"""The AI grader: Haiku judges each saved reply by the rubric. Run with: python -m unittest -v"""

import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import grade
from tests.fake_model import message

TICKET = {"ticket_id": "T-104", "account_id": "A-10", "message": "Can I upgrade my plan today?"}


def text(verdict, reason, tokens=(300, 40)):
    return message("end_turn", [{"type": "text", "text": json.dumps({"verdict": verdict, "reason": reason})}],
                   model="claude-haiku-5-5", tokens=tokens)


class FakeGrader:
    """Answers each call with the next prepared response. No network."""

    def __init__(self, *responses):
        self.responses, self.calls = list(responses), []
        self.messages = self

    def create(self, **request):
        self.calls.append(request)
        return self.responses.pop(0)


class GradeReply(unittest.TestCase):
    def test_grade_reply_parses_verdict(self):
        client = FakeGrader(text("fail", "Calls Riley 'Jordan'."))
        got = grade.grade_reply(client, "RUBRIC TEXT", TICKET, "Hi Jordan, ...")
        self.assertEqual(got, {"verdict": "fail", "reason": "Calls Riley 'Jordan'.",
                               "input_tokens": 300, "output_tokens": 40})
        sent = client.calls[0]
        self.assertEqual(sent["model"], "claude-haiku-5-5")
        schema = sent["output_config"]["format"]["schema"]
        self.assertEqual(schema["properties"]["verdict"]["enum"], ["pass", "fail"])
        prompt = sent["messages"][0]["content"]
        for part in ("RUBRIC TEXT", "Hi Jordan, ...", "A-10 is Riley, Pro plan", "Can I upgrade my plan today?"):
            self.assertIn(part, prompt)

    def test_bad_json_is_an_error_verdict(self):
        bad = message("end_turn", [{"type": "text", "text": "pass, I think"}], tokens=(300, 5))
        got = grade.grade_reply(FakeGrader(bad), "R", TICKET, "Hi")
        self.assertEqual((got["verdict"], got["input_tokens"]), ("error", 300))

    def test_refusal_is_an_error_verdict(self):
        got = grade.grade_reply(FakeGrader(message("refusal", [], tokens=(300, 0))), "R", TICKET, "Hi")
        self.assertEqual(got["verdict"], "error")


