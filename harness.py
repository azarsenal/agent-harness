"""Draft a support reply. With --live, a Claude model writes it. Stopped runs resume, slow lookups retry."""

import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import time

import anthropic

MODEL = "claude-opus-5-5"
MAX_STEPS = 5
LOOKUP_TRIES = 3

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
        connection.execute(
            "INSERT INTO accounts VALUES (?, ?, ?) ON CONFLICT(id) DO NOTHING",
            ("A-100", "Jordan", "Starter"),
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


def lookup_account(connection, account_id):
    account = connection.execute(
        "SELECT name, plan FROM accounts WHERE id = ?", (account_id,)
    ).fetchone()
    if account is None:
        raise ValueError("Account not found. Verify the account ID before drafting.")
    return {"name": account[0], "plan": account[1]}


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
    asked = block.input.get("account_id")
    print(f"Model asked: {block.name}({asked!r})")
    if block.name != "lookup_account":
        result, failed = f"Unknown tool: {block.name}", True
    elif asked != ticket["account_id"]:
        result, failed = "You may only look up this ticket's account.", True
    else:
        result, failed = json.dumps(lookup_with_retries(connection, asked, timeouts)), False
    print(f"Harness answered: {result}")
    return {"type": "tool_result", "tool_use_id": block.id,
            "content": result, "is_error": failed}


def model_reply(connection, ticket, stop_after_lookup=False, timeouts=0):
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
    else:
        messages = [{"role": "user", "content": request}]
    for _ in range(MAX_STEPS):
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            system=SYSTEM,
            tools=[LOOKUP_TOOL],
            messages=messages,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",  # if the model declines, a fallback model answers
        )
        if response.stop_reason == "refusal":
            raise ValueError("The model declined this ticket.")
        if response.stop_reason != "tool_use":
            reply = "".join(b.text for b in response.content if b.type == "text")
            if not reply.strip():
                raise ValueError("The model returned an empty reply.")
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


def save_draft(database, ticket, live=False, stop_after_lookup=False, timeouts=0):
    with closing(open_database(database)) as connection:
        if has_draft(connection, ticket):
            return None
        if live:
            body = model_reply(connection, ticket, stop_after_lookup, timeouts)  # no lock held
        else:
            body = template_reply(connection, ticket)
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
        return body


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticket", type=Path, help="Path to a JSON ticket")
    parser.add_argument("--db", type=Path, default=Path("data/harness.sqlite3"))
    parser.add_argument("--live", action="store_true", help="Ask a Claude model")
    parser.add_argument("--stop-after-lookup", action="store_true",
                        help="Stop on purpose after the first lookup (to practice resuming)")
    parser.add_argument("--timeouts", type=int, default=0, metavar="N",
                        help="Pretend the first N lookup tries time out (to practice retries)")
    args = parser.parse_args()
    try:
        ticket = read_ticket(args.ticket)
        body = save_draft(args.db, ticket, live=args.live,
                          stop_after_lookup=args.stop_after_lookup, timeouts=args.timeouts)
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
