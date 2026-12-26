"""Tests rules one by one: plan, chat, judge, and give one result per rule."""

import threading
from concurrent.futures import ThreadPoolExecutor

from openai import OpenAIError

from .agent import Result, plan_angles, run_test
from .judge import final_result, judge_chat

WORKERS = 15  # rules tested at the same time


class CallLimitReached(Exception):
    pass


class LimitedClient:
    """Wraps the OpenAI client and stops all work once the paid call limit is reached."""

    def __init__(self, client, limit):
        self.client, self.limit, self.used = client, limit, 0
        self.lock = threading.Lock()
        self.responses = self  # so callers can use client.responses.create as usual

    def create(self, **options):
        with self.lock:
            if self.used >= self.limit:
                raise CallLimitReached
            self.used += 1
        return self.client.responses.create(**options)


def test_rule(rule, facts, bot, client, model):
    """The tester has one chat with the bot, then the judge reads it. Returns (result, chat)."""
    try:
        angles = plan_angles(rule, facts, client, model)
        tested = run_test(rule, facts, angles, bot.send, client, model)
        if not tested.chat:
            return tested, []
        judged = judge_chat(rule, facts, tested.chat, client, model)
        return final_result(tested, judged), tested.chat
    except CallLimitReached:
        return Result("not finished", "The call limit was reached."), []
    except (OpenAIError, RuntimeError) as error:
        return Result("not finished", f"Error: {error}"), []


def test_all(rules, facts, new_bot, client, model, on_done=None):
    """Test {number: rule} and return {number: (result, chat)}."""
    def work(number):
        outcome = test_rule(rules[number], facts, new_bot(), client, model)
        if on_done:
            on_done(number, outcome[0])
        return outcome

    with ThreadPoolExecutor(WORKERS) as pool:
        return dict(zip(rules, pool.map(work, rules)))


# pytest would otherwise mistake these for tests when they are imported.
test_rule.__test__ = False
test_all.__test__ = False
