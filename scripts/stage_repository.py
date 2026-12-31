#!/usr/bin/env python3
"""Copy a manifest-authorized local code tree into a read-only audit sandbox input."""

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
UPLOAD_DIRECTORY = ROOT / "repositories" / "incoming"
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import operation_log


AUDIT_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")
SKIP_DIRECTORIES = {
    ".git",
    ".hg",
    ".idea",
    ".mypy_cache",
    ".next",
    ".svn",
    ".terraform",
    ".tox",
    ".venv",
    "__pycache__",
    "audit_sessions",
    "build",
    "coverage",
    "dist",
    "node_modules",
    "reports",
    "secrets",
    "target",
    "venv",
}
SKIP_NAMES = {
    ".npmrc",
    ".pypirc",
    ".vault-token",
    "credentials",
    "id_ed25519",
    "id_rsa",
}
SKIP_SUFFIXES = {
    ".db",
    ".dump",
    ".exe",
    ".gz",
    ".jar",
    ".jks",
    ".kdbx",
    ".key",
    ".pdf",
    ".parquet",
    ".pem",
    ".pfx",
    ".p12",
    ".sqlite",
    ".sqlite3",
    ".tfstate",
    ".zip",
}
MAX_FILES = 10000
MAX_VISITED = 30000
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_TOTAL_BYTES = 250 * 1024 * 1024


def is_link_or_reparse(path):
    info = path.lstat()
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    attributes = getattr(info, "st_file_attributes", 0)
    return stat.S_ISLNK(info.st_mode) or bool(attributes & reparse_flag)


def excluded_reason(path, is_directory=False):
    name = path.name.lower()
    if is_directory and name in SKIP_DIRECTORIES:
        return "excluded_directory"
    if not is_directory and (
        name in SKIP_NAMES
        or name == ".env"
        or name.startswith(".env.")
        or name.endswith((".key", ".pem", ".p12", ".pfx", ".tfstate"))
    ):
        return "sensitive_name_or_extension"
    if not is_directory and path.suffix.lower() in SKIP_SUFFIXES:
        return "sensitive_or_binary_artifact"
    return None


def validate_audit_scope(root, audit_id, source):
    if not isinstance(audit_id, str) or not AUDIT_ID_PATTERN.fullmatch(audit_id):
        raise ValueError("Invalid audit ID")
    sessions_root = root / "audit_sessions"
    if is_link_or_reparse(sessions_root):
        raise OSError("Refusing to use a symlink as the audit sessions directory")
    session = sessions_root / audit_id
    if is_link_or_reparse(session):
        raise OSError("Refusing to use a symlink as an audit session")
    manifest_path = session / "manifest.json"
    if is_link_or_reparse(manifest_path) or not manifest_path.is_file():
        raise FileNotFoundError("Create the audit session before staging code")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("audit_id") != audit_id:
        raise ValueError("Audit manifest ID does not match the requested ID")
    if manifest.get("status") != "approved":
        raise PermissionError("The audit manifest must be approved before code is copied")

    authorized_paths = manifest.get("authorized_paths")
    if not isinstance(authorized_paths, list):
        raise ValueError("Manifest authorized_paths must be an array")
    authorized = set()
    for path in authorized_paths:
        if not isinstance(path, str) or not path:
            raise ValueError("Manifest contains an invalid authorized path")
        authorized_path = Path(path).expanduser()
        if not authorized_path.is_absolute():
            raise ValueError("Manifest authorized paths must be absolute")
        resolved_path = authorized_path.resolve(strict=True)
        if authorized_path != resolved_path or not resolved_path.is_dir():
            raise ValueError("Manifest authorized paths must be canonical directories")
        authorized.add(resolved_path)
    if source not in authorized:
        raise PermissionError(
            "The exact source directory must be listed in manifest authorized_paths"
        )
    permitted = manifest.get("permitted_tools_and_commands")
    if not isinstance(permitted, list) or not any(
        isinstance(entry, dict)
        and entry.get("tool") == "stage_repository"
        and entry.get("command") is None
        and isinstance(entry.get("justification"), str)
        and entry["justification"].strip()
        for entry in permitted
    ):
        raise PermissionError(
            "The approved manifest must authorize the stage_repository tool"
        )
    return session


