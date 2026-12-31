import json
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import setup_environment


class ScaffoldTests(unittest.TestCase):
    def test_json_files_parse_and_registry_sources_are_pending(self):
        registry_path = ROOT / "legal_knowledge" / "metadata" / "document_registry.json"
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(registry["documents"]), 10)
        ids = set()
        for document in registry["documents"]:
            self.assertNotIn(document["id"], ids)
            ids.add(document["id"])
            self.assertTrue(document["source_url"].startswith("https://"))
            self.assertEqual(document["review_status"], "pending")
            self.assertIsNone(document["local_path"])

        for path in [
            ROOT / "legal_knowledge" / "metadata" / "version_history.json",
            ROOT / "legal_knowledge" / "metadata" / "certification_sources.json",
            ROOT / ".claude" / "settings.json",
            ROOT / ".claude-plugin" / "plugin.json",
            ROOT / "schemas" / "audit-manifest.schema.json",
            ROOT / "schemas" / "agent-handoff.schema.json",
            ROOT / "schemas" / "finding.schema.json",
        ]:
            with self.subTest(path=path):
                json.loads(path.read_text(encoding="utf-8"))

    def test_local_mcp_is_configured_and_sensitive_actions_require_confirmation(self):
        mcp_config = setup_environment.build_mcp_config()
        server = mcp_config["mcpServers"]["legal_sources"]
        self.assertIn(server["command"], {"python", "python3", "py"})
        self.assertEqual(
            server["args"][-1],
            "${CLAUDE_PROJECT_DIR}/scripts/legal_sources_mcp.py",
        )

        settings = json.loads(
            (ROOT / ".claude" / "settings.json").read_text(encoding="utf-8")
        )
        pre_tool_hooks = settings["hooks"]["PreToolUse"]
        self.assertEqual(pre_tool_hooks[0]["matcher"], "Bash|PowerShell")
        self.assertEqual(
            pre_tool_hooks[0]["hooks"][0]["command"],
            "python scripts/guard_command.py",
        )
        permissions = settings["permissions"]
        for command in (
            "Bash(python scripts/setup_environment.py)",
            "Bash(py -3 scripts/setup_environment.py)",
            "Bash(python3 scripts/setup_environment.py)",
        ):
            with self.subTest(command=command):
                self.assertIn(command, permissions["allow"])
        self.assertIn("mcp__legal_sources__refresh_pdf_candidates", permissions["ask"])
        self.assertIn("mcp__legal_sources__stage_repository_snapshot", permissions["ask"])
        self.assertIn("mcp__legal_sources__run_sandbox_command", permissions["ask"])
        self.assertIn("Write(./.env)", permissions["deny"])
        self.assertIn("Edit(./secrets/**)", permissions["deny"])

    def test_hook_allows_setup_but_blocks_arbitrary_execution(self):
        hook = ROOT / "scripts" / "guard_command.py"
        allowed = subprocess.run(
            [sys.executable, str(hook)],
            input=json.dumps(
                {"tool_input": {"command": "python scripts/setup_environment.py"}}
            ),
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(allowed.returncode, 0, allowed.stderr)

        denied = subprocess.run(
            [sys.executable, str(hook)],
            input=json.dumps({"tool_input": {"command": "python -c print(1)"} }),
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertNotEqual(denied.returncode, 0)
        self.assertIn("Blocked", denied.stderr)

        host_test = subprocess.run(
            [sys.executable, str(hook)],
            input=json.dumps(
                {"tool_input": {"command": "python -m unittest discover -s tests -v"}}
            ),
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertNotEqual(host_test.returncode, 0)

    def test_hook_allows_environment_preflight_and_approved_setup_commands(self):
        hook = ROOT / "scripts" / "guard_command.py"
        for command in (
            "python scripts/setup_environment.py",
            "py -3 scripts/setup_environment.py",
            "python3 scripts/setup_environment.py --install-mcp --configure-mcp",
            "python scripts/install_git_hooks.py",
            "py -3 scripts/install_git_hooks.py",
        ):
            with self.subTest(command=command):
                result = subprocess.run(
                    [sys.executable, str(hook)],
                    input=json.dumps({"tool_input": {"command": command}}),
                    text=True,
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)

        rejected = subprocess.run(
            [sys.executable, str(hook)],
            input=json.dumps(
                {
                    "tool_input": {
                        "command": "python scripts/setup_environment.py --install-mcp"
                    }
                }
            ),
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertNotEqual(rejected.returncode, 0)

    def test_hook_blocks_direct_source_download_commands(self):
        hook = ROOT / "scripts" / "guard_command.py"
        blocked = subprocess.run(
            [sys.executable, str(hook)],
            input=json.dumps(
                {"tool_input": {"command": "python scripts/update_documents.py --download"}}
            ),
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertNotEqual(blocked.returncode, 0)

        narrowed_source = subprocess.run(
            [sys.executable, str(hook)],
            input=json.dumps(
                {
                    "tool_input": {
                        "command": (
                            "python scripts/update_documents.py --download "
                            "--source india-dpdp-rules-2025"
                        )
                    }
                }
            ),
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertNotEqual(narrowed_source.returncode, 0)

    def test_source_checker_requires_explicit_network_flag(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "check_sources.py")],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("--check", result.stderr)

    def test_document_download_requires_explicit_network_flag(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "update_documents.py")],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("--download", result.stderr)

    def test_agent_and_skill_files_have_basic_frontmatter(self):
        markdown_files = list((ROOT / ".claude" / "agents").glob("*.md"))
        markdown_files += list((ROOT / ".claude" / "skills").rglob("SKILL.md"))
        self.assertGreaterEqual(len(markdown_files), 7)
        for path in markdown_files:
            with self.subTest(path=path):
                content = path.read_text(encoding="utf-8")
                self.assertTrue(content.startswith("---\n"))
                self.assertIn("\nname: ", content)
                self.assertIn("\ndescription: ", content)
                self.assertIn("\n---\n", content)


if __name__ == "__main__":
    unittest.main()
