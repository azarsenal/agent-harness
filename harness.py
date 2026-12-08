"""Draft a support reply. With --live, a Claude model writes it. Every run leaves a trace."""

import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import time

import anthropic

import tracing

MODEL = "claude-haiku-5-5"  # evals episode 8: as good as Opus 5.5 on our tickets, about 1/38 of the cost
MAX_STEPS = 5
LOOKUP_TRIES = 3
MAX_WORDS = 80  # replies must stay under this many words
RUN = time.strftime("%Y-%m-%d %H:%M:%S")  # names this run in the trace
# Dollars per million tokens (input, output), from Anthropic's pricing page, December 2026.
PRICES = {"claude-opus-5-5": (4.00, 20.00), "claude-haiku-5-5": (0.10, 0.50)}
# Models with a server-side fallback: if the model declines, a fallback model answers. Haiku 5.5 has none.
FALLBACK_MODELS = {"claude-opus-5-5"}


def cost_usd(model, input_tokens, output_tokens):
    price_in, price_out = PRICES[model]
    return (input_tokens * price_in + output_tokens * price_out) / 1_000_000

# The pretend customers every database starts with. Look-alike IDs on purpose: A-10 / A-100, A-40 / A-400.
SEED_ACCOUNTS = [
    ("A-100", "Jordan", "Starter"),
    ("A-10", "Riley", "Pro"),
    ("A-200", "Sam", "Starter"),
    ("A-300", "Morgan", "Enterprise"),
    ("A-40", "Casey", "Starter"),
    ("A-400", "Avery", "Pro"),
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    plan TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS drafts (
    ticket_id TEXT PRIMARY KEY,
    account_id TEXT NOT NULL REFERENCES accounts(id),
    body TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS checkpoints (
    ticket_id TEXT PRIMARY KEY,
    messages TEXT NOT NULL,
    status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS traces (
    id INTEGER PRIMARY KEY,
    run TEXT NOT NULL,
    ticket_id TEXT NOT NULL,
    event TEXT NOT NULL,
    detail TEXT NOT NULL
);
"""


class Stopped(Exception):
    """The run stopped on purpose after the lookup; its checkpoint is saved."""

LOOKUP_TOOL = {
    "name": "lookup_account",
    "description": "Look up a customer account by ID. Returns the name and plan.",
    "input_schema": {
        "type": "object",
        "properties": {"account_id": {"type": "string"}},
        "required": ["account_id"],
        "additionalProperties": False,
    },
    "strict": True,
}

SYSTEM = (
    "You draft replies for a support team. Before you write, call "
    "lookup_account for the ticket's account. Answer with the reply text only, "
    "under 80 words, and never promise anything the account data doesn't show."
)


def read_ticket(path):
    ticket = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(ticket, dict):
        raise ValueError("The ticket must be a JSON object.")
    for key in ("ticket_id", "account_id"):
        value = ticket.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{key} must be a nonempty string.")
    return ticket


def open_database(database):
    database.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database, timeout=10)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA)
    with connection:
        connection.executemany(
            "INSERT INTO accounts VALUES (?, ?, ?) ON CONFLICT(id) DO NOTHING",
            SEED_ACCOUNTS,
        )
    return connection


def has_draft(connection, ticket):
    existing = connection.execute(
        "SELECT account_id FROM drafts WHERE ticket_id = ?",
        (ticket["ticket_id"],),
    ).fetchone()
    if existing and existing[0] != ticket["account_id"]:
        raise ValueError("This ticket ID already belongs to another account.")
    return existing is not None


def trace(connection, ticket, event, detail):
    # One line per step, so you can read back what a run actually did.
    with connection:
        connection.execute(
            "INSERT INTO traces (run, ticket_id, event, detail) VALUES (?, ?, ?, ?)",
            (RUN, ticket["ticket_id"], event, detail),
        )


def show_trace(database, ticket):
    with closing(open_database(database)) as connection:
        rows = connection.execute(
            "SELECT run, event, detail FROM traces WHERE ticket_id = ? ORDER BY id",
            (ticket["ticket_id"],),
        ).fetchall()
    if not rows:
        print(f"No trace for {ticket['ticket_id']} yet.")
    last_run = None
    for run, event, detail in rows:
        if run != last_run:
            print(f"Run {run}")
            last_run = run
        print(f"  {event:<8} {detail}")


def lookup_account(connection, account_id):
    # Exact match only: "A-10" finds A-10, never A-100.
    account = connection.execute(
        "SELECT id, name, plan FROM accounts WHERE id = ?", (account_id,)
    ).fetchone()
    if account is None or account[0] != account_id:  # never hand back a different account
        raise ValueError("Account not found. Verify the account ID before drafting.")
    return {"id": account[0], "name": account[1], "plan": account[2]}


def fetch_account(connection, account_id, attempt, timeouts):
    # Stands in for an account service across the network, which can be slow.
    if attempt <= timeouts:  # --timeouts N: the first N tries time out, for practice
        raise TimeoutError
    return lookup_account(connection, account_id)


def lookup_with_retries(connection, account_id, timeouts=0):
    # Safe to retry: a lookup only reads, so trying again changes nothing.
    for attempt in range(1, LOOKUP_TRIES + 1):
        try:
            return fetch_account(connection, account_id, attempt, timeouts)
        except TimeoutError:
            if attempt == LOOKUP_TRIES:
                raise TimeoutError(f"The lookup timed out {LOOKUP_TRIES} times. Run it again later.")
            print(f"Lookup timed out (try {attempt} of {LOOKUP_TRIES}). "
                  f"Trying again in {attempt} s.")
            time.sleep(attempt)  # wait a little longer each time


def template_reply(connection, ticket):
    account = lookup_account(connection, ticket["account_id"])
    trace(connection, ticket, "lookup",
          f"asked {ticket['account_id']!r}, matched {account['id']!r} "
          f"({account['name']}, {account['plan']})")
    return (
        f"Hi {account['name']}, thanks for reaching out. "
        f"I found your {account['plan']} account. What can I help you with today?"
    )


def load_checkpoint(connection, ticket):
    row = connection.execute(
        "SELECT messages FROM checkpoints WHERE ticket_id = ? AND status = 'running'",
        (ticket["ticket_id"],),
    ).fetchone()
    return json.loads(row[0]) if row else None


def save_checkpoint(connection, ticket, messages, status="running"):
    # Saved exactly as the API returned it, so a resumed run can send it back unchanged.
    with connection:
        connection.execute(
            "INSERT INTO checkpoints VALUES (?, ?, ?) ON CONFLICT(ticket_id) "
            "DO UPDATE SET messages = excluded.messages, status = excluded.status",
            (ticket["ticket_id"], json.dumps(messages), status),
        )


def run_tool(connection, ticket, block, timeouts=0):
    # The harness decides what the model may see: only this ticket's account.
    with tracing.span(block.name, "tool", block.input) as step:
        asked = block.input.get("account_id")
        print(f"Model asked: {block.name}({asked!r})")
        trace(connection, ticket, "model", f"asked {block.name}({asked!r})")
        if block.name != "lookup_account":
            result, failed = f"Unknown tool: {block.name}", True
        elif asked != ticket["account_id"]:
            result, failed = "You may only look up this ticket's account.", True
        else:
            account = lookup_with_retries(connection, asked, timeouts)
            trace(connection, ticket, "lookup",
                  f"asked {asked!r}, matched {account['id']!r} "
                  f"({account['name']}, {account['plan']})")
            del account["id"]  # the model only gets the name and plan
            result, failed = json.dumps(account), False
        if failed:
            trace(connection, ticket, "guard", result)
            tracing.failed(step, result)
        print(f"Harness answered: {result}")
        if step:
            step.set_output(result)
        return {"type": "tool_result", "tool_use_id": block.id,
                "content": result, "is_error": failed}


def model_reply(connection, ticket, stop_after_lookup=False, timeouts=0, model=MODEL):
    lookup_account(connection, ticket["account_id"])  # fix 1: no account, no model call
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise ValueError("Set ANTHROPIC_API_KEY first. The README shows how.")
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    request = (
        f"Ticket {ticket['ticket_id']} from account {ticket['account_id']}:\n"
        f"{ticket.get('message', 'The customer needs help with their account.')}"
    )
    messages = load_checkpoint(connection, ticket)
    if messages:
        print(f"Resuming {ticket['ticket_id']} from its checkpoint ({len(messages)} messages)")
        trace(connection, ticket, "resume", f"from the checkpoint ({len(messages)} messages)")
    else:
        messages = [{"role": "user", "content": request}]
    shortened = False
    fallback = {}  # if the model declines, a fallback model answers (only where there is one)
    if model in FALLBACK_MODELS:
        fallback = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}
    for _ in range(MAX_STEPS):
        response = client.beta.messages.create(
            model=model,
            max_tokens=16000,
            system=SYSTEM,
            tools=[LOOKUP_TOOL],
            messages=messages,
            **fallback,
        )
        trace(connection, ticket, "usage", json.dumps({
            "model": model, "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens}))  # what this call cost
        if response.stop_reason == "refusal":
            raise ValueError("The model declined this ticket.")
        if response.stop_reason != "tool_use":
            reply = "".join(b.text for b in response.content if b.type == "text")
            if not reply.strip():
                raise ValueError("The model returned an empty reply.")
            words = len(reply.split())
            if words >= MAX_WORDS and not shortened:  # fix 2: ask once for a shorter reply
                trace(connection, ticket, "length", f"{words} words, asked for a shorter reply")
                messages.append({"role": "assistant", "content": reply})
                messages.append({"role": "user", "content": (
                    f"Shorten this reply to under {MAX_WORDS} words. It has {words} words. "
                    "Answer with the reply text only.")})
                shortened = True
                continue
            return reply.strip()
        messages.append({"role": "assistant",
                         "content": [b.to_dict(mode="json") for b in response.content]})
        results = [run_tool(connection, ticket, block, timeouts)
                   for block in response.content if block.type == "tool_use"]
        messages.append({"role": "user", "content": results})
        save_checkpoint(connection, ticket, messages)
        if stop_after_lookup:
            raise Stopped("Stopped after the lookup. Run it again to resume.")
    raise ValueError(f"The model took more than {MAX_STEPS} steps.")


def save_draft(database, ticket, live=False, stop_after_lookup=False, timeouts=0, model=MODEL):
    with tracing.span(f"ticket {ticket['ticket_id']}", "chain", ticket) as step:
        with closing(open_database(database)) as connection:
            trace(connection, ticket, "ticket",
                  f"{ticket['ticket_id']} from account {ticket['account_id']!r}")
            if has_draft(connection, ticket):
                trace(connection, ticket, "draft", "already saved, stopped before the model")
                return None
            if live:
                body = model_reply(connection, ticket, stop_after_lookup, timeouts, model)  # no lock held
            else:
                body = template_reply(connection, ticket)
            trace(connection, ticket, "reply", f"starts {body[:40]!r}")
            with connection:
                # Check again inside the lock, so a run that finished first wins.
                connection.execute("BEGIN IMMEDIATE")
                if has_draft(connection, ticket):
                    return None
                connection.execute(
                    "INSERT INTO drafts (ticket_id, account_id, body) VALUES (?, ?, ?)",
                    (ticket["ticket_id"], ticket["account_id"], body),
                )
                connection.execute(
                    "UPDATE checkpoints SET status = 'done' WHERE ticket_id = ?",
                    (ticket["ticket_id"],),
                )
            trace(connection, ticket, "draft", f"saved for account {ticket['account_id']!r}")
        if step:
            step.set_output(body)
        return body


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticket", type=Path, help="Path to a JSON ticket")
    parser.add_argument("--db", type=Path, default=Path("data/harness.sqlite3"))
    parser.add_argument("--live", action="store_true", help="Ask a Claude model")
    parser.add_argument("--model", choices=sorted(PRICES), default=MODEL, help="Which model, with --live")
    parser.add_argument("--stop-after-lookup", action="store_true",
                        help="Stop on purpose after the first lookup (to practice resuming)")
    parser.add_argument("--timeouts", type=int, default=0, metavar="N",
                        help="Pretend the first N lookup tries time out (to practice retries)")
    parser.add_argument("--phoenix", action="store_true",
                        help="Also send this run's steps to Phoenix (evals episode 9)")
    parser.add_argument("--trace", action="store_true",
                        help="Print this ticket's trace instead of running it")
    args = parser.parse_args()
    try:
        ticket = read_ticket(args.ticket)
        if args.trace:
            return show_trace(args.db, ticket)
        if args.phoenix:
            tracing.start()
        body = save_draft(args.db, ticket, live=args.live,
                          stop_after_lookup=args.stop_after_lookup, timeouts=args.timeouts, model=args.model)
    except Stopped as stop:
        parser.exit(0, f"{stop}\n")
    except KeyboardInterrupt:
        parser.exit(130, "\nInterrupted. Run it again to resume from the last checkpoint.\n")
    except (OSError, ValueError, sqlite3.Error, anthropic.AnthropicError) as error:
        parser.exit(1, f"Error: {error}\n")
    if body and args.live:
        print(f"Reply:\n{body}")
    print(f"Draft {ticket['ticket_id']} is in {args.db.resolve()}")


if __name__ == "__main__":
    main()
