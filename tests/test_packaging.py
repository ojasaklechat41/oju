"""Packaging smoke tests for built wheel artifacts."""

from __future__ import annotations

import os
import json
import subprocess
import sys
import textwrap
import venv
from pathlib import Path
from zipfile import ZipFile


PROMPT_ASSETS = {
    "backend_coding_agent": Path("oju/prompts/backend_coding_agent/prompt.txt"),
    "frontend_coding_agent": Path("oju/prompts/frontend_coding_agent/prompt.txt"),
}


def _run(
    command: list[str],
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run a subprocess and raise immediately on failure."""
    return subprocess.run(
        command,
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )


def _python_bin(venv_dir: Path) -> Path:
    return venv_dir / ("Scripts" if sys.platform == "win32" else "bin") / "python"


def _write_provider_stubs(stub_root: Path) -> None:
    files = {
        "openai/__init__.py": """
class OpenAIError(Exception):
    pass


class OpenAI:
    def __init__(self, *args, **kwargs):
        pass
""",
        "anthropic/__init__.py": """
class AnthropicError(Exception):
    pass


class RateLimitError(Exception):
    pass


class APIConnectionError(Exception):
    pass


class Anthropic:
    def __init__(self, *args, **kwargs):
        pass
""",
        "google/__init__.py": "",
        "google/generativeai.py": """
def configure(*args, **kwargs):
    return None


class GenerativeModel:
    def __init__(self, *args, **kwargs):
        pass
""",
        "google/api_core/__init__.py": "",
        "google/api_core/exceptions.py": """
class InvalidArgument(Exception):
    pass


class PermissionDenied(Exception):
    pass
""",
    }

    for relative_path, content in files.items():
        destination = stub_root / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(textwrap.dedent(content).lstrip(), encoding="utf-8")


def test_built_wheel_installs_prompt_assets_and_agent_loads_them(tmp_path: Path) -> None:
    """Build the wheel, install it into isolation, and exercise installed prompt assets."""
    repo_root = Path(__file__).resolve().parents[1]
    dist_dir = tmp_path / "dist"
    venv_dir = tmp_path / "venv"
    stub_root = tmp_path / "stubs"

    expected_prompts = {
        agent_name: (repo_root / prompt_path).read_text(encoding="utf-8").strip()
        for agent_name, prompt_path in PROMPT_ASSETS.items()
    }

    _run(
        [sys.executable, "-m", "pip", "wheel", ".", "--no-deps", "--wheel-dir", str(dist_dir)],
        cwd=repo_root,
    )

    wheel_path = next(dist_dir.glob("oju-*.whl"))
    with ZipFile(wheel_path) as wheel_archive:
        archive_names = set(wheel_archive.namelist())

    for prompt_path in PROMPT_ASSETS.values():
        assert prompt_path.as_posix() in archive_names

    venv.EnvBuilder(with_pip=True).create(venv_dir)
    venv_python = _python_bin(venv_dir)
    _run([str(venv_python), "-m", "pip", "install", "--no-deps", str(wheel_path)])

    _write_provider_stubs(stub_root)

    verification_script = textwrap.dedent(
        """
        import importlib.resources as resources
        import json
        from unittest.mock import patch

        from oju.agent import Agent

        expected_prompts = json.loads(%r)
        seen_prompts = {}

        for agent_name, expected_prompt in expected_prompts.items():
            prompt_text = (
                resources.files("oju")
                .joinpath("prompts", agent_name, "prompt.txt")
                .read_text(encoding="utf-8")
                .strip()
            )
            assert prompt_text == expected_prompt

            with patch("oju.providers.call_openai", autospec=True) as mock_call:
                mock_call.side_effect = (
                    lambda model, system_prompt, prompt, api_key: seen_prompts.setdefault(
                        agent_name,
                        {
                            "model": model,
                            "system_prompt": system_prompt,
                            "prompt": prompt,
                            "api_key": api_key,
                        },
                    )
                    and f"mocked:{agent_name}"
                )

                response = Agent(
                    agent_name=agent_name,
                    model="gpt-4",
                    provider="openai",
                    api_key="test-key",
                    prompt_input=f"input for {agent_name}",
                )

            assert response == f"mocked:{agent_name}"
            assert seen_prompts[agent_name] == {
                "model": "gpt-4",
                "system_prompt": expected_prompt,
                "prompt": f"input for {agent_name}",
                "api_key": "test-key",
            }

        print(json.dumps(seen_prompts, sort_keys=True))
        """
        % json.dumps(expected_prompts, sort_keys=True)
    )

    env = {**os.environ, "PYTHONPATH": str(stub_root)}
    _run([str(venv_python), "-c", verification_script], env=env)
