import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import run_sandbox


class SandboxRunnerTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.project_root = Path(self.temporary_directory.name) / "agent"
        self.source = self.project_root / "repositories" / "incoming" / "sample"
        self.source.mkdir(parents=True)
        (self.source / "test_app.py").write_text("assert True\n", encoding="utf-8")
        self.audit_id = "AUDIT-TEST-2"
        self.session = self.project_root / "audit_sessions" / self.audit_id
        sandbox = self.session / "sandbox"
        (sandbox / "input" / "repository").mkdir(parents=True)
        (sandbox / "output").mkdir()
        (sandbox / "compose.yaml").write_text("services: {}\n", encoding="utf-8")

        command = "python -m unittest -v"
        manifest = {
            "audit_id": self.audit_id,
            "status": "approved",
            "authorized_paths": [str(self.source.resolve())],
            "permitted_tools_and_commands": [
                {
                    "tool": "stage_repository",
                    "command": None,
                    "justification": "Stage source",
                },
                {
                    "tool": "run_sandbox_command",
                    "command": command,
                    "justification": "Run the approved unit tests",
                },
            ],
            "network_access": False,
            "production_access": False,
        }
        (self.session / "manifest.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
        staging = {
            "audit_id": self.audit_id,
            "source_directory": str(self.source.resolve()),
            "destination": "sandbox/input/repository",
            "file_count": 1,
            "status": "staged_pending_review",
        }
        (sandbox / "staging_manifest.json").write_text(
            json.dumps(staging), encoding="utf-8"
        )
        self.command = command

    def test_runs_only_the_manifest_approved_command_through_compose(self):
        process = mock.Mock()
        process.stdout = io.BytesIO(b"tests passed\n")
        process.stderr = io.BytesIO(b"")
        process.wait.return_value = 0
        with (
            mock.patch.object(run_sandbox.shutil, "which", return_value="docker"),
            mock.patch.object(run_sandbox.subprocess, "Popen", return_value=process) as popen,
            mock.patch.object(run_sandbox.operation_log, "append_event"),
        ):
            result = run_sandbox.run_sandbox_command(
                self.audit_id, self.command, project_root=self.project_root
            )

        self.assertEqual(result["status"], "succeeded")
        self.assertEqual(result["stdout"], "tests passed\n")
        command = popen.call_args.args[0]
        self.assertIn("--pull", command)
        self.assertIn("never", command)
        self.assertEqual(command[-4:], ["python", "-m", "unittest", "-v"])
        self.assertIn(str(self.session / "sandbox" / "compose.yaml"), command)

    def test_rejects_unapproved_and_shell_commands_before_docker(self):
        with (
            mock.patch.object(run_sandbox.shutil, "which", return_value="docker"),
            mock.patch.object(run_sandbox.subprocess, "Popen") as popen,
        ):
            with self.assertRaises(PermissionError):
                run_sandbox.run_sandbox_command(
                    self.audit_id, "python -m pytest", project_root=self.project_root
                )
            with self.assertRaises(ValueError):
                run_sandbox.run_sandbox_command(
                    self.audit_id,
                    "python -m unittest; whoami",
                    project_root=self.project_root,
                )
        popen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
