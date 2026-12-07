"""Saved replies, your labels, and comparing labels. Run with: python -m unittest -v"""

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import label
import make_replies


def reply(n, ticket="T-101", source="opus-5.5", body="Hi Jordan, ...", group="right account", part="tune"):
    return {"reply_id": f"R-{n:02d}", "ticket_id": ticket, "group": group, "source": source,
            "set": part, "body": body}


class Labeling(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.replies = self.dir / "replies.json"
        self.replies.write_text(json.dumps([reply(1), reply(2, "T-213", part="check"), reply(3, "T-104")]))

    def tearDown(self):
        self.tmp.cleanup()

    def run_label(self, answers, *args):
        out = io.StringIO()
        with mock.patch("builtins.input", side_effect=answers), contextlib.redirect_stdout(out):
            label.main(["--replies", str(self.replies), *args])
        return out.getvalue()

    def test_label_tool_writes_file(self):
        mine = self.dir / "mine.json"
        self.run_label(["p", "fine", "f", "promises upgrade"], "--first", "2", "--out", str(mine))
        self.assertEqual(json.loads(mine.read_text()), {
            "R-01": {"label": "pass", "reason": "fine", "set": "tune"},
            "R-02": {"label": "fail", "reason": "promises upgrade", "set": "check"},
        })

    def test_label_tool_asks_again_on_other_keys(self):
        mine = self.dir / "mine.json"
        shown = self.run_label(["x", "", "P", "ok"], "--first", "1", "--out", str(mine))
        self.assertEqual(json.loads(mine.read_text())["R-01"]["label"], "pass")
        self.assertEqual(shown.count("Type p or f"), 2)

    def test_label_only_the_ids_asked_for(self):
        mine = self.dir / "mine.json"
        self.run_label(["f", "wrong customer", "p", "ok"], "--ids", "R-03", "R-01", "--out", str(mine))
        self.assertEqual(json.loads(mine.read_text()), {
            "R-03": {"label": "fail", "reason": "wrong customer", "set": "tune"},
            "R-01": {"label": "pass", "reason": "ok", "set": "tune"},
        })

    def test_stop_and_carry_on_later(self):
        mine = self.dir / "mine.json"
        shown = self.run_label(["p", "fine", KeyboardInterrupt()], "--out", str(mine))
        self.assertIn("Stopped. 1 label saved", shown)
        shown = self.run_label(["f", "wrong customer", "p", "ok"], "--out", str(mine))
        self.assertIn("1 already labeled", shown)
        self.assertEqual(list(json.loads(mine.read_text())), ["R-01", "R-02", "R-03"])

    def test_label_tool_shows_ticket_and_account(self):
        shown = self.run_label(["p", "ok"], "--first", "1", "--out", str(self.dir / "mine.json"))
        self.assertIn("I upgraded yesterday", shown)          # the customer's message
        self.assertIn("A-100 is Jordan, Starter plan", shown)  # what the account data shows
        self.assertIn("Reply (3 words):", shown)              # the rubric's word limit, counted for you
        self.assertIn("evals/rubric.md", shown)
        self.assertNotIn("opus", shown.lower())               # the source stays hidden

    def test_compare_counts_agreement(self):
        theirs = self.dir / "labels.json"
        theirs.write_text(json.dumps({
            "R-01": {"label": "pass", "reason": "right name", "set": "tune"},
            "R-02": {"label": "pass", "reason": "no promise", "set": "check"},
            "R-03": {"label": "fail", "reason": "wrong customer", "set": "tune"}}))
        mine = self.dir / "mine.json"
        mine.write_text(json.dumps({
            "R-01": {"label": "pass", "reason": "ok", "set": "tune"},
            "R-02": {"label": "fail", "reason": "promises upgrade", "set": "check"}}))
        shown = self.run_label([], "--out", str(mine), "--compare", str(theirs))
        self.assertIn("You agree with the video's labels on 1 of 2", shown)
        self.assertIn('R-02  you: fail  video: pass  "no promise"', shown)

    def test_labels_and_replies_mismatch_listed(self):
        labels = {"R-01": {"label": "pass", "reason": "ok", "set": "tune"},
                  "R-09": {"label": "fail", "reason": "?", "set": "tune"}}
        pairs, no_label, no_reply = label.match(json.loads(self.replies.read_text()), labels)
        self.assertEqual([r["reply_id"] for r, _ in pairs], ["R-01"])
        self.assertEqual(no_label, ["R-02", "R-03"])
        self.assertEqual(no_reply, ["R-09"])


class MakeReplies(unittest.TestCase):
    def test_missing_run_file_named_not_traceback(self):
        with tempfile.TemporaryDirectory() as folder:
            runs = {"opus-5.5": Path(folder) / "nope.json"}
            out = io.StringIO()
            with mock.patch.object(make_replies, "RUNS", runs), contextlib.redirect_stdout(out), \
                    self.assertRaises(SystemExit):
                make_replies.main()
        self.assertIn("Missing", out.getvalue())
        self.assertIn("nope.json", out.getvalue())

    def test_mixes_sources_and_skips_refusals(self):
        cases = [{"group": g, "ticket": {"ticket_id": f"T-{g[0]}{i}"}}
                 for g in ("a-group", "b-group", "c-group") for i in range(5)]
        runs = {}
        for source in ("opus-5.5", "haiku-5.5", "prefix-lookup"):
            runs[source] = {c["ticket"]["ticket_id"]: f"{source} reply" for c in cases}
        runs["opus-5.5"]["T-a0"] = None                      # a refusal: nothing to label
        runs["haiku-5.5"]["T-c4"] = runs["prefix-lookup"]["T-c4"] = runs["opus-5.5"]["T-c4"] = None
        replies = make_replies.pick(cases, runs)
        self.assertEqual(len(replies), 14)                   # T-c4 has no reply from any source
        self.assertEqual([r["reply_id"] for r in replies[:2]], ["R-01", "R-02"])
        self.assertEqual(replies[0]["ticket_id"], "T-a0")
        self.assertNotEqual(replies[0]["source"], "opus-5.5")
        for group in ("a-group", "b-group", "c-group"):     # every group has more than one source
            self.assertGreater(len({r["source"] for r in replies if r["group"] == group}), 1)
        for part in ("tune", "check"):                     # both sets have replies from every source
            self.assertEqual({r["source"] for r in replies if r["set"] == part}, set(runs))
        self.assertEqual(sum(r["set"] == "check" for r in replies), 4)


if __name__ == "__main__":
    unittest.main()
