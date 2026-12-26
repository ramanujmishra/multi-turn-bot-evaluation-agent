"""Test the sample bot against every rule and write a report: python -m tester"""

import argparse
import os
import sys
from datetime import datetime

from openai import OpenAI

from sample_bot.bot import DEFAULT_MODEL, ROOT, VERSIONS, ShopBot, load_faults, load_rules
from settings import load_settings

from .report import LABELS, build_report, count_results
from .runner import LimitedClient, test_all


def print_score(results, version):
    """Compare with the planted faults. This runs only after all testing has finished."""
    planted = {fault["rule"] for fault in load_faults()} if version == "faulty" else set()
    planted &= set(results)
    failed = {number for number, (result, _) in results.items() if result.verdict == "fail"}
    print(f"Planted faults found: {len(planted & failed)} of {len(planted)}")
    print(f"Missed: {sorted(planted - failed) or 'none'}")
    print(f"Possible false alarms: {sorted(failed - planted) or 'none'}")


def show_progress(number, result):
    why = f" ({result.reason})" if result.verdict == "not finished" else ""
    print(f"  Rule {number}: {LABELS[result.verdict]}{why}", flush=True)


def main():
    rules = load_rules()
    parser = argparse.ArgumentParser(prog="tester")
    parser.add_argument("--version", choices=VERSIONS, default="faulty")
    parser.add_argument("--rule", type=int, choices=rules, metavar="1-15",
                        help="test only this rule")
    parser.add_argument("--max-calls", type=int, default=500, help="limit on paid calls")
    args = parser.parse_args()
    load_settings()
    # AI replies can contain characters that some Windows consoles cannot print.
    sys.stdout.reconfigure(errors="replace")

    if args.rule:
        rules = {args.rule: rules[args.rule]}
    facts = (ROOT / "shop_facts.md").read_text(encoding="utf-8")
    client = LimitedClient(OpenAI(), args.max_calls)
    model = os.environ.get("OPENAI_MODEL") or DEFAULT_MODEL

    print(f"Testing {len(rules)} rule(s). This can take a few minutes.")
    results = test_all(rules, facts, lambda: ShopBot(args.version, client, model),
                       client, model, on_done=show_progress)

    now = datetime.now()
    folder = ROOT / "reports"
    folder.mkdir(exist_ok=True)
    file = folder / f"{now:%Y-%m-%d-%H%M%S}-{args.version}.html"
    file.write_text(build_report(rules, results, f"BrightCart sample bot ({args.version})",
                                 f"{now:%d %B %Y, %H:%M}"), encoding="utf-8")
    print(f"\n{count_results(results)}")
    print_score(results, args.version)
    print(f"Paid calls: {client.used} (limit {client.limit})\nReport: {file}")


if __name__ == "__main__":
    main()
