import json
import hashlib
import io
import importlib.util
import contextlib
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
SPEC_PATH = ROOT / "scripts" / "update_documents.py"
SPEC = importlib.util.spec_from_file_location("update_documents", SPEC_PATH)
update_documents = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(update_documents)


def pdf_bytes():
    return b"%PDF-1.7\n" + (b"review fixture " * 12) + b"\n%%EOF\n"


class FakeResponse:
    def __init__(self, content, content_type="application/pdf"):
        self.content = io.BytesIO(content)
        self.headers = {"Content-Type": content_type, "Content-Length": str(len(content))}
        self.status = 200

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, size=-1):
        return self.content.read(size)


class FakeOpener:
    def __init__(self, content, content_type="application/pdf"):
        self.content = content
        self.content_type = content_type

    def open(self, _request, timeout):
        self.timeout = timeout
        return FakeResponse(self.content, self.content_type)


class DocumentUpdaterTests(unittest.TestCase):
    def setUp(self):
        self.document = {
            "id": "test-publication",
            "download_url": "https://docs.example.gov/publication.pdf",
            "download_hosts": ["docs.example.gov"],
            "sha256": None,
        }

    def test_download_url_requires_exact_allowlisted_https_host(self):
        self.assertTrue(
            update_documents.is_allowed_url(
                self.document["download_url"], self.document["download_hosts"]
            )
        )
        self.assertFalse(
            update_documents.is_allowed_url(
                "https://docs.example.gov.attacker.test/file.pdf",
                self.document["download_hosts"],
            )
        )
        self.assertFalse(
            update_documents.is_allowed_url(
                "http://docs.example.gov/publication.pdf",
                self.document["download_hosts"],
            )
        )

    def test_pdf_response_rejects_html_even_if_http_succeeds(self):
        response = FakeResponse(b"<html>not a PDF</html>", "text/html")
        with self.assertRaisesRegex(ValueError, "Unexpected content type"):
            update_documents.read_pdf_response(response)

    def test_non_pdf_payload_is_rejected(self):
        response = FakeResponse(b"<html>not a PDF</html>")
        with self.assertRaisesRegex(ValueError, "structurally plausible PDF"):
            update_documents.read_pdf_response(response)

    def test_candidate_is_staged_without_overwrite_and_deduplicated(self):
        data = pdf_bytes()
        opener_factory = lambda: FakeOpener(data)
        with tempfile.TemporaryDirectory() as temporary_directory:
            with patch.object(update_documents, "ROOT", Path(temporary_directory)):
                first = update_documents.process_document(self.document, opener_factory)
                second = update_documents.process_document(self.document, opener_factory)

                self.assertEqual(first["status"], "staged_pending_review")
                self.assertEqual(second["status"], "already_staged")
                candidate = Path(temporary_directory) / first["candidate_path"]
                self.assertEqual(candidate.read_bytes(), data)
                self.assertEqual(first["sha256"], hashlib.sha256(data).hexdigest())

    def test_candidate_matching_registered_approved_hash_is_not_re_staged(self):
        data = pdf_bytes()
        document = dict(self.document)
        document["sha256"] = hashlib.sha256(data).hexdigest()
        with tempfile.TemporaryDirectory() as temporary_directory:
            with patch.object(update_documents, "ROOT", Path(temporary_directory)):
                result = update_documents.process_document(
                    document, lambda: FakeOpener(data)
                )
                self.assertEqual(result["status"], "matches_registry_hash")
                self.assertFalse((Path(temporary_directory) / "legal_knowledge").exists())

    def test_redirect_handler_rejects_unlisted_host(self):
        handler = update_documents.ApprovedHostRedirectHandler(
            self.document["download_hosts"]
        )
        request = type("Request", (), {"full_url": self.document["download_url"]})()
        with self.assertRaises(HTTPError):
            handler.redirect_request(
                request,
                None,
                302,
                "Found",
                {},
                "https://attacker.example/file.pdf",
            )

    def test_registry_download_urls_are_validated(self):
        documents = update_documents.load_documents()
        self.assertIn("india-dpdp-rules-2025", {item["id"] for item in documents})
        for document in documents:
            if document.get("download_url"):
                with self.subTest(source=document["id"]):
                    self.assertTrue(
                        update_documents.is_allowed_url(
                            document["download_url"], document["download_hosts"]
                        )
                    )

    def test_registry_rejects_header_injection_in_download_user_agent(self):
        registry = {
            "documents": [
                {
                    "id": "test",
                    "download_url": "https://www.meity.gov.in/file.pdf",
                    "download_hosts": ["www.meity.gov.in"],
                    "download_user_agent": "agent\r\nAuthorization: secret",
                }
            ]
        }
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "registry.json"
            path.write_text(json.dumps(registry), encoding="utf-8")
            with patch.object(update_documents, "REGISTRY", path):
                with self.assertRaisesRegex(ValueError, "User-Agent"):
                    update_documents.load_documents()

    def test_registry_rejects_path_traversal_document_id(self):
        registry = {"documents": [{"id": "../outside", "download_url": None}]}
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "registry.json"
            path.write_text(json.dumps(registry), encoding="utf-8")
            with patch.object(update_documents, "REGISTRY", path):
                with self.assertRaisesRegex(ValueError, "document id"):
                    update_documents.load_documents()

    def test_registry_cannot_expand_the_downloader_host_allowlist(self):
        registry = {
            "documents": [
                {
                    "id": "test",
                    "download_url": "https://attacker.example/file.pdf",
                    "download_hosts": ["attacker.example"],
                }
            ]
        }
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "registry.json"
            path.write_text(json.dumps(registry), encoding="utf-8")
            with patch.object(update_documents, "REGISTRY", path):
                with self.assertRaisesRegex(ValueError, "download URL"):
                    update_documents.load_documents()

    def test_cli_returns_success_or_failure_from_retrieval_result_statuses(self):
        success_payload = {
            "results": [{"id": "test-publication", "status": "already_staged"}]
        }
        failure_payload = {
            "results": [{"id": "test-publication", "status": "failed"}]
        }
        with patch.object(
            update_documents, "retrieve_documents", return_value=success_payload
        ):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(update_documents.main(["--download"]), 0)
        with patch.object(
            update_documents, "retrieve_documents", return_value=failure_payload
        ):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(update_documents.main(["--download"]), 1)


if __name__ == "__main__":
    unittest.main()
