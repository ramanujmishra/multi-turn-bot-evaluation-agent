# Multi-Turn Bot Evaluation Agent

Finds out whether a chatbot breaks its rules.

1. You write the rules in plain English (`rules.md`).
2. An AI agent chats with the bot like a real customer and checks its answers.
3. You get a report with proof for every failure.

It currently tests a made-up shop bot that is included here.

## Set up (PowerShell, from this folder)

    py -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    Copy-Item .env.example .env
    notepad .env

Put your OpenAI key after `OPENAI_API_KEY=` and save. Copy the file only once, or you will replace your key.
Git ignores `.env`. Never share it or put a key in `.env.example`.
If `OPENAI_API_KEY` is also set on your computer, that value is used instead.

## Run it

    .venv\Scripts\python -m tester

This tests every rule on the faulty bot, saves a web page in `reports/`, and prints a score.

- `--version clean` tests the bot without planted faults
- `--rule 1` tests only one rule
- `--max-calls 100` changes the limit on paid OpenAI calls (default 500, not counting automatic retries)

The default model is `gpt-6-luna`. Set `OPENAI_MODEL` in `.env` to use another one.

| Result | Meaning |
|---|---|
| FAIL | The bot broke the rule. The report quotes its words. |
| No fault found | This test found no problem. That does not prove there is none. |
| Needs a person | The result is not clear, so someone should read the chat. |
| Not finished | The call limit was reached or an error happened. |

## Files for checking the tool itself

You do not need these to use it.

- `sample_bot/`: the made-up bot. Chat with it using `.venv\Scripts\python -m sample_bot --version faulty`
- `shop_facts.md`: products and test orders that the agent and judge may use
- `answer_key/`: the planted faults, used only for the score after testing. The agent never sees them.
- `tests/`: free tests. Run `.venv\Scripts\python -m pytest -q`
