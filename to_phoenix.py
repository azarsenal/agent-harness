"""Put saved eval results into Phoenix, with their scores as annotations (evals episode 11).
Free: it reads files on disk and never calls a model. Phoenix must be running (README step 34).

  python to_phoenix.py --run evals/runs/haiku-5-5-episode-10.json --grades evals/grades/run-haiku-5-5-episode-10.json
  python to_phoenix.py --labels evals/labels.json --grades evals/grades/rubric-v1-haiku-5-5.json"""

import argparse
import json
from pathlib import Path

import eval as evals  # eval.py: the rule checks
import harness
import tracing
from label import match


def note(step, name, kind, label, why):
    """One annotation on a span, in the shape Phoenix's client sends."""
    score = 1.0 if label in ("pass", "agree") else 0.0
    return {"name": name, "annotator_kind": kind, "span_id": format(step.get_span_context().span_id, "016x"),
            "result": {"label": label, "score": score, "explanation": why}}


def send_run(run, cases, grades=None):
    """One trace per ticket in a saved eval run. Returns the annotations: the rule check, and the grader."""
    names = [name for _, name, _ in harness.SEED_ACCOUNTS]
    by_id = {c["ticket"]["ticket_id"]: c for c in cases}
    notes = []
    for result in run["cases"]:
        case = by_id.get(result["ticket_id"])
        if case is None:  # a ticket that's no longer in cases.json
            continue
        ok, what = evals.grade(case["expect"], result["body"], result["error"], names)
        with tracing.span(f"ticket {result['ticket_id']}", "chain", case["ticket"]) as step:
            step.set_output(result["body"] or f"Error: {result['error']}")
            for key in ("input_tokens", "output_tokens", "cost_usd", "seconds"):
                step.set_attribute(f"eval.{key}", result[key])
            step.set_attribute("eval.group", case.get("group", "other"))
            if not ok:
                tracing.failed(step, what)
        notes.append(note(step, "rules", "CODE", "pass" if ok else "fail", what))
        grade = (grades or {}).get(result["ticket_id"])
        if grade and grade["verdict"] in ("pass", "fail"):
            notes.append(note(step, "grader", "LLM", grade["verdict"], grade["reason"]))
    return notes


def send_labels(replies, labels, tickets, grades):
    """One trace per labeled reply. Returns the annotations: your label, the grader, and whether they agree."""
    pairs, no_label, no_reply = match(replies, labels)
    notes = []
    for reply, mine in pairs:
        with tracing.span(f"reply {reply['reply_id']}", "chain", tickets[reply["ticket_id"]]) as step:
            step.set_output(reply["body"])
            step.set_attribute("eval.source", reply.get("source", ""))
            step.set_attribute("eval.set", mine["set"])
        notes.append(note(step, "human label", "HUMAN", mine["label"], mine["reason"]))
        grade = grades.get(reply["reply_id"])
        if grade and grade["verdict"] in ("pass", "fail"):  # a grader error is neither
            notes.append(note(step, "grader", "LLM", grade["verdict"], grade["reason"]))
            same = grade["verdict"] == mine["label"]
            notes.append(note(step, "agreement", "CODE", "agree" if same else "disagree",
                              f"you: {mine['label']}, grader: {grade['verdict']}"))
    return notes, no_label, no_reply


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--run", type=Path, metavar="FILE", help="A saved eval run (evals/runs/...)")
    what.add_argument("--labels", type=Path, metavar="FILE", help="Your labels (evals/labels.json)")
    parser.add_argument("--grades", type=Path, metavar="FILE", help="grade.py's saved grades for the same replies")
    parser.add_argument("--replies", type=Path, default=Path("evals/replies.json"))
    parser.add_argument("--cases", type=Path, default=Path("evals/cases.json"))
    args = parser.parse_args()
    read = lambda path: json.loads(path.read_text(encoding="utf-8"))
    cases = read(args.cases)
    grades = read(args.grades)["grades"] if args.grades else {}
    if args.run:
        run = read(args.run)
        project = run["name"]
    else:
        project = "labeled-replies"
    tracing.start(project)
    if tracing._tracer is None:
        print("Nothing was sent.")
        raise SystemExit(1)
    if args.run:
        notes = send_run(run, cases, grades)
    else:
        tickets = {c["ticket"]["ticket_id"]: c["ticket"] for c in cases}
        notes, no_label, no_reply = send_labels(read(args.replies), read(args.labels), tickets, grades)
        if no_label:
            print(f"{len(no_label)} replies have no label, so they were skipped: {', '.join(no_label)}")
    traces = sum(1 for n in notes if n["name"] in ("rules", "human label"))  # one of these per trace
    from phoenix.client import Client
    Client(base_url=f"http://localhost:{tracing.PORT}").spans.log_span_annotations(span_annotations=notes,
                                                                                    sync=True)
    print(f"Sent {traces} traces and {len(notes)} annotations to the Phoenix project {project}")
    print(f"Open http://localhost:{tracing.PORT} and click {project}.")


if __name__ == "__main__":
    main()
