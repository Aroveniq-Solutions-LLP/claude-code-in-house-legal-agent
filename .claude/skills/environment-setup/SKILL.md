---
name: environment-setup
description: Check and configure the local Python MCP and Docker sandbox prerequisites.
---

# Environment setup

Use this skill when the user asks to set up the project, when the local MCP is unavailable, or before the first workflow that requires the MCP or Docker runner. Do not install system software just because this skill is loaded.

## 1. Check the environment

Run the project helper from the project root:

- Windows: `python scripts/setup_environment.py`; if it is unavailable or opens the Microsoft Store, try `py -3 scripts/setup_environment.py`.
- Linux/macOS: `python3 scripts/setup_environment.py`.

The check reports the Python version, pinned MCP SDK, Docker Compose, daemon, and whether the sandbox image is present. A missing Docker daemon does not block legal Q&A or PDF source tools; it does block `run_sandbox_command`.

If Python cannot run the helper, or the helper refuses MCP configuration because the selected command is a Windows Store alias, do not guess an interpreter path or download an installer. Tell the user Python 3.11+ with the pinned MCP SDK must be available on the Claude Code process's `PATH` (or ask them to install/enable the Python launcher), then retry the check.

The project `PreToolUse` hook itself also requires `python` on `PATH`. If Claude reports that this hook cannot start, stop shell attempts and ask the user to correct Python availability; do not disable or bypass the hook to continue.

## 2. Install the MCP dependency and configure MCP

If the helper reports that `mcp==2.4.1` is missing or mismatched, explain that setup will install the pinned package to the selected Python user's site packages. Ask the user before running:

```text
python scripts/setup_environment.py --install-mcp --configure-mcp
```

Use `py -3` or `python3` instead of `python` when that is the working interpreter command. If the SDK is already installed and only `.mcp.json` needs creation/update, ask before running the same command with `--configure-mcp` only.

The helper writes a local, Git-ignored `.mcp.json`, selects a platform command, preserves other MCP servers, and does not store a machine-specific path. Restart Claude Code after it changes the MCP configuration. Do not edit the file by hand unless the helper fails and the user approves the proposed change.

## 3. Check Docker only for sandbox execution

If Docker CLI/Compose or the daemon is missing, report the exact helper output. Ask the user to install Docker Desktop/Engine or start the existing service using their approved method. Do not use `winget`, `brew`, `apt`, `sudo`, or another system installer automatically.

If Docker is ready but the sandbox image is missing, explain that pulling the image uses the network and ask the user before running:

```text
python scripts/setup_environment.py --pull-sandbox-image
```

Use the platform's working Python command. The helper will refuse to pull if the daemon is unavailable. Never claim the sandbox is ready until a daemon and image are both confirmed.

## 4. Recover from failures

If a setup command fails:

1. Read the actual error and identify whether it is a Python/PATH issue, package install issue, malformed MCP JSON, Docker CLI/Compose issue, or unavailable daemon.
2. Retry only with the supported interpreter command above or a corrected command explicitly allowed by the user. Do not use inline shell code or chain commands.
3. If the helper's user-level MCP install/configuration fails, explain the failure and ask before attempting a different package source or modifying files.
4. If Python or Docker itself is absent, ask the user to install it through an approved method; do not make privileged OS changes.
5. After successful configuration, run `python -m unittest discover -s tests -v` (or `py -3 -m unittest discover -s tests -v` / `python3 -m unittest discover -s tests -v`) as a project smoke test.
6. Report exactly what succeeded and what remains unavailable. Do not silently continue to a workflow that requires the missing component.

This project does not create a workspace virtual environment. The MCP process runs on the host; only approved audit commands run in the Docker sandbox.

## 5. Install Git hooks when requested

If the user asks to enable commit checks, first confirm this project folder is already a Git checkout. Explain that installation sets only this checkout's `core.hooksPath` and marks the tracked hook files executable. Ask before running `python scripts/install_git_hooks.py` (or the matching Python command). The installer refuses to replace a different existing hook path and does not run `git init`. If Git is unavailable or this is not a checkout, report that the hook files are present but not active; do not initialize a repository on the user's behalf.
