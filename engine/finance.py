"""Deterministic portfolio and point-in-time forecast calculations. Weights/returns in %."""

import csv
import io
import json
import math
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def number(x, limit=1e12):
    n = float(x)
    require(math.isfinite(n) and abs(n) <= limit, "Invalid number")
    return n


def read_book(data, xlsx=False):
    if xlsx:
        from openpyxl import load_workbook

        it = load_workbook(
            io.BytesIO(data), read_only=True, data_only=True
        ).active.values
        keys = [str(x).lower().strip() for x in next(it)]
        raw = [dict(zip(keys, row)) for row in it if any(row)]
    else:
        raw = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))
    return normalize(raw)


def normalize(raw):
    require(0 < len(raw) <= 250, "1–250 rows required")
    rows = []
    seen = set()
    for r in raw:
        t = str(r.get("ticker") or "").strip().upper()
        require(
            t not in seen and re.fullmatch("[A-Z][A-Z0-9.-]{0,10}", t),
            "Invalid or duplicate ticker",
        )
        seen.add(t)
        watch = str(r.get("watch", 0)).lower() in ("1", "true", "yes")
        w = number(r.get("weight") or 0, 200)
        require(
            (w == 0) == watch,
            "Watchlist requires zero weight. Holdings need signed weights.",
        )
        s = r.get("shock")
        s = None if s is None or s == "" else number(s, 1000)
        require(s is None or s >= -100, "Price cannot drop more than 100%")
        rows.append(
            dict(
                ticker=t,
                weight=w,
                shock=s,
                watch=watch,
                thesis=str(r.get("thesis") or "")[:300],
                cost=str(r.get("cost") or "")[:30],
            )
        )
    return rows


def stress(book):
    nav, budget = number(book["nav"]), number(book["budget"], 10000)
    require(min(nav, budget) > 0, "NAV and budget must be positive")
    holdings = normalize(book["rows"])
    gross = sum(abs(r["weight"]) for r in holdings)
    require(gross > 0, "Add a position")
    covered = 0
    pnl = 0
    loss = 0
    for r in holdings:
        w, s = r["weight"], r["shock"]
        r["bp"] = None
        if not r["watch"] and s is not None:
            covered += abs(w)
            r["bp"] = round(w * s, 6)
            pnl += r["bp"]
            loss += max(0, -r["bp"])
    for r in holdings:
        b = r["bp"]
        r["cap"] = (
            round(max(0, budget - loss - b) / abs(r["shock"]), 4)
            if covered == gross and b is not None and b < 0
            else None
        )
    return dict(
        rows=holdings,
        nav=nav,
        budget=budget,
        gross=round(gross, 4),
        net=round(sum(r["weight"] for r in holdings), 4),
        coverage=round(100 * covered / gross, 4),
        complete=covered == gross,
        bp=round(pnl, 4),
        dollar=round(nav * pnl / 10000, 2),
        breach=pnl < -budget if covered == gross else None,
    )


def bridge(mid, adjustments):
    seen = set()
    out = number(mid)
    for a in adjustments:
        require(a["event"] and a["event"] not in seen, "Duplicate shock")
        seen.add(a["event"])
        require(a["unit"] == "USDm", "Expected USDm")
        delta = number(a["gross"]) - number(a["included"])
        require(abs(delta - number(a["delta"])) < 1e-6, "Adjustment already included")
        out += delta
    require(out > 0, "Invalid revenue")
    return round(out, 3)


def event_study(rows):
    """Rows are chronological benchmark-aligned daily returns in decimal form."""
    dates = [x["date"] for x in rows]
    require(
        len(rows) >= 5 and dates == sorted(set(dates)),
        "Need five distinct sorted sessions",
    )
    series = [number(x["stock"]) - number(x["benchmark"]) for x in rows]
    return {str(i): round(100 * sum(series[:i]), 5) for i in (1, 3, 5)}


def history(window=4, records=None):
    """Use guidance known at release and previous outcomes only. First estimate is M0."""
    raw = (
        json.loads((ROOT / "examples/guidance.json").read_text())
        if records is None
        else records
    )
    out = {}
    for t, items in raw.items():
        past = []
        points = []
        for p in sorted(items, key=lambda x: x["issued"]):
            require(
                p["issued"] < p["reported"] and p["unit"] == "USDm",
                "Invalid observation",
            )
            g, a, h = p["mid"], p["actual"], p["width"]
            require(g > h >= 0 and a > 0, "Invalid guidance")
            observed = [e for d, e in past if d <= p["issued"]]
            bias = statistics.mean(observed[-window:]) if observed else 0
            forecast = g * (1 + bias)
            signed = (a - g) / g
            points.append(
                dict(
                    p,
                    bias=round(signed * 100, 3),
                    widthPct=round(200 * h / g, 3),
                    hit=abs(a - g) <= h if h else None,
                    m1=round(forecast, 3),
                    m0error=abs(g - a),
                    m1error=round(abs(forecast - a), 4),
                )
            )
            past.append((p["reported"], signed))
        out[t] = points
    return out


def evaluate(window=4):
    hist = history(window)

    def compare(points):
        scores = {}
        for m in ("m0", "m1"):
            err = [r[m + "error"] for r in points]
            scores[m] = dict(
                mae=round(statistics.mean(err), 2),
                mape=round(
                    statistics.mean(e / p["actual"] for e, p in zip(err, points)) * 100,
                    4,
                ),
            )
        return dict(n=len(points), **scores)

    return dict(
        window=window,
        development=compare([r for ps in hist.values() for r in ps[4:-4]]),
        holdout=compare([r for ps in hist.values() for r in ps[-4:]]),
    )
