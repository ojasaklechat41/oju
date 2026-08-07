"""Tests for automatic .env loading on package import."""
import importlib
import os

import oju


def test_env_file_loaded_automatically_on_import(tmp_path, monkeypatch):
    """A .env file in the working directory should be picked up on import."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OJU_TEST_DOTENV_VAR", raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text("OJU_TEST_DOTENV_VAR=hello_from_dotenv\n")

    importlib.reload(oju)

    assert os.getenv("OJU_TEST_DOTENV_VAR") == "hello_from_dotenv"
