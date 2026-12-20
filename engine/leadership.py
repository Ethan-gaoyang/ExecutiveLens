"""Dated research cases. Public observations and editable teaching priors stay separate."""
import json
from statistics import mean
from datetime import date
from .finance import ROOT, history, require


def read(file):
    return json.loads((ROOT / "examples" / file).read_text())


def calibration(rows):
    if not rows:
        return dict(n=0, score=None, note="No matched revenue range in this case. Leave guidance unscored.")
    errors = [(r["actual"] / r["mid"] - 1) * 100 for r in rows]
    misses = [max(0, r["mid"] - r["width"] - r["actual"]) for r in rows]
    accuracy, bias = mean(map(abs, errors)), mean(errors)
    below = sum(m > 0 for m in misses)
    above = sum(r["actual"] > r["mid"] + r["width"] for r in rows)
    n = len(rows)
    # Teaching convention: cap absolute error penalty at 10% and require four periods.
    score = round(60 * max(0, 1 - accuracy / 10) + 40 * (1 - below/n)) if n >= 4 else None
    note = (f"{n} matched quarter{'s' if n != 1 else ''}. Mean absolute midpoint error "
            f"{accuracy:.2f}%, signed bias {bias:+.2f}%, {below} below range. ")
    note += ("Insufficient history for a recurring pattern." if n < 4 else
             "Test conservative targets against demand surprises." if bias > 0 else
             "Check for optimism and delivery slippage.")
    return dict(n=n, score=score, note=note, accuracy=round(accuracy,2), bias=round(bias,2),
                below=below, above=above, inside=n-above-below, worst=round(max(misses),2))


def score(inputs, guide):
    require(len(inputs) == 8 and all(type(x) is int and 1 <= x <= 5 for x in inputs), "Bad prior")
    execution, capital, organization, structure, signals, resilience, exposure, response = [
        (x - 1) * 25 for x in inputs]
    # Response is part of organizational capability and moderates ONLY incremental shock risk.
    components = [execution, capital, (organization + response)/2]
    if guide is not None:
        components.append(guide)
    base = .4*structure + .4*signals + .2*(100-resilience)
    multiplier = 1 + .5*(exposure/100)*(1-response/100)
    return dict(quality=round(mean(components),2), base=round(base,2),
                multiplier=multiplier, risk=round(min(100,base*multiplier),2))


def revenue_records():
    # Keep the original two-issuer method comparison fixed. Broader case studies
    # belong to the tracker only and must not leak into the holdout.
    return read("guidance.json") | read("track-records.json")["records"]


def commitments(item, cutoff):
    if not item:
        return None
    require(all(item[k].startswith("https://") for k in ("source","result")),
            "Missing commitment evidence")
    for row in item["items"]:
        require(item["issued"] < row["end"] <= item["reported"] <= cutoff,
                "Commitment outside observation window")
        require(row["value"] > 0 and row["lo"] > 0, "Invalid commitment")
        if "hi" in row:
            require(row["hi"] > row["lo"], "Invalid segment range")
            row["outcome"] = ("Below" if row["value"] < row["lo"] else
                              "Above" if row["value"] > row["hi"] else "Inside")
        elif row["unit"] == "USDm":
            row["outcome"] = "At or above reference" if row["value"] >= row["lo"] else "Below reference"
        else:
            row["outcome"] = "Met" if row["value"] > row["lo"] else "Missed"
    return item


def case_metrics(t,c,pairs):
    g = calibration(pairs)
    if c["other"]:
        g["note"] = " · ".join(row["label"] + " " + row["outcome"].lower() for row in c["other"]["items"])
    if pairs and (date.fromisoformat(c["date"])-date.fromisoformat(pairs[-1]["reported"])).days > 365:
        g["score"] = None
        g["note"] += " Historical archive only. The last observation predates the case by more than one year."
    if t == "SMCI":
        g["note"] += " Uses original outlooks and quarterly releases, before any later revisions."

    return g


def universe():
    cases = read("leadership.json")
    raw = revenue_records()
    other = read("track-records.json")["other"]
    for t, c in cases.items():
        c["other"] = commitments(other.get(t),c["date"])
        rows = [r for r in raw.get(t, []) if r["reported"] <= c["date"]]
        require(len({r["end"] for r in rows}) == len(rows), "Duplicate target")
        for r in rows:
            require(r["issued"] < r["end"] <= r["reported"] and r["width"] > 0
                    and all(r[k].startswith("https://") for k in ("source","result")), "Bad pair")
        pairs = history(records={t:rows})[t]
        g = case_metrics(t,c,pairs)
        c.update(ticker=t, guidance=g, rows=pairs, scores=score(c["assumptions"],g["score"]))
    return cases


