"""Run every case in evals/cases.json through the harness and grade the result."""

import argparse
from contextlib import closing, redirect_stdout
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import time

import harness
import history


def run_case(case, folder, live, model=harness.MODEL):
    # Each case gets a fresh database, so one case can't change another.
    database = folder / f"{case['ticket']['ticket_id']}.sqlite3"
    started = time.perf_counter()
    try:
        with redirect_stdout(io.StringIO()):  # keep the harness's own lines out of the report
            body = harness.save_draft(database, case["ticket"], live=live, model=model)
        error = None
    except (ValueError, sqlite3.Error) as problem:  # a refusal, or the database saying no
        body, error = None, str(problem)
    seconds = time.perf_counter() - started
    with closing(harness.open_database(database)) as connection:
        lookup = connection.execute(
            "SELECT detail FROM traces WHERE event = 'lookup' ORDER BY id DESC"
        ).fetchone()
        usage = [json.loads(row[0]) for row in connection.execute(
            "SELECT detail FROM traces WHERE event = 'usage'")]
    return {
        "ticket_id": case["ticket"]["ticket_id"], "body": body, "error": error,
        "input_tokens": sum(u["input_tokens"] for u in usage),
        "output_tokens": sum(u["output_tokens"] for u in usage),
        "cost_usd": round(sum(harness.cost_usd(u["model"], u["input_tokens"], u["output_tokens"])
                              for u in usage), 6),
        "seconds": round(seconds, 2),
        "lookup": lookup[0] if lookup else None,
    }


def check_rules(expect, body):
    # Rules a reply must follow, checked word for word (case doesn't matter).
    text = body.lower()
    problems = [f"says '{word}'" for word in expect.get("must_not_contain", [])
                if word.lower() in text]
    problems += [f"doesn't mention '{word}'" for word in expect.get("must_mention", [])
                 if word.lower() not in text]
    return problems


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
    if found != [expect["name"]]:
        return False, f"reply is for {', '.join(found) or 'nobody'}, expected {expect['name']}"
    problems = check_rules(expect, body)
    if problems:
        return False, f"reply is for {expect['name']}, but {', '.join(problems)}"
    return True, f"reply is for {expect['name']}"


def code_version():
    # Which code made this run: the git commit, if there is one.
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=Path("evals/cases.json"))
    parser.add_argument("--live", action="store_true", help="Grade the model's replies")
    parser.add_argument("--model", choices=sorted(harness.PRICES), default=harness.MODEL,
                        help="Which model writes the replies, with --live")
    parser.add_argument("--save", type=Path, metavar="FILE",
                        help="With --live: save the replies, tokens and cost to FILE")
    parser.add_argument("--replay", type=Path, metavar="FILE",
                        help="Grade the replies saved in FILE again (free, no key needed)")
    parser.add_argument("--history", type=Path, default=history.DEFAULT, metavar="FILE",
                        help="Add this run to the run history in FILE")
    args = parser.parse_args()
    cases = json.loads(args.cases.read_text(encoding="utf-8"))
    names = [name for _, name, _ in harness.SEED_ACCOUNTS]
    if args.replay:
        saved = json.loads(args.replay.read_text(encoding="utf-8"))
        results = {r["ticket_id"]: r for r in saved["cases"]}
        missing = [c for c in cases if c["ticket"]["ticket_id"] not in results]
        cases = [c for c in cases if c["ticket"]["ticket_id"] in results]
        print(f"Replaying {args.replay} ({saved['model']}, code {saved['code']}, {saved['created']})")
        if missing:
            print(f"{len(missing)} cases not in this run")
    passed, done = 0, []
    groups = {}  # group name -> [passed, total]
    with tempfile.TemporaryDirectory() as folder:
        for case in cases:
            if args.replay:
                result = results[case["ticket"]["ticket_id"]]
            else:
                result = run_case(case, Path(folder), args.live, args.model)
            ok, what = grade(case["expect"], result["body"], result["error"], names)
            passed += ok
            done.append({**result, "group": case.get("group", "other"), "passed": ok, "what": what})
            group = groups.setdefault(case.get("group", "other"), [0, 0])
            group[0] += ok
            group[1] += 1
            print(f"{'PASS' if ok else 'FAIL'}  {case['ticket']['ticket_id']}  "
                  f"{case['case']:<29} {what}")
            if not ok and result.get("lookup"):
                print(f"      trace: lookup {result['lookup']}")
    print()
    for name, (good, total) in groups.items():
        print(f"{name:<20} {good} of {total}")
    if args.live or args.replay:
        print(f"Cost ${sum(r['cost_usd'] for r in done):.4f}, "
              f"{sum(r['seconds'] for r in done):.1f} seconds")
    print(f"{passed} of {len(cases)} passed")
    if args.save and args.live:
        args.save.parent.mkdir(parents=True, exist_ok=True)
        args.save.write_text(json.dumps({
            "name": args.save.stem, "model": args.model, "code": code_version(),
            "created": time.strftime("%Y-%m-%d"),
            "cases": [{k: r[k] for k in ("ticket_id", "body", "error", "input_tokens",
                                         "output_tokens", "cost_usd", "seconds")} for r in done],
        }, indent=2) + "\n", encoding="utf-8")
        print(f"Saved this run to {args.save}")
    if args.replay:
        name, model, source = saved["name"], saved["model"], f"replay:{args.replay}"
    elif args.live:
        name, model, source = (args.save.stem if args.save else "live"), args.model, "live"
    else:
        name, model, source = "offline", "none", "offline"
    run = history.record_run(args.history, name, model, source, done)
    print(f"Saved as run {run} in {args.history}")
    raise SystemExit(0 if passed == len(cases) else 1)


if __name__ == "__main__":
    main()