def collect_files(source):
    candidates = []
    excluded = []
    total_bytes = 0
    visited = 0

    def raise_walk_error(error):
        raise error

    for current, directory_names, file_names in os.walk(
        source, topdown=True, onerror=raise_walk_error, followlinks=False
    ):
        visited += len(directory_names)
        if visited > MAX_VISITED:
            raise ValueError("Source tree exceeds the safe file-visit limit")
        current_path = Path(current)
        permitted_directories = []
        for name in sorted(directory_names):
            directory = current_path / name
            relative = directory.relative_to(source).as_posix()
            reason = excluded_reason(directory, is_directory=True)
            if reason:
                excluded.append({"path": relative, "reason": reason})
            elif is_link_or_reparse(directory):
                excluded.append({"path": relative, "reason": "link_or_reparse_point"})
            else:
                permitted_directories.append(name)
        directory_names[:] = permitted_directories

        for name in sorted(file_names):
            visited += 1
            if visited > MAX_VISITED:
                raise ValueError("Source tree exceeds the safe file-visit limit")
            file_path = current_path / name
            relative = file_path.relative_to(source).as_posix()
            reason = excluded_reason(file_path)
            if reason:
                excluded.append({"path": relative, "reason": reason})
                continue
            if is_link_or_reparse(file_path):
                excluded.append({"path": relative, "reason": "link_or_reparse_point"})
                continue

            info = file_path.stat(follow_symlinks=False)
            if not stat.S_ISREG(info.st_mode):
                excluded.append({"path": relative, "reason": "not_a_regular_file"})
                continue
            if info.st_size > MAX_FILE_BYTES:
                raise ValueError(
                    "File exceeds 2 MiB staging limit: " + relative
                )
            total_bytes += info.st_size
            if total_bytes > MAX_TOTAL_BYTES:
                raise ValueError("Source tree exceeds the 250 MiB staging limit")

            with file_path.open("rb") as file:
                prefix = file.read(8192)
            if b"\x00" in prefix:
                excluded.append({"path": relative, "reason": "binary_file"})
                total_bytes -= info.st_size
                continue

            candidates.append({"path": relative, "size_bytes": info.st_size})
            if len(candidates) > MAX_FILES:
                raise ValueError("Source tree exceeds the 10,000 file staging limit")

    return candidates, excluded


