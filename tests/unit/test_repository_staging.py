import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import stage_repository


class RepositoryStagingTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.project_root = Path(self.temporary_directory.name) / "agent"
        self.source = self.project_root / "repositories" / "incoming" / "sample"
        self.source.mkdir(parents=True)
        (self.source / "src").mkdir()
        (self.source / "src" / "app.py").write_text("print('safe')\n", encoding="utf-8")
        (self.source / ".env").write_text("TOKEN=do-not-copy\n", encoding="utf-8")
        (self.source / "reference.pdf").write_bytes(b"%PDF-1.7\n%%EOF")

        audit_id = "AUDIT-TEST-1"
        session = self.project_root / "audit_sessions" / audit_id
        session.mkdir(parents=True)
        manifest = {
            "audit_id": audit_id,
            "status": "approved",
            "authorized_paths": [str(self.source.resolve())],
            "permitted_tools_and_commands": [
                {
                    "tool": "stage_repository",
                    "command": None,
                    "justification": "Copy the approved repository snapshot",
                }
            ],
        }
        (session / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        (self.project_root / "sandbox").mkdir()
        (self.project_root / "sandbox" / "compose.yaml").write_text(
            "services: {}\n", encoding="utf-8"
        )
        self.audit_id = audit_id

    def test_stages_authorized_incoming_source_without_copying_common_secrets(self):
        with mock.patch.object(stage_repository.operation_log, "append_event"):
            result = stage_repository.stage_repository(
                self.source, self.audit_id, project_root=self.project_root
            )

        destination = (
            self.project_root
            / "audit_sessions"
            / self.audit_id
            / "sandbox"
            / "input"
            / "repository"
        )
        self.assertEqual(result["status"], "staged_pending_review")
        self.assertEqual(result["file_count"], 1)
        self.assertTrue((destination / "src" / "app.py").is_file())
        self.assertFalse((destination / ".env").exists())
        self.assertFalse((destination / "reference.pdf").exists())
        self.assertEqual(result["excluded_count"], 2)

        manifest = json.loads(
            (
                self.project_root
                / "audit_sessions"
                / self.audit_id
                / "sandbox"
                / "staging_manifest.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["copy_mode"], "read-only files; source code was not executed")
        self.assertEqual(len(manifest["files"][0]["sha256"]), 64)

    def test_requires_approved_manifest_and_exact_path(self):
        manifest_path = (
            self.project_root / "audit_sessions" / self.audit_id / "manifest.json"
        )
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["status"] = "pending_scope_approval"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

        with self.assertRaises(PermissionError):
            stage_repository.stage_repository(
                self.source, self.audit_id, project_root=self.project_root
            )

        manifest["authorized_paths"] = [str(self.source.resolve())]
        manifest["permitted_tools_and_commands"] = []
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaises(PermissionError):
            stage_repository.stage_repository(
                self.source, self.audit_id, project_root=self.project_root
            )

        manifest["status"] = "approved"
        manifest["authorized_paths"] = []
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaises(PermissionError):
            stage_repository.stage_repository(
                self.source, self.audit_id, project_root=self.project_root
            )

    def test_rejects_agent_root_as_source(self):
        with self.assertRaises(ValueError):
            stage_repository.stage_repository(
                self.project_root, self.audit_id, project_root=self.project_root
            )


if __name__ == "__main__":
    unittest.main()
