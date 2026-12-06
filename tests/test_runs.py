"""Saved runs: usage in the trace, cost, --save and --replay. Run with: python -m unittest -v"""

import contextlib
from contextlib import closing
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import eval as ev
import harness
from tests.fake_model import FakeClient

TICKET = {"ticket_id": "T-104", "account_id": "A-10", "message": "Can I upgrade my plan today?"}


def run_eval(*args, fake=None):
    """Run eval.main() with these arguments; returns (exit code, printed text)."""
    out = io.StringIO()
    with mock.patch("sys.argv", ["eval.py", *args]), contextlib.redirect_stdout(out), \
         mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test"}), \
         mock.patch("harness.anthropic.Anthropic", lambda *a, **k: fake or FakeClient()), \
         tempfile.TemporaryDirectory() as folder, \
         mock.patch("history.DEFAULT", Path(folder) / "evals.sqlite3"):
        try:
            ev.main()
        except SystemExit as stop:
            return stop.code, out.getvalue()
    return 0, out.getvalue()


class Usage(unittest.TestCase):
    def test_usage_written_to_trace(self):
        with tempfile.TemporaryDirectory() as folder, \
             mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test"}), \
             mock.patch("harness.anthropic.Anthropic", lambda *a, **k: FakeClient()), \
             contextlib.redirect_stdout(io.StringIO()):
            database = Path(folder) / "h.sqlite3"
            harness.save_draft(database, TICKET, live=True)
            with closing(harness.open_database(database)) as connection:
                rows = [json.loads(r[0]) for r in connection.execute(
                    "SELECT detail FROM traces WHERE event = 'usage' ORDER BY id")]
        self.assertEqual(rows, [{"model": "claude-opus-5-5", "input_tokens": 100, "output_tokens": 20}] * 2)

    def test_cost_usd(self):
        self.assertEqual(harness.cost_usd("claude-opus-5-5", 1_000_000, 0), 4.0)
        self.assertEqual(harness.cost_usd("claude-haiku-5-5", 0, 1_000_000), 0.5)


class SaveAndReplay(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.dir = Path(self.folder.name)
        self.addCleanup(self.folder.cleanup)

    def cases_file(self, cases):
        path = self.dir / "cases.json"
        path.write_text(json.dumps(cases))
        return str(path)

    def test_replay_matches_live_grading(self):
        cases = self.cases_file(json.loads(Path("evals/cases.json").read_text())[:6])
        saved = str(self.dir / "run.json")
        code_live, live = run_eval("--cases", cases, "--live", "--save", saved,
                                   fake=FakeClient(reply="Hi {name}, I've upgraded you."))
        code_replay, replay = run_eval("--cases", cases, "--replay", saved)
        verdicts = lambda text: [l for l in text.splitlines() if l.startswith(("PASS", "FAIL"))]
        self.assertEqual(verdicts(replay), verdicts(live))
        self.assertEqual(code_replay, code_live)
        run = json.loads(Path(saved).read_text())
        self.assertEqual(run["model"], "claude-opus-5-5")
        self.assertEqual(len(run["cases"]), 6)
        first = run["cases"][0]
        self.assertEqual(sorted(first), ["body", "cost_usd", "error", "input_tokens",
                                         "output_tokens", "seconds", "ticket_id"])
        self.assertEqual((first["input_tokens"], first["output_tokens"]), (200, 40))

    def test_replay_reports_missing_cases(self):
        all_cases = json.loads(Path("evals/cases.json").read_text())
        saved = str(self.dir / "run.json")
        run_eval("--cases", self.cases_file(all_cases[:4]), "--live", "--save", saved)
        code, text = run_eval("--replay", saved)
        self.assertIn(f"{len(all_cases) - 4} cases not in this run", text)
        self.assertIn("4 of 4 passed", text)

    def test_run_records_refusal_as_error(self):
        cases = self.cases_file(json.loads(Path("evals/cases.json").read_text())[:2])
        saved = str(self.dir / "run.json")
        code, text = run_eval("--cases", cases, "--live", "--save", saved, fake=FakeClient(refuse=True))
        run = json.loads(Path(saved).read_text())
        self.assertEqual([c["error"] for c in run["cases"]], ["The model declined this ticket."] * 2)
        self.assertEqual(run["cases"][0]["input_tokens"], 100)
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
