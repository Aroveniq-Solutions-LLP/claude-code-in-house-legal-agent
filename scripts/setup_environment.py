#!/usr/bin/env python3
"""Check local prerequisites and generate a host-specific Claude MCP config."""

import argparse
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MCP_VERSION = "2.4.1"
SANDBOX_IMAGE = "python:3.12-slim"
MCP_CONFIG = ROOT / ".mcp.json"
MINIMUM_PYTHON = (3, 11)


def python_command(system=None):
    system = system or platform.system()
    if system == "Windows":
        if shutil.which("py"):
            return "py", ["-3." + str(sys.version_info.minor)]
        python_path = shutil.which("python")
        if python_path and "windowsapps" not in Path(python_path).as_posix().lower():
            return "python", []
        if shutil.which("python3"):
            return "python3", []
        return "python", []
    if shutil.which("python3"):
        return "python3", []
    return "python", []


def validate_mcp_command():
    command, version_args = python_command()
    executable = shutil.which(command)
    if not executable:
        return False, command + " is not on PATH"
    if (
        platform.system() == "Windows"
        and "windowsapps" in Path(executable).as_posix().lower()
    ):
        return False, command + " resolves to the Windows app execution alias"

    try:
        result = subprocess.run(
            [command]
            + version_args
            + [
                "-c",
                "import importlib.metadata; print(importlib.metadata.version('mcp'))",
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return False, str(error)
    if result.returncode:
        detail = result.stderr.strip() or "Python command could not run"
        return False, detail[:500]
    if result.stdout.strip() != MCP_VERSION:
        return False, "selected Python command does not resolve mcp==" + MCP_VERSION
    return True, None


def build_mcp_config(system=None):
    command, version_args = python_command(system)
    return {
        "mcpServers": {
            "legal_sources": {
                "command": command,
                "args": version_args
                + ["${CLAUDE_PROJECT_DIR}/scripts/legal_sources_mcp.py"],
                "env": {
                    "PYTHONUTF8": "1",
                    "PYTHONDONTWRITEBYTECODE": "1",
                },
            }
        }
    }


def write_mcp_config(path):
    path = Path(path)
    if path.exists():
        existing = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(existing, dict):
            raise ValueError("Existing MCP configuration must be a JSON object")
    else:
        existing = {}

    servers = existing.setdefault("mcpServers", {})
    if not isinstance(servers, dict):
        raise ValueError("Existing mcpServers value must be a JSON object")
    servers["legal_sources"] = build_mcp_config()["mcpServers"]["legal_sources"]

    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary_name = tempfile.mkstemp(
        prefix=path.name + ".", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as temporary:
            json.dump(existing, temporary, indent=2)
            temporary.write("\n")
        Path(temporary_name).replace(path)
    except Exception:
        try:
            Path(temporary_name).unlink()
        except FileNotFoundError:
            pass
        raise


def installed_mcp_version():
    try:
        return importlib.metadata.version("mcp")
    except importlib.metadata.PackageNotFoundError:
        return None


def install_mcp():
    command = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--user",
        "-r",
        str(ROOT / "requirements-mcp.txt"),
    ]
    subprocess.run(command, check=True)


def check_docker(pull_image=False):
    docker = shutil.which("docker")
    if not docker:
        print("Docker CLI: missing (needed only for sandbox command execution)")
        return not pull_image

    try:
        compose = subprocess.run(
            [docker, "compose", "version"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except subprocess.TimeoutExpired:
        print("Docker Compose: timed out while checking the CLI")
        return not pull_image
    if compose.returncode:
        print("Docker Compose: unavailable; install Compose v2")
        return not pull_image
    print("Docker Compose: " + compose.stdout.strip())

    try:
        daemon = subprocess.run(
            [docker, "info", "--format", "{{.ServerVersion}}"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except subprocess.TimeoutExpired:
        print("Docker daemon: timed out; check that Docker Desktop/Engine is running")
        return not pull_image
    if daemon.returncode:
        print("Docker daemon: unavailable; start Docker Desktop or the Docker Engine")
        diagnostic = daemon.stderr.strip()
        if diagnostic:
            print("Docker detail: " + diagnostic[:500])
        return not pull_image
    print("Docker daemon: ready (" + daemon.stdout.strip() + ")")

    try:
        image = subprocess.run(
            [docker, "image", "inspect", SANDBOX_IMAGE],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
    except subprocess.TimeoutExpired:
        print("Sandbox image: timed out while checking " + SANDBOX_IMAGE)
        return not pull_image
    if image.returncode and pull_image:
        print("Pulling the approved sandbox base image: " + SANDBOX_IMAGE)
        subprocess.run([docker, "pull", SANDBOX_IMAGE], check=True, timeout=600)
        return True
    if image.returncode:
        print(
            "Sandbox image: missing; rerun with --pull-sandbox-image after reviewing "
            + SANDBOX_IMAGE
        )
        return not pull_image
    print("Sandbox image: available (" + SANDBOX_IMAGE + ")")
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--install-mcp",
        action="store_true",
        help="Install the pinned MCP SDK to this Python user's site packages if needed",
    )
    parser.add_argument(
        "--configure-mcp",
        action="store_true",
        help="Generate or update .mcp.json with the current platform's Python command",
    )
    parser.add_argument(
        "--pull-sandbox-image",
        action="store_true",
        help="Pull the sandbox image after confirming the Docker daemon is available",
    )
    args = parser.parse_args(argv)

    if sys.version_info[:2] < MINIMUM_PYTHON:
        print("Python 3.11 or newer is required; found " + sys.version.split()[0])
        return 1
    if sys.prefix != sys.base_prefix:
        print("Run setup with the regular user/system Python, not from a virtual environment.")
        return 1
    print("Python: " + sys.version.split()[0] + " (" + sys.executable + ")")

    mcp_version = installed_mcp_version()
    if mcp_version != MCP_VERSION and args.install_mcp:
        install_mcp()
        mcp_version = installed_mcp_version()
    if mcp_version == MCP_VERSION:
        print("MCP SDK: mcp==" + MCP_VERSION)
    elif mcp_version:
        print(
            "MCP SDK: found version "
            + mcp_version
            + "; expected "
            + MCP_VERSION
            + ". Run with --install-mcp."
        )
    else:
        print("MCP SDK: missing. Run with --install-mcp.")

    if args.configure_mcp:
        command, _ = python_command()
        command_ready, diagnostic = validate_mcp_command()
        if not command_ready:
            print(
                "MCP configuration: not written; "
                + diagnostic
                + ". Make the Python installation with mcp=="
                + MCP_VERSION
                + " available on PATH, then retry."
            )
            return 1
        write_mcp_config(MCP_CONFIG)
        print("MCP configuration: wrote " + str(MCP_CONFIG))

    docker_ready = check_docker(pull_image=args.pull_sandbox_image)
    if (mcp_version != MCP_VERSION) or not docker_ready:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
