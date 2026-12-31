import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import repository_safety


class RepositorySafetyHookTests(unittest.TestCase):
    def test_blocks_sensitive_paths_but_allows_repository_placeholders(self):
        for path in (
            ".env",
            ".env.production",
            ".mcp.json",
            "C:\\outside\\secret.txt",
            "../escape.txt",
            "secrets/provider.json",
            "audit_sessions/example/report.json",
            "legal_knowledge/staging/candidate.pdf",
            "legal_knowledge/pdfs/international/standard.pdf",
            "evals/results/run.json",
        ):
            with self.subTest(path=path):
                self.assertIsNotNone(repository_safety.path_problem(path))

        for path in (
            ".env.example",
            "audit_sessions/.gitkeep",
            "reports/.gitkeep",
            "repositories/incoming/.gitkeep",
            "tests/test_contract.py",
        ):
            with self.subTest(path=path):
                self.assertIsNone(repository_safety.path_problem(path))

    def test_scans_credentials_and_checks_json_and_python_without_execution(self):
        self.assertIn(
            "possible Anthropic API key",
            repository_safety.content_problems(
                "config.py",
                ("key = 'sk-ant-" + "A" * 24 + "'").encode("utf-8"),
            ),
        )
        self.assertTrue(repository_safety.content_problems("config.json", b"{"))
        self.assertTrue(repository_safety.content_problems("invalid.py", b"if:"))
        self.assertEqual(
            repository_safety.content_problems("valid.py", b"value = 1\n"),
            [],
        )

    def test_post_commit_record_is_local_and_contains_no_file_content(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            git_dir = Path(temporary_directory)
            result = subprocess.CompletedProcess(
                ["git", "rev-parse"],
                0,
                stdout=str(git_dir).encode("utf-8"),
                stderr=b"",
            )
            with mock.patch.object(repository_safety, "git", return_value=result):
                repository_safety.append_post_commit_record(
                    "commit-id",
                    ["src/module.py"],
                    ["src/module.py: possible API key"],
                )
            record = json.loads(
                (git_dir / "legal-agent-hook-audit.jsonl").read_text(encoding="utf-8")
            )
        self.assertEqual(record["commit"], "commit-id")
        self.assertEqual(record["changed_paths"], ["src/module.py"])
        self.assertEqual(record["status"], "blocked_after_commit")
        self.assertNotIn("secret value", json.dumps(record))

    def test_post_commit_reports_log_failures_without_a_traceback(self):
        error_output = io.StringIO()
        with (
            mock.patch.object(repository_safety, "git", side_effect=OSError("disk full")),
            redirect_stderr(error_output),
        ):
            result = repository_safety.post_commit()
        self.assertEqual(result, 1)
        self.assertIn("disk full", error_output.getvalue())


if __name__ == "__main__":
    unittest.main()
