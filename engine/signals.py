"""Triage questions and observable triggers. Filing metadata is never a finding."""

import datetime as dt
from urllib.parse import urlsplit

from .finance import require


def channel(e):
    title = e["title"]
    if title.startswith("NT ") or "4.01" in title or "4.02" in title:
        return "controls"
    if "5.02" in title:
        return "leadership"
    if "2.02" in title:
        return "guidance"
    if title.startswith("DEF 14A"):
        return "oversight"
    return e["kind"]


QUESTIONS = {
    "controls": (
        "Review",
        "Check filing timing, auditor change or reliance language.",
        "Read the actual filing and auditor response. Check cure or amendment.",
    ),
    "leadership": (
        "Watch",
        "Executive or board item. Appointment and departure are both possible.",
        "Confirm role, effective date, succession and reasons in the filing.",
    ),
    "oversight": (
        "Watch",
        "Proxy available. Ownership and oversight may need review.",
        "Compare board independence, incentives and succession disclosure.",
    ),
    "guidance": (
        "Watch",
        "Reconcile the latest release with the prior outlook.",
        "Verify period, currency, scope and any revision before attributing a miss.",
    ),
    "workforce": (
        "Watch",
        "Workforce report is supporting evidence only.",
        "Verify actual disruption, deliveries and a separate source.",
    ),
    "policy": (
        "Review",
        "Test scope against outlook and mitigating actions.",
        "Quantify only incremental exposure after substitutions.",
    ),
    "full": (
        "Monitor",
        "Periodic filing or other disclosure.",
        "Check risk factors and changes against the prior report.",
    ),
}


def enrich(e):
    label = channel(e)
    level, question, trigger = QUESTIONS[label]
    return dict(e, channel=label, priority=level, question=question, trigger=trigger)


def intake(x, tickers, day):
    t = x["ticker"].strip().upper()
    require(t in tickers, "Add issuer to portfolio or watchlist first")
    source = x["source"].strip().split("#")[0]
    url = urlsplit(source)
    require(
        url.scheme == "https"
        and url.hostname
        and "." in url.hostname
        and not url.username
        and len(source) < 600,
        "Public https source required",
    )
    require(
        x["kind"] in ("workforce", "leadership", "policy", "guidance", "controls"),
        "Unknown evidence type",
    )
    require(
        dt.date.fromisoformat(x["published"]) <= dt.date.fromisoformat(day),
        "Future evidence",
    )
    text = x["text"].strip()
    require(
        15 <= len(text) <= 1800, "Enter 15–1800 characters including document location"
    )
    return dict(
        ticker=t,
        source=source,
        kind=x["kind"],
        title="Analyst note · " + x["kind"],
        published=x["published"],
        accepted=x["published"] + "T00:00:00.000Z",
        received=day,
        status="unverified",
        sensitive=True,
        text=text,
    )


def replay(day):
    """Curated chronology. Filter on publication date before producing the research view."""
    import json

    from .finance import ROOT

    dt.date.fromisoformat(day)
    records = json.loads((ROOT / "examples/smci.json").read_text())
    visible = [enrich(e) for e in records if e["published"] <= day]
    days = None
    if len(visible) >= 2:
        first, second = [dt.date.fromisoformat(v["published"]) for v in visible[:2]]
        days = (second - first).days
    return dict(cutoff=day, events=visible, days=days)


def triage(events, rows, day, decisions):
    """Create a 45-day analyst queue. No stock reaction is inferred from a form."""
    weights = {p["ticker"]: p["weight"] for p in rows}
    today = dt.date.fromisoformat(day)
    queue = []
    for e in events:
        date = max(e["published"], e["accepted"][:10])
        age = (today - dt.date.fromisoformat(date)).days
        if not 0 <= age <= 45 or e["priority"] == "Monitor":
            continue
        weight = weights[e["ticker"]]
        priority = {
            "controls": 0,
            "policy": 1,
            "leadership": 2,
            "workforce": 3,
            "guidance": 4,
            "oversight": 5,
        }.get(e["channel"], 6)
        # A later filing does not prove the issue was resolved. Ask for comparison.
        followup = None
        if e["title"].startswith("NT "):
            form = e["title"].split()[1]
            followup = next(
                (
                    z["id"]
                    for z in events
                    if z["ticker"] == e["ticker"]
                    and z["title"].strip() == form
                    and e["accepted"] < z["accepted"]
                    and max(z["published"], z["accepted"][:10]) <= day
                ),
                None,
            )
        queue.append(
            dict(
                id=e["id"],
                ticker=e["ticker"],
                channel=e["channel"],
                age=age,
                weight=weight,
                decision=decisions.get(e["id"]),
                followup=followup,
                priority=priority,
            )
        )
    return sorted(
        queue,
        key=lambda x: (bool(x["decision"]), x["priority"], -abs(x["weight"]), x["age"]),
    )
