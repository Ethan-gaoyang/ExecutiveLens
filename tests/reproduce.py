"""Build an offline view and an auditable run record from disposable teaching data."""

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from engine.harness import ROOT, Desk, now, put, snapshot


def save(name, obj):
    (ROOT / "evidence" / name).write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + "\n"
    )


def describe(r):
    return {
        k: r[k]
        for k in (
            "id",
            "parent",
            "key",
            "mode",
            "stage",
            "round",
            "roles",
            "saved",
            "manifest",
            "attempt",
            "issues",
            "approved_by",
        )
        if k in r
    } | {
        "sales_USDm": r["numbers"].get("forecast"),
        "bp": r["numbers"]["bp"],
        "saved_count": len(r["results"]),
    }


def crash_and_reopen(home):
    # Exit in the fourth dispatch. No graceful pause, no manual editing of the database.
    child = """import os,sys
from pathlib import Path
from engine import harness
original=harness.act
def crash(role,*args):
    if role=='organization':os._exit(42)
    return original(role,*args)
harness.act=crash
harness.Desk(Path(sys.argv[1])).start('policy',full=True)
"""
    proc = subprocess.run([sys.executable, "-c", child, str(home)], cwd=ROOT)
    assert proc.returncode == 42
    d = Desk(home)
    old = d.summary()["runs"][0]
    assert len(old["results"]) == 3 and old["stage"] == "running"
    try:
        d.resume(old["id"])
    except ValueError as e:
        assert "lease" in str(e)
        refusal = str(e)
    else:
        raise AssertionError("active lease should block dispatch")
    # Simulate time passage, preserve the persisted lease and all outputs.
    with patch("engine.harness.time.time", return_value=time.time() + 181):
        new = d.resume(old["id"])
    assert new["stage"] == "proposed" and len(new["results"]) == 8
    assert all(new["results"][k] == v for k, v in old["results"].items())
    assert sum(new["attempt"].values()) == 9
    d.command(new["id"], "adopt")
    approved = d.command(new["id"], "approve")
    u = d.start("update")
    held = d.start("policy", "recorded", True)
    assert u["parent"] == new["id"] and u["numbers"]["forecast"] == 9615
    assert held["stage"] == "escalated"
    before = d.summary()
    assert len([x for x in before["notes"] if "Export scope" in x["body"]]) == 1
    evo = d.evo()
    assert evo["stage"] == "retain"
    d.brief()
    d.brief(True)
    state = d.summary()
    report = dict(
        engine=snapshot(),
        utc=now(),
        data="synthetic exercise. Real child exit. Simulated +181 seconds. No model calls during replay.",
        child_exit=proc.returncode,
        interrupted=describe(old),
        premature_retry=refusal,
        recovered=describe(new),
        unchanged_outputs=list(old["results"]),
        dispatches=sum(new["attempt"].values()),
        PM_simulation=describe(approved),
        new_evidence=describe(u),
        recorded_model_case=describe(held),
        notifications=before["notes"],
        variant_comparison=evo,
        trace_oldest_first=before["trace"][::-1],
    )
    save("run.json", report)
    return state


def rollback(home):
    d = Desk(home)
    with d.db() as c:
        put(c, "release", 8)
    trial = [d.evo(action) for action in ("evaluate", "adopt", "rollback")]
    assert d.summary()["metrics"]["window"] == 8
    save(
        "rollback.json",
        dict(
            fixture="Separate sandbox seeded with an 8-quarter incumbent. Simulated founder click.",
            actions=trial,
            final_window=8,
        ),
    )


def stand_alone(state):
    html = (ROOT / "frontend/index.html").read_text()
    css = (ROOT / "frontend/desk.css").read_text()
    js = (ROOT / "frontend/desk.js").read_text()
    value = json.dumps(
        dict(state, poll=False, codex=False, errors=[]), ensure_ascii=False
    ).replace("<", "\\u003c")
    html = html.replace(
        '<link href="/desk.css" rel="stylesheet" />', "<style>" + css + "</style>"
    )
    html = html.replace(
        '<script src="/desk.js"></script>',
        "<script>window.EL_SNAPSHOT="
        + value
        + "</script><script>"
        + js.replace("</script", "<\\/script")
        + "</script>",
    )
    assert 'src="/desk' not in html and 'href="/desk' not in html
    (ROOT / "evidence/Walkthrough.html").write_text(html)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        state = crash_and_reopen(home / "a")
        rollback(home / "b")
        state["branches"] = {}
        for cmd, expected in [("adopt", 9615), ("reject", 9765)]:
            desk = Desk(home / cmd)
            start = desk.start("policy", full=True)
            desk.command(start["id"], cmd)
            parent = desk.command(start["id"], "approve")
            child = desk.start("update")
            assert child["numbers"]["forecast"] == expected and child["parent"] == parent["id"]
            state["branches"][cmd] = [describe(r) for r in (start,parent,child)]
        save("pm-branches.json", state["branches"])
        case_desk = Desk(home / "cases")
        state["caseRuns"] = {}
        for ticker in state["cases"]:
            r = case_desk.start("case:"+ticker, full=True, issuer=ticker)
            assert r["stage"] == "review" and len(r["results"]) == 8
            state["caseRuns"][ticker] = dict(id=r["id"], results=r["results"], manifest=r["manifest"])
        save("leadership-runs.json", state["caseRuns"])
        stand_alone(state)
        print(
            "Recovered after dispatch 4. Preserved outputs 1–3. Updated 9700 to 9550 to 9615. Held dissent. Verified rollback."
        )
