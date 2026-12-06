"""Run history and the report. Run with: python -m unittest -v"""

import contextlib
from contextlib import closing
import io
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest import mock

import eval as ev
import history
import report


def result(ticket, passed, group="right account", cost=0.01, seconds=1.0, what="reply is for Jordan"):
    return {"ticket_id": ticket, "group": group, "passed": passed, "what": what, "cost_usd": cost,
            "seconds": seconds, "input_tokens": 100, "output_tokens": 20}


class History(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "data" / "evals.sqlite3"

    def tearDown(self):
        self.tmp.cleanup()

    def test_record_run_totals(self):
        run = history.record_run(self.db, "first", "claude-opus-5-5", "live", [
            result("T-101", True, cost=0.01), result("T-104", False, cost=0.02), result("T-105", True, cost=0.03)])
        self.assertEqual(run, 1)
        with closing(sqlite3.connect(self.db)) as db:
            row = db.execute("SELECT name, model, source, passed, total, input_tokens, output_tokens, "
                             "cost_usd, seconds FROM eval_runs WHERE id = 1").fetchone()
            cases = db.execute("SELECT COUNT(*) FROM eval_results WHERE run_id = 1").fetchone()[0]
        self.assertEqual(row[:7], ("first", "claude-opus-5-5", "live", 2, 3, 300, 60))
        self.assertAlmostEqual(row[7], 0.06)
        self.assertAlmostEqual(row[8], 3.0)
        self.assertEqual(cases, 3)

    def test_report_lists_changed_cases(self):
        history.record_run(self.db, "offline", "none", "offline", [result("T-101", True), result("T-203", True)])
        history.record_run(self.db, "second", "claude-opus-5-5", "live", [
            result("T-101", True), result("T-203", False, what="reply is for Riley, but says 'refund'")])
        text = report.report(self.db)
        self.assertIn("T-203  PASS → FAIL  reply is for Riley, but says 'refund'", text)
        self.assertNotIn("T-101", text)
        self.assertIn("1 case changed", text)

    def test_report_with_one_run_says_so(self):
        history.record_run(self.db, "offline", "none", "offline", [result("T-101", True)])
        self.assertIn("Only one run so far. Run the eval again to compare.", report.report(self.db))

    def test_report_with_no_runs_says_so(self):
        self.assertEqual(report.report(self.db), "No runs yet. Run: python eval.py")

    def test_report_named_runs_and_unknown_run(self):
        for name in ("a", "b", "c"):
            history.record_run(self.db, name, "none", "offline", [result("T-101", True)])
        text = report.report(self.db, runs=(1, 3))
        self.assertIn("Run 1", text)
        self.assertIn("Run 3", text)
        self.assertNotIn("Run 2", text)
        self.assertEqual(report.report(self.db, runs=(1, 9)), "No run 9. Runs so far: 1 to 3")

    def test_report_counts_cases_in_only_one_run(self):
        history.record_run(self.db, "old", "none", "offline", [result("T-101", True)])
        history.record_run(self.db, "new", "none", "offline", [result("T-101", True), result("T-230", True)])
        self.assertIn("1 case in only one run", report.report(self.db))


class EvalRecords(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.db = self.dir / "evals.sqlite3"

    def tearDown(self):
        self.tmp.cleanup()

    def run_eval(self, *args):
        out = io.StringIO()
        with mock.patch("sys.argv", ["eval.py", "--history", str(self.db), *args]), \
             contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
            ev.main()
        return out.getvalue()

    def test_offline_and_replay_runs_are_recorded(self):
        cases = json.loads(Path("evals/cases.json").read_text())
        text = self.run_eval()
        self.assertIn(f"Saved as run 1 in {self.db}", text)
        self.run_eval("--replay", "evals/runs/opus-5-5-first.json")
        with closing(sqlite3.connect(self.db)) as db:
            runs = db.execute("SELECT name, model, source, total FROM eval_runs ORDER BY id").fetchall()
            groups = {g for (g,) in db.execute("SELECT DISTINCT grp FROM eval_results")}
        self.assertEqual(runs, [("offline", "none", "offline", len(cases)),
                                ("opus-5-5-first", "claude-opus-5-5",
                                 "replay:evals/runs/opus-5-5-first.json", len(cases))])
        self.assertIn("lookalike ID", groups)


if __name__ == "__main__":
    unittest.main()
