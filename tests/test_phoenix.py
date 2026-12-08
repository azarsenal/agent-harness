"""Evals episode 9: --phoenix sends each ticket's steps to Phoenix. Run with: python -m unittest -v
None of these tests needs Phoenix installed or running."""

import contextlib
import io
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

import harness
import tracing
from tests.fake_model import FakeClient
from tests.test_runs import TICKET


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class FakeSpan:
    def __init__(self, name, kind, log):
        self.name, self.kind, self.log = name, kind, log
        self.input = self.output = self.error = self.status = None
        self.attributes, self.id = {}, len(log.spans) + 1  # each span gets its own ID

    def set_attribute(self, key, value):
        self.attributes[key] = value

    def get_span_context(self):
        return types.SimpleNamespace(span_id=self.id)

    def set_input(self, value):
        self.input = value

    def set_output(self, value):
        self.output = value

    def set_status(self, status):
        self.status = status


class FakeTracer:
    """Records the spans the harness opens, in order, with what was open around each one."""

    def __init__(self):
        self.spans, self.open = [], []

    @contextlib.contextmanager
    def start_as_current_span(self, name, openinference_span_kind=None):
        span = FakeSpan(name, openinference_span_kind, self)
        span.parent = self.open[-1].name if self.open else None
        self.spans.append(span)
        self.open.append(span)
        try:
            yield span
        except Exception as error:
            span.error = type(error).__name__
            raise
        finally:
            self.open.pop()


def run_harness(*args, fake=None):
    """Run harness.main() with these arguments; returns (exit code, printed text)."""
    out = io.StringIO()
    with mock.patch("sys.argv", ["harness.py", *args]), contextlib.redirect_stdout(out), \
         contextlib.redirect_stderr(out), \
         mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test"}), \
         mock.patch("harness.anthropic.Anthropic", lambda *a, **k: fake or FakeClient()):
        try:
            harness.main()
        except SystemExit as stop:
            return stop.code, out.getvalue()
    return 0, out.getvalue()


class PhoenixFlag(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.ticket = Path(self.folder.name) / "ticket.json"
        self.ticket.write_text('{"ticket_id": "T-104", "account_id": "A-10", "message": "Can I upgrade?"}')
        self.db = Path(self.folder.name) / "h.sqlite3"
        self.addCleanup(setattr, tracing, "_tracer", None)

    def test_no_phoenix_import_without_flag(self):
        # Phoenix is optional: the harness must start without it, and without --phoenix it never loads it.
        code = ("import sys, harness; "
                "print(sorted(m for m in sys.modules if m.split('.')[0] == 'phoenix'))")
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
        self.assertEqual(out.stdout.strip(), "[]")

    def test_start_without_phoenix_running_warns_and_continues(self):
        with mock.patch("tracing.PORT", free_port()):
            code, text = run_harness(str(self.ticket), "--db", str(self.db), "--live", "--phoenix")
        self.assertEqual(code, 0, text)
        self.assertIn("Phoenix isn't running at http://localhost:", text)
        self.assertIn("Start it in a second Terminal tab (README step 34). Carrying on without it.", text)
        self.assertIn("Draft T-104 is in", text)

    def test_start_without_the_tracing_client_says_how_to_install_it(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            with mock.patch("tracing.PORT", listener.getsockname()[1]), \
                 mock.patch.dict(sys.modules, {"phoenix": None, "phoenix.otel": None}):
                code, text = run_harness(str(self.ticket), "--db", str(self.db), "--live", "--phoenix")
        self.assertEqual(code, 0, text)
        self.assertIn("pip install -r requirements-phoenix.txt", text)
        self.assertIn("Draft T-104 is in", text)

    def test_start_records_what_the_model_wrote(self):
        # Phoenix runs on this Mac, so the trace may hold the messages, not just their sizes.
        otel = types.ModuleType("phoenix.otel")
        otel.register = lambda **settings: mock.Mock(settings=settings)
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            with mock.patch("tracing.PORT", listener.getsockname()[1]), \
                 mock.patch.dict(sys.modules, {"phoenix": types.ModuleType("phoenix"), "phoenix.otel": otel}), \
                 mock.patch.dict(os.environ, {}, clear=True), contextlib.redirect_stdout(io.StringIO()) as out:
                tracing.start()
                mode = os.environ.get("ANTHROPIC_OPEN_TELEMETRY_TRACES_CONTENT_MODE")
        self.assertEqual(mode, "content")
        self.assertIn("Sending this run to Phoenix at http://localhost:", out.getvalue())

    def test_ticket_and_lookup_are_spans(self):
        tracer = FakeTracer()
        tracing._tracer = tracer
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test"}), \
             mock.patch("harness.anthropic.Anthropic", lambda *a, **k: FakeClient()), \
             contextlib.redirect_stdout(io.StringIO()):
            body = harness.save_draft(self.db, TICKET, live=True)
        self.assertEqual([(s.name, s.kind, s.parent) for s in tracer.spans],
                         [("ticket T-104", "chain", None), ("lookup_account", "tool", "ticket T-104")])
        self.assertEqual(tracer.spans[0].input, TICKET)  # the whole ticket, so a bad account ID shows
        self.assertEqual(tracer.spans[0].output, body)
        self.assertEqual(tracer.spans[1].input, {"account_id": "A-10"})
        self.assertIn("Riley", tracer.spans[1].output)
        self.assertIsNone(tracer.spans[1].status)

    def test_unknown_account_error_is_inside_the_ticket_span(self):
        # T-211's account ID has a space. Since episode 10 the harness stops before the model,
        # and the ticket span sees that error, so Phoenix marks the trace as failed.
        tracer = FakeTracer()
        tracing._tracer = tracer
        ticket = {"ticket_id": "T-211", "account_id": "A-100 ", "message": "Where is my receipt?"}
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test"}), \
             mock.patch("harness.anthropic.Anthropic", lambda *a, **k: FakeClient()), \
             contextlib.redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
            harness.save_draft(self.db, ticket, live=True)
        self.assertEqual([(s.name, s.error) for s in tracer.spans], [("ticket T-211", "ValueError")])

    def test_a_refused_lookup_shows_red(self):
        # The model asks for another account: the guard refuses, and that step is marked failed.
        tracer = FakeTracer()
        tracing._tracer = tracer
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test"}), \
             mock.patch("harness.anthropic.Anthropic", lambda *a, **k: FakeClient(ask="A-100")), \
             contextlib.redirect_stdout(io.StringIO()):
            harness.save_draft(self.db, TICKET, live=True)
        self.assertIn("only look up this ticket's account", tracer.spans[1].output)
        self.assertEqual(tracer.spans[1].status.status_code.name, "ERROR")
        self.assertIn("only look up this ticket's account", tracer.spans[1].status.description)

if __name__ == "__main__":
    unittest.main()
