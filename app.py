"""Loopback-only prototype for one local PM. No public exposure or remote authentication."""

import datetime as dt
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from engine.desk import answer
from engine.harness import ROOT, Desk, default, read_book, require

desk = Desk(Path(os.environ.get("EL_HOME", ROOT / ".runtime")))
pool = ThreadPoolExecutor(3)
stop = threading.Event()
events = []


def job(fn, *args):
    def go():
        try:
            fn(*args)
        except Exception as e:
            events.append(type(e).__name__ + " · " + str(e)[:120])

    pool.submit(go)


def tick():
    eastern = ZoneInfo("America/New_York")
    last = 0
    while not stop.is_set():
        clock = dt.datetime.now(eastern)
        if time.time() - last >= 3600:
            if os.getenv("EL_POLL") == "1":
                job(desk.refresh)
            last = time.time()
        if clock.weekday() < 5 and clock.hour >= 8:
            desk.brief()
        if clock.weekday() == 4 and clock.hour >= 16:
            desk.brief(True)
        stop.wait(300)


@asynccontextmanager
async def lifespan(app):
    threading.Thread(target=tick, daemon=True).start()
    yield
    stop.set()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


@app.middleware("http")
async def local(request: Request, call_next):
    if request.method == "POST":
        origin = request.headers.get("origin", "")
        if request.headers.get("x-lens") != "desk" or (
            origin and origin != "http://" + request.headers.get("host", "")
        ):
            return JSONResponse({"detail": "Local dashboard only"}, 403)
        if (
            not request.headers.get("content-length", "").isdigit()
            or int(request.headers.get("content-length", "0")) > 2_000_000
        ):
            return JSONResponse({"detail": "Upload exceeds 2 MB"}, 413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.get("/")
def page():
    return FileResponse(ROOT / "frontend/index.html")


@app.get("/{asset}")
def assets(asset: str):
    if asset == "state":
        s = desk.summary()
        return dict(
            s,
            poll=os.getenv("EL_POLL") == "1",
            busy=desk.mutex.locked(),
            errors=events[-3:],
            codex=os.getenv("EL_CODEX") == "1",
        )
    if asset not in ("desk.js", "desk.css"):
        raise HTTPException(404)
    return FileResponse(ROOT / "frontend" / asset)


@app.post("/action/{verb}")
def action(verb: str, x: dict):
    try:
        if verb == "book":
            desk.set_book(x)
        elif verb == "decide":
            desk.decide(x["id"], x["reason"])
        elif verb == "note":
            return desk.add_note(x)
        elif verb == "reset":
            desk.set_book(default())
        elif verb == "ask":
            return {"answer": answer(desk.summary(), x["q"])}
        elif verb == "brief":
            return {"answer": desk.brief(x["weekly"])}
        elif verb == "refresh":
            job(desk.refresh)
        elif verb == "review":
            mode = x.get("mode", "rules")
            require(
                mode != "codex" or os.getenv("EL_CODEX") == "1", "Live model disabled"
            )
            if mode == "codex":
                job(desk.start, x["key"], mode, x.get("full", False), None, None, x.get("issuer"))
            else:
                return desk.start(x["key"], mode, x.get("full", False), x.get("pause"), issuer=x.get("issuer"))
        elif verb == "resume":
            require(
                any(
                    r["id"] == x["id"]
                    and (r["mode"] != "codex" or os.getenv("EL_CODEX") == "1")
                    for r in desk.summary()["runs"]
                ),
                "Run unavailable",
            )
            job(desk.resume, x["id"])
        elif verb in ("approve", "pause", "cancel", "adopt", "reject"):
            desk.command(x["id"], verb)
        elif verb == "evo":
            return desk.evo(x["cmd"])
        else:
            raise ValueError("Unknown operation")
        return {"ok": True}
    except (ValueError, KeyError, TypeError, StopIteration) as e:
        raise HTTPException(422, str(e))


@app.post("/upload/{kind}")
async def upload(kind: str, request: Request):
    try:
        require(kind in ("xlsx", "csv"), "Expected csv or xlsx")
        return read_book(await request.body(), kind == "xlsx")
    except Exception as e:
        raise HTTPException(
            422, "Check columns: ticker,weight,shock,watch,thesis. " + str(e)[:90]
        )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("EL_PORT", 8715)))
