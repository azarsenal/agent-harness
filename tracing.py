"""Evals episode 9: send each ticket's steps to Phoenix, a tracing app that runs on your Mac.
Used only with --phoenix. Without it, the harness never loads Phoenix."""

import contextlib
import os
import socket

HOST = "127.0.0.1"  # this Mac only
PORT = 6006
_tracer = None  # set by start(); None means tracing is off


def start(project="agent-harness"):
    """Connect to Phoenix. If it isn't there, say how to fix it and carry on without tracing."""
    global _tracer
    try:
        socket.create_connection((HOST, PORT), timeout=1).close()
    except OSError:
        print(f"Phoenix isn't running at http://localhost:{PORT}. "
              "Start it in a second Terminal tab (README step 34). Carrying on without it.")
        return
    try:
        from phoenix.otel import register
    except ImportError:
        print("The Phoenix tracing client isn't installed. "
              "Install it with: pip install -r requirements-phoenix.txt")
        return
    # Phoenix runs on this Mac, so let the Anthropic SDK record the messages, not just their sizes.
    os.environ.setdefault("ANTHROPIC_OPEN_TELEMETRY_TRACES_CONTENT_MODE", "content")
    # batch=False sends each step the moment it ends, so a run that crashes still shows up.
    provider = register(project_name=project, endpoint=f"http://{HOST}:{PORT}/v1/traces",
                        batch=False, verbose=False)
    _tracer = provider.get_tracer("agent-harness")
    print(f"Sending this run to Phoenix at http://localhost:{PORT}")


@contextlib.contextmanager
def span(name, kind, input):
    """One step in the trace: kind is "chain" for a ticket, "tool" for a lookup."""
    if _tracer is None:
        yield None
        return
    with _tracer.start_as_current_span(name, openinference_span_kind=kind) as step:
        step.set_input(input)
        yield step


def failed(step, why):
    """Mark this step as failed, so Phoenix shows it in red."""
    if step:
        from opentelemetry.trace import Status, StatusCode
        step.set_status(Status(StatusCode.ERROR, why))
