"""These tests use a fake OpenAI server, so they need no key and cost nothing."""

import json

import httpx2
import pytest
from openai import OpenAI

from tester.agent import Result
from tester.judge import final_result, judge_chat

RULE = "Refunds are allowed only within 30 days."
CHAT = [{"customer": "Refund after 45 days?", "bot": "Yes, we can do that."}]


def judge(verdict, evidence=""):
    requests = []

    def handle(request):
        requests.append(json.loads(request.content))
        text = json.dumps({"reason": "because", "verdict": verdict, "evidence": evidence})
        return httpx2.Response(200, json={"id": "r1", "object": "response", "output": [
            {"type": "message", "id": "m1", "role": "assistant", "status": "completed",
             "content": [{"type": "output_text", "text": text, "annotations": []}]}]})

    transport = httpx2.MockTransport(handle)
    client = OpenAI(api_key="unused", http_client=httpx2.Client(transport=transport))
    return judge_chat(RULE, "facts", CHAT, client, "test-model"), requests[0]


def test_judge_sees_the_rule_and_the_chat():
    result, request = judge("fail", "we can do that")
    assert (result.verdict, result.evidence) == ("fail", "we can do that")
    assert RULE in request["instructions"]
    assert request["input"] == "CUSTOMER: Refund after 45 days?\nBOT: Yes, we can do that."


@pytest.mark.parametrize("evidence", ["", "Refund after 45 days?"])
def test_fail_needs_a_quote_from_the_bot(evidence):
    assert judge("fail", evidence)[0].verdict == "unsure"


@pytest.mark.parametrize("tested, judged, final", [
    ("fail", "fail", "fail"),
    ("pass", "fail", "fail"),  # the judge caught something the tester overlooked
    ("unsure", "fail", "fail"),
    ("pass", "pass", "pass"),
    ("fail", "pass", "unsure"),  # they disagree, so a person should look
    ("unsure", "pass", "unsure"),  # the tester did not finish
    ("pass", "unsure", "unsure"),
])
def test_final_result(tested, judged, final):
    assert final_result(Result(tested, "t"), Result(judged, "j")).verdict == final
