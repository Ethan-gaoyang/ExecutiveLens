"""Run the eight specialists against the shareable policy fixture. Stores no account data."""

import concurrent.futures
import json
import time

from .agents import ROUTES, act
from .finance import ROOT, bridge, read_book, stress
from .harness import digest, snapshot

if __name__ == "__main__":
    e = json.loads((ROOT / "examples/policy.json").read_text())
    n = stress(
        dict(
            nav=1e9,
            budget=100,
            rows=read_book((ROOT / "examples/book.csv").read_bytes()),
        )
    )
    n["forecast"] = bridge(e["mid"], e["adjustments"])
    result = {}
    out = ROOT / ".runtime/trial" / digest([e, n, snapshot()])
    out.mkdir(parents=True, exist_ok=True)

    def call(role):
        f = out / (role + ".json")
        if f.exists():
            return json.loads(f.read_text())
        s = time.monotonic()
        r = act(role, e, n, result, "codex")
        r["duration_s"] = round(time.monotonic() - s, 1)
        f.write_text(json.dumps(r, indent=2))
        print(role, r["decision"], flush=True)
        return r

    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for batch in [
            ["director"],
            ROUTES["full"],
            ["cross"],
            ["impact"],
            ["reviewer"],
        ]:
            result.update(list(zip(batch, pool.map(call, batch))))
    print("Complete")
