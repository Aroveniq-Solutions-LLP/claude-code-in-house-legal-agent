#!/usr/bin/env python3
"""Statically validate Git snapshots without executing repository code."""

import ast
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[1]
MAX_FILES = 1000
MAX_FILE_BYTES = 4 * 1024 * 1024
BLOCKED_ROOTS = {"audit_sessions", "database_schemas", "reports", "secrets"}
BLOCKED_SUFFIXES = {".key", ".p12", ".pfx", ".pem"}
SECRET_PATTERNS = (
    (re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"), "private key material"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "AWS access key"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"), "GitHub token"),
    (re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b"), "Anthropic API key"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{15,}\b"), "Slack token"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"), "Google API key"),
)


class SafetyCheckError(Exception):
    pass


def git(args, check=True):
    executable = shutil.which("git")
    if not executable:
        raise SafetyCheckError("Git is not available on PATH")
    try:
        result = subprocess.run(
            [executable] + list(args),
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise SafetyCheckError("Git command failed: " + str(error))
    if check and result.returncode:
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise SafetyCheckError(detail or "Git command failed")
    return result


def normalized_path(path):
    value = path.replace("\\", "/")
    parts = PurePosixPath(value).parts
    if (
        not value
        or value.startswith("/")
        or re.match(r"^[A-Za-z]:/", value)
        or ".." in parts
    ):
        return None
    return value, tuple(part.lower() for part in parts)


def path_problem(path):
    normalized = normalized_path(path)
    if normalized is None:
        return "invalid or escaping path"
    value, parts = normalized
    filename = parts[-1]
    if filename == ".gitkeep" and "secrets" not in parts:
        return None
    if filename == ".mcp.json" or filename == ".vault-token":
        return "local credentials/configuration must not be committed"
    if filename == ".env" or (filename.startswith(".env.") and filename != ".env.example"):
        return "environment files must not be committed"
    if any(part in BLOCKED_ROOTS for part in parts):
        return "restricted audit, report, schema, or secret data must not be committed"
    if "repositories" in parts and "incoming" in parts:
        return "uploaded repositories must not be committed"
    if "legal_knowledge" in parts and "staging" in parts:
        return "unreviewed legal-source candidates must not be committed"
    if "legal_knowledge" in parts and filename.endswith(".pdf"):
        return "licensed or source PDFs must not be committed"
    if Path(filename).suffix.lower() in BLOCKED_SUFFIXES:
        return "credential or private-key file must not be committed"
    if "evals" in parts and "results" in parts:
        return "evaluation outputs must not be committed"
    if parts and parts[0] == "repositories" and value.lower() != "repositories/.gitkeep":
        return "repository uploads must not be committed"
    if parts and parts[0] == "database_schemas" and value.lower() != "database_schemas/.gitkeep":
        return "database exports must not be committed"
    return None


def content_problems(path, content):
    problems = []
    if len(content) > MAX_FILE_BYTES:
        return ["staged file exceeds the 4 MiB safety limit"]
    if b"\x00" in content:
        return ["binary files are not allowed by the default commit policy"]
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return ["file is not valid UTF-8 text"]

    for pattern, description in SECRET_PATTERNS:
        if pattern.search(text):
            problems.append("possible " + description)
    suffix = Path(path).suffix.lower()
    if suffix == ".json":
        try:
            json.loads(text)
        except json.JSONDecodeError as error:
            problems.append("invalid JSON at line " + str(error.lineno))
    elif suffix == ".jsonl":
        for line_number, line in enumerate(text.splitlines(), start=1):
            if not line.strip():
                continue
            try:
                json.loads(line)
            except json.JSONDecodeError:
                problems.append("invalid JSONL at line " + str(line_number))
                break
    elif suffix == ".py":
        try:
            ast.parse(text, filename=path)
        except SyntaxError as error:
            problems.append("Python syntax error at line " + str(error.lineno or 0))
    return problems


def snapshot_paths(ref):
    if ref == "index":
        result = git(["diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"])
        return [item.decode("utf-8", "surrogateescape") for item in result.stdout.split(b"\x00") if item]
    result = git(
        [
            "diff-tree",
            "--root",
            "--no-commit-id",
            "--name-only",
            "--diff-filter=ACMR",
            "-r",
            "-z",
            ref,
        ]
    )
    return [item.decode("utf-8", "surrogateescape") for item in result.stdout.split(b"\x00") if item]


def read_blob(ref, path):
    object_name = ":" + path if ref == "index" else ref + ":" + path
    size_result = git(["cat-file", "-s", object_name])
    try:
        size = int(size_result.stdout.strip())
    except ValueError:
        raise SafetyCheckError("Could not read staged file size: " + path)
    if size > MAX_FILE_BYTES:
        return b"x" * (MAX_FILE_BYTES + 1)
    return git(["cat-file", "blob", object_name]).stdout


def scan_snapshot(ref):
    paths = snapshot_paths(ref)
    if len(paths) > MAX_FILES:
        return ["snapshot has more than " + str(MAX_FILES) + " changed files"]
    problems = []
    for path in paths:
        reason = path_problem(path)
        if reason:
            problems.append(path + ": " + reason)
            continue
        try:
            content = read_blob(ref, path)
        except (OSError, SafetyCheckError, ValueError) as error:
            problems.append(path + ": " + str(error))
            continue
        problems.extend(path + ": " + issue for issue in content_problems(path, content))
    return problems


def append_post_commit_record(commit, paths, problems):
    git_dir = Path(
        os.fsdecode(git(["rev-parse", "--absolute-git-dir"]).stdout.strip())
    ).resolve()
    if not git_dir.is_dir():
        raise SafetyCheckError("Git metadata directory is unavailable")
    log_path = git_dir / "legal-agent-hook-audit.jsonl"
    if log_path.is_symlink():
        raise SafetyCheckError("Post-commit log path must not be a symlink")
    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "commit": commit,
        "changed_paths": paths,
        "status": "blocked_after_commit" if problems else "passed",
        "findings": problems,
    }
    data = (json.dumps(record, sort_keys=True) + "\n").encode("utf-8")
    flags = os.O_APPEND | os.O_CREAT | os.O_WRONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = os.open(str(log_path), flags, 0o600)
    try:
        if hasattr(os, "fchmod"):
            os.fchmod(descriptor, 0o600)
        offset = 0
        while offset < len(data):
            written = os.write(descriptor, data[offset:])
            if not written:
                raise OSError("Could not complete post-commit log write")
            offset += written
    finally:
        os.close(descriptor)


