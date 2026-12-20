import argparse
import json
import os
from pathlib import Path

from engine.desk import answer
from engine.harness import ROOT, Desk, read_book

p = argparse.ArgumentParser(description="ExecutiveLens local workbench")
p.add_argument(
    "operation",
    choices=[
        "init",
        "research",
        "assess",
        "monitor",
        "guidance",
        "stress",
        "review",
        "evo",
        "ask",
        "resume",
        "state",
        "brief",
        "demo",
    ],
)
p.add_argument("value", nargs="?", default="")
p.add_argument("--packet", type=Path, help="Local issuer JSON for assess only")
p.add_argument("--codex", action="store_true")
p.add_argument("--full", action="store_true")
p.add_argument("--pause-after", type=int)
a = p.parse_args()
d = Desk(Path(os.environ.get("EL_HOME", ROOT / ".runtime")))
op = a.operation
x = a.value
if a.packet and (op!="assess" or a.codex or a.pause_after):
    p.error("Use --packet with assess in local mode only")
if op == "init":
    if x:
        rows = read_book(Path(x).read_bytes(), x.lower().endswith("xlsx"))
        b = d.summary()["portfolio"]
        b["rows"] = rows
        d.set_book(b)
    r = d.summary()["portfolio"]
elif op == "assess":
    t = x.strip().upper()
    if a.packet:
        try:
            r = d.assess_host(json.loads(a.packet.read_text()),t)
        except (ValueError,KeyError,TypeError,AttributeError,OSError) as exc:
            p.error("Invalid local research packet: "+str(exc))
    elif t not in d.summary()["cases"]:
        p.error("No dated case. Use the leadership skill with public evidence for a new issuer.")
    else:
        r = d.start("case:"+t, "codex" if a.codex else "rules", True, a.pause_after, issuer=t)
elif op == "research":
    if x and x not in ("policy", "update"):
        feed = d.summary()["feed"]
        if not any(e["id"] == x for e in feed):
            x = next(
                (
                    e["id"]
                    for e in feed
                    if e["ticker"] == x.upper() and e["status"] == "index"
                ),
                None,
            )
            if not x:
                p.error(
                    "No matching source. Add the ticker and refresh the feed first."
                )
    r = d.start(x or "policy", "codex" if a.codex else "rules", a.full, a.pause_after)
elif op == "demo":
    r = [
        d.start("policy", "recorded", True),
        d.start("policy", full=True),
        d.start("update"),
    ]
elif op == "monitor":
    r = d.refresh()
elif op == "review":
    r = d.summary()["runs"]
elif op == "brief":
    r = d.brief(x == "week")
elif op == "stress":
    r = d.summary()["portfolio"]
elif op == "evo":
    r = d.evo(x or "evaluate")
elif op == "ask":
    r = answer(d.summary(), x)
elif op == "resume":
    r = d.resume(x)
elif op == "guidance":
    state = d.summary()
    r = state["guidance"].get(x.upper()) or state["cases"].get(x.upper(),{}).get("other",{}) if x else state["metrics"]
else:
    r = d.summary()
print(json.dumps(r, indent=2, ensure_ascii=False))
