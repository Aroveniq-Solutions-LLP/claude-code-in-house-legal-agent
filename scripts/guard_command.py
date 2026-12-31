#!/usr/bin/env python3
"""Fail-closed Claude Code PreToolUse hook for the starter's safe commands."""

import json
import re
import sys


ALLOWED_COMMANDS = {
    "git status --short",
    "git diff --check",
    "git diff --cached --check",
    "python -m unittest discover -s tests -v",
    "py -3 -m unittest discover -s tests -v",
    "python3 -m unittest discover -s tests -v",
    "python scripts/install_git_hooks.py",
    "py -3 scripts/install_git_hooks.py",
    "python3 scripts/install_git_hooks.py",
}
SHELL_OPERATORS = re.compile(r"[;&|`$<>\r\n]")


def main():
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, UnicodeDecodeError):
        print("Blocked: malformed hook input; shell access is disabled by default.", file=sys.stderr)
        return 2
    tool_input = event.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if not isinstance(command, str) or not command.strip():
        print("Blocked: missing or invalid shell command.", file=sys.stderr)
        return 2
    normalized = command.strip()
    if SHELL_OPERATORS.search(normalized) or normalized not in ALLOWED_COMMANDS:
        print(
            "Blocked: this starter does not execute reviewed code or arbitrary shell commands.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
