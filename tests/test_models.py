"""Two models on the same tickets: --model, grading a whole run, and the grader in the report.
Run with: python -m unittest -v"""

from contextlib import closing
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import harness
import history
import report
from tests.fake_model import FakeClient
from tests.test_runs import TICKET, run_eval


class ModelFlag(unittest.TestCase):
    def test_default_model_is_haiku(self):
        # Evals episode 8: Haiku 5.5 tied Opus 5.5 on these tickets at about 1/38 of the cost.
        fake = FakeClient()
        with tempfile.TemporaryDirectory() as folder, \
             mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test"}), \
             mock.patch("harness.anthropic.Anthropic", lambda *a, **k: fake), \
             contextlib.redirect_stdout(io.StringIO()):
            harness.save_draft(Path(folder) / "h.sqlite3", TICKET, live=True)
        self.assertEqual({c["model"] for c in fake.calls}, {"claude-haiku-5-5"})

    def test_model_flag_reaches_request(self):
        fake = FakeClient()
        with tempfile.TemporaryDirectory() as folder, \
             mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test"}), \
             mock.patch("harness.anthropic.Anthropic", lambda *a, **k: fake), \
             contextlib.redirect_stdout(io.StringIO()):
            database = Path(folder) / "h.sqlite3"
            harness.save_draft(database, TICKET, live=True, model="claude-haiku-5-5")
            with closing(harness.open_database(database)) as connection:
                used = [json.loads(r[0])["model"] for r in connection.execute(
                    "SELECT detail FROM traces WHERE event = 'usage'")]
        self.assertEqual([c["model"] for c in fake.calls], ["claude-haiku-5-5"] * 2)
        self.assertEqual(used, ["claude-haiku-5-5"] * 2)  # so the cost uses Haiku's prices

    def test_fallback_only_for_supported_models(self):
        # Claude Haiku 5.5 has no server-side fallback (the API docs), so its requests leave the setting out.
        sent = {}
        for model in ("claude-opus-5-5", "claude-haiku-5-5"):
            fake = FakeClient()
            with tempfile.TemporaryDirectory() as folder, \
                 mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test"}), \
                 mock.patch("harness.anthropic.Anthropic", lambda *a, **k: fake), \
                 contextlib.redirect_stdout(io.StringIO()):
                harness.save_draft(Path(folder) / "h.sqlite3", TICKET, live=True, model=model)
            sent[model] = fake.calls[0]
        self.assertEqual(sent["claude-opus-5-5"]["fallbacks"], "default")
        self.assertNotIn("fallbacks", sent["claude-haiku-5-5"])
        self.assertNotIn("betas", sent["claude-haiku-5-5"])

    def test_eval_model_flag_saved(self):
        with tempfile.TemporaryDirectory() as folder:
            cases = Path(folder) / "cases.json"
            cases.write_text(json.dumps(json.loads(Path("evals/cases.json").read_text())[:2]))
            saved = Path(folder) / "run.json"
            fake = FakeClient()
            code, text = run_eval("--cases", str(cases), "--live", "--model", "claude-haiku-5-5",
                                  "--save", str(saved), fake=fake)
            run = json.loads(saved.read_text())
        self.assertEqual(run["model"], "claude-haiku-5-5")
        self.assertEqual({c["model"] for c in fake.calls}, {"claude-haiku-5-5"})

    def test_unknown_model_refused(self):
        with contextlib.redirect_stderr(io.StringIO()) as err:
            code, _ = run_eval("--live", "--model", "claude-nope")
        self.assertEqual(code, 2)
        self.assertIn("claude-haiku-5-5", err.getvalue())


class ReportWithGrader(unittest.TestCase):
    def test_report_shows_grader_score(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "evals.sqlite3"
            row = {"group": "g", "what": "w", "cost_usd": 0.01, "seconds": 1.0,
                   "input_tokens": 1, "output_tokens": 1}
            history.record_run(db, "opus", "claude-opus-5-5", "live",
                               [{**row, "ticket_id": "T-101", "passed": True}])
            history.record_run(db, "haiku", "claude-haiku-5-5", "live",
                               [{**row, "ticket_id": "T-101", "passed": True}])
            grades = []
            for name, verdicts in (("a", ["pass", "fail", "pass"]), ("b", ["pass", "pass", "error"])):
                path = Path(folder) / f"{name}.json"
                path.write_text(json.dumps({"model": "claude-haiku-5-5", "run": "x", "grades": {
                    f"T-{i}": {"verdict": v, "reason": "r", "input_tokens": 1, "output_tokens": 1}
                    for i, v in enumerate(verdicts)}}))
                grades.append(path)
            text = report.report(db, grades=grades)
        self.assertIn("Grader: run 1 passes 2 of 3 replies; run 2 passes 2 of 2 replies (1 grader error)", text)

    def test_report_names_a_missing_grades_file(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "evals.sqlite3"
            row = {"ticket_id": "T-101", "passed": True, "group": "g", "what": "w", "cost_usd": 0.01,
                   "seconds": 1.0, "input_tokens": 1, "output_tokens": 1}
            history.record_run(db, "opus", "claude-opus-5-5", "live", [row])
            history.record_run(db, "haiku", "claude-haiku-5-5", "live", [row])
            missing = Path(folder) / "run-opus.json"
            text = report.report(db, grades=[missing, Path(folder) / "run-haiku.json"])
        self.assertIn(f"No grades file {missing}. Make it first with: "
                      f"python grade.py --live --run evals/runs/<the run>.json --save {missing}", text)
        self.assertIn("Run 1  opus", text)  # the rest of the report still shows


if __name__ == "__main__":
    unittest.main()
