import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class ReviewContractTests(unittest.TestCase):
    def test_agent_handoff_roles_and_skills_exist(self):
        agents = ROOT / ".claude" / "agents"
        skills = ROOT / ".claude" / "skills"
        for name in ("orchestrator.md", "technical_review.md", "information_reconciliation.md"):
            with self.subTest(name=name):
                self.assertTrue((agents / name).is_file())
        for name in (
            "environment-setup",
            "legal-knowledge",
            "legal-document-updater",
            "technical-compliance-review",
            "information-reconciliation",
            "product-description",
        ):
            with self.subTest(name=name):
                self.assertTrue((skills / name / "SKILL.md").is_file())

    def test_certification_claims_are_distinguished_from_attestation(self):
        data = json.loads(
            (ROOT / "legal_knowledge" / "metadata" / "certification_sources.json").read_text(encoding="utf-8")
        )
        frameworks = {entry["framework"]: entry for entry in data["sources"]}
        self.assertIn("not a product certificate", frameworks["SOC 2"]["important_distinction"])
        self.assertIn("does not issue", frameworks["HIPAA"]["important_distinction"])

    def test_compliance_scope_has_manifest_and_classification_contract(self):
        scope = (ROOT / "COMPLIANCE_SCOPE.md").read_text(encoding="utf-8")
        instructions = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
        for classification in (
            "CONFIRMED_FAILURE",
            "POTENTIAL_FAILURE",
            "MISSING_EVIDENCE",
            "COMPLIANT_WITH_EVIDENCE",
            "NOT_APPLICABLE",
            "REVIEW_BLOCKED",
        ):
            with self.subTest(classification=classification):
                self.assertIn(classification, scope + instructions)

    def test_finding_schema_uses_canonical_classifications(self):
        schema = json.loads(
            (ROOT / "schemas" / "finding.schema.json").read_text(encoding="utf-8")
        )
        self.assertEqual(
            schema["properties"]["classification"]["enum"],
            [
                "CONFIRMED_FAILURE",
                "POTENTIAL_FAILURE",
                "MISSING_EVIDENCE",
                "COMPLIANT_WITH_EVIDENCE",
                "NOT_APPLICABLE",
                "REVIEW_BLOCKED",
            ],
        )


if __name__ == "__main__":
    unittest.main()
