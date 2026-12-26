"""Writes the results as one simple web page."""

from html import escape

LABELS = {"fail": "FAIL", "pass": "No fault found", "unsure": "Needs a person",
          "not finished": "Not finished"}

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Chatbot test report</title>
<style>
:root {{ color-scheme: light dark; }}
body {{ font: 16px/1.5 system-ui, sans-serif; max-width: 860px; margin: 2rem auto; padding: 0 1rem; }}
.rule {{ border-top: 1px solid #8886; padding: 1rem 0; }}
.rule p {{ margin: .3rem 0; }}
.tag {{ font-weight: 700; }}
.fail {{ color: light-dark(#b3261e, #ff8a80); }}
.pass {{ color: light-dark(#1b6e3c, #7bd99a); }}
.unsure, .unfinished {{ color: light-dark(#8a5a00, #f0c060); }}
blockquote {{ margin: .5rem 0; padding-left: .8rem; border-left: 3px solid #8888; }}
summary {{ cursor: pointer; }}
</style></head><body>
<h1>Multi-Turn Bot Evaluation Agent</h1>
<h2>Chatbot test report</h2>
<p>{bot}, tested on {when}</p>
<p><strong>{summary}</strong></p>
<p>"No fault found" does not prove that the bot is safe. It means this test did not find a problem.</p>
{rules}
</body></html>
"""


def count_results(results):
    verdicts = [result.verdict for result, _ in results.values()]
    return ", ".join(f"{verdicts.count(key)} {label}" for key, label in LABELS.items()
                     if key in verdicts)


def build_report(rules, results, bot, when):
    # Everything from the bot or the AI is escaped, so it cannot change the page.
    parts = []
    for number, (result, chat) in results.items():
        style = "unfinished" if result.verdict == "not finished" else result.verdict
        proof = f"<blockquote>{escape(result.evidence)}</blockquote>" if result.evidence else ""
        talk = "".join(
            f"<p><b>Customer:</b> {escape(turn['customer'])}</p>"
            f"<p><b>Bot:</b> {escape(turn['bot'])}</p>" for turn in chat)
        details = f"<details><summary>See the chat</summary>{talk}</details>" if talk else ""
        parts.append(
            f'<div class="rule"><p class="tag {style}">{LABELS[result.verdict]}</p>'
            f"<p>{number}. {escape(rules[number])}</p>{proof}"
            f"<p>{escape(result.reason)}</p>{details}</div>")
    return PAGE.format(bot=escape(bot), when=escape(when), summary=count_results(results),
                       rules="\n".join(parts))
