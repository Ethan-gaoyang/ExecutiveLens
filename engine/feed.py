"""SEC submissions metadata. A filing index establishes receipt, never the content of a claim."""

import json
import os
import re
import time

import requests

from .finance import ROOT, require

CIKS = dict(
    NVDA=1045810,
    AMD=2488,
    INTC=50863,
    MU=723125,
    AVGO=1730168,
    QCOM=804328,
    MRVL=1835632,
    AAPL=320193,
    MSFT=789019,
    GOOGL=1652044,
    SMCI=1375365,
)


def fetch(url):
    agent = os.getenv(
        "EL_SEC_AGENT", "ExecutiveLens university project / public issuer research"
    )
    r = requests.get(
        url, headers={"User-Agent": agent, "Accept": "application/json"}, timeout=12
    )
    r.raise_for_status()
    return r.json()


def filings(ticker, cik=None):
    code = cik or CIKS[ticker]
    j = fetch(f"https://data.sec.gov/submissions/CIK{code:010d}.json")
    require(int(j["cik"]) == code and ticker in j["tickers"], "SEC issuer mismatch")
    r = j["filings"]["recent"]
    rows = []
    for i, f in enumerate(r["form"]):
        if f not in (
            "8-K",
            "8-K/A",
            "10-K",
            "10-Q",
            "DEF 14A",
            "NT 10-K",
            "NT 10-Q",
            "10-Q/A",
            "10-K/A",
        ):
            continue
        acc = r["accessionNumber"][i]
        items = r["items"][i]
        url = f"https://www.sec.gov/Archives/edgar/data/{code}/{acc.replace('-', '')}/{acc}-index.htm"
        kind = (
            "leadership"
            if "5.02" in items
            else "guidance"
            if "2.02" in items
            else "full"
        )
        rows.append(
            dict(
                ticker=ticker,
                source=url,
                id=acc,
                kind=kind,
                published=r["filingDate"][i],
                accepted=r["acceptanceDateTime"][i],
                title=f + " " + items,
                text=f"{ticker} filed {f}. Items: {items}. SEC index metadata only. Read the original before changing assumptions.",
                status="index",
                sensitive=False,
            )
        )
        if len(rows) == 10:
            break
    require(rows, "No covered filings")
    return rows


def lookup(ticker):
    if ticker in CIKS:
        return CIKS[ticker]
    require(re.fullmatch("[A-Z][A-Z0-9.-]{0,10}", ticker), "Invalid issuer")
    return next(
        int(r["cik_str"])
        for r in fetch("https://www.sec.gov/files/company_tickers.json").values()
        if r["ticker"] == ticker
    )


def scan(tickers, record):
    for t in sorted(set(tickers)):
        try:
            rows = filings(t, lookup(t))
        except Exception as e:
            record(t, [], type(e).__name__)
        else:
            record(t, rows, None)
        time.sleep(0.45)


if __name__ == "__main__":
    out = {}

    def save(t, rows, error):
        print(t, len(rows), error, flush=True)
        if rows:
            out[t] = rows

    scan(CIKS, save)
    require(len(out) >= 1, "SEC unavailable")
    (ROOT / "examples/filings.json").write_text(json.dumps(out, indent=2) + "\n")
