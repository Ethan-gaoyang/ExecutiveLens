"""Shared user-facing operations; works locally without hosted dependencies."""

import re


def answer(s, q):
    text = q.upper()
    t = next(
        (
            t
            for t in list(s["cases"]) + list(s["health"])
            if re.search(r"(?<![A-Z])" + re.escape(t) + r"(?![A-Z])", text)
        ),
        None,
    )
    if any(k in text for k in ("GUID", "FORECAST", "营收", "指引", "预测", "CREDIB")):
        if t not in s["guidance"]:
            other = s["cases"].get(t, {}).get("other")
            if other:
                results = ", ".join(row["label"]+" "+row["outcome"] for row in other["items"])
                return f"{t} · {other['label']} · {results}. {other['note']} {other['result']}"
            return "Specify a ticker from the ten historical research cases."
        rows = s["guidance"][t]
        p = rows[-1]
        return (
            f"{t} · {sum(r['hit'] for r in rows)}/{len(rows)} in range. Latest matched fiscal end {p['end']} · guidance {p['mid']:,} ± {p['width']:,}, actual {p['actual']:,} USDm. "
            f"Original midpoint error {p['bias']:+.2f}%. Confirmed results only. Source: "
            + p["result"]
        )
    if any(
        k in text for k in ("SEC", "FILING", "新闻", "监管", "披露", "公告", "管理层")
    ):
        a = [e for e in s["feed"] if not t or e["ticker"] == t]
        return (
            "\n".join(
                f"{x['published']} {x['ticker']} · {x['title']} {x['source']}"
                for x in a[:3]
            )
            + "\nIndex only. Check the original."
            if a
            else "No covered filings."
        )
    if any(
        k in text
        for k in (
            "REVIEW",
            "RISK",
            "STRESS",
            "风险",
            "仓位",
            "压力",
            "EXPOSURE",
            "PORTFOLIO",
            "LIMIT",
            "BUDGET",
            "损失",
        )
    ):
        n = s["portfolio"]
        row = next((r for r in n["rows"] if r["ticker"] == t), None)
        return (
            s["brief"]
            + f" Budget {n['budget']:g} bp. "
            + (
                f"{t} conditional cap: {row['cap']}%."
                if row and row["cap"] is not None
                else "Review adverse contributions first. Scenario only."
            )
        )
    if any(k in text for k in ("WHY", "EVIDENCE", "为什么", "证据", "AUDIT")):
        return "\n".join(s["recording"][k]["finding"] for k in ("cross", "reviewer"))
    return "Local evidence lookup: ask about NVDA guidance, AMD filings, portfolio risk or evidence. Open the company page to launch a new review."
