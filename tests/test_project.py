import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import repository_safety


class StarterProjectTests(unittest.TestCase):
    def test_settings_and_source_registry_are_valid_json(self):
        settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
        registry = json.loads(
            (ROOT / "legal_knowledge" / "metadata" / "document_registry.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertIn("permissions", settings)
        self.assertEqual(
            settings["hooks"]["PreToolUse"][0]["matcher"],
            "Bash|PowerShell",
        )
        self.assertIn("Write(./.env)", settings["permissions"]["deny"])
        self.assertGreater(len(registry["documents"]), 0)
        self.assertTrue(
            all(item["source_url"].startswith("https://") for item in registry["documents"])
        )
        self.assertTrue(
            all(item["review_status"] == "pending" for item in registry["documents"])
        )

    def test_three_agent_definitions_and_one_skill_exist(self):
        agents = ROOT / ".claude" / "agents"
        self.assertTrue((agents / "orchestrator.md").is_file())
        self.assertTrue((agents / "technical_review.md").is_file())
        self.assertTrue((agents / "information_reconciliation.md").is_file())
        self.assertTrue(
            (ROOT / ".claude" / "skills" / "legal-review" / "SKILL.md").is_file()
        )

    def test_manual_evaluation_cases_have_prompts_and_expectations(self):
        cases = json.loads((ROOT / "evals" / "cases.json").read_text(encoding="utf-8"))
        self.assertEqual(len(cases), 3)
        self.assertTrue(all(case.get("prompt") and case.get("expected") for case in cases))

    def test_git_hooks_and_static_safety_checks_are_present(self):
        for hook in ("pre-commit", "post-commit"):
            hook_path = ROOT / ".githooks" / hook
            self.assertTrue(hook_path.is_file())
            self.assertIn("repository_safety.py " + hook, hook_path.read_text(encoding="utf-8"))
        self.assertIsNotNone(repository_safety.path_problem(".env"))
        self.assertIsNotNone(repository_safety.path_problem("C:\\outside\\secret.txt"))
        self.assertIsNone(repository_safety.path_problem(".env.example"))
        self.assertIn(
            "possible GitHub token",
            repository_safety.content_problems(
                "sample.txt",
                ("ghp_" + "A" * 24).encode("utf-8"),
            ),
        )

    def test_pre_tool_guard_allows_project_tests_and_denies_arbitrary_execution(self):
        guard = ROOT / "scripts" / "guard_command.py"
        allowed = subprocess.run(
            [sys.executable, str(guard)],
            input=json.dumps(
                {"tool_input": {"command": "python -m unittest discover -s tests -v"}}
            ),
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(allowed.returncode, 0, allowed.stderr)

        blocked = subprocess.run(
            [sys.executable, str(guard)],
            input=json.dumps({"tool_input": {"command": "python scripts/reviewed_app.py"}}),
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertNotEqual(blocked.returncode, 0)

    def test_post_commit_record_is_written_outside_the_worktree(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            git_dir = Path(temporary_directory)
            result = subprocess.CompletedProcess(
                ["git", "rev-parse"],
                0,
                stdout=str(git_dir).encode("utf-8"),
                stderr=b"",
            )
            with mock.patch.object(repository_safety, "git", return_value=result):
                repository_safety.append_post_commit_record("commit-id", ["README.md"], [])
            record = json.loads(
                (git_dir / "legal-agent-hook-audit.jsonl").read_text(encoding="utf-8")
            )
        self.assertEqual(record["status"], "passed")
        self.assertEqual(record["changed_paths"], ["README.md"])


if __name__ == "__main__":
    unittest.main()
