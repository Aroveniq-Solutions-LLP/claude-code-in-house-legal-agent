#!/usr/bin/env python3
"""Install this project's tracked Git hooks without replacing existing hook config."""

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HOOKS_PATH = ".githooks"


def run_git(args):
    try:
        return subprocess.run(
            ["git"] + args,
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except FileNotFoundError:
        print("Git is not available on PATH.", file=sys.stderr)
        return None
    except subprocess.TimeoutExpired:
        print("Git timed out while configuring hooks.", file=sys.stderr)
        return None


def main():
    repository = run_git(["rev-parse", "--show-toplevel"])
    if repository is None:
        return 1
    if repository.returncode:
        print(
            "This folder is not a Git repository. Initialize or clone it, then rerun this installer.",
            file=sys.stderr,
        )
        return 1
    if Path(repository.stdout.strip()).resolve() != ROOT.resolve():
        print("Refusing to configure hooks outside this project root.", file=sys.stderr)
        return 1

    existing = run_git(["config", "--local", "--get", "core.hooksPath"])
    if existing is None:
        return 1
    if existing.returncode == 0 and existing.stdout.strip() != HOOKS_PATH:
        print(
            "A different local core.hooksPath is already configured; inspect it and change it manually.",
            file=sys.stderr,
        )
        return 1
    if existing.returncode not in (0, 1):
        print("Could not read local Git hook configuration.", file=sys.stderr)
        return 1

    for hook_name in ("pre-commit", "post-commit"):
        hook = ROOT / HOOKS_PATH / hook_name
        if not hook.is_file():
            print("Required hook is missing: " + hook_name, file=sys.stderr)
            return 1
        try:
            hook.chmod(hook.stat().st_mode | 0o111)
        except OSError as error:
            print("Could not mark hook executable: " + str(error), file=sys.stderr)
            return 1

    if existing.returncode == 0:
        print("Git hooks already use " + HOOKS_PATH)
        return 0
    configured = run_git(["config", "--local", "core.hooksPath", HOOKS_PATH])
    if configured is None:
        return 1
    if configured.returncode:
        print(
            "Could not configure core.hooksPath: "
            + (configured.stderr.strip() or "unknown Git error"),
            file=sys.stderr,
        )
        return 1
    print("Installed pre-commit and post-commit hooks from " + HOOKS_PATH)
    return 0


if __name__ == "__main__":
    sys.exit(main())
