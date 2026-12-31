import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class PluginPackagingTests(unittest.TestCase):
    def test_plugin_manifest_is_valid_json_and_source_components_exist(self):
        manifest = json.loads(
            (ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["name"], "in-house-legal-counsel-agent")
        self.assertTrue((ROOT / ".claude" / "agents" / "orchestrator.md").is_file())
        self.assertTrue((ROOT / ".claude" / "skills" / "legal-knowledge" / "SKILL.md").is_file())

    def test_packaging_refuses_to_overwrite_an_existing_directory(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "package_plugin", ROOT / "scripts" / "package_plugin.py"
        )
        package_plugin = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(package_plugin)
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "existing"
            output.mkdir()
            with self.assertRaises(FileExistsError):
                package_plugin.build(output)

    def test_packaging_emits_plugin_discovery_layout(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "package_plugin", ROOT / "scripts" / "package_plugin.py"
        )
        package_plugin = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(package_plugin)
        with tempfile.TemporaryDirectory() as temp_dir:
            output = package_plugin.build(Path(temp_dir) / "bundle")
            self.assertTrue((output / "agents" / "orchestrator.md").is_file())
            self.assertTrue((output / "skills" / "legal-knowledge" / "SKILL.md").is_file())
            self.assertTrue((output / "schemas" / "finding.schema.json").is_file())
            self.assertTrue((output / "CLAUDE.md").is_file())
            self.assertTrue(
                (output / "legal_knowledge" / "metadata" / "document_registry.json").is_file()
            )
            hooks = json.loads((output / "hooks" / "hooks.json").read_text(encoding="utf-8"))
            self.assertIn("PreToolUse", hooks["hooks"])
            self.assertEqual(
                hooks["hooks"]["PreToolUse"][0]["matcher"],
                "Bash|PowerShell",
            )


if __name__ == "__main__":
    unittest.main()
