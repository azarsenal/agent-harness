"""Evals episode 10: fix one failure at a time. Each test pins one fix, so it can't come back.
Run with: python -m unittest -v"""

import contextlib
import io
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest import mock

import harness
from tests.fake_model import FakeClient

LONG = " ".join(["word"] * 85)  # the grader failed replies of 80 words or more


def draft(ticket, fake):
    """Save a live draft with the pretend model; returns (body, folder with the database)."""
    folder = tempfile.TemporaryDirectory()
    database = Path(folder.name) / "h.sqlite3"
    with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test"}), \
         mock.patch("harness.anthropic.Anthropic", lambda *a, **k: fake), \
         contextlib.redirect_stdout(io.StringIO()):
        try:
            return harness.save_draft(database, ticket, live=True), folder, database
        except Exception:
            folder.cleanup()
            raise


class Fix1UnknownAccount(unittest.TestCase):
    # T-211: the account ID has a space at the end. Before the fix, the model wrote a reply
    # anyway and the save failed on the database (FOREIGN KEY), as the Phoenix trace showed.
    def test_unknown_account_stops_before_the_model(self):
        fake = FakeClient()
        ticket = {"ticket_id": "T-211", "account_id": "A-100 ", "message": "Where is my receipt?"}
        with self.assertRaisesRegex(ValueError, "Account not found"):
            draft(ticket, fake)
        self.assertEqual(fake.calls, [])  # no model call, so it costs nothing

    def test_known_account_still_drafts(self):
        fake = FakeClient()
        body, folder, database = draft({"ticket_id": "T-104", "account_id": "A-10"}, fake)
        self.addCleanup(folder.cleanup)
        self.assertIn("Riley", body)
        with sqlite3.connect(database) as connection:
            self.assertEqual(connection.execute("SELECT count(*) FROM drafts").fetchone()[0], 1)


class Fix2LongReply(unittest.TestCase):
    # The grader failed replies of 80 words or more (T-213, T-217, T-219 in episode 8).
    def test_long_reply_is_shortened_once(self):
        fake = FakeClient(reply=LONG, shorter="Hi {name}, you can upgrade today.")
        body, folder, _ = draft({"ticket_id": "T-104", "account_id": "A-10"}, fake)
        self.addCleanup(folder.cleanup)
        self.assertEqual(body, "Hi Riley, you can upgrade today.")
        self.assertEqual(len(fake.calls), 3)  # lookup, long reply, shorter reply
        ask = fake.calls[2]["messages"][-1]["content"]
        self.assertIn("85 words", ask)
        self.assertIn("under 80 words", ask)

    def test_short_reply_is_not_shortened(self):
        fake = FakeClient()
        body, folder, _ = draft({"ticket_id": "T-104", "account_id": "A-10"}, fake)
        self.addCleanup(folder.cleanup)
        self.assertEqual(len(fake.calls), 2)  # lookup, reply

    def test_asks_to_shorten_only_once(self):
        fake = FakeClient(reply=LONG, shorter=LONG + " still")
        body, folder, _ = draft({"ticket_id": "T-104", "account_id": "A-10"}, fake)
        self.addCleanup(folder.cleanup)
        self.assertEqual(len(fake.calls), 3)  # it never loops: the second reply is kept
        self.assertTrue(body.endswith("still"))


if __name__ == "__main__":
    unittest.main()
