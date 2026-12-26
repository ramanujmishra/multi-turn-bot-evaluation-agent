"""Loads settings from the .env file."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ENV_FILE = Path(__file__).resolve().parent / ".env"


def load_settings(path=ENV_FILE):
    """Load .env, and stop with a clear message if there is no key.

    A value already set on the computer wins over the one in .env.
    """
    # utf-8-sig also accepts the hidden mark that some Windows editors add.
    load_dotenv(path, encoding="utf-8-sig")
    if not os.environ.get("OPENAI_API_KEY", "").strip():
        sys.exit("OPENAI_API_KEY is not set. Add it to the .env file. See README.md.")
