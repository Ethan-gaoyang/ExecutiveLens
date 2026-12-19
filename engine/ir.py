"""Turn archived official releases into dated, numeric snapshots. No page copies in Git."""

import datetime
import json
import re
import time

import requests
from bs4 import BeautifulSoup

from .finance import ROOT, require

MONTH = r"[A-Z][a-z]+ \d{1,2}, 20\d\d"


def iso(day):
    return datetime.datetime.strptime(day, "%B %d, %Y").date().isoformat()


def parse(page, symbol, url):
    soup = BeautifulSoup(page, "html.parser")
    text = " ".join(" ".join(soup.stripped_strings).split())
    if symbol == "AMD":
        pub = soup.select_one("time")["datetime"][:10]
        date = iso(
            re.search("Months Ended (?:[A-Za-z ]*?Ended )?(" + MONTH + ")", text)[1]
        )
    else:
        pub = iso(re.search(MONTH, text)[0])
        date = iso(re.search("quarter ended (" + MONTH + ")", text, re.I)[1])
    a = re.search(r"Revenue (?:\(\$M\) )?\$ ?(\d{1,3},\d{3})", text, re.I)
    g = re.search(
        r"revenue (?:is expected to be|to be approximately) \$([\d.]+) billion, plus or minus (?:\$([\d.]+) million|([\d.]+)%)",
        text,
        re.I,
    )
    require(a and g, "Unexpected table or outlook format: " + url)
    m = round(float(g[1]) * 1000)
    return dict(
        reported=pub,
        end=date,
        actual=int(a[1].replace(",", "")),
        mid=m,
        width=float(g[2]) if g[2] else round(m * float(g[3]) / 100, 3),
        url=url,
    )


def get(url):
    require(
        url.startswith(("https://ir.amd.com/", "https://nvidianews.nvidia.com/")),
        "Unknown source",
    )
    r = requests.get(url, timeout=18)
    r.raise_for_status()
    return r.content


def pair(items):
    rows = []
    for x, y in zip(items, items[1:]):
        require(x["reported"] < y["end"] < y["reported"], "Check fiscal chronology")
        require(
            65
            < (
                datetime.date.fromisoformat(y["end"])
                - datetime.date.fromisoformat(x["end"])
            ).days
            < 120,
            "Nonadjacent quarters",
        )
        rows.append(
            dict(
                issued=x["reported"],
                source=x["url"],
                mid=x["mid"],
                width=x["width"],
                unit="USDm",
                end=y["end"],
                actual=y["actual"],
                reported=y["reported"],
                result=y["url"],
            )
        )
    return rows


if __name__ == "__main__":
    urls = json.loads((ROOT / "examples/releases.json").read_text())
    cache = ROOT / ".runtime/raw"
    cache.mkdir(exist_ok=True, parents=True)
    out = {}
    for t in ["NVDA", "AMD"]:
        series = []
        for i in reversed(range(18)):
            k = t[0] + str(i)
            f = cache / k
            if not f.exists():
                f.write_bytes(get(urls[k]))
                time.sleep(1)
            series.append(parse(f.read_bytes(), t, urls[k]))
        out[t] = pair(series)
        print(t, len(out[t]), series[-1])
    (ROOT / "examples/guidance.json").write_text(json.dumps(out, indent=2) + "\n")
