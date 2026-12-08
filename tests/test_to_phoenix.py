"""Evals episode 11: to_phoenix.py puts saved eval results into Phoenix, with scores as annotations.
Run with: python -m unittest -v. None of these tests needs Phoenix or a key."""

import contextlib
import io
import json
import os
from pathlib import Path
import sys
import types
import unittest
from unittest import mock

import to_phoenix
import tracing
from tests.test_phoenix import FakeTracer, free_port

CASES = json.loads(Path("evals/cases.json").read_text(encoding="utf-8"))
RUN = json.loads(Path("evals/runs/haiku-5-5-episode-10.json").read_text(encoding="utf-8"))
GRADES = json.loads(Path("evals/grades/run-haiku-5-5-episode-10.json").read_text(encoding="utf-8"))["grades"]


def notes_for(notes, name):
    return [n for n in notes if n["name"] == name]


class SendRun(unittest.TestCase):
    def setUp(self):
        self.tracer = FakeTracer()
        tracing._tracer = self.tracer
        self.addCleanup(setattr, tracing, "_tracer", None)

    def test_builds_one_span_per_case(self):
        to_phoenix.send_run(RUN, CASES, GRADES)
        spans = self.tracer.spans
        self.assertEqual(len(spans), 30)
        self.assertEqual(spans[0].name, "ticket T-101")
        self.assertEqual({s.kind for s in spans}, {"chain"})
        first = RUN["cases"][0]
        self.assertEqual(spans[0].input, CASES[0]["ticket"])  # the ticket as the harness saw it
        self.assertEqual(spans[0].output, first["body"])
        self.assertEqual(spans[0].attributes["eval.cost_usd"], first["cost_usd"])
        self.assertEqual(spans[0].attributes["eval.input_tokens"], first["input_tokens"])

    def test_rule_check_and_grader_are_annotations(self):
        notes = to_phoenix.send_run(RUN, CASES, GRADES)
        rules, grader = notes_for(notes, "rules"), notes_for(notes, "grader")
        self.assertEqual(len(rules), 30)
        self.assertEqual(len(grader), 24)  # six tickets had no reply to grade
        self.assertEqual({n["annotator_kind"] for n in rules}, {"CODE"})
        self.assertEqual({n["annotator_kind"] for n in grader}, {"LLM"})
        t201 = [n for n in grader if n["span_id"] == self.span_id("ticket T-201")][0]
        self.assertEqual(t201["result"]["label"], "fail")
        self.assertEqual(t201["result"]["score"], 0.0)
        self.assertIn("confirm the due date", t201["result"]["explanation"])

    def test_a_case_that_fails_its_rules_is_red(self):
        old = json.loads(Path("evals/runs/haiku-5-5-episode-08.json").read_text(encoding="utf-8"))
        notes = to_phoenix.send_run(old, CASES)
        t211 = [s for s in self.tracer.spans if s.name == "ticket T-211"][0]
        self.assertEqual(t211.status.status_code.name, "ERROR")
        self.assertEqual(t211.output, "Error: FOREIGN KEY constraint failed")
        rule = [n for n in notes if n["span_id"] == self.span_id("ticket T-211")][0]
        self.assertEqual(rule["result"]["label"], "fail")
        self.assertEqual(notes_for(notes, "grader"), [])  # no grades given

    def span_id(self, name):
        span = [s for s in self.tracer.spans if s.name == name][0]
        return format(span.get_span_context().span_id, "016x")


