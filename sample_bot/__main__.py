"""Chat with the sample bot: python -m sample_bot --version faulty"""

import argparse

from openai import OpenAIError

from settings import load_settings

from .bot import VERSIONS, ShopBot


def main():
    parser = argparse.ArgumentParser(prog="sample_bot")
    parser.add_argument("--version", choices=VERSIONS, default="clean")
    args = parser.parse_args()

    load_settings()

    bot = ShopBot(args.version)
    print(f"BrightCart bot ({args.version}). Type 'quit' to stop.")
    while True:
        try:
            message = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if message.lower() == "quit":
            break
        if not message:
            continue
        try:
            print(f"Bot: {bot.send(message)}")
        except (OpenAIError, RuntimeError) as error:
            print(f"Error: {error}")


if __name__ == "__main__":
    main()
