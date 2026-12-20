"""Fault injections are synthetic. No API, model, network or real positions are used."""

import io
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from engine.agents import ROLES, offline
from engine.desk import answer
from engine.finance import bridge, evaluate, event_study, history, read_book, stress
from engine.harness import ROOT, Desk, check_amounts, default, fact, load, put


class Controls(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)
        self.d = Desk(self.path)
        self.e = load("examples/policy.json")
        self.b = default()

    def read(self, r):
        with self.d.db() as c:
            return self.d.read(c, r["id"])

    def test_01_unregistered_source(self):
        with self.assertRaisesRegex(ValueError, "registry"):
            self.d.start("nonexistent-news")
        self.assertFalse(self.d.summary()["runs"])

    def test_02_exclude_future(self):
        self.e["published"] = "2099-01-01"
        with (
            patch("engine.harness.load", return_value=self.e),
            self.assertRaisesRegex(ValueError, "Future"),
        ):
            self.d.start()
        self.assertEqual(self.d.summary()["trace"][0]["action"], "source-rejected")

    def test_03_units(self):
        self.e["adjustments"][0]["unit"] = "USDb"
        with self.assertRaisesRegex(ValueError, "USDm"):
            bridge(10000, self.e["adjustments"])

    def test_04_same_origin_ten_repeats(self):
        item = dict(self.d.summary()["feed"][0], id="test-filing", kind="guidance")

        def repeat(tickers, f):
            for n in range(10):
                f(item["ticker"], [item], None)

        with patch("engine.feed.scan", side_effect=repeat):
            self.d.refresh()
        s = self.d.summary()
        self.assertEqual(
            [
                len([e for e in s["feed"] if e["id"] == item["id"]]),
                len(s["notes"]),
                len(s["runs"]),
            ],
            [1, 1, 1],
        )
        with self.assertRaises(ValueError):
            self.d.command(s["runs"][0]["id"], "approve")

    def test_05_no_conviction_from_investigation(self):
        self.e["status"] = "investigation"
        with self.assertRaisesRegex(ValueError, "Allegation"):
            fact(self.e, "confirmed")

    def test_06_exclude_already_included(self):
        a = self.e["adjustments"]
        self.assertEqual(bridge(10000, a), 9700)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            bridge(10000, a + a)
        a[1]["delta"] = -300
        with self.assertRaisesRegex(ValueError, "included"):
            bridge(10000, a)

    def test_07_three_rounds_unresolved_stub(self):
        def dissent(role, e, n, prior, *unused):
            o = offline(role, e, n, prior)
            if role == "cross":
                o["decision"] = "repair"
            return o

        with patch("engine.harness.act", side_effect=dissent):
            r = self.d.start("policy", "codex", True)
        self.assertEqual(
            (r["stage"], r["round"], r["issues"], r["calls"]),
            ("escalated", 3, ["cross"], 14),
        )
        self.assertEqual(r["attempt"]["1director"], 1)
        with self.assertRaises(ValueError):
            self.d.command(r["id"], "approve")

    def test_08_process_loss_after_checkpoint(self):
        code = """from engine.harness import Desk
import sys,os
from pathlib import Path
d=Desk(Path(sys.argv[1]))
r=d.start('policy',full=True,pause_after=3)
os._exit(31 if len(r['results'])==3 else 2)"""
        result = subprocess.run([sys.executable, "-c", code, str(self.path)], cwd=ROOT)
        self.assertEqual(result.returncode, 31)
        s = self.d.summary()
        r = s["runs"][0]
        self.assertEqual(r["stage"], "paused")
        r2 = Desk(self.path).resume(r["id"])
        self.assertEqual((len(r2["results"]), sum(r2["attempt"].values())), (8, 8))
        self.assertTrue(all(r2["results"][k] == v for k, v in r["results"].items()))
        self.d.start("policy", full=True)
        self.assertEqual(len(self.d.summary()["notes"]), 1)

    def test_09_linked_update_rechecks_guidance(self):
        r = self.d.start("policy", full=True)
        # Rules mode now proposes a second-order adjustment: the run holds at
        # the PM gate with the forecast untouched until the PM decides.
        self.assertEqual(r["stage"], "proposed")
        self.assertEqual(r["numbers"]["forecast"], 9700)
        self.d.command(r["id"], "reject")
        u = self.d.start("update")
        self.assertEqual(u["parent"], r["id"])
        self.assertEqual(
            (self.read(r)["numbers"]["forecast"], u["numbers"]["forecast"]),
            (9700, 9765),
        )
        self.assertEqual(
            u["roles"], ["director", "guidance", "cross", "impact", "reviewer"]
        )
        self.assertEqual(self.read(r)["stage"], "review")
        self.assertEqual(self.read(r)["rejected"]["rejected_by"], "pm")
        self.b["nav"] *= 2
        self.d.set_book(self.b)
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.d.command(u["id"], "approve")
        self.assertNotEqual(u["id"], self.d.start("update")["id"])

    def test_10_permission_log(self):
        self.b["nav"] = 2
        with self.assertRaisesRegex(ValueError, "Permission"):
            self.d.set_book(self.b, "agent")
        s = self.d.summary()
        self.assertEqual(
            (s["trace"][0]["action"], s["portfolio"]["nav"]), ("denied", 1e9)
        )

    def test_11_budget_stop(self):
        r = self.d.start("policy", "codex", True, limit=0)
        self.assertEqual((r["stage"], r["calls"], r["results"]), ("exhausted", 0, {}))

    def test_12_no_regression_and_rollback(self):
        self.assertEqual(self.d.evo()["stage"], "retain")
        with self.assertRaises(ValueError):
            self.d.evo("adopt")
        with self.d.db() as c:
            put(c, "release", 8)
        self.assertEqual(self.d.evo()["stage"], "pending")
        with self.assertRaises(ValueError):
            self.d.evo("adopt", "agent")
        self.d.evo("adopt")
        self.assertEqual(self.d.summary()["metrics"]["window"], 4)
        self.d.evo("rollback")
        self.assertEqual(self.d.summary()["metrics"]["window"], 8)

    def test_13_unavailable_feed_and_missing_shock(self):
        def scan(t, f):
            f("NVDA", [], None)
            f("NVDA", [], "Timeout")

        with patch("engine.feed.scan", side_effect=scan):
            self.d.refresh()
        self.b["rows"][0]["shock"] = None
        self.d.set_book(self.b)
        s = self.d.summary()
        h = s["health"]["NVDA"]
        p = s["portfolio"]
        self.assertEqual((h["error"], s["coverage"], p["breach"]), ("Timeout", 0, None))
        self.assertTrue(h["last"])
        self.assertLess(p["coverage"], 100)
        self.assertTrue(all(x["cap"] is None for x in p["rows"]))

    def test_14_short_squeeze_is_loss(self):
        n = stress(self.b)
        self.assertEqual(
            (n["bp"], n["dollar"], n["rows"][0]["cap"], n["rows"][2]["bp"]),
            (-182, -18200000, 2.5333, -30),
        )
        n["rows"][2]["bp"] = 30
        with self.assertRaisesRegex(ValueError, "recomputation"):
            check_amounts(n, self.b)

    def test_15_unverified_intake_stays_local(self):
        x = dict(
            source="https://example.org/story",
            ticker="NVDA",
            text="Illustrative unverified labor report p.2",
            kind="workforce",
            published="2024-01-01",
        )
        r = self.d.add_note(x)
        self.assertEqual((r["stage"], len(self.d.summary()["notes"])), ("escalated", 0))
        self.assertEqual(self.d.add_note(x)["id"], r["id"])
        with self.assertRaisesRegex(ValueError, "Private"):
            self.d.start(r["key"], "codex")
        with self.assertRaises(ValueError):
            self.d.add_note(dict(x, source="javascript:alert(1)"))

    def test_16_tamper_approval_and_checkpoint(self):
        r = self.d.start("policy", full=True, pause_after=3)
        with self.d.db() as c:
            r["results"]["director"]["finding"] = "replaced"
            self.d.write(c, r, "fault", {})
        with self.assertRaisesRegex(ValueError, "Checkpoint"):
            self.d.resume(r["id"])
        u = self.d.start("update")
        with self.d.db() as c:
            u["numbers"]["forecast"] = 12000
            self.d.write(c, u, "fault", {})
        with self.assertRaisesRegex(ValueError, "Forecast"):
            self.d.command(u["id"], "approve")

    def test_17_provider_failure_and_resume(self):
        with patch("engine.harness.act", side_effect=TimeoutError):
            r = self.d.start()
        self.assertEqual(r["stage"], "blocked")
        self.assertEqual(self.d.resume(r["id"])["stage"], "proposed")

    def test_18_live_lease_and_terminal_cancel(self):
        r = self.d.start(pause_after=1)
        with self.d.db() as c:
            r.update(stage="running", lease=time.time() + 10)
            self.d.write(c, r, "fault", {})
        with self.assertRaisesRegex(ValueError, "lease"):
            self.d.resume(r["id"])
        self.d.command(r["id"], "cancel")
        self.assertEqual(self.d.resume(r["id"])["stage"], "cancelled")

    def test_19_recorded_dissent(self):
        r = self.d.start("policy", "recorded", True)
        self.assertEqual(
            (r["stage"], r["calls"], r["issues"]),
            ("escalated", 0, ["cross", "governance"]),
        )
        self.assertEqual(set(ROLES), set(r["results"]))

    def test_20_xlsx_roundtrip_and_duplicate(self):
        from openpyxl import Workbook

        w = Workbook()
        b = io.BytesIO()
        w.active.append(["ticker", "weight", "shock"])
        w.active.append(["ABC", -2, 12])
        w.save(b)
        self.assertEqual(read_book(b.getvalue(), True)[0]["weight"], -2)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            read_book(b"ticker,weight\nXYZ,1\nXYZ,2\n")

    def test_21_point_in_time(self):
        raw = load("examples/guidance.json")
        a = history(4, raw)["NVDA"]
        raw["NVDA"][10]["actual"] *= 2
        b = history(4, raw)["NVDA"]
        self.assertEqual([x["m1"] for x in a[:11]], [x["m1"] for x in b[:11]])
        self.assertNotEqual(a[11]["m1"], b[11]["m1"])
        self.assertEqual((len(a), evaluate()["holdout"]["n"]), (17, 8))

    def test_22_cross_entry_queries_and_brief(self):
        s = self.d.summary()
        self.assertIn("-182", answer(s, "NVDA 仓位风险"))
        self.assertIn("https://", answer(s, "AMD 营收指引"))
        self.d.brief()
        self.d.brief()
        self.assertEqual(len(self.d.summary()["notes"]), 1)

    def test_23_daily_excess_returns(self):
        rows = self.e["returns"]
        self.assertEqual(event_study(rows), {"1": -3.0, "3": -5.0, "5": -4.5})
        with self.assertRaises(ValueError):
            event_study(rows[::-1])

    def test_24_publication_cutoff(self):
        from engine.signals import replay

        self.assertEqual(replay("2024-08-27")["events"], [])
        early = replay("2024-10-24")
        self.assertIsNone(early["days"])
        self.assertEqual([e["title"] for e in early["events"]], ["10-K delay expected"])
        later = replay("2024-10-30")
        self.assertEqual((len(later["events"]), later["days"]), (2, 63))

    def test_25_late_worker_result_after_cancel(self):
        def cancel(role, e, n, prior, *args):
            run = self.d.summary()["runs"][0]
            self.d.command(run["id"], "cancel")
            return offline(role, e, n, prior)

        with patch("engine.harness.act", side_effect=cancel):
            r = self.d.start()
        self.assertEqual((r["stage"], r["results"]), ("cancelled", {}))

    def test_26_pending_performance_does_not_erase_rollback(self):
        with self.d.db() as c:
            put(c, "release", 8)
        self.d.evo()
        self.d.evo("adopt")
        self.d.evo()
        self.d.evo("rollback")
        self.assertEqual(self.d.summary()["metrics"]["window"], 8)

    def test_27_unrendered_point_estimates(self):
        raw = load("examples/guidance.json")
        raw["NVDA"][0]["width"] = 0
        self.assertIsNone(history(4, raw)["NVDA"][0]["hit"])

    def test_28_close_reopen_and_late_filing(self):
        from engine.signals import enrich, triage

        events = [
            dict(
                ticker="NVDA",
                id=k,
                kind="full",
                title=f,
                published=d,
                accepted=d + "T09:00:00Z",
            )
            for k, f, d in [("a", "NT 10-Q", "2024-03-03"), ("b", "10-Q", "2024-03-10")]
        ]
        queue = triage([enrich(e) for e in events], self.b["rows"], "2024-03-11", {})
        self.assertEqual((len(queue), queue[0]["followup"]), (1, "b"))
        key = self.d.summary()["feed"][0]["id"]
        self.d.decide(key, "Checked for the exercise")
        self.d.decide(key, None)
        self.assertEqual(
            [t["action"] for t in self.d.summary()["trace"][:2]],
            ["reopen", "close-review"],
        )

    def test_29_structured_adjustment_pm_gate(self):
        # Rules mode proposes from the packet's second_order field; the run
        # must hold at "proposed" with the forecast unchanged until the PM
        # adopts, and adopting must reprice through bridge() and be audited.
        r = self.d.start("policy", full=True)
        self.assertEqual(r["stage"], "proposed")
        self.assertEqual(r["numbers"]["forecast"], 9700)
        a = r["results"]["impact"]["adjustment"]
        self.assertEqual(
            (a["mechanism"], a["amount"], a["evidence_id"], a["confidence"]),
            ("Customer capex pushout on exposed hyperscalers", -150, "LAB-01", 0.4),
        )
        with self.assertRaisesRegex(ValueError, "eligible"):
            self.d.command(r["id"], "approve")  # can't approve past the gate
        self.d.command(r["id"], "adopt")
        r = self.read(r)
        self.assertEqual(r["stage"], "review")
        self.assertEqual(r["adopted"]["adopted_by"], "pm")
        # Bridge: 9700 base + the adopted -150 row.
        self.assertEqual(r["numbers"]["forecast"], 9550)
        self.assertEqual(r["numbers"]["pre_adopt_forecast"], 9700)
        # Adopted decision feeds verify()'s bridge recompute and the manifest:
        # tampering with it breaks approve on both layers.
        with self.d.db() as c:
            r["adopted"]["amount"] = -999
            self.d.write(c, r, "fault", {})
        with self.assertRaisesRegex(ValueError, "Forecast mismatch"):
            self.d.command(r["id"], "approve")
        with self.assertRaisesRegex(ValueError, "Changed parent"):
            self.d.start("update")

    def test_approved_carry(self):
        r = self.d.start("policy", full=True)
        self.d.command(r["id"], "adopt")
        before = self.d.start("update")
        self.d.command(r["id"], "approve")
        u = self.d.start("update")
        self.assertNotIn("adjustment", u["results"]["impact"])
        with self.assertRaisesRegex(ValueError,"Parent changed"):
            self.d.command(before["id"],"approve")
        self.assertNotEqual(before["id"],u["id"])
        self.assertEqual(u["numbers"]["forecast"],9615)
        self.assertEqual(self.d.start("update")["id"],u["id"])

    def test_rejected_tamper(self):
        r = self.d.start("policy",full=True)
        r = self.d.command(r["id"],"reject")
        with self.d.db() as c:
            r["rejected"]["amount"] = -300
            self.d.write(c,r,"fault",{})
        with self.assertRaisesRegex(ValueError,"Changed research"):
            self.d.command(r["id"],"approve")

    def test_cases(self):
        cases=self.d.summary()["cases"]
        self.assertEqual(len(cases),10)
        for t,c in cases.items():
            r=self.d.start("case:"+t,issuer=t)
            self.assertEqual((r["stage"],len(r["results"])),("review",8))
            self.assertTrue(all(v["source"]==c["url"] for v in r["results"].values()))
            self.assertTrue(all(row["reported"]<=c["date"] for row in c["rows"]))
        self.assertEqual(cases["NVDA"]["rows"][-1]["actual"],39331)
        self.assertEqual(cases["META"]["guidance"]["above"],3)
        self.assertIsNone(cases["TSLA"]["guidance"]["score"])
        self.assertIsNotNone(cases["INTC"]["guidance"]["score"])

    def test_tracker_scope(self):
        state=self.d.summary()
        records=state["guidance"]
        self.assertEqual(set(records),set("NVDA AMD INTC AMZN META SMCI AAPL".split()))
        self.assertEqual(sum(map(len,records.values())),54)
        self.assertEqual(records["AAPL"][-1]["actual"],91819)
        self.assertIsNone(state["cases"]["AAPL"]["guidance"]["score"])
        self.assertEqual(state["metrics"]["holdout"]["n"],8)
        for ticker in ("TSLA","MSFT","GOOGL"):
            c=state["cases"][ticker]
            self.assertFalse(c["rows"])
            self.assertIn(c["other"]["label"],answer(state,ticker+" guidance"))
            self.assertTrue(c["other"]["items"])
            self.assertIsNone(c["guidance"]["score"])
        tesla=state["cases"]["TSLA"]["other"]
        self.assertEqual([r["outcome"] for r in tesla["items"]],["Missed","Met"])

    def test_tracker_cutoff(self):
        from engine.leadership import commitments
        data=load("examples/track-records.json")["other"]["MSFT"]
        with self.assertRaises(ValueError):
            commitments(data,"2025-04-29")

    def test_no_fallback(self):
        for key in ("policy","case:NVDA","case:UNKNOWN"):
            with self.assertRaises(ValueError):
                self.d.start(key,issuer="TSLA")

    def test_host_packet(self):
        custom=load("plugin/skills/el-leadership/example.json")
        r=self.d.assess_host(custom,"DEMO.SH")
        self.assertEqual((r["stage"],len(r["results"])),("escalated",8))
        case=r["event"]["leadership"]
        self.assertEqual((case["guidance"]["bias"],case["scores"]),(5,None))
        with self.assertRaises(ValueError):
            self.d.start(r["key"],mode="codex")
        custom["rows"][0]["unit"]="USDm"
        with self.assertRaises(ValueError):
            self.d.assess_host(custom,"DEMO.SH")
        custom["rows"][0]["unit"]="CNYm"
        custom["rows"][0]["reported"]="2025-05-01"
        with self.assertRaises(ValueError):
            self.d.assess_host(custom,"DEMO.SH")

    def test_quarterly_tracker(self):
        ledger = load("examples/quarters.json")
        self.assertEqual(set(ledger), set(load("examples/leadership.json")))
        periods = [f"{year} Q{q}" for year in range(2022, 2027) for q in range(1, 5)]
        for ticker, records in ledger.items():
            self.assertEqual([r["period"] for r in records], periods)
            for r in records:
                self.assertTrue(r["source"].startswith("https://"))
                pending = ticker != "NVDA" and r["period"] == "2026 Q4"
                self.assertEqual(r["actual"] is None, pending)
                if pending:
                    self.assertNotIn("result", r)
                    continue
                self.assertGreater(r["revenue"], 0)
                self.assertLess(r["issued"], r["end"])
                self.assertLess(r["end"], r["filed"])
                self.assertIn("www.sec.gov", r["result"])
                if "hi" in r:
                    self.assertLess(r["lo"], r["hi"])
        self.assertEqual(ledger["TSLA"][11]["ytd"], 1789226)
        self.assertEqual(ledger["GOOGL"][11]["actual"], 14276)
        self.assertEqual(ledger["META"][9]["actual"], 39071)

    def test_sensitivity(self):
        from engine.leadership import score
        base=[3]*6
        calm=score(base+[1,3],None)
        shock=score(base+[5,3],None)
        ready=score(base+[5,5],None)
        self.assertEqual(calm["quality"],shock["quality"])
        self.assertEqual(shock["risk"],62.5)
        self.assertEqual(ready["risk"],calm["risk"])
        self.assertGreater(ready["quality"],shock["quality"])


if __name__ == "__main__":
    unittest.main()
