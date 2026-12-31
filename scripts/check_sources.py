#!/usr/bin/env python3
"""Check HTTP availability metadata for curated source URLs; never downloads documents."""

import argparse
import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "legal_knowledge" / "metadata" / "document_registry.json"
RESULTS = ROOT / "legal_knowledge" / "metadata" / "source_check_results.json"
USER_AGENT = "InHouseLegalCounselAgent-SourceIndex/0.1 (metadata-only)"
ALLOWED_SOURCE_DOMAINS = (
    "aicpa-cima.com",
    "cert-in.org.in",
    "ecfr.gov",
    "indiacode.nic.in",
    "iso.org",
    "meity.gov.in",
    "nist.gov",
    "owasp.org",
)


def is_allowed_source_url(url):
    try:
        parsed = urlsplit(url)
        hostname = (parsed.hostname or "").lower().rstrip(".")
        return (
            parsed.scheme == "https"
            and hostname
            and parsed.username is None
            and parsed.password is None
            and parsed.port in (None, 443)
            and any(
                hostname == domain or hostname.endswith("." + domain)
                for domain in ALLOWED_SOURCE_DOMAINS
            )
        )
    except ValueError:
        return False


class ApprovedDomainRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        if not is_allowed_source_url(new_url):
            raise urllib.error.HTTPError(
                request.full_url,
                code,
                "Refused redirect to an unapproved source domain",
                headers,
                None,
            )
        return super().redirect_request(request, response, code, message, headers, new_url)


def load_sources():
    with REGISTRY.open("r", encoding="utf-8") as file:
        registry = json.load(file)
    if not isinstance(registry.get("documents"), list):
        raise ValueError("Registry must contain a documents array")

    sources = []
    seen = set()
    for item in registry["documents"]:
        source_id = item.get("id")
        url = item.get("source_url")
        if not isinstance(source_id, str) or not source_id:
            raise ValueError("Each document must have a non-empty id")
        if source_id in seen:
            raise ValueError("Duplicate document id: " + source_id)
        seen.add(source_id)
        if not isinstance(url, str) or not is_allowed_source_url(url):
            raise ValueError("Source must use HTTPS on an approved publisher domain: " + source_id)
        sources.append((source_id, url))
    return sources


def check_one(source_id, url):
    request = urllib.request.Request(
        url,
        method="HEAD",
        headers={"User-Agent": USER_AGENT, "Accept": "*/*"},
    )
    checked_at = datetime.now(timezone.utc).isoformat()
    try:
        opener = urllib.request.build_opener(ApprovedDomainRedirectHandler())
        with opener.open(request, timeout=8) as response:
            return {
                "id": source_id,
                "url": url,
                "checked_at": checked_at,
                "http_status": response.status,
                "etag": response.headers.get("ETag"),
                "last_modified": response.headers.get("Last-Modified"),
                "result": "metadata_only",
            }
    except urllib.error.HTTPError as error:
        return {
            "id": source_id,
            "url": url,
            "checked_at": checked_at,
            "http_status": error.code,
            "etag": error.headers.get("ETag") if error.headers else None,
            "last_modified": error.headers.get("Last-Modified") if error.headers else None,
            "result": "http_error",
        }
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return {
            "id": source_id,
            "url": url,
            "checked_at": checked_at,
            "http_status": None,
            "etag": None,
            "last_modified": None,
            "result": "connection_error",
            "error": str(error),
        }


def main():
    parser = argparse.ArgumentParser(
        description="Check curated source URL HTTP metadata only; does not determine legal changes."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Explicitly allow outbound HTTPS HEAD requests to registered source URLs.",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Write metadata results to legal_knowledge/metadata/source_check_results.json.",
    )
    args = parser.parse_args()
    if not args.check:
        parser.error("pass --check to explicitly authorize outbound source checks")

    try:
        sources = load_sources()
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print("Source registry error: " + str(error), file=sys.stderr)
        return 2

    results = [check_one(source_id, url) for source_id, url in sources]
    for result in results:
        print(
            "{}: {} ({})".format(
                result["id"],
                result["http_status"] if result["http_status"] is not None else "unavailable",
                result["result"],
            )
        )

    if args.write:
        payload = {
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "notice": "HTTP metadata is not evidence that a legal instrument changed or remains current.",
            "results": results,
        }
        RESULTS.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print("Wrote metadata-only results to " + str(RESULTS))

    return 1 if any(result["result"] != "metadata_only" for result in results) else 0


if __name__ == "__main__":
    sys.exit(main())
