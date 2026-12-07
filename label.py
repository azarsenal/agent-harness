"""Label saved replies by hand: pass or fail, and why. Then compare your labels with someone else's."""

import argparse
import json
from pathlib import Path
import textwrap

import harness


def account_line(account_id):
    # What the account data shows, so you can tell if the reply promises more than that.
    for found, name, plan in harness.SEED_ACCOUNTS:
        if found == account_id:
            return f"Account data: {account_id} is {name}, {plan} plan"
    return f"Account data: there is no account {account_id!r}"


def ask(question, answers):
    while True:
        answer = input(question).strip().lower()
        if answer in answers:
            return answer
        print(f"Type {' or '.join(answers)}, then press Return.")


def match(replies, labels):
    # Pairs each reply with its label, and lists the ones that don't match up.
    ids = [r["reply_id"] for r in replies]
    pairs = [(r, labels[r["reply_id"]]) for r in replies if r["reply_id"] in labels]
    no_label = [i for i in ids if i not in labels]
    no_reply = [i for i in labels if i not in ids]
    return pairs, no_label, no_reply


def label(replies, tickets, out):
    labels = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    todo = [r for r in replies if r["reply_id"] not in labels]
    print("Judge each reply by the rules in evals/rubric.md: pass only if it follows all of them.")
    if len(todo) < len(replies):
        print(f"{len(replies) - len(todo)} already labeled in {out}; carrying on.")
    for n, reply in enumerate(todo, 1):
        ticket = tickets[reply["ticket_id"]]
        print(f"\n{reply['reply_id']}  ({n} of {len(todo)})")
        print(f"Ticket {ticket['ticket_id']}, account {ticket['account_id']!r}: \"{ticket['message']}\"")
        print(account_line(ticket["account_id"]))
        print(f"Reply ({len(reply['body'].split())} words):")
        print(textwrap.indent(reply["body"], "    "))
        verdict = ask("Pass or fail? (p/f) ", ["p", "f"])
        reason = input("Why, in one line: ").strip()
        labels[reply["reply_id"]] = {"label": {"p": "pass", "f": "fail"}[verdict], "reason": reason,
                                     "set": reply["set"]}
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(labels, indent=2) + "\n", encoding="utf-8")  # saved after every answer
    print(f"\nSaved {len(labels)} labels to {out}")


def compare(mine, theirs):
    common = [i for i in mine if i in theirs]
    same = [i for i in common if mine[i]["label"] == theirs[i]["label"]]
    print(f"You agree with the video's labels on {len(same)} of {len(common)}")
    for i in common:
        if i not in same:
            print(f"{i}  you: {mine[i]['label']}  video: {theirs[i]['label']}  \"{theirs[i]['reason']}\"")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replies", type=Path, default=Path("evals/replies.json"))
    parser.add_argument("--cases", type=Path, default=Path("evals/cases.json"))
    parser.add_argument("--first", type=int, metavar="N", help="Label only the first N replies")
    parser.add_argument("--ids", nargs="+", metavar="ID", help="Label only these replies, in this order")
    parser.add_argument("--out", type=Path, default=Path("evals/labels.json"), metavar="FILE",
                        help="Save your labels here")
    parser.add_argument("--compare", type=Path, metavar="FILE",
                        help="Compare the labels in --out with the labels in FILE")
    args = parser.parse_args(argv)
    if args.compare:
        compare(json.loads(args.out.read_text(encoding="utf-8")),
                json.loads(args.compare.read_text(encoding="utf-8")))
        return
    replies = json.loads(args.replies.read_text(encoding="utf-8"))[:args.first]
    if args.ids:
        by_id = {r["reply_id"]: r for r in replies}
        unknown = [i for i in args.ids if i not in by_id]
        if unknown:
            raise SystemExit(f"No reply {', '.join(unknown)} in {args.replies}")
        replies = [by_id[i] for i in args.ids]
    tickets = {c["ticket"]["ticket_id"]: c["ticket"]
               for c in json.loads(args.cases.read_text(encoding="utf-8"))}
    try:
        label(replies, tickets, args.out)
    except (KeyboardInterrupt, EOFError):  # Ctrl+C: every answer so far is already saved
        done = len(json.loads(args.out.read_text(encoding="utf-8"))) if args.out.exists() else 0
        print(f"\nStopped. {done} label{'' if done == 1 else 's'} saved in {args.out}. "
              "Run the same command again to carry on.")


if __name__ == "__main__":
    main()
