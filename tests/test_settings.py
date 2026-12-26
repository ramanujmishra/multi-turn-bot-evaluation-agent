import os

import pytest

from settings import load_settings


@pytest.fixture
def no_key(monkeypatch):
    # Setting it first makes pytest restore the original value afterwards.
    monkeypatch.setenv("OPENAI_API_KEY", "placeholder")
    monkeypatch.delenv("OPENAI_API_KEY")


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig"])
def test_key_is_read_from_env_file(no_key, tmp_path, encoding):
    file = tmp_path / ".env"
    file.write_text("OPENAI_API_KEY=not-a-real-key\n", encoding=encoding)
    load_settings(file)
    assert os.environ["OPENAI_API_KEY"] == "not-a-real-key"


def test_value_on_the_computer_wins(monkeypatch, tmp_path):
    monkeypatch.setenv("OPENAI_API_KEY", "from-computer")
    file = tmp_path / ".env"
    file.write_text("OPENAI_API_KEY=from-file\n", encoding="utf-8")
    load_settings(file)
    assert os.environ["OPENAI_API_KEY"] == "from-computer"


def test_blank_or_missing_file_gives_a_clear_message(no_key, tmp_path):
    with pytest.raises(SystemExit, match="Add it to the .env file"):
        load_settings(tmp_path / "missing")
    file = tmp_path / ".env"
    file.write_text("OPENAI_API_KEY=\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="Add it to the .env file"):
        load_settings(file)