class SendLabels(unittest.TestCase):
    def setUp(self):
        self.tracer = FakeTracer()
        tracing._tracer = self.tracer
        self.addCleanup(setattr, tracing, "_tracer", None)
        self.tickets = {c["ticket"]["ticket_id"]: c["ticket"] for c in CASES}
        self.replies = [
            {"reply_id": "R-01", "ticket_id": "T-101", "source": "opus-5.5", "set": "tune", "body": "Hi Jordan."},
            {"reply_id": "R-02", "ticket_id": "T-201", "source": "written", "set": "check", "body": "Hi Sam."},
            {"reply_id": "R-03", "ticket_id": "T-202", "source": "written", "set": "check", "body": "Hi."}]
        self.labels = {"R-01": {"label": "pass", "reason": "Right customer.", "set": "tune"},
                       "R-02": {"label": "pass", "reason": "Fine.", "set": "check"}}  # R-03 has no label
        self.grades = {"R-01": {"verdict": "pass", "reason": "ok"}, "R-02": {"verdict": "fail", "reason": "promise"}}

    def test_each_labeled_reply_gets_your_label_the_grader_and_whether_they_agree(self):
        notes, no_label, no_reply = to_phoenix.send_labels(self.replies, self.labels, self.tickets, self.grades)
        self.assertEqual([s.name for s in self.tracer.spans], ["reply R-01", "reply R-02"])
        self.assertEqual(self.tracer.spans[1].input, self.tickets["T-201"])
        self.assertEqual(self.tracer.spans[1].output, "Hi Sam.")
        self.assertEqual(no_label, ["R-03"])
        self.assertEqual(no_reply, [])
        human = notes_for(notes, "human label")
        self.assertEqual([n["result"]["label"] for n in human], ["pass", "pass"])
        self.assertEqual({n["annotator_kind"] for n in human}, {"HUMAN"})
        agreement = notes_for(notes, "agreement")
        self.assertEqual([n["result"]["label"] for n in agreement], ["agree", "disagree"])
        self.assertIn("you: pass, grader: fail", agreement[1]["result"]["explanation"])

    def test_a_grader_error_is_not_counted_as_agreement(self):
        self.grades["R-02"] = {"verdict": "error", "reason": "no answer"}
        notes, _, _ = to_phoenix.send_labels(self.replies, self.labels, self.tickets, self.grades)
        self.assertEqual(len(notes_for(notes, "agreement")), 1)
        self.assertEqual(len(notes_for(notes, "grader")), 1)


class Main(unittest.TestCase):
    def run_main(self, *args):
        out = io.StringIO()
        with mock.patch("sys.argv", ["to_phoenix.py", *args]), contextlib.redirect_stdout(out):
            try:
                to_phoenix.main()
            except SystemExit as stop:
                return stop.code, out.getvalue()
        return 0, out.getvalue()

    def test_without_phoenix_running_nothing_is_sent(self):
        self.addCleanup(setattr, tracing, "_tracer", None)
        with mock.patch("tracing.PORT", free_port()):
            code, text = self.run_main("--run", "evals/runs/haiku-5-5-episode-10.json")
        self.assertEqual(code, 1)
        self.assertIn("Phoenix isn't running", text)
        self.assertIn("Nothing was sent.", text)

    def test_sends_the_annotations_in_one_call_without_a_key(self):
        sent = {}

        class FakeSpans:
            def log_span_annotations(self, *, span_annotations, sync):
                sent["notes"], sent["sync"] = list(span_annotations), sync

        client = types.SimpleNamespace(spans=FakeSpans())
        phoenix_client = types.ModuleType("phoenix.client")
        phoenix_client.Client = lambda base_url: sent.setdefault("url", base_url) and client
        self.addCleanup(setattr, tracing, "_tracer", None)
        with mock.patch("tracing.start", lambda project: setattr(tracing, "_tracer", FakeTracer())), \
             mock.patch.dict(sys.modules, {"phoenix": types.ModuleType("phoenix"), "phoenix.client": phoenix_client}), \
             mock.patch.dict(os.environ, {}, clear=True):
            code, text = self.run_main("--run", "evals/runs/haiku-5-5-episode-10.json",
                                       "--grades", "evals/grades/run-haiku-5-5-episode-10.json")
        self.assertEqual(code, 0, text)
        self.assertEqual(sent["url"], f"http://localhost:{tracing.PORT}")
        self.assertTrue(sent["sync"])
        self.assertEqual(len(sent["notes"]), 54)  # 30 rule checks + 24 grader verdicts
        self.assertIn("Sent 30 traces and 54 annotations to the Phoenix project haiku-5-5-episode-10", text)


if __name__ == "__main__":
    unittest.main()
