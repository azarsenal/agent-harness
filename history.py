"""Keep every eval run in data/evals.sqlite3, so you can compare one run with the next."""

from contextlib import closing
from pathlib import Path
import sqlite3
import time

DEFAULT = Path("data/evals.sqlite3")

SCHEMA = """
CREATE TABLE IF NOT EXISTS eval_runs (
    id INTEGER PRIMARY KEY, name TEXT, created TEXT, model TEXT, source TEXT,
    passed INTEGER, total INTEGER, input_tokens INTEGER, output_tokens INTEGER,
    cost_usd REAL, seconds REAL);
CREATE TABLE IF NOT EXISTS eval_results (
    run_id INTEGER REFERENCES eval_runs(id), ticket_id TEXT, grp TEXT, passed INTEGER,
    what TEXT, cost_usd REAL, seconds REAL);
"""


def open_history(db):
    db.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db)
    connection.executescript(SCHEMA)
    return connection


def record_run(db, name, model, source, results):
    # One row for the run (totals), one row per case. Returns the run's number.
    with closing(open_history(db)) as connection, connection:
        run = connection.execute(
            "INSERT INTO eval_runs (name, created, model, source, passed, total, input_tokens, "
            "output_tokens, cost_usd, seconds) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (name, time.strftime("%Y-%m-%d %H:%M"), model, source,
             sum(bool(r["passed"]) for r in results), len(results),
             sum(r.get("input_tokens", 0) for r in results),
             sum(r.get("output_tokens", 0) for r in results),
             round(sum(r.get("cost_usd", 0) for r in results), 6),
             round(sum(r.get("seconds", 0) for r in results), 2))).lastrowid
        connection.executemany(
            "INSERT INTO eval_results (run_id, ticket_id, grp, passed, what, cost_usd, seconds) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            [(run, r["ticket_id"], r["group"], bool(r["passed"]), r["what"],
              r.get("cost_usd", 0), r.get("seconds", 0)) for r in results])
    return run
