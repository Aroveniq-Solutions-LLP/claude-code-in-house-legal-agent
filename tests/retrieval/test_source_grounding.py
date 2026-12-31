import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class SourceGroundingTests(unittest.TestCase):
    def test_no_source_is_marked_approved_without_local_reviewed_copy(self):
        registry = json.loads(
            (ROOT / "legal_knowledge" / "metadata" / "document_registry.json").read_text(encoding="utf-8")
        )
        for document in registry["documents"]:
            with self.subTest(source=document["id"]):
                if document["review_status"] == "approved":
                    self.assertTrue(document["local_path"])
                    self.assertTrue(document["sha256"])
                    self.assertTrue(document["edition"])

    def test_unreviewed_registry_warns_that_links_are_only_leads(self):
        registry = json.loads(
            (ROOT / "legal_knowledge" / "metadata" / "document_registry.json").read_text(encoding="utf-8")
        )
        self.assertIn("Source leads only", registry["notice"])


if __name__ == "__main__":
    unittest.main()
