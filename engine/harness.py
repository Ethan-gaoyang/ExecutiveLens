"""Single-writer controller. SQLite transactions are the authoritative checkpoints."""

import contextlib
import datetime as dt
import hashlib
import json
import sqlite3
import threading
import time
import uuid

from . import feed
from .agents import ROLES, act, route
from .finance import (
    ROOT,
    bridge,
    evaluate,
    event_study,
    history,
    read_book,
    require,
    stress,
)
from .signals import enrich, intake, replay, triage


def dump(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, allow_nan=False)


def digest(x):
    return hashlib.sha256(dump(x).encode()).hexdigest()[:20]


def now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def load(f):
    return json.loads((ROOT / f).read_text())


def default():
    return dict(
        rows=read_book((ROOT / "examples/book.csv").read_bytes()), nav=1e9, budget=100
    )


def snapshot():
    paths = [
        *(ROOT / "engine").glob("*.py"),
        ROOT / "engine/roles.json",
        ROOT / "examples/guidance.json",
        ROOT / "examples/smci.json",
        ROOT / "examples/leadership.json",
        ROOT / "examples/track-records.json",
    ]
    return digest({p.name: p.read_text() for p in paths})


def fact(event, claim="observation"):
    require(
        event.get("source") and event.get("text") and event.get("id"), "Source missing"
    )
    require(
        dt.date.fromisoformat(event["published"])
        <= dt.date.fromisoformat(event["asof"]),
        "Future evidence",
    )
    if event.get("accepted"):
        require(event["accepted"][:10] <= event["asof"], "Not yet published")
    require(
        event["status"] == "confirmed" or claim != "confirmed",
        "Allegation is not a finding",
    )
    require(not event.get("sensitive") or claim != "publish", "Human review required")


def permission(actor, op):
    require(
        op
        in {
            "controller": ["write_state"],
            "pm": ["book", "approve"],
            "founder": ["release"],
            "agent": ["candidate"],
        }.get(actor, []),
        "Permission denied",
    )


def check_amounts(numbers, book):
    expected = stress(book)
    require(
        expected["bp"] == numbers["bp"] and expected["rows"] == numbers["rows"],
        "Financial recomputation mismatch",
    )


def manifest(r):
    parts = [
        r[k]
        for k in (
            "code",
            "portfolio",
            "event",
            "results",
            "numbers",
            "release",
            "mode",
            "roles",
        )
    ]
    # Adopted adjustment participates in the manifest so any later edit to the
    # decision breaks the approve-time "Changed research" check.
    parts.append(dump(r["adopted"]) if r.get("adopted") else "")
    parts.extend([r.get("rejected"), r.get("parent"), r.get("carry"), r.get("pm_check")])
    return digest(parts)


def pending_proposal(r):
    """The impact role's structured proposal, if any, still unadopted."""
    o = r["results"].get("impact")
    a = o and o.get("adjustment")
    if not a or r.get("adopted") or r.get("rejected"):
        return None
    # Evidence discipline: a proposal must cite a fact the desk already holds.
    return a if a.get("evidence_id") == r["event"]["id"] else None


def adjustment_row(a):
    """Shape an adopted proposal into a bridge() adjustment row."""
    return {"event": a["mechanism"], "gross": a["amount"], "included": 0, "delta": a["amount"], "unit": "USDm"}


def verify(r):
    check_amounts(r["numbers"], r["portfolio"])
    n = r["numbers"]
    e = r["event"]
    if "mid" in e:
        rows = list(e["adjustments"])
        if r.get("carry"):
            rows.append(adjustment_row(r["carry"]))
        if r.get("adopted"):
            rows.append(adjustment_row(r["adopted"]))
        require(
            n.get("forecast") == bridge(e["mid"], rows), "Forecast mismatch"
        )
    if "returns" in e:
        require(n.get("car") == event_study(e["returns"]), "Return mismatch")
    require(
        set(r["results"]) == set(r["roles"]) and digest(r["results"]) == r["saved"],
        "Artifact set changed",
    )


def notify(c, key, body):
    c.execute("insert or ignore into notes values(?,?,?)", (key, now(), body))


def get(c, k):
    r = c.execute("select body from settings where k=?", (k,)).fetchone()
    return json.loads(r[0]) if r else None


def put(c, k, v):
    c.execute("insert or replace into settings values(?,?)", (k, dump(v)))


def active(c):
    return get(c, "release") or 4


def book(c):
    return get(c, "book") or default()


