#!/usr/bin/env python3
"""Fetch allowlisted official PDF candidates into a non-authoritative staging area."""

import argparse
import hashlib
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "legal_knowledge" / "metadata" / "document_registry.json"
RESULTS = ROOT / "legal_knowledge" / "metadata" / "download_results.json"
STAGING = ROOT / "legal_knowledge" / "staging"
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import operation_log


MAX_BYTES = 25 * 1024 * 1024
TIMEOUT_SECONDS = 30
ALLOWED_MEDIA_TYPES = {"application/pdf", "application/octet-stream"}
ALLOWED_DOWNLOAD_HOSTS = {
    "github.com",
    "nvlpubs.nist.gov",
    "raw.githubusercontent.com",
    "www.cert-in.org.in",
    "www.meity.gov.in",
}


def is_allowed_url(url, allowed_hosts):
    try:
        parsed = urlsplit(url)
        hostname = (parsed.hostname or "").lower().rstrip(".")
        return (
            parsed.scheme == "https"
            and hostname in {host.lower().rstrip(".") for host in allowed_hosts}
            and parsed.username is None
            and parsed.password is None
            and parsed.port in (None, 443)
        )
    except (AttributeError, TypeError, ValueError):
        return False


class ApprovedHostRedirectHandler(urllib.request.HTTPRedirectHandler):
    def __init__(self, allowed_hosts):
        super().__init__()
        self.allowed_hosts = allowed_hosts

    def redirect_request(self, request, response, code, message, headers, new_url):
        if not is_allowed_url(new_url, self.allowed_hosts):
            raise urllib.error.HTTPError(
                request.full_url,
                code,
                "Refused redirect to a host not listed for this document",
                headers,
                None,
            )
        return super().redirect_request(request, response, code, message, headers, new_url)


def load_documents():
    with REGISTRY.open("r", encoding="utf-8") as file:
        registry = json.load(file)
    if not isinstance(registry, dict) or not isinstance(registry.get("documents"), list):
        raise ValueError("Registry must contain a documents array")

    documents = []
    seen = set()
    for document in registry["documents"]:
        if not isinstance(document, dict):
            raise ValueError("Each document record must be an object")
        document_id = document.get("id")
        if not isinstance(document_id, str) or not re.fullmatch(
            r"[a-z0-9][a-z0-9-]{0,79}", document_id
        ):
            raise ValueError("Each document id must contain only lowercase letters, digits, and hyphens")
        if document_id in seen:
            raise ValueError("Duplicate document id: " + document_id)
        seen.add(document_id)

        download_url = document.get("download_url")
        if download_url is None:
            documents.append(document)
            continue
        allowed_hosts = document.get("download_hosts")
        if (
            not isinstance(allowed_hosts, list)
            or not allowed_hosts
            or not all(isinstance(host, str) and host for host in allowed_hosts)
            or not all(
                host.lower().rstrip(".") in ALLOWED_DOWNLOAD_HOSTS
                for host in allowed_hosts
            )
            or not is_allowed_url(download_url, allowed_hosts)
        ):
            raise ValueError("Invalid or unapproved download URL for " + document_id)
        user_agent = document.get("download_user_agent")
        if user_agent is not None and (
            not isinstance(user_agent, str)
            or not user_agent.strip()
            or len(user_agent) > 256
            or "\r" in user_agent
            or "\n" in user_agent
        ):
            raise ValueError("Invalid download User-Agent for " + document_id)
        documents.append(document)
    return documents


def read_pdf_response(response):
    headers = response.headers
    content_type = headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
    if content_type not in ALLOWED_MEDIA_TYPES:
        raise ValueError("Unexpected content type: " + (content_type or "(missing)"))

    length = headers.get("Content-Length")
    if length:
        try:
            if int(length) > MAX_BYTES:
                raise ValueError("Document exceeds the 25 MiB size limit")
        except ValueError as error:
            if str(error) == "Document exceeds the 25 MiB size limit":
                raise
            raise ValueError("Invalid Content-Length header") from error

    content = bytearray()
    while True:
        chunk = response.read(min(64 * 1024, MAX_BYTES + 1 - len(content)))
        if not chunk:
            break
        content.extend(chunk)
        if len(content) > MAX_BYTES:
            raise ValueError("Document exceeds the 25 MiB size limit")

    data = bytes(content)
    if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-2048:]:
        raise ValueError("Response is not a structurally plausible PDF")
    return data, content_type