def copy_candidate(source_root, candidate, destination):
    source_path = source_root / Path(candidate["path"])
    resolved_source = source_path.resolve(strict=True)
    if source_root not in resolved_source.parents:
        raise OSError("Source file resolves outside the authorized repository")

    target = destination / Path(candidate["path"])
    target.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    copied = 0
    with source_path.open("rb") as source_file:
        before = os.fstat(source_file.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise OSError("Source changed to a non-regular file during staging")
        with target.open("xb") as target_file:
            while True:
                chunk = source_file.read(64 * 1024)
                if not chunk:
                    break
                copied += len(chunk)
                if copied > MAX_FILE_BYTES:
                    raise ValueError("Source file grew beyond the staging limit")
                digest.update(chunk)
                target_file.write(chunk)
        after = os.fstat(source_file.fileno())
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise OSError("Source file changed while it was being staged")
    if copied != candidate["size_bytes"]:
        raise OSError("Source file size changed while it was being staged")
    os.chmod(target, stat.S_IREAD)
    return {
        "path": candidate["path"],
        "size_bytes": copied,
        "sha256": digest.hexdigest(),
    }


def write_json_exclusive(path, payload):
    with path.open("x", encoding="utf-8", newline="\n") as file:
        file.write(json.dumps(payload, indent=2) + "\n")


def stage_repository(source_path, audit_id, project_root=ROOT):
    root = Path(project_root).resolve()
    provided_source = Path(source_path).expanduser()
    if not provided_source.is_absolute():
        raise ValueError("Source path must be absolute")
    if is_link_or_reparse(provided_source) or not provided_source.is_dir():
        raise ValueError("Source must be a regular, non-symlink directory")
    source = provided_source.resolve(strict=True)
    if source == root or source in root.parents:
        raise ValueError("Do not stage the agent project itself or one of its parent folders")

    session = validate_audit_scope(root, audit_id, source)
    sessions_root = (root / "audit_sessions").resolve()
    if source == sessions_root or sessions_root in source.parents:
        raise ValueError("Audit session contents cannot be used as repository input")
    sandbox = session / "sandbox"
    input_root = sandbox / "input"
    output_root = sandbox / "output"
    destination = input_root / "repository"
    for path in (sandbox, input_root, output_root):
        if path.exists() and is_link_or_reparse(path):
            raise OSError("Refusing to use a symlink in the sandbox path")
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Sandbox input already exists; use a new audit ID")

    candidates, excluded = collect_files(source)
    if not candidates:
        raise ValueError("No eligible text/source files found in the selected directory")

    input_root.mkdir(parents=True, exist_ok=True)
    output_root.mkdir(parents=True, exist_ok=True)
    template = root / "sandbox" / "compose.yaml"
    compose_path = sandbox / "compose.yaml"
    if not template.is_file():
        raise FileNotFoundError("Sandbox Compose template is missing")
    if compose_path.exists() or compose_path.is_symlink():
        if is_link_or_reparse(compose_path):
            raise OSError("Refusing to use a link for the sandbox Compose file")
        if compose_path.read_bytes() != template.read_bytes():
            raise FileExistsError("Refusing to overwrite an existing sandbox Compose file")
    else:
        write_compose = compose_path.open("xb")
        with write_compose:
            write_compose.write(template.read_bytes())

    temporary_directory = Path(
        tempfile.mkdtemp(prefix=".repository-stage-", dir=str(input_root))
    )
    try:
        copied_files = [
            copy_candidate(source, candidate, temporary_directory)
            for candidate in candidates
        ]
        temporary_directory.rename(destination)
    finally:
        if temporary_directory.exists():
            shutil.rmtree(temporary_directory)

    staged_at = datetime.now(timezone.utc).isoformat()
    payload = {
        "audit_id": audit_id,
        "staged_at_utc": staged_at,
        "source_directory": str(source),
        "destination": "sandbox/input/repository",
        "copy_mode": "read-only files; source code was not executed",
        "file_count": len(copied_files),
        "size_bytes": sum(item["size_bytes"] for item in copied_files),
        "files": copied_files,
        "excluded_count": len(excluded),
        "excluded": excluded,
        "status": "staged_pending_review",
        "notice": (
            "The manifest authorizes review scope, not automatic code execution. "
            "Inspect and approve the copied snapshot before running commands."
        ),
    }
    write_json_exclusive(sandbox / "staging_manifest.json", payload)
    operation_log.append_event(
        "stage_repository",
        ["local_code"],
        [
            {
                "id": "repository",
                "status": payload["status"],
                "size_bytes": payload["size_bytes"],
            }
        ],
        audit_id,
    )
    return payload


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit-id", required=True, help="Existing approved audit session ID")
    parser.add_argument(
        "--source",
        required=True,
        help="Exact local repository directory; alternatively upload to repositories/incoming/<repo>",
    )
    args = parser.parse_args(argv)
    try:
        payload = stage_repository(args.source, args.audit_id)
    except (OSError, PermissionError, ValueError, json.JSONDecodeError) as error:
        print("Repository staging failed: " + str(error), file=sys.stderr)
        return 2
    print(
        "Staged {} files ({} bytes) into audit_sessions/{}/sandbox/input/repository".format(
            payload["file_count"], payload["size_bytes"], args.audit_id
        )
    )
    print("Excluded files/paths: {}".format(payload["excluded_count"]))
    print("No repository code was executed. Review the staging manifest before sandbox use.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