def pre_commit():
    try:
        problems = scan_snapshot("index")
    except (OSError, SafetyCheckError, ValueError) as error:
        print("Pre-commit check could not complete: " + str(error), file=sys.stderr)
        return 1
    if problems:
        print("Commit blocked by repository safety checks:", file=sys.stderr)
        for problem in problems:
            print("- " + problem, file=sys.stderr)
        return 1
    print("Pre-commit static safety checks passed.")
    return 0


def post_commit():
    try:
        commit = git(["rev-parse", "HEAD"]).stdout.decode("ascii").strip()
        paths = snapshot_paths(commit)
        problems = scan_snapshot(commit)
        append_post_commit_record(commit, paths, problems)
    except (OSError, SafetyCheckError, ValueError) as error:
        print("Post-commit check could not complete: " + str(error), file=sys.stderr)
        return 1
    if problems:
        print(
            "Post-commit check found an issue. The commit already exists; stop release/push "
            "and review the findings:",
            file=sys.stderr,
        )
        for problem in problems:
            print("- " + problem, file=sys.stderr)
        return 1
    print("Post-commit static check passed; local metadata was recorded.")
    return 0


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args == ["pre-commit"]:
        return pre_commit()
    if args == ["post-commit"]:
        return post_commit()
    print("Usage: repository_safety.py pre-commit|post-commit", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
