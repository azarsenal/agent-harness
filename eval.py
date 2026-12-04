"""Run every case in evals/cases.json through the harness and grade the result."""

import argparse
from contextlib import closing, redirect_stdout
import io
import json
from pathlib import Path
import sqlite3
import tempfile

import harness


def run_case(case, folder, live):
    # Each case gets a fresh database, so one case can't change another.
    database = folder / f"{case['ticket']['ticket_id']}.sqlite3"
    try:
        with redirect_stdout(io.StringIO()):  # keep the harness's own lines out of the report
            body = harness.save_draft(database, case["ticket"], live=live)
        error = None
    except (ValueError, sqlite3.Error) as problem:  # a refusal, or the database saying no
        body, error = None, str(problem)
    with closing(harness.open_database(database)) as connection:
        names = [row[0] for row in connection.execute("SELECT name FROM accounts")]
        lookup = connection.execute(
            "SELECT detail FROM traces WHERE event = 'lookup' ORDER BY id DESC"
        ).fetchone()
    return body, error, names, lookup[0] if lookup else None


def grade(expect, body, error, names):
    # Returns (passed, what happened), in words a person can check.
    if "error" in expect:
        if error and expect["error"] in error:
            return True, f"refused: {error}"
        if error:
            return False, f"wrong error: {error}"
        found = [name for name in names if name in body]
        return False, f"expected an error, got a reply for {', '.join(found) or 'nobody'}"
    if error:
        return False, f"expected a reply for {expect['name']}, got an error: {error}"
    found = [name for name in names if name in body]
    if found == [expect["name"]]:
        return True, f"reply is for {expect['name']}"
    return False, f"reply is for {', '.join(found) or 'nobody'}, expected {expect['name']}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=Path("evals/cases.json"))
    parser.add_argument("--live", action="store_true", help="Grade the model's replies")
    args = parser.parse_args()
    cases = json.loads(args.cases.read_text(encoding="utf-8"))
    passed = 0
    with tempfile.TemporaryDirectory() as folder:
        for case in cases:
            body, error, names, lookup = run_case(case, Path(folder), args.live)
            ok, what = grade(case["expect"], body, error, names)
            passed += ok
            print(f"{'PASS' if ok else 'FAIL'}  {case['ticket']['ticket_id']}  "
                  f"{case['case']:<29} {what}")
            if not ok and lookup:
                print(f"      trace: lookup {lookup}")
    print(f"{passed} of {len(cases)} passed")
    raise SystemExit(0 if passed == len(cases) else 1)


if __name__ == "__main__":
    main()
