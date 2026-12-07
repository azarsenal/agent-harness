"""Pick about 30 saved replies to label by hand, mixed from three runs, into evals/replies.json."""

import json
from pathlib import Path

# Where the replies come from. The source stays in the file, but label.py never shows it.
RUNS = {
    "opus-5.5": Path("evals/runs/opus-5-5-first.json"),
    "haiku-5.5": Path("evals/runs/haiku-5-5-first.json"),
    "episode-07-code": Path("evals/runs/opus-5-5-episode-07-code.json"),
}


def pick(cases, runs):
    # One reply per ticket. The sources take turns; a refusal (no reply) passes to the next source.
    # Every third reply from each source goes in the "check" set, held back to test the grader later.
    sources, replies, taken = list(runs), [], {source: 0 for source in runs}
    for i, case in enumerate(cases):
        ticket = case["ticket"]["ticket_id"]
        for k in range(len(sources)):
            source = sources[(i + k) % len(sources)]
            body = runs[source].get(ticket)
            if body:
                replies.append({"reply_id": f"R-{len(replies) + 1:02d}", "ticket_id": ticket,
                                "group": case["group"], "source": source,
                                "set": "check" if taken[source] % 3 == 2 else "tune", "body": body})
                taken[source] += 1
                break
    return replies


def main():
    missing = [str(path) for path in RUNS.values() if not path.exists()]
    if missing:
        print(f"Missing {', '.join(missing)}. Make each saved run first (real-run.md shows how), then try again.")
        raise SystemExit(1)
    cases = json.loads(Path("evals/cases.json").read_text(encoding="utf-8"))
    runs = {source: {r["ticket_id"]: r["body"]
                     for r in json.loads(path.read_text(encoding="utf-8"))["cases"]}
            for source, path in RUNS.items()}
    replies = pick(cases, runs)
    out = Path("evals/replies.json")
    out.write_text(json.dumps(replies, indent=2) + "\n", encoding="utf-8")
    counts = ", ".join(f"{s} {sum(r['source'] == s for r in replies)}" for s in RUNS)
    print(f"Wrote {len(replies)} replies to {out} ({counts})")


if __name__ == "__main__":
    main()
