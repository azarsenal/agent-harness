"""Draft a local support reply from a synthetic account lookup."""

import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3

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
"""


def read_ticket(path):
    ticket = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(ticket, dict):
        raise ValueError("The ticket must be a JSON object.")
    for key in ("ticket_id", "account_id"):
        value = ticket.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{key} must be a nonempty string.")
    return ticket


def save_draft(database, ticket):
    database.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(database, timeout=10)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(SCHEMA)

        with connection:
            # Serialize the read and write so concurrent runs agree on one draft.
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                "INSERT INTO accounts VALUES (?, ?, ?) ON CONFLICT(id) DO NOTHING",
                ("A-100", "Jordan", "Starter"),
            )
            existing = connection.execute(
                "SELECT account_id FROM drafts WHERE ticket_id = ?",
                (ticket["ticket_id"],),
            ).fetchone()
            if existing:
                if existing[0] != ticket["account_id"]:
                    raise ValueError("This ticket ID already belongs to another account.")
                return

            account = connection.execute(
                "SELECT name, plan FROM accounts WHERE id = ?",
                (ticket["account_id"],),
            ).fetchone()
            if account is None:
                raise ValueError("Account not found. Verify the account ID before drafting.")

            name, plan = account
            body = (
                f"Hi {name}, thanks for reaching out. "
                f"I found your {plan} account. What can I help you with today?"
            )
            connection.execute(
                "INSERT INTO drafts (ticket_id, account_id, body) VALUES (?, ?, ?)",
                (ticket["ticket_id"], ticket["account_id"], body),
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticket", type=Path, help="Path to a JSON ticket")
    parser.add_argument("--db", type=Path, default=Path("data/harness.sqlite3"))
    args = parser.parse_args()
    try:
        ticket = read_ticket(args.ticket)
        save_draft(args.db, ticket)
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"Error: {error}\n")
    print(f"Draft {ticket['ticket_id']} is in {args.db.resolve()}")


if __name__ == "__main__":
    main()
