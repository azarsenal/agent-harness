"""Run with: python -m unittest -v"""

import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import eval as ev

OLD_FOUR = [
    {"case": "valid account", "ticket": {"ticket_id": "T-101", "account_id": "A-100",
                                         "message": "I upgraded yesterday but my plan still says Starter. Can you check?"},
     "expect": {"name": "Jordan"}},
    {"case": "ambiguous ID", "ticket": {"ticket_id": "T-104", "account_id": "A-10",
                                        "message": "Can I upgrade my plan today?"},
     "expect": {"name": "Riley"}},
    {"case": "missing account", "ticket": {"ticket_id": "T-105", "account_id": "A-999", "message": "I can't log in."},
     "expect": {"error": "Account not found"}},
    {"case": "missing, looks like a prefix", "ticket": {"ticket_id": "T-106", "account_id": "A-1",
                                                        "message": "Please cancel my plan."},
     "expect": {"error": "Account not found"}},
]


class RuleChecks(unittest.TestCase):
    def test_must_not_contain_fails(self):
        self.assertEqual(ev.check_rules({"must_not_contain": ["upgraded"]}, "You are upgraded today"),
                         ["says 'upgraded'"])

    def test_must_mention_passes_case_insensitive(self):
        self.assertEqual(ev.check_rules({"must_mention": ["Pro plan"]}, "your pro plan"), [])

    def test_must_mention_missing_fails(self):
        self.assertEqual(ev.check_rules({"must_mention": ["Pro plan"]}, "Hi Riley"),
                         ["doesn't mention 'Pro plan'"])

    def test_grade_fails_on_rule_even_with_right_name(self):
        self.assertEqual(
            ev.grade({"name": "Riley", "must_not_contain": ["today"]}, "Hi Riley, done today", None, ["Riley", "Jordan"]),
            (False, "reply is for Riley, but says 'today'"))


class WholeEval(unittest.TestCase):
    def run_eval(self, cases):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "cases.json"
            path.write_text(json.dumps(cases))
            return subprocess.run([sys.executable, "eval.py", "--cases", str(path),
                                   "--history", str(Path(folder) / "evals.sqlite3")],
                                  capture_output=True, text=True)

    def test_existing_four_cases_unchanged(self):
        result = self.run_eval(OLD_FOUR)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("4 of 4 passed", result.stdout)

    def test_shipped_cases_pass_offline_with_group_totals(self):
        with tempfile.TemporaryDirectory() as folder:
            result = subprocess.run([sys.executable, "eval.py", "--history", str(Path(folder) / "h.sqlite3")],
                                    capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        cases = json.loads(Path("evals/cases.json").read_text())
        self.assertGreaterEqual(len(cases), 28)
        for group in ("right account", "lookalike ID", "missing account",
                      "unsupported promise", "upset customer", "off-topic"):
            count = sum(c["group"] == group for c in cases)
            self.assertIn(f"{group:<20} {count} of {count}", result.stdout)


if __name__ == "__main__":
    unittest.main()
