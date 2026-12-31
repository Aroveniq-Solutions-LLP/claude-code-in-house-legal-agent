import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import operation_log


class OperationLogTests(unittest.TestCase):
    def test_logs_only_minimal_event_fields(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            log_path = root / "metadata" / "events.jsonl"
            with mock.patch.object(operation_log, "ROOT", root), mock.patch.object(
                operation_log, "CENTRAL_LOG", log_path
            ):
                operation_log.append_event(
                    "refresh_pdf_candidates",
                    ["public-source-id"],
                    [
                        {
                            "id": "public-source-id",
                            "status": "staged_pending_review",
                            "sha256": "a" * 64,
                            "error": "must not be written",
                            "prompt": "must not be written",
                        }
                    ],
                )

            event = json.loads(log_path.read_text(encoding="utf-8"))
            self.assertEqual(event["operation"], "refresh_pdf_candidates")
            self.assertEqual(event["results"][0]["status"], "staged_pending_review")
            self.assertEqual(event["results"][0]["sha256"], "a" * 64)
            self.assertNotIn("error", event["results"][0])
            self.assertNotIn("prompt", event["results"][0])


if __name__ == "__main__":
    unittest.main()
