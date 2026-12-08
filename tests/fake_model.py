"""A pretend Claude for tests: asks for the ticket's account, then writes a reply. No network."""

import json
import re

from anthropic.types.beta import BetaMessage


def message(stop, content, model="claude-opus-5-5", tokens=(100, 20)):
    return BetaMessage.model_validate({
        "id": "msg_test", "type": "message", "role": "assistant", "model": model,
        "stop_reason": stop, "stop_sequence": None, "content": content,
        "usage": {"input_tokens": tokens[0], "output_tokens": tokens[1]}})


class FakeClient:
    """Use as: mock.patch("harness.anthropic.Anthropic", lambda *a, **k: FakeClient(...))."""

    def __init__(self, reply="Hi {name}, thanks for writing in.", refuse=False, shorter=None, ask=None):
        self.reply, self.refuse, self.shorter, self.calls = reply, refuse, shorter, []
        self.ask = ask  # ask for this account instead of the ticket's
        self.name = "there"
        self.beta = self
        self.messages = self

    def create(self, **request):
        self.calls.append(request)
        if self.refuse:
            return message("refusal", [])
        last = request["messages"][-1]["content"]
        if isinstance(last, str) and last.startswith("Shorten"):  # the harness asks for a shorter reply
            return message("end_turn", [{"type": "text", "text": self.shorter.format(name=self.name)}])
        if isinstance(last, str):
            account = self.ask or re.search(r"from account (.+?):\n", last).group(1).strip()  # like the real models
            return message("tool_use", [{"type": "tool_use", "id": "tu1", "name": "lookup_account",
                                         "input": {"account_id": account}}])
        try:
            name = json.loads(last[0]["content"]).get("name", "there")
        except ValueError:  # the harness refused the lookup
            name = "there"
        self.name = name
        return message("end_turn", [{"type": "text", "text": self.reply.format(name=name)}])