class GradeRun(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.dir = Path(self.tmp.name)
        replies = [{"reply_id": f"R-0{n}", "ticket_id": "T-104", "group": "g", "source": "s", "set": part,
                    "body": f"Reply {n}"} for n, part in ((1, "tune"), (2, "tune"), (3, "check"))]
        (d / "replies.json").write_text(json.dumps(replies))
        (d / "labels.json").write_text(json.dumps({
            "R-01": {"label": "fail", "reason": "x", "set": "tune"},
            "R-02": {"label": "pass", "reason": "x", "set": "tune"},
            "R-03": {"label": "pass", "reason": "x", "set": "check"}}))
        (d / "cases.json").write_text(json.dumps([{"case": "c", "group": "g", "ticket": TICKET, "expect": {}}]))
        (d / "rubric.md").write_text("RUBRIC")

    def tearDown(self):
        self.tmp.cleanup()

    def run_grade(self, *args, client=None, key="test-key"):
        d, out = self.dir, io.StringIO()
        files = ["--replies", str(d / "replies.json"), "--labels", str(d / "labels.json"),
                 "--cases", str(d / "cases.json"), "--rubric", str(d / "rubric.md")]
        env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
        if key:
            env["ANTHROPIC_API_KEY"] = key
        make = (lambda *a, **k: client) if client else mock.Mock(side_effect=AssertionError("no client in replay"))
        with mock.patch.dict(os.environ, env, clear=True), mock.patch("grade.anthropic.Anthropic", make), \
                contextlib.redirect_stdout(out):
            grade.main([*files, *args])
        return out.getvalue()

    def test_grader_error_is_counted_not_fatal(self):
        bad = message("end_turn", [{"type": "text", "text": "{not json"}], tokens=(300, 5))
        client = FakeGrader(bad, text("pass", "Polite and correct."), text("fail", "Over 80 words."))
        out = self.run_grade("--live", client=client)
        self.assertIn('ERROR     R-01  you: fail  grader: error', out)
        self.assertIn('AGREE     R-02  you: pass  grader: pass  "Polite and correct."', out)
        self.assertIn('DISAGREE  R-03  you: pass  grader: fail  "Over 80 words."', out)
        self.assertIn("Grader agrees with you on 1 of 2 (tune 1 of 1, check 0 of 1); grader errors: 1; "
                      "cost $0.0001", out)

    def test_replay_needs_no_client(self):
        saved = self.dir / "grades.json"
        client = FakeGrader(text("fail", "a"), text("pass", "b"), text("pass", "c"))
        live = self.run_grade("--live", "--save", str(saved), client=client)
        replay = self.run_grade("--replay", str(saved), key=None)
        self.assertIn("Grader agrees with you on 3 of 3", replay)
        self.assertEqual(live.replace(f"Saved the grades to {saved}\n", ""), replay)

    def test_replay_with_only_some_labels(self):
        saved = self.dir / "grades.json"
        self.run_grade("--live", "--save", str(saved), client=FakeGrader(text("fail", "a"), text("pass", "b"),
                                                                         text("fail", "c")))
        mine = self.dir / "mine.json"
        mine.write_text(json.dumps({"R-03": {"label": "fail", "reason": "y", "set": "check"}}))
        out = self.run_grade("--replay", str(saved), "--labels", str(mine), key=None)
        self.assertIn("Grader agrees with you on 1 of 1 (check 1 of 1)", out)
        self.assertNotIn("R-01", out)

    def test_rubric_flag_selects_file(self):
        other = self.dir / "rubric-v2.md"
        other.write_text("RUBRIC V2")
        saved = self.dir / "grades.json"
        client = FakeGrader(text("fail", "a"), text("pass", "b"), text("pass", "c"))
        self.run_grade("--live", "--rubric", str(other), "--save", str(saved), client=client)
        self.assertTrue(all(c["messages"][0]["content"].startswith("RUBRIC V2") for c in client.calls))
        self.assertEqual(json.loads(saved.read_text())["rubric"], str(other))

    def test_grade_a_whole_run(self):
        run = self.dir / "opus-run.json"
        run.write_text(json.dumps({"name": "opus-run", "model": "claude-opus-5-5", "cases": [
            {"ticket_id": "T-104", "body": "Hi Riley, you're on Pro.", "error": None},
            {"ticket_id": "T-999", "body": None, "error": "No account 'A-9'."}]}))
        saved = self.dir / "run-grades.json"
        client = FakeGrader(text("pass", "Right customer."))
        live = self.run_grade("--live", "--run", str(run), "--save", str(saved), client=client)
        self.assertEqual(len(client.calls), 1)  # only the ticket that got a reply is graded
        self.assertIn("Hi Riley, you're on Pro.", client.calls[0]["messages"][0]["content"])
        self.assertIn('PASS      T-104  "Right customer."', live)
        self.assertIn("Grader passes 1 of 1 replies in opus-run (claude-opus-5-5); 1 ticket had no reply; "
                      "grader errors: 0", live)
        self.assertEqual(json.loads(saved.read_text())["run"], str(run))
        replay = self.run_grade("--replay", str(saved), key=None)
        self.assertEqual(live.replace(f"Saved the grades to {saved}\n", ""), replay)

    def test_live_without_key_says_how(self):
        with self.assertRaises(SystemExit) as stop:
            self.run_grade("--live", key=None)
        self.assertIn("ANTHROPIC_API_KEY", str(stop.exception))


if __name__ == "__main__":
    unittest.main()
