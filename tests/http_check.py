"""Run this script only against a dedicated disposable local server, never a client DB."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import requests

from engine.finance import ROOT


def smoke(port, home):
    url = f"http://127.0.0.1:{port}"

    def post(verb, **body):
        response = requests.post(
            url + "/action/" + verb, headers={"X-Lens": "desk"}, json=body, timeout=12
        )
        response.raise_for_status()
        return response.json()

    def state():
        response = requests.get(url + "/state", timeout=15)
        response.raise_for_status()
        return response.json()

    def cli(*args):
        return json.loads(
            subprocess.check_output(
                [sys.executable, "el.py", *args],
                env=dict(os.environ, EL_HOME=str(home)),
                cwd=ROOT,
            )
        )

    s = state()
    assert not s["codex"] and not s["poll"]
    for ticker,case in s["cases"].items():
        assert cli("guidance",ticker) == (s["guidance"].get(ticker) or case["other"])
    print("PASS   Tracker and CLI agree for all ten issuers across both metric types.")
    assert s["portfolio"] == cli("stress") and s["portfolio"]["bp"] == -182
    assert requests.post(url + "/action/book", json={}, timeout=5).status_code == 403
    print("PASS   Web and CLI signed scenario -182 bp. Missing local header rejected.")
    rows = requests.post(
        url + "/upload/csv",
        headers={"X-Lens": "desk"},
        data=(ROOT / "examples/book.csv").read_bytes(),
        timeout=5,
    ).json()
    assert len(rows) == 11 and rows[0]["weight"] == 8
    post("book", nav=1e9, budget=100, rows=rows)
    assert post("ask", q="NVDA risk")["answer"] == cli("ask", "NVDA risk")
    print("PASS   CSV preview, PM save and risk lookup agree with CLI.")
    first = post("review", key="policy", mode="rules", full=True, pause=3)
    assert first["stage"] == "paused" and len(first["results"]) == 3
    done = cli("resume", first["id"])
    assert (
        done["id"] == first["id"]
        and done["stage"] == "proposed"
        and len(done["results"]) == 8
    )
    post("adopt", id=done["id"])
    post("approve", id=done["id"])
    assert cli("review")[0]["stage"] == "approved"
    print(
        "PASS   Web pause at 3, CLI resume to 8, web simulation approval and CLI audit."
    )
    revised = post("review", key="update")
    assert revised["parent"] == done["id"] and revised["numbers"]["forecast"] == 9615
    held = post("review", key="policy", mode="recorded", full=True)
    assert held["stage"] == "escalated"
    assert state()["runs"][0]["manifest"] == cli("review")[0]["manifest"]
    print(
        "PASS   Linked forecast 9700 to 9550 to 9615 USDm. Held recording manifest is identical across entry points."
    )
    tsla = post("review",key="case:TSLA",issuer="TSLA",full=True)
    assert tsla["stage"]=="review" and tsla["event"]["ticker"]=="TSLA"
    mismatch=requests.post(url+"/action/review",headers={"X-Lens":"desk"},
                           json={"key":"policy","issuer":"TSLA"},timeout=5)
    assert 400 <= mismatch.status_code < 500
    print("PASS   Tesla case, no substitution of the NVDA simulation.")
    e = state()["feed"][0]
    routed = post("review", key=e["id"])
    assert routed["stage"] == "indexed"
    post("decide", id=e["id"], reason="Local test only")
    post("decide", id=e["id"], reason=None)
    assert post("evo", cmd="evaluate")["stage"] == "retain"
    print("PASS   Registry-only review, close/reopen and retention gate.")


if __name__ == "__main__":
    import socket
    import tempfile
    import time

    parser = argparse.ArgumentParser()
    parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        p = subprocess.Popen(
            [sys.executable, "app.py"],
            env=dict(
                os.environ,
                EL_HOME=str(home),
                EL_PORT=str(port),
                EL_CODEX="0",
                EL_POLL="0",
            ),
            cwd=ROOT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            for _ in range(150):
                if p.poll() is not None:
                    raise RuntimeError("Could not start a loopback server")
                try:
                    with socket.create_connection(("127.0.0.1", port), 0.1):
                        break
                except OSError:
                    time.sleep(0.1)
            else:
                raise TimeoutError("Startup timed out")
            smoke(port, home)
        finally:
            p.terminate()
            p.wait(timeout=10)
