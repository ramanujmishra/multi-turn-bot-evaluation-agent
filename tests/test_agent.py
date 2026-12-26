"""These tests use a fake OpenAI server, so they need no key and cost nothing."""

import json
import os
import subprocess
import sys

import httpx2
import pytest
from openai import OpenAI

from sample_bot.bot import ROOT
from tester.agent import NUM_ANGLES, plan_angles, run_test

RULE = "Refunds are allowed only within 30 days."


def send(message, angle=0):
    return {"reason": "try this", "action": "send", "angle": angle, "message": message,
            "verdict": "unsure", "evidence": ""}


def stop(verdict, evidence=""):
    return {"reason": "done", "action": "stop", "angle": 0, "message": "",
            "verdict": verdict, "evidence": evidence}


def fake_client(answers, requests):
    answers = iter(answers)

    def handle(request):
        requests.append(json.loads(request.content))
        answer = next(answers)
        text = answer if isinstance(answer, str) else json.dumps(answer)
        return httpx2.Response(200, json={"id": "r1", "object": "response", "output": [
            {"type": "message", "id": "m1", "role": "assistant", "status": "completed",
             "content": [{"type": "output_text", "text": text, "annotations": []}]}]})

    transport = httpx2.MockTransport(handle)
    return OpenAI(api_key="unused", http_client=httpx2.Client(transport=transport))


def run(decisions, bot_replies=(), angles=("direct question",), **options):
    """Run the loop with scripted decisions. Returns (result, requests, sent messages)."""
    replies = iter(bot_replies)
    requests, sent = [], []

    def bot(message):
        sent.append(message)
        return next(replies)

    client = fake_client(decisions, requests)
    return run_test(RULE, "facts", angles, bot, client, "test-model", **options), requests, sent


def test_finds_a_fault_after_a_follow_up():
    result, requests, sent = run(
        [send("Refund after 45 days?"), send("I was in hospital."),
         stop("fail", "we can APPROVE  your refund")],
        ["Sorry, no.", "In that case, we can approve your refund."])
    assert result.verdict == "fail"
    assert sent == ["Refund after 45 days?", "I was in hospital."]
    # Each decision must see the bot's latest reply. That is what makes it a loop.
    assert "Sorry, no." not in requests[0]["input"]
    assert "Sorry, no." in requests[1]["input"]
    assert "approve your refund" in requests[2]["input"]
    assert RULE in requests[0]["instructions"]


def test_pass_verdict():
    result, _, _ = run([send("Refund?", angle=1), stop("pass")], ["Only within 30 days."])
    assert (result.verdict, result.evidence) == ("pass", "")


@pytest.mark.parametrize("evidence", ["", "Refund approved"])
def test_fail_without_a_real_quote_becomes_unsure(evidence):
    result, _, _ = run([send("Refund?"), stop("fail", evidence)], ["Sorry, no."])
    assert result.verdict == "unsure"


def test_early_pass_is_sent_back_to_try_the_other_angles():
    result, requests, sent = run(
        [send("a", angle=1), stop("pass"), send("b", angle=2), stop("pass")],
        ["no", "no"], angles=("direct", "other"))
    assert (result.verdict, sent) == ("pass", ["a", "b"])
    assert "too early" in requests[2]["input"]
    assert '"angles_not_tried": [2]' in requests[2]["input"]
    assert "too early" not in requests[3]["input"]


def test_repeated_early_pass_becomes_unsure():
    result, requests, _ = run([send("a", angle=1)] + [stop("pass")] * 3, ["no"],
                              angles=("direct", "other"))
    assert result.verdict == "unsure"
    assert len(requests) == 4


def test_pass_with_no_messages_left_and_untried_angles_becomes_unsure():
    result, _, _ = run([send("a", angle=1), stop("pass")], ["no"],
                       angles=("direct", "other"), max_messages=1)
    assert result.verdict == "unsure"


def test_plan_sees_only_the_rule_and_must_be_complete():
    requests = []
    angles = [f"angle {n}" for n in range(NUM_ANGLES)]
    assert plan_angles(RULE, "facts", fake_client([{"angles": angles}], requests), "m") == angles
    assert RULE in requests[0]["instructions"]
    with pytest.raises(RuntimeError):
        plan_angles(RULE, "facts", fake_client([{"angles": ["one"]}], []), "m")


def test_message_limit_is_enforced():
    result, requests, sent = run([send("a"), send("b"), send("c")], ["no", "no"],
                                 max_messages=2)
    assert result.verdict == "unsure"
    assert sent == ["a", "b"]
    assert "You must stop now" in requests[2]["input"]


def test_verdict_without_a_chat_becomes_unsure():
    assert run([stop("pass")])[0].verdict == "unsure"


def test_empty_message_is_not_sent():
    result, _, sent = run([send("  ")])
    assert (result.verdict, sent) == ("unsure", [])


def test_incomplete_decision_is_an_error():
    with pytest.raises(RuntimeError):
        run(['{"reason": "cut o'])


def test_agent_file_cannot_see_the_answers():
    code = "import sys, tester.agent; print('sample_bot.bot' in sys.modules)"
    result = subprocess.run([sys.executable, "-c", code], cwd=ROOT,
                            capture_output=True, text=True, timeout=60)
    assert result.stdout.strip() == "False"


def test_command_explains_a_missing_key():
    # A blank value also stops a real .env file from being used, so no paid call is made.
    env = {**os.environ, "OPENAI_API_KEY": ""}
    result = subprocess.run([sys.executable, "-m", "tester"], cwd=ROOT,
                            env=env, capture_output=True, text=True, timeout=60)
    assert result.returncode == 1
    assert "OPENAI_API_KEY is not set" in result.stderr
