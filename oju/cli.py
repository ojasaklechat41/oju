"""Command-line interface for the oju package.

Implements the ``oju`` console-script entry point declared in
``pyproject.toml`` ([project.scripts] oju = "oju.cli:main").
"""
import argparse
import os
import sys
from typing import List, Optional

PROVIDER_ENV_VARS = {
    "openai": "OPENAI_API_KEY",
    "claude": "ANTHROPIC_API_KEY",
    "gemini": "GOOGLE_API_KEY",
}


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for the oju CLI."""
    parser = argparse.ArgumentParser(
        prog="oju",
        description="Run an oju agent against a prompt using the configured LLM provider.",
    )
    parser.add_argument(
        "--agent-name",
        required=True,
        help="Name of the agent (used to locate its prompt directory under oju/prompts).",
    )
    parser.add_argument(
        "--provider",
        required=True,
        choices=sorted(PROVIDER_ENV_VARS.keys()),
        help="LLM provider to use.",
    )
    parser.add_argument(
        "--model",
        required=True,
        help="Model name to use for the given provider (e.g. gpt-4, claude-3-opus-20240229).",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        help=(
            "API key for the provider. If omitted, it is read from the matching "
            "environment variable (OPENAI_API_KEY, ANTHROPIC_API_KEY, or GOOGLE_API_KEY)."
        ),
    )
    parser.add_argument(
        "--prompt",
        required=True,
        help="User prompt to send to the agent.",
    )
    parser.add_argument(
        "--system-prompt",
        default=None,
        help="Optional custom system prompt that overrides the file-based one.",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """Entry point for the ``oju`` console script."""
    parser = build_parser()
    args = parser.parse_args(argv)

    api_key = args.api_key or os.environ.get(PROVIDER_ENV_VARS[args.provider])
    if not api_key:
        parser.error(
            f"--api-key was not provided and "
            f"{PROVIDER_ENV_VARS[args.provider]} is not set in the environment"
        )

    try:
        # Import lazily so ``oju --help`` and argparse errors work even when
        # provider SDKs have not been installed yet.
        from . import agent

        response = agent.Agent(
            agent_name=args.agent_name,
            model=args.model,
            provider=args.provider,
            api_key=api_key,
            prompt_input=args.prompt,
            custom_system_prompt=args.system_prompt,
        )
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    print(response)
    return 0


if __name__ == "__main__":
    sys.exit(main())