def packet(ticker):
    c = universe().get(ticker)
    require(c, "No dated leadership case for this issuer")
    return dict(id="BRIEF-"+ticker, ticker=ticker, source=c["url"], published=c["date"],
                asof=c["date"], kind="full", status="confirmed", sensitive=False,
                title=c["name"]+" · historical leadership exercise", text=c["fact"],
                leadership=c, context="Illustrative priors. Only the dated observation and paired releases are facts.")


def role_output(role, event, prior):
    c = event["leadership"]
    s = c["scores"]
    require(c["ticker"] == event["ticker"] and c["url"] == event["source"], "Issuer mismatch")
    if role == "reviewer":
        require(all(k in prior and prior[k]["source"] == c["url"] for k in
                    ("director","guidance","organization","governance","external","cross","impact")),
                "Missing handoff")
        require((case_metrics(c["ticker"],c,c["rows"]) if "other" in c else calibration(c["rows"])) == c["guidance"]
                and (score(c["assumptions"], c["guidance"]["score"]) if c["assumptions"] is not None else None) == s, "Recompute before release")
    findings = {
        "director": (c["question"], "Use only evidence available by "+c["date"]+"."),
        "guidance": (c["guidance"]["note"], "Inspect original dates, range and actual in the ledger."),
        "governance": ("Structural vulnerability is an analyst assumption. Board effectiveness is unverified.",
                       "Check proxy, succession and delegated authority."),
        "organization": (c["organization"], "Corroborate with operating outcomes and independent reporting."),
        "external": (c["shock"]+" is a stress assumption.", c["response"]),
        "cross": (c["counter"], "Challenge attribution. Multiple issuer releases still represent one issuer."),
        "impact": (f"Illustration: quality {s['quality']:.1f}, risk {s['base']:.1f} → {s['risk']:.1f}." if s else "No analyst assumptions. Numerical assessment withheld.",
                   c["capital"]),
        "reviewer": ("Matched issuer, seven handoffs and recomputed indicators. Assumptions need PM review.",
                     c["trigger"])
    }
    finding, check = findings[role]
    return dict(finding=finding, check=check, decision="pass", source=c["url"])



def imported_case(data, issuer, today):
    """Validate a host agent's new issuer packet. All inputs remain unverified."""
    import math
    import re
    from urllib.parse import urlsplit

    def day(d):
        return date.fromisoformat(d).isoformat()

    def link(url):
        u = urlsplit(url)
        require(u.scheme == "https" and u.hostname and not u.username and not u.password,
                "Public HTTPS source required")
        return url

    require(isinstance(data,dict) and data.get("ticker")==issuer and
            re.fullmatch(r"[A-Z0-9.:-]{1,22}",issuer), "Company evidence mismatch")
    fields = ("name","question","fact","counter","response","capital","organization","trigger","shock")
    c = {k: data[k].strip() for k in fields}
    require(all(0 < len(x) <= 1200 for x in c.values()), "Invalid case text")
    c.update(ticker=issuer, date=day(data["date"]), url=link(data["url"]))
    require(c["date"] <= today, "Future evidence")
    currency = data["unit"]
    require(currency in ("CNYm","HKDm","USDm"), "Use a single currency in millions")
    rows = []
    for r in data.get("rows",[]):
        require(r["ticker"] == issuer and r["unit"] == currency, "Issuer or unit mismatch")
        issued,end,reported = [day(r[k]) for k in ("issued","end","reported")]
        require(issued < end <= reported <= c["date"] and
                all(x["end"] != end for x in rows), "Invalid target dates")
        lo,hi,actual = [r[k] for k in ("low","high","actual")]
        require(all(type(x) in (float,int) and math.isfinite(x) and 0<x<1e12
                    for x in (lo,hi,actual)) and lo<hi, "Invalid amount")
        rows.append(dict(issued=issued,end=end,reported=reported,mid=(hi+lo)/2,
                         width=(hi-lo)/2,unit=currency,actual=actual,
                         source=link(r["source"]),result=link(r["result"])))
    g = calibration(rows)
    inputs = data.get("assumptions")
    c.update(rows=rows, unit=currency, guidance=g, assumptions=inputs,
             scores=score(inputs,g["score"]) if inputs is not None else None)
    return dict(id="HOST-"+issuer, ticker=issuer, source=c["url"], published=c["date"],
                asof=c["date"], kind="full", status="unverified", sensitive=True,
                title=c["name"]+" · host research", text=c["fact"], leadership=c,
                context="Imported observations require human source verification.")
