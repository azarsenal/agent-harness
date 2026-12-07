"""An AI grader: Claude Haiku judges each saved reply by evals/rubric.md, and we count how often it agrees
with your labels. --live calls the model (costs about a cent); --replay reads a saved run (free).
--run FILE grades every reply in a saved eval run instead, to compare models."""

import argparse
import json
import os
import sys
from pathlib import Path

import anthropic

import harness
from label import account_line

GRADER = "claude-haiku-5-5"
SYSTEM = ("You grade replies written by a customer-support assistant. Judge each reply only by the rubric "
          "you are given. A reply passes only if it follows every rule. Give your verdict and a reason in "
          "one short line.")
# Structured output: the answer must be JSON with exactly these two fields, and verdict must be pass or fail.
VERDICT = {
    "type": "object",
    "properties": {"verdict": {"type": "string", "enum": ["pass", "fail"]}, "reason": {"type": "string"}},
    "required": ["verdict", "reason"],
    "additionalProperties": False,
}


def prompt(rubric, ticket, body):
    # The grader sees what you saw in label.py: the rubric, the ticket, the account data and the reply.
    return (f"{rubric}\n\n---\n\nTicket {ticket['ticket_id']}, account {ticket['account_id']!r}: "
            f"\"{ticket['message']}\"\n{account_line(ticket['account_id'])}\n"
            f"Reply ({len(body.split())} words):\n<reply>\n{body}\n</reply>")


def grade_reply(client, rubric, ticket, body, model=GRADER):
    response = client.messages.create(
        model=model,
        max_tokens=4000,
        system=SYSTEM,
        messages=[{"role": "user", "content": prompt(rubric, ticket, body)}],
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": VERDICT}},
    )
    used = {"input_tokens": response.usage.input_tokens, "output_tokens": response.usage.output_tokens}
    if response.stop_reason != "end_turn":  # declined, or ran out of room before the JSON was finished
        return {"verdict": "error", "reason": f"The grader stopped early ({response.stop_reason}).", **used}
    try:
        answer = json.loads("".join(b.text for b in response.content if b.type == "text"))
        return {"verdict": answer["verdict"], "reason": answer["reason"], **used}
    except (json.JSONDecodeError, KeyError, TypeError):
        return {"verdict": "error", "reason": "The grader's answer wasn't the JSON we asked for.", **used}


def grade_all(replies, tickets, rubric, model=GRADER):
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("Set ANTHROPIC_API_KEY first. The README shows how.")
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    grades = {}
    for n, reply in enumerate(replies, 1):
        print(f"Grading {reply['reply_id']} ({n} of {len(replies)})", end="\r", file=sys.stderr, flush=True)
        grades[reply["reply_id"]] = grade_reply(client, rubric, tickets[reply["ticket_id"]], reply["body"], model)
    print(" " * 40, end="\r", file=sys.stderr)  # progress goes to stderr, so the report is the same as --replay
    return {"model": model, "grades": grades}


def report(run, labels):
    grades, agree, counted, errors = run["grades"], {}, {}, 0
    cost = sum(harness.cost_usd(run["model"], g["input_tokens"], g["output_tokens"]) for g in grades.values())
    for reply_id, g in grades.items():
        if reply_id not in labels:  # you labeled only some replies: compare just those
            continue
        mine = labels[reply_id]
        if g["verdict"] == "error":
            errors += 1
            print(f"ERROR     {reply_id}  you: {mine['label']}  grader: error  \"{g['reason']}\"")
            continue
        same = g["verdict"] == mine["label"]
        counted[mine["set"]] = counted.get(mine["set"], 0) + 1
        agree[mine["set"]] = agree.get(mine["set"], 0) + same
        print(f"{'AGREE   ' if same else 'DISAGREE'}  {reply_id}  you: {mine['label']}  grader: {g['verdict']}  "
              f"\"{g['reason']}\"")
    parts = ", ".join(f"{s} {agree.get(s, 0)} of {counted[s]}" for s in ("tune", "check") if s in counted)
    print(f"Grader agrees with you on {sum(agree.values())} of {sum(counted.values())} ({parts}); "
          f"grader errors: {errors}; cost ${cost:.4f}")