def fileval(e):
    return (e["ticker"], e["id"], dump(e))


class Desk:
    def __init__(self, base=None):
        self.home = ROOT / ".runtime" if base is None else base
        self.home.mkdir(exist_ok=True, parents=True)
        self.path = self.home / "desk.sqlite"
        self.mutex = threading.Lock()
        with self.db() as c:
            c.executescript("""
             create table if not exists settings(k text primary key,body text);
             create table if not exists filings(t text,id text primary key,body text);
             create table if not exists runs(id text primary key,rev integer,body text);
             create table if not exists notes(k text primary key,ts text,body text);
             create table if not exists trace(id integer primary key,ts text,rid text,action text,body text);
             """)
            if not get(c, "seeded"):
                for rows in load("examples/filings.json").values():
                    c.executemany(
                        "insert or ignore into filings values(?,?,?)",
                        map(fileval, rows),
                    )
                put(c, "seeded", True)

    @contextlib.contextmanager
    def db(self):
        c = sqlite3.connect(self.path, timeout=12)
        try:
            c.execute("begin immediate")
            yield c
            c.commit()
        except BaseException:
            c.rollback()
            raise
        finally:
            c.close()

    @staticmethod
    def log(c, key, action, data):
        c.execute(
            "insert into trace(ts,rid,action,body) values (?,?,?,?)",
            (now(), key, action, dump(data)),
        )

    def set_book(self, b, actor="pm"):
        try:
            permission(actor, "book")
        except ValueError:
            with self.db() as c:
                self.log(c, actor, "denied", {"action": "book"})
            raise
        clean = stress(b)
        for row in clean["rows"]:
            for k in ["cap", "bp"]:
                row.pop(k)
        value = dict(rows=clean["rows"], nav=clean["nav"], budget=clean["budget"])
        with self.db() as c:
            prev = book(c)
            if digest(prev) != digest(value):
                self.log(c, "PM", "mandate", {"prior": prev, "new": value})
                put(c, "book", value)

    def refresh(self):
        if not self.mutex.acquire(False):
            return "scan in progress"
        try:
            with self.db() as c:
                tickers = [r["ticker"] for r in book(c)["rows"]]

            def record(t, rows, error):
                with self.db() as c:
                    last = get(c, "feed." + t) or {}
                    put(
                        c,
                        "feed." + t,
                        dict(
                            attempt=now(),
                            last=last.get("last") if error else now(),
                            error=error,
                        ),
                    )
                    for e in rows:
                        new = c.execute(
                            "insert or ignore into filings values(?,?,?)", fileval(e)
                        ).rowcount
                        if new:
                            notify(c, e["id"], t + " · " + e["title"] + " · index only")
                            self.log(
                                c, e["id"], "new-index", dict(published=e["published"])
                            )
                for e in rows:
                    if (e["kind"] != "full" or enrich(e)["priority"] == "Review") and e[
                        "id"
                    ] not in old:
                        self.start(e["id"], mode="rules")

            with self.db() as c:
                old = {r[0] for r in c.execute("select id from filings")}
            feed.scan(tickers, record)
            return "scan finished"
        finally:
            self.mutex.release()

    def decide(self, key, reason, actor="pm"):
        permission(actor, "approve")
        with self.db() as c:
            self.packet(c, key)
            decisions = get(c, "decisions") or {}
            if reason is None:
                decisions.pop(key, None)
            else:
                require(
                    isinstance(reason, str) and 5 <= len(reason.strip()) <= 220,
                    "Give a reason (5–220 characters)",
                )
                decisions[key] = dict(reason=reason.strip(), by=actor, time=now())
            put(c, "decisions", decisions)
            self.log(
                c,
                key,
                "close-review" if reason else "reopen",
                dict(reason=reason, by=actor),
            )

    def add_note(self, x):
        with self.db() as c:
            e = intake(x, [r["ticker"] for r in book(c)["rows"]], now()[:10])
            e["id"] = "note-" + digest(
                [e["ticker"], e["source"], e["text"], e["published"], e["kind"]]
            )
            if c.execute(
                "insert or ignore into filings values(?,?,?)", fileval(e)
            ).rowcount:
                self.log(c, e["id"], "private-intake", {"kind": e["kind"]})
        return self.start(e["id"])

    def assess_host(self, data, issuer):
        from .leadership import imported_case
        e = imported_case(data,issuer,now()[:10])
        key = "host:"+digest(e)
        with self.db() as c:
            put(c,key,e)
        return self.start(key,full=True,issuer=issuer)

    def packet(self, c, key):
        if key.startswith("host:"):
            e = get(c,key)
            require(e and key=="host:"+digest(e), "Host packet changed")
        elif key.startswith("case:"):
            from .leadership import packet
            e = packet(key[5:])
        elif key in ("policy", "update"):
            e = load("examples/" + key + ".json")
        else:
            row = c.execute("select body from filings where id=?", (key,)).fetchone()
            require(row, "Source not in filing registry")
            e = json.loads(row[0])
            require(e["id"] == key, "Source mismatch")
            day = now()[:10]
            e["asof"] = max(e["published"], e["accepted"][:10], e.get("received", ""))
            require(e["asof"] <= day, "Future evidence")
        fact(e)
        return e

    def start(
        self, key="policy", mode="rules", full=False, pause_after=None, limit=None, issuer=None
    ):
        require(mode in ("rules", "codex", "recorded"), "Invalid run mode")
        require(
            mode != "recorded" or (key == "policy" and full),
            "Recording only for full LAB-01",
        )
        try:
            with self.db() as c:
                e = self.packet(c, key)
                if issuer is not None:
                    require(key not in ("policy","update") and e["ticker"] == issuer, "Company evidence mismatch")
        except ValueError as exc:
            with self.db() as c:
                self.log(c, key, "source-rejected", str(exc))
            raise
        require(
            not e.get("sensitive") or mode == "rules", "Private material stays local"
        )
        with self.db() as c:
            b = book(c)
            n = stress(b)
            require(
                key in ("policy", "update") or key.startswith(("case:","host:"))
                or e["ticker"] in [x["ticker"] for x in b["rows"]],
                "Issuer outside mandate",
            )
            if "mid" in e:
                n["forecast"] = bridge(e["mid"], e["adjustments"])
            if "returns" in e:
                n["car"] = event_study(e["returns"])
            kind = "full" if full else e["kind"]
            base = dict(
                key=key,
                mode=mode,
                kind=kind,
                event=e,
                portfolio=b,
                release=active(c),
                code=snapshot(),
            )
            if key == "update":
                # A new PM decision changes the child identity. Never pick up an
                # older scenario from a different mandate or model release.
                parents = [json.loads(row[0]) for row in c.execute(
                    "select body from runs order by rowid desc")]
                candidates = [z for z in parents if z["key"] == "policy"
                              and z["mode"] == mode and z["portfolio"] == b
                              and z["release"] == base["release"] and z["code"] == base["code"]
                              and z["stage"] in ("approved", "review")]
                parent = next((z for z in candidates if z["stage"] == "approved"),
                              candidates[0] if candidates else None)
                base["parent"] = parent["id"] if parent else None
                base["carry"] = None
                if parent:
                    require(manifest(parent) == parent["manifest"], "Changed parent")
                    if parent["stage"] == "approved" and parent.get("adopted"):
                        base["carry"] = parent["adopted"]
                        n["forecast"] = bridge(e["mid"], e["adjustments"] + [adjustment_row(base["carry"])])
            rid = digest(base)
            if c.execute("select 1 from runs where id=?", (rid,)).fetchone():
                return self.read(c, rid)
            run = dict(
                **base,
                id=rid,
                created=now(),
                rev=0,
                stage="ready",
                numbers=n,
                roles=route(kind),
                results={},
                calls=0,
                spent=0,
                round=1,
                attempt={},
                limit=limit if limit is not None else (40 if kind == "full" else 12),
            )
            if not e.get("sensitive"):
                notify(
                    c,
                    e["id"],
                    e["ticker"]
                    + " · "
                    + e["title"]
                    + " · "
                    + ("simulation" if key in ("policy", "update") else "index only"),
                )
            c.execute("insert into runs values(?,?,?)", (rid, 0, dump(run)))
            self.log(c, rid, "start", dict(key=key, mode=mode, release=run["release"]))
        return self.resume(rid, pause_after)

    @staticmethod
    def read(c, rid):
        r = c.execute("select body from runs where id=?", (rid,)).fetchone()
        require(r, "Missing run")
        return json.loads(r[0])

    def write(self, c, r, what, info):
        old = r["rev"]
        r["rev"] += 1
        ok = c.execute(
            "update runs set rev=?,body=? where id=? and rev=?",
            (old + 1, dump(r), r["id"], old),
        ).rowcount
        require(ok, "Stale state revision")
        self.log(c, r["id"], what, info)

    def command(self, rid, cmd, actor="pm"):
        permission(actor, "approve")
        with self.db() as c:
            r = self.read(c, rid)
            if cmd in ("adopt", "reject"):
                require(r["stage"] == "proposed", "No proposal pending")
                require(manifest(r) == r["manifest"], "Changed proposal")
                verify(r)
            if cmd == "adopt":
                # PM gate for the structured adjustment proposal. Adopting
                # recomputes the forecast with the proposal as an extra bridge
                # row; the run then carries both scenarios (pre/post) through
                # review so the reviewer signs off on the delta, not a number.
                require(r["stage"] == "proposed", "No proposal pending")
                a = pending_proposal(r)
                require(a, "Proposal invalid or evidence missing")
                r["adopted"] = dict(a, adopted_by=actor, adopted_at=now())
                if "mid" in r["event"]:
                    rows = list(r["event"]["adjustments"])
                    rows.append(adjustment_row(a))
                    r["numbers"]["forecast"] = bridge(r["event"]["mid"], rows)
                    r["numbers"]["pre_adopt_forecast"] = bridge(
                        r["event"]["mid"], r["event"]["adjustments"]
                    )
                verify(r)
                r["pm_check"] = {"decision":cmd,"recomputed_USDm":r["numbers"]["forecast"]}
                r["manifest"] = manifest(r)
                r["stage"] = "review"
                notify(c, "adopt" + rid, "Adjustment adopted · " + a["mechanism"])
            elif cmd == "reject":
                require(r["stage"] == "proposed", "No proposal pending")
                r["rejected"] = dict(pending_proposal(r) or {}, rejected_by=actor)
                verify(r)
                r["pm_check"] = {"decision":cmd,"recomputed_USDm":r["numbers"]["forecast"]}
                r["manifest"] = manifest(r)
                r["stage"] = "review"
                notify(c, "reject" + rid, "Adjustment rejected · decision recorded")
            elif cmd == "approve":
                require(
                    r["stage"] == "review" and r["event"]["status"] == "confirmed",
                    "No eligible research",
                )
                verify(r)
                require(manifest(r) == r["manifest"], "Changed research")
                require(
                    r["mode"] != "recorded"
                    and all(o["decision"] == "pass" for o in r["results"].values()),
                    "Resolve findings",
                )
                require(
                    digest(book(c)) == digest(r["portfolio"])
                    and r["code"] == snapshot()
                    and r["release"] == active(c),
                    "Stale inputs",
                )
                require(
                    self.packet(c, r["key"]) == r["event"], "Revalidate changed source"
                )
                if r["key"] == "update" and r.get("parent"):
                    parent = self.read(c, r["parent"])
                    require(parent["stage"] == "approved" and manifest(parent)==parent["manifest"]
                            and parent.get("adopted")==r["carry"],
                            "Parent changed or awaits approval. Approve parent and rerun update.")
                r["stage"] = "approved"
                r["approved_by"] = actor
                r["approved_at"] = now()
                notify(c, "approved" + rid, "Approved simulation · " + r["event"]["id"])
            elif cmd in ("cancel", "pause"):
                require(
                    r["stage"]
                    in ("ready", "running", "paused", "blocked", "proposed"),
                    "Terminal or reviewed",
                )
                r["stage"] = "cancelled" if cmd == "cancel" else "paused"
            else:
                raise ValueError("Invalid transition")
            self.write(c, r, cmd, dict(actor=actor))
        return r

    def resume(self, rid, pause_after=None):
        token = uuid.uuid4().hex
        with self.db() as c:
            r = self.read(c, rid)
            if r["stage"] in (
                "review",
                "approved",
                "exhausted",
                "cancelled",
                "indexed",
                "escalated",
                "proposed",
            ):
                return r
            require(
                r["stage"] != "running" or time.time() > r.get("lease", 0),
                "Worker lease active",
            )
            require(
                snapshot() == r["code"] and self.packet(c, r["key"]) == r["event"],
                "Source or package changed",
            )
            require(
                digest(book(c)) == digest(r["portfolio"]),
                "Mandate changed, fork a new case",
            )
            require(
                r["id"]
                == digest(
                    {
                        k: r[k]
                        for k in (
                            "key",
                            "mode",
                            "kind",
                            "event",
                            "portfolio",
                            "release",
                            "code",
                            *(("parent", "carry") if r["key"] == "update" else ()),
                        )
                    }
                ),
                "Input checkpoint mismatch",
            )
            if r.get("saved"):
                require(digest(r["results"]) == r["saved"], "Checkpoint mismatch")
            r.update(token=token, lease=time.time() + 180, stage="running")
            self.write(c, r, "lease", {"done": list(r["results"])})
        while True:
            with self.db() as c:
                r = self.read(c, rid)
                if r["stage"] != "running" or r["token"] != token:
                    return r
                pending = [role for role in r["roles"] if role not in r["results"]]
                if not pending:
                    verify(r)
                    failures = [
                        k for k, v in r["results"].items() if v["decision"] != "pass"
                    ]
                    if failures and r["round"] < 3 and r["mode"] == "codex":
                        r["round"] += 1
                        r["feedback"] = {k: r["results"][k] for k in failures}
                        self.log(c, rid, "revision", r["results"])
                        r["results"] = {
                            k: v
                            for k, v in r["results"].items()
                            if k not in failures + ["cross", "impact", "reviewer"]
                        }
                        r["saved"] = digest(r["results"])
                        self.write(c, r, "repair", failures)
                        continue
                    r["stage"] = (
                        "escalated"
                        if failures or r["event"]["status"] == "unverified"
                        else "indexed"
                        if r["event"]["status"] == "index"
                        else "review"
                    )
                    r["issues"] = failures
                    r["manifest"] = manifest(r)
                    proposal = pending_proposal(r)
                    if proposal and r["stage"] == "review":
                        # Structured adjustment exists: hold for the PM gate
                        # instead of auto-pricing. The forecast is NOT recomputed
                        # until the PM adopts it.
                        r["stage"] = "proposed"
                    self.write(
                        c,
                        r,
                        "delivery",
                        {
                            "stage": r["stage"],
                            "issues": failures,
                            "manifest": r["manifest"],
                        },
                    )
                    return r
                role = pending[0]
                attempt = str(r["round"]) + role
                if (
                    r["calls"] >= r["limit"]
                    or r["spent"] >= 1800
                    or r["attempt"].get(attempt, 0) >= 3
                ):
                    r["stage"] = "exhausted"
                    self.write(c, r, "limit", role)
                    return r
                r["attempt"][attempt] = r["attempt"].get(attempt, 0) + 1
                if r["mode"] == "codex":
                    r["calls"] += 1
                r["lease"] = time.time() + 180
                self.write(c, r, "dispatch", [role, r["round"], r["attempt"][attempt]])
            started = time.monotonic()
            try:
                ctx = dict(r["results"])
                if r.get("feedback"):
                    ctx["review_notes"] = r["feedback"]
                if r["mode"] == "recorded":
                    o = load("evidence/codex/" + role + ".json")
                else:
                    o = act(
                        role,
                        r["event"],
                        r["numbers"],
                        ctx,
                        r["mode"],
                        min(150, 1800 - r["spent"]),
                    )
                require(
                    o["source"] == r["event"]["source"] and o["finding"],
                    "Artifact mismatch",
                )
            except Exception as exc:
                r.update(
                    stage="blocked",
                    problem=type(exc).__name__ + " · retry when service is available",
                )
                r["spent"] += time.monotonic() - started
                with self.db() as c:
                    current = self.read(c, rid)
                    if current["rev"] != r["rev"]:
                        return current
                    self.write(c, r, "blocked", role)
                return r
            r["spent"] += time.monotonic() - started
            r["results"][role] = o
            r.pop("problem", None)
            r["saved"] = digest(r["results"])
            if pause_after == len(r["results"]):
                r["stage"] = "paused"
            with self.db() as c:
                current = self.read(c, rid)
                if current["rev"] != r["rev"]:
                    return current
                self.write(c, r, "checkpoint", [role, o["decision"], r["saved"]])
            if r["stage"] == "paused":
                return r

    def summary(self):
        with self.db() as c:
            b = book(c)
            n = stress(b)
            w = active(c)
            statuses = {r["ticker"]: get(c, "feed." + r["ticker"]) for r in n["rows"]}
            events = [
                json.loads(x[0])
                for x in c.execute(
                    "select body from filings where t in ("
                    + ",".join("?" * len(statuses))
                    + ")",
                    list(statuses),
                )
            ]
            events = sorted(
                map(enrich, events), key=lambda e: e["accepted"], reverse=True
            )
            queue = triage(events, n["rows"], now()[:10], get(c, "decisions") or {})
            code = snapshot()
            runs = [
                json.loads(x[0])
                for x in c.execute("select body from runs order by rowid desc limit 40")
            ]
            for r in runs:
                r["stale"] = (
                    digest(r["portfolio"]) != digest(b)
                    or code != r["code"]
                    or r["release"] != w
                )
                r.pop("token", None)
            notes = [
                dict(time=t, body=m)
                for t, m in c.execute(
                    "select ts,body from notes order by rowid desc limit 40"
                )
            ]
            logs = [
                dict(ts=t, id=i, action=a)
                for t, i, a in c.execute(
                    "select ts,rid,action from trace order by id desc limit 60"
                )
            ]
            change = get(c, "candidate")
            can_rollback = bool(get(c, "rollback"))
        weights = {p["ticker"]: p["weight"] for p in n["rows"]}
        sources = sum(
            abs(weights[t])
            for t, v in statuses.items()
            if v
            and v["last"]
            and not v["error"]
            and time.time() - dt.datetime.fromisoformat(v["last"]).timestamp() < 7200
        )
        direct = sorted(
            [p for p in n["rows"] if p["bp"] is not None], key=lambda p: p["bp"]
        )
        headline = (
            ", ".join(f"{p['ticker']} {p['bp']:+g} bp" for p in direct if p["bp"] < 0)
            or "No adverse input"
        )
        report = f"Scenario {n['bp']:+g} bp · covered gross {n['coverage']:.1f}% · {headline}."
        from .leadership import universe, revenue_records
        return dict(
            cases=universe(),
            replay=[replay(day) for day in ("2024-08-28", "2024-10-30", "2025-02-25")],
            queue=queue,
            portfolio=n,
            feed=events,
            health=statuses,
            runs=runs,
            notes=notes,
            trace=logs,
            coverage=round(sources / sum(abs(w) for w in weights.values()) * 100, 1),
            quarters=load("examples/quarters.json"),
            guidance=history(w, revenue_records()),
            metrics=evaluate(w),
            brief=report,
            canRollback=can_rollback,
            candidate=change,
            version=code,
            recording={k: load("evidence/codex/" + k + ".json") for k in ROLES},
        )

    def brief(self, weekly=False):
        s = self.summary()
        d = dt.datetime.now(dt.timezone.utc)
        k = d.strftime("week %G-%V" if weekly else "morning %F")
        line = k + " · " + s["brief"] + " SEC checks " + str(s["coverage"]) + "% · "
        line += (
            str(len(s["runs"]))
            + " recent runs · "
            + str(sum(r["stage"] == "escalated" for r in s["runs"]))
            + " escalations"
            if weekly
            else "Open checks · "
            + (
                ", ".join(
                    dict.fromkeys(
                        x["ticker"] + " " + x["channel"]
                        for x in s["queue"]
                        if not x["decision"]
                    )
                )[:220]
                or "no current queue items"
            )
        )
        with self.db() as c:
            notify(c, k, line)
        return line

    def evo(self, action="evaluate", actor="founder"):
        with self.db() as c:
            w = active(c)
            old = get(c, "candidate")
            if action == "evaluate":
                candidate = 8 if w == 4 else 4
                a, b = evaluate(w), evaluate(candidate)
                win = all(
                    b[part]["m1"]["mape"] < a[part]["m1"]["mape"]
                    for part in ("development", "holdout")
                )
                release = digest(
                    [snapshot(), load("examples/guidance.json"), candidate]
                )
                old = dict(
                    prior=a,
                    next=b,
                    stage="pending" if win else "retain",
                    candidate=release,
                )
            elif action == "adopt":
                permission(actor, "release")
                require(old and old["stage"] == "pending", "No eligible candidate")
                candidate = old["next"]["window"]
                require(
                    old["candidate"]
                    == digest([snapshot(), load("examples/guidance.json"), candidate]),
                    "Invalidated candidate",
                )
                put(c, "release", candidate)
                put(c, "rollback", old)
                old["stage"] = "adopted"
            elif action == "rollback":
                permission(actor, "release")
                old = get(c, "rollback")
                require(old and old["next"]["window"] == w, "No adopted candidate")
                put(c, "rollback", None)
                put(c, "release", old["prior"]["window"])
                old["stage"] = "rolled back"
            else:
                raise ValueError("Unknown action")
            put(c, "candidate", old)
            self.log(c, "Evo", action, old)
            return old
