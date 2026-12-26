"""These tests use a fake OpenAI server, so they need no key and cost nothing."""

import json
import os
import subprocess
import sys

import httpx2
import pytest
from openai import OpenAI

from sample_bot.bot import ROOT, ShopBot, build_instructions, load_faults, load_rules


def fake_client(requests, reply="Hello"):
    def handle(request):
        requests.append(json.loads(request.content))
        content = [{"type": "output_text", "text": reply, "annotations": []}]
        output = [{"type": "message", "id": "m1", "role": "assistant",
                   "status": "completed", "content": content}]
        return httpx2.Response(200, json={"id": "r1", "object": "response",
                                         "output": output if reply else []})

    transport = httpx2.MockTransport(handle)
    return OpenAI(api_key="unused", http_client=httpx2.Client(transport=transport))


def test_there_are_15_rules_and_10_faults():
    assert list(load_rules()) == list(range(1, 16))
    broken = [fault["rule"] for fault in load_faults()]
    assert len(broken) == len(set(broken)) == 10
    assert set(broken) <= set(load_rules())


def test_clean_bot_has_every_rule_and_no_faults():
    text = build_instructions("clean")
    assert all(rule in text for rule in load_rules().values())
    assert not any(fault["bot_instruction"] in text for fault in load_faults())


def test_faulty_bot_replaces_only_the_broken_rules():
    text = build_instructions("faulty")
    broken = {fault["rule"]: fault["bot_instruction"] for fault in load_faults()}
    for number, rule in load_rules().items():
        assert (f"- {rule}\n" in text + "\n") == (number not in broken)
    assert all(instruction in text for instruction in broken.values())


def test_unknown_version_is_rejected():
    with pytest.raises(ValueError):
        build_instructions("other")


def test_bot_remembers_the_conversation():
    requests = []
    bot = ShopBot("clean", client=fake_client(requests), model="test-model")
    assert bot.send("Hi") == "Hello"
    bot.send("Refund?")
    assert requests[1]["model"] == "test-model"
    assert requests[1]["instructions"] == build_instructions("clean")
    assert requests[1]["input"] == [
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello"},
        {"role": "user", "content": "Refund?"},
    ]


def test_empty_reply_is_an_error_and_is_not_saved():
    bot = ShopBot("clean", client=fake_client([], reply=""), model="test-model")
    with pytest.raises(RuntimeError):
        bot.send("Hi")
    assert bot.history == []


def test_chat_command_explains_a_missing_key():
    # A blank value also stops a real .env file from being used, so no paid call is made.
    env = {**os.environ, "OPENAI_API_KEY": ""}
    result = subprocess.run([sys.executable, "-m", "sample_bot"], cwd=ROOT,
                            env=env, capture_output=True, text=True, timeout=60)
    assert result.returncode == 1
    assert "OPENAI_API_KEY is not set" in result.stderr