def run_score(run):
    # (replies that pass, replies graded, grader errors) for a graded eval run
    verdicts = [g["verdict"] for g in run["grades"].values()]
    return verdicts.count("pass"), verdicts.count("pass") + verdicts.count("fail"), verdicts.count("error")


def report_run(run):
    # A whole eval run, graded: there are no labels to agree with, so this counts the grader's verdicts.
    grades = run["grades"]
    cost = sum(harness.cost_usd(run["model"], g["input_tokens"], g["output_tokens"]) for g in grades.values())
    for ticket_id, g in grades.items():
        print(f"{g['verdict'].upper():<8}  {ticket_id}  \"{g['reason']}\"")
    passed, graded, errors = run_score(run)
    none = run["no_reply"]
    print(f"Grader passes {passed} of {graded} replies in {run['run_name']} ({run['run_model']}); "
          f"{none} ticket{'' if none == 1 else 's'} had no reply; grader errors: {errors}; cost ${cost:.4f}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    how = parser.add_mutually_exclusive_group(required=True)
    how.add_argument("--live", action="store_true", help="Ask the model to grade every reply (costs money)")
    how.add_argument("--replay", type=Path, metavar="FILE", help="Show a saved grading run again (free)")
    parser.add_argument("--save", type=Path, metavar="FILE", help="With --live: save the grades here")
    parser.add_argument("--run", type=Path, metavar="FILE",
                        help="With --live: grade every reply in this saved eval run (evals/runs/...)")
    parser.add_argument("--labels", type=Path, default=Path("evals/labels.json"), metavar="FILE",
                        help="Compare the grader with these labels (yours, from label.py, if you like)")
    parser.add_argument("--replies", type=Path, default=Path("evals/replies.json"))
    parser.add_argument("--cases", type=Path, default=Path("evals/cases.json"))
    parser.add_argument("--rubric", type=Path, default=Path("evals/rubric.md"))
    args = parser.parse_args(argv)
    labels = json.loads(args.labels.read_text(encoding="utf-8"))
    tickets = {c["ticket"]["ticket_id"]: c["ticket"] for c in json.loads(args.cases.read_text(encoding="utf-8"))}
    if args.replay:
        run = json.loads(args.replay.read_text(encoding="utf-8"))
    elif args.run:
        saved = json.loads(args.run.read_text(encoding="utf-8"))
        # each ticket's reply is graded; a ticket the harness refused has no reply to grade
        replies = [{"reply_id": c["ticket_id"], "ticket_id": c["ticket_id"], "body": c["body"]}
                   for c in saved["cases"] if c["body"]]
        run = {"rubric": str(args.rubric), "run": str(args.run), "run_name": saved["name"],
               "run_model": saved["model"], "no_reply": len(saved["cases"]) - len(replies),
               **grade_all(replies, tickets, args.rubric.read_text(encoding="utf-8"))}
    else:
        replies = [r for r in json.loads(args.replies.read_text(encoding="utf-8")) if r["reply_id"] in labels]
        # the saved file says which rubric graded it, so two rubrics' runs can be told apart later
        run = {"rubric": str(args.rubric), **grade_all(replies, tickets, args.rubric.read_text(encoding="utf-8"))}
    if "run" in run:  # graded an eval run (--run)
        report_run(run)
    else:
        report(run, labels)
    if args.save:
        args.save.parent.mkdir(parents=True, exist_ok=True)
        args.save.write_text(json.dumps(run, indent=2) + "\n", encoding="utf-8")
        print(f"Saved the grades to {args.save}")


if __name__ == "__main__":
    main()
