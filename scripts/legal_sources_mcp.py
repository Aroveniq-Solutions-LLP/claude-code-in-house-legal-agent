#!/usr/bin/env python3
"""Local MCP tools for registered legal-source discovery and PDF staging."""

import json
import sys
from pathlib import Path


SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import check_sources
import operation_log
import run_sandbox
import stage_repository
import update_documents
from mcp.server import MCPServer


mcp = MCPServer("legal_sources")


@mcp.tool()
def list_registered_sources(audit_id: str = "") -> str:
    """List official source records and their review/download status; makes no network requests."""
    documents = update_documents.load_documents()
    operation_log.append_event(
        "list_registered_sources",
        [document["id"] for document in documents],
        [{"id": document["id"], "status": document.get("review_status", "unknown")} for document in documents],
        audit_id or None,
    )
    public_records = [
        {
            "id": document["id"],
            "title": document.get("title"),
            "publisher": document.get("publisher"),
            "edition": document.get("edition"),
            "source_url": document.get("source_url"),
            "acquisition_status": document.get("acquisition_status"),
            "review_status": document.get("review_status"),
            "local_path": document.get("local_path"),
            "sha256": document.get("sha256"),
        }
        for document in documents
    ]
    return json.dumps(
        {
            "notice": (
                "Registry entries are not approved legal authority unless review_status is approved."
            ),
            "sources": public_records,
        },
        indent=2,
    )


@mcp.tool()
def check_registered_source(source_id: str, audit_id: str = "") -> str:
    """Check one registered official publisher URL with HTTPS HEAD; this does not detect legal changes."""
    sources = dict(check_sources.load_sources())
    if source_id not in sources:
        raise ValueError("Unknown source ID: " + source_id)
    result = check_sources.check_one(source_id, sources[source_id])
    operation_log.append_event(
        "check_source_url",
        [source_id],
        [{"id": source_id, "status": result["result"], "http_status": result["http_status"]}],
        audit_id or None,
    )
    return json.dumps(
        {
            "notice": (
                "HTTP metadata is not proof that a document changed or remains current."
            ),
            "result": result,
        },
        indent=2,
    )


@mcp.tool()
def refresh_pdf_candidates(source_id: str = "", audit_id: str = "") -> str:
    """Fetch one or all configured official PDFs into ignored staging; never approves or replaces a source."""
    source_ids = [source_id] if source_id else None
    payload = update_documents.retrieve_documents(source_ids, audit_id or None)
    return json.dumps(payload, indent=2)


@mcp.tool()
def read_retrieval_results(audit_id: str = "") -> str:
    """Read the latest local retrieval summary; does not make a network request."""
    if not update_documents.RESULTS.is_file():
        payload = {"status": "not_run", "results": []}
    else:
        payload = json.loads(update_documents.RESULTS.read_text(encoding="utf-8"))
    operation_log.append_event(
        "read_retrieval_results",
        [item.get("id", "") for item in payload.get("results", []) if item.get("id")],
        payload.get("results", []),
        audit_id or None,
    )
    return json.dumps(payload, indent=2)


@mcp.tool()
def get_code_upload_location() -> str:
    """Return the local ignored drop-folder where an operator can place sanitized source code."""
    location = str(stage_repository.UPLOAD_DIRECTORY)
    operation_log.append_event(
        "get_code_upload_location",
        ["repositories/incoming"],
        [{"id": "upload_folder", "status": "available"}],
    )
    return json.dumps(
        {
            "path": location,
            "instructions": (
                "Place a sanitized repository directory here, then approve its exact path "
                "in the audit manifest before staging."
            ),
        },
        indent=2,
    )


@mcp.tool()
def stage_repository_snapshot(source_path: str, audit_id: str) -> str:
    """Copy an approved, manifest-authorized local code directory into the read-only audit sandbox."""
    payload = stage_repository.stage_repository(
        source_path, audit_id, project_root=update_documents.ROOT
    )
    return json.dumps(payload, indent=2)


@mcp.tool()
def run_sandbox_command(audit_id: str, command: str) -> str:
    """Run one exact manifest-approved command in the no-network, read-only audit container."""
    payload = run_sandbox.run_sandbox_command(audit_id, command)
    return json.dumps(payload, indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")
