"""Tests for the oju CLI (oju/cli.py)."""
import pytest
from unittest.mock import patch

from oju import cli


def test_help_documents_all_flags(capsys):
    """`--help` should print usage documenting every flag and exit 0."""
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["--help"])

    assert excinfo.value.code == 0
    out = capsys.readouterr().out
    for flag in (
        "--agent-name",
        "--provider",
        "--model",
        "--api-key",
        "--prompt",
        "--system-prompt",
    ):
        assert flag in out


def test_missing_required_argument_is_clean_usage_error(capsys):
    """Missing a required argument exits non-zero with a usage message, not a traceback."""
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["--provider", "openai", "--model", "gpt-4", "--prompt", "hi"])

    assert excinfo.value.code != 0
    err = capsys.readouterr().err
    assert "usage" in err.lower()
    assert "Traceback" not in err


def test_invalid_provider_choice_is_clean_usage_error(capsys):
    """An invalid --provider choice exits non-zero with a usage message, not a traceback."""
    with pytest.raises(SystemExit) as excinfo:
        cli.main(
            [
                "--agent-name",
                "test_agent",
                "--provider",
                "not_a_real_provider",
                "--model",
                "gpt-4",
                "--prompt",
                "hi",
                "--api-key",
                "test_key",
            ]
        )

    assert excinfo.value.code != 0
    err = capsys.readouterr().err
    assert "usage" in err.lower()
    assert "Traceback" not in err


def test_missing_api_key_without_env_var_is_clean_usage_error(monkeypatch, capsys):
    """No --api-key and no matching env var exits non-zero with a clean message."""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    with pytest.raises(SystemExit) as excinfo:
        cli.main(
            [
                "--agent-name",
                "test_agent",
                "--provider",
                "openai",
                "--model",
                "gpt-4",
                "--prompt",
                "hi",
            ]
        )

    assert excinfo.value.code != 0
    err = capsys.readouterr().err
    assert "OPENAI_API_KEY" in err
    assert "Traceback" not in err


def test_successful_mocked_run_prints_response_and_exits_zero(capsys):
    """A mocked successful Agent() call prints the response to stdout and returns 0."""
    with patch("oju.agent.Agent") as mock_agent:
        mock_agent.return_value = "Test response"

        exit_code = cli.main(
            [
                "--agent-name",
                "test_agent",
                "--provider",
                "openai",
                "--model",
                "gpt-4",
                "--prompt",
                "hi",
                "--api-key",
                "test_key",
                "--system-prompt",
                "Custom system prompt",
            ]
        )

    assert exit_code == 0
    assert capsys.readouterr().out.strip() == "Test response"
    mock_agent.assert_called_once_with(
        agent_name="test_agent",
        model="gpt-4",
        provider="openai",
        api_key="test_key",
        prompt_input="hi",
        custom_system_prompt="Custom system prompt",
    )


def test_api_key_falls_back_to_env_var(monkeypatch, capsys):
    """When --api-key is omitted, the matching provider env var is used instead."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "env_key")

    with patch("oju.agent.Agent") as mock_agent:
        mock_agent.return_value = "Test response"

        exit_code = cli.main(
            [
                "--agent-name",
                "test_agent",
                "--provider",
                "claude",
                "--model",
                "claude-3-opus-20240229",
                "--prompt",
                "hi",
            ]
        )

    assert exit_code == 0
    mock_agent.assert_called_once_with(
        agent_name="test_agent",
        model="claude-3-opus-20240229",
        provider="claude",
        api_key="env_key",
        prompt_input="hi",
        custom_system_prompt=None,
    )


def test_agent_failure_prints_clean_error_and_exits_nonzero(capsys):
    """When Agent() raises, the CLI prints a clean error (no traceback) and exits non-zero."""
    with patch("oju.agent.Agent") as mock_agent:
        mock_agent.side_effect = ValueError("Unsupported provider: openai")

        exit_code = cli.main(
            [
                "--agent-name",
                "test_agent",
                "--provider",
                "openai",
                "--model",
                "gpt-4",
                "--prompt",
                "hi",
                "--api-key",
                "test_key",
            ]
        )

    assert exit_code != 0
    err = capsys.readouterr().err
    assert "Unsupported provider: openai" in err
    assert "Traceback" not in err
