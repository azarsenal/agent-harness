"""Compare two eval runs: the last two, or the two you name with --runs."""

import argparse
from contextlib import closing
from pathlib import Path

import history


def show_run(row):
    run, name, model, passed, total, cost, seconds = row
    score = f"{passed} of {total} passed ({round(100 * passed / total) if total else 0}%)"
    return f"Run {run}  {name:<16} {model:<16} {score:<23} ${cost:.4f} {seconds:>7.1f} s"


def report(db, runs=None):
    with closing(history.open_history(db)) as connection:
        ids = [i for (i,) in connection.execute("SELECT id FROM eval_runs ORDER BY id")]
        if not ids:
            return "No runs yet. Run: python eval.py"
        if runs:
            missing = [r for r in runs if r not in ids]
            if missing:
                return f"No run {missing[0]}. Runs so far: {ids[0]} to {ids[-1]}"
        elif len(ids) == 1:
            return show_run(run_row(connection, ids[0])) + \
                "\nOnly one run so far. Run the eval again to compare."
        else:
            runs = ids[-2:]
        old, new = runs
        lines = [show_run(run_row(connection, old)), show_run(run_row(connection, new)), ""]
        before, after = results(connection, old), results(connection, new)
        changed = [t for t in after if t in before and before[t][0] != after[t][0]]
        lines.append(f"{len(changed)} case{'' if len(changed) == 1 else 's'} changed"
                     + (":" if changed else ""))
        for ticket in changed:
            verdict = lambda ok: "PASS" if ok else "FAIL"
            lines.append(f"{ticket}  {verdict(before[ticket][0])} → {verdict(after[ticket][0])}  "
                         f"{after[ticket][1]}")
        only = set(before) ^ set(after)
        if only:
            lines.append(f"{len(only)} case{'' if len(only) == 1 else 's'} in only one run")
        return "\n".join(lines)


def run_row(connection, run):
    return connection.execute("SELECT id, name, model, passed, total, cost_usd, seconds "
                              "FROM eval_runs WHERE id = ?", (run,)).fetchone()


def results(connection, run):
    return {ticket: (passed, what) for ticket, passed, what in connection.execute(
        "SELECT ticket_id, passed, what FROM eval_results WHERE run_id = ? ORDER BY ticket_id", (run,))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, nargs=2, metavar=("A", "B"), help="Compare run A with run B")
    parser.add_argument("--history", type=Path, default=history.DEFAULT, metavar="FILE")
    args = parser.parse_args()
    print(report(args.history, args.runs))


if __name__ == "__main__":
    main()