def fetch_pdf(document, opener_factory=None):
    allowed_hosts = document["download_hosts"]
    url = document["download_url"]
    if not is_allowed_url(url, allowed_hosts):
        raise ValueError("Download URL is not allowlisted")

    headers = {"Accept": "application/pdf"}
    if document.get("download_user_agent"):
        headers["User-Agent"] = document["download_user_agent"]
    request = urllib.request.Request(url, headers=headers)
    if opener_factory is None:
        opener_factory = lambda: urllib.request.build_opener(
            ApprovedHostRedirectHandler(allowed_hosts)
        )
    opener = opener_factory()
    with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
        data, content_type = read_pdf_response(response)
        return data, content_type, response.status


def stage_document(document, data):
    digest = hashlib.sha256(data).hexdigest()
    relative_path = Path("legal_knowledge") / "staging" / document["id"] / (
        document["id"] + "-" + digest[:12] + ".pdf"
    )
    target = ROOT / relative_path
    target.parent.mkdir(parents=True, exist_ok=True)
    resolved_root = ROOT.resolve()
    resolved_parent = target.parent.resolve()
    if resolved_parent != resolved_root and resolved_root not in resolved_parent.parents:
        raise OSError("Staging path resolves outside the project root")

    if target.exists():
        if target.is_symlink():
            raise OSError("Refusing to use a symlink as a staged candidate")
        existing_digest = hashlib.sha256(target.read_bytes()).hexdigest()
        if existing_digest != digest:
            raise OSError("Refusing to overwrite an existing candidate with a different hash")
        result = "already_staged"
    else:
        with target.open("xb") as file:
            file.write(data)
        result = "staged_pending_review"
    return result, relative_path.as_posix(), digest


def process_document(document, opener_factory=None):
    document_id = document["id"]
    if not document.get("download_url"):
        return {
            "id": document_id,
            "status": document.get("acquisition_status", "no_download_url"),
            "detail": "No downloadable PDF is configured; use the official source link.",
        }

    try:
        data, content_type, http_status = fetch_pdf(document, opener_factory)
        digest = hashlib.sha256(data).hexdigest()
        if document.get("sha256") and document["sha256"].lower() == digest:
            return {
                "id": document_id,
                "status": "matches_registry_hash",
                "http_status": http_status,
                "content_type": content_type,
                "size_bytes": len(data),
                "sha256": digest,
            }
        status, local_path, digest = stage_document(document, data)
        return {
            "id": document_id,
            "status": status,
            "http_status": http_status,
            "content_type": content_type,
            "size_bytes": len(data),
            "sha256": digest,
            "candidate_path": local_path,
        }
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
        return {
            "id": document_id,
            "status": "failed",
            "error": str(error),
        }


def retrieve_documents(source_ids=None, audit_id=None):
    documents = load_documents()
    requested_ids = set(source_ids or [])
    known_ids = {document["id"] for document in documents}
    unknown_ids = requested_ids - known_ids
    if unknown_ids:
        raise ValueError("Unknown document ID(s): " + ", ".join(sorted(unknown_ids)))
    if requested_ids:
        documents = [
            document for document in documents if document["id"] in requested_ids
        ]
    operation_log.resolve_log_path(audit_id)

    retrieved_at = datetime.now(timezone.utc).isoformat()
    results = [process_document(document) for document in documents]
    payload = {
        "retrieved_at": retrieved_at,
        "notice": (
            "Downloaded files are unreviewed candidates. Retrieval, HTTP status, and hash "
            "do not establish legal currency, applicability, licensing, or approval."
        ),
        "results": results,
    }
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    RESULTS.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    operation_log.append_event(
        "refresh_pdf_candidates",
        [document["id"] for document in documents],
        results,
        audit_id,
    )
    return payload


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=(
            "Download only registered official PDF URLs into legal_knowledge/staging/. "
            "Candidates are never approved or used as legal authority automatically."
        )
    )
    parser.add_argument(
        "--download",
        action="store_true",
        help="Explicitly authorize outbound HTTPS downloads from registered allowlisted hosts.",
    )
    parser.add_argument(
        "--source",
        action="append",
        dest="source_ids",
        help="Limit retrieval to a registered document ID; may be repeated.",
    )
    parser.add_argument(
        "--audit-id",
        help="Append a metadata-only event to the matching audit session log.",
    )
    args = parser.parse_args(argv)
    if not args.download:
        parser.error("pass --download to explicitly authorize PDF retrieval")

    try:
        payload = retrieve_documents(args.source_ids, args.audit_id)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print("Document retrieval failed: " + str(error), file=sys.stderr)
        return 2

    for result in payload["results"]:
        detail = result.get("candidate_path") or result.get("detail") or result.get("error", "")
        print("{}: {}{}".format(result["id"], result["status"], " - " + detail if detail else ""))
    print("Wrote retrieval results to " + str(RESULTS))
    return (
        1
        if any(result["status"] == "failed" for result in payload["results"])
        else 0
    )


if __name__ == "__main__":
    sys.exit(main())
