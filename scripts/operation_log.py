#!/usr/bin/env python3
"""Append minimal source-tool activity records without prompts or document content."""

import json
import re
import stat
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CENTRAL_LOG = ROOT / "legal_knowledge" / "metadata" / "source_tool_events.jsonl"
AUDIT_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")
HASH_PATTERN = re.compile(r"[0-9a-f]{64}\Z")


def is_link_or_reparse(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    attributes = getattr(info, "st_file_attributes", 0)
    return stat.S_ISLNK(info.st_mode) or bool(attributes & reparse_flag)


def resolve_log_path(audit_id=None):
    if not audit_id:
        path = CENTRAL_LOG
    else:
        if not isinstance(audit_id, str) or not AUDIT_ID_PATTERN.fullmatch(audit_id):
            raise ValueError("Invalid audit ID")
        sessions_root = ROOT / "audit_sessions"
        if is_link_or_reparse(sessions_root):
            raise OSError("Refusing to use a symlink as the audit sessions directory")
        session = sessions_root / audit_id
        if is_link_or_reparse(session):
            raise OSError("Refusing to use a symlink as an audit session")
        manifest_path = session / "manifest.json"
        if is_link_or_reparse(manifest_path) or not manifest_path.is_file():
            raise FileNotFoundError("Audit session manifest not found: " + audit_id)
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if not isinstance(manifest, dict) or manifest.get("audit_id") != audit_id:
            raise ValueError("Audit session manifest ID does not match")
        log_dir = session / "logs"
        if is_link_or_reparse(log_dir):
            raise OSError("Refusing to write through an audit log symlink")
        path = log_dir / "tool_events.jsonl"
    if is_link_or_reparse(path):
        raise OSError("Refusing to write through a tool log symlink")
    root = ROOT.resolve()
    parent = path.parent.resolve()
    if parent != root and root not in parent.parents:
        raise OSError("Log path resolves outside the project root")
    return path


def append_event(operation, resources, results, audit_id=None):
    if not isinstance(operation, str) or not re.fullmatch(r"[a-z_]{1,48}", operation):
        raise ValueError("Invalid operation name")
    if not isinstance(resources, list) or not all(
        isinstance(resource, str) and resource for resource in resources
    ):
        raise ValueError("Resources must be non-empty string identifiers")
    if not isinstance(results, list):
        raise ValueError("Results must be a list")

    safe_results = []
    for result in results:
        if not isinstance(result, dict):
            raise ValueError("Each operation result must be an object")
        safe_result = {}
        for field in ("id", "status"):
            value = result.get(field)
            if isinstance(value, str):
                safe_result[field] = value
        sha256 = result.get("sha256")
        if isinstance(sha256, str) and HASH_PATTERN.fullmatch(sha256):
            safe_result["sha256"] = sha256
        for field in ("http_status", "size_bytes", "exit_code"):
            value = result.get(field)
            if isinstance(value, int) and not isinstance(value, bool):
                safe_result[field] = value
        safe_results.append(safe_result)

    event = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "operation": operation,
        "audit_id": audit_id,
        "resources": resources,
        "results": safe_results,
    }
    path = resolve_log_path(audit_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as log_file:
        log_file.write(json.dumps(event, separators=(",", ":")) + "\n")
    return path
