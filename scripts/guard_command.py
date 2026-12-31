#!/usr/bin/env python3
"""Fail-closed Claude Code PreToolUse hook for approved host setup commands."""

import json
import re
import sys


ALLOWED_COMMANDS = {
    "python scripts/setup_environment.py",
    "py -3 scripts/setup_environment.py",
    "python3 scripts/setup_environment.py",
    "python scripts/setup_environment.py --configure-mcp",
    "py -3 scripts/setup_environment.py --configure-mcp",
    "python3 scripts/setup_environment.py --configure-mcp",
    "python scripts/setup_environment.py --install-mcp --configure-mcp",
    "py -3 scripts/setup_environment.py --install-mcp --configure-mcp",
    "python3 scripts/setup_environment.py --install-mcp --configure-mcp",
    "python scripts/setup_environment.py --pull-sandbox-image",
    "py -3 scripts/setup_environment.py --pull-sandbox-image",
    "python3 scripts/setup_environment.py --pull-sandbox-image",
    "python scripts/install_git_hooks.py",
    "py -3 scripts/install_git_hooks.py",
    "python3 scripts/install_git_hooks.py",
    "python scripts/package_plugin.py",
    "py -3 scripts/package_plugin.py",
    "python3 scripts/package_plugin.py",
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
    if not isinstance(command, str) or "\n" in command or "\r" in command:
        print("Blocked: missing or invalid Bash command.", file=sys.stderr)
        return 2
    normalized = command.strip()
    if SHELL_OPERATORS.search(normalized) or normalized not in ALLOWED_COMMANDS:
        print(
            "Blocked: run repository commands only through the approved isolated runner.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
