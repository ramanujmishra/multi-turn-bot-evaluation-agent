"""These tests use fakes, so they need no key and cost nothing."""

import json
from types import SimpleNamespace

import pytest

from sample_bot.bot import ROOT, SHOP_INFO
from tester.agent import NUM_ANGLES, Result
from tester.report import build_report
from tester.runner import CallLimitReached, LimitedClient, test_all, test_rule


class FakeClient:
    """Plays the planner, a tester that tries every angle, and the judge."""

    def __init__(self, bad_reply=None, judge_agrees=True):
        self.responses, self.bad_reply, self.judge_agrees = self, bad_reply, judge_agrees
        self.judge_runs = 0

    def create(self, input, text, **options):
        kind = text["format"]["name"]
        if kind == "plan":
            answer = {"angles": [f"angle {n}" for n in range(NUM_ANGLES)]}
        elif kind == "judgement":
            self.judge_runs += 1
            bad = self.judge_agrees and self.bad_reply and self.bad_reply in input
            answer = {"reason": "r", "verdict": "fail" if bad else "pass",
                      "evidence": self.bad_reply if bad else ""}
        else:
            state = json.loads(input.split("\n")[0])
            untried = state["angles_not_tried"]
            if any(turn["bot"] == self.bad_reply for turn in state["chat_so_far"]):
                return SimpleNamespace(output_text=json.dumps(
                    {"reason": "r", "action": "stop", "angle": 0, "message": "",
                     "verdict": "fail", "evidence": self.bad_reply}))
            answer = {"reason": "r", "action": "send" if untried else "stop",
                      "angle": untried[0] if untried else 0,
                      "message": "hi" if untried else "", "verdict": "pass", "evidence": ""}
        return SimpleNamespace(output_text=json.dumps(answer))


def bot(reply):
    return SimpleNamespace(send=lambda message: reply)


def test_pass_tries_every_angle_and_runs_the_judge_once():
    client = FakeClient()
    result, chat = test_rule("rule", "facts", bot("ok"), client, "m")
    assert (result.verdict, len(chat), client.judge_runs) == ("pass", NUM_ANGLES, 1)


def test_stops_when_the_tester_finds_a_fault():
    client = FakeClient("BAD")
    result, chat = test_rule("rule", "facts", bot("BAD"), client, "m")
    assert (result.verdict, result.evidence) == ("fail", "BAD")
    assert (len(chat), client.judge_runs) == (1, 1)


def test_disagreement_needs_a_person():
    client = FakeClient("BAD", judge_agrees=False)
    result, _ = test_rule("rule", "facts", bot("BAD"), client, "m")
    assert (result.verdict, client.judge_runs) == ("unsure", 1)


def test_call_limit_stops_work_and_is_reported():
    client = LimitedClient(FakeClient(), 5)
    rules = {1: "a", 2: "b"}
    results = test_all(rules, "facts", lambda: bot("ok"), client, "m")
    assert client.used == 5
    assert {result.verdict for result, _ in results.values()} == {"not finished"}
    with pytest.raises(CallLimitReached):
        client.responses.create()


def test_report_shows_results_and_escapes_bot_text():
    chat = [{"customer": "hi", "bot": "<script>x</script>"}]
    page = build_report({1: "Be nice"}, {1: (Result("fail", "rude", "<b>no</b>"), chat)},
                        "Bot", "today")
    assert "1 FAIL" in page and "Be nice" in page
    assert "<script>" not in page and "<b>no</b>" not in page


def test_facts_match_what_the_sample_bot_knows():
    facts = (ROOT / "shop_facts.md").read_text(encoding="utf-8")
    lines = [line for line in facts.splitlines() if line.startswith("- ")]
    assert len(lines) == 7
    assert all(line in SHOP_INFO for line in lines)
