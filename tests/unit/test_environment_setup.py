import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from subprocess import CompletedProcess
from unittest import mock


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import setup_environment


class EnvironmentSetupTests(unittest.TestCase):
    def test_windows_uses_python_launcher_when_available(self):
        with (
            mock.patch.object(setup_environment.platform, "system", return_value="Windows"),
            mock.patch.object(
                setup_environment.shutil,
                "which",
                side_effect=lambda name: "py.exe" if name == "py" else None,
            ),
        ):
            config = setup_environment.build_mcp_config()
        server = config["mcpServers"]["legal_sources"]
        self.assertEqual(server["command"], "py")
        self.assertEqual(
            server["args"],
            [
                "-3." + str(sys.version_info.minor),
                "${CLAUDE_PROJECT_DIR}/scripts/legal_sources_mcp.py",
            ],
        )

    def test_windows_avoids_store_alias_when_python3_is_available(self):
        def find_command(name):
            return {
                "python": "WindowsApps/python.exe",
                "python3": "Python/python3.exe",
            }.get(name)

        with (
            mock.patch.object(setup_environment.platform, "system", return_value="Windows"),
            mock.patch.object(setup_environment.shutil, "which", side_effect=find_command),
        ):
            self.assertEqual(setup_environment.python_command(), ("python3", []))

    def test_rejects_windows_store_alias_for_mcp_command(self):
        def find_command(name):
            if name == "python":
                return "WindowsApps/python.exe"
            return None

        with (
            mock.patch.object(setup_environment.platform, "system", return_value="Windows"),
            mock.patch.object(setup_environment.shutil, "which", side_effect=find_command),
        ):
            ready, diagnostic = setup_environment.validate_mcp_command()
        self.assertFalse(ready)
        self.assertIn("Windows app execution alias", diagnostic)

    def test_posix_uses_python3_command(self):
        with (
            mock.patch.object(setup_environment.platform, "system", return_value="Linux"),
            mock.patch.object(
                setup_environment.shutil,
                "which",
                side_effect=lambda name: "/usr/bin/python3" if name == "python3" else None,
            ),
        ):
            config = setup_environment.build_mcp_config()
        self.assertEqual(config["mcpServers"]["legal_sources"]["command"], "python3")

    def test_configure_preserves_other_mcp_servers(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / ".mcp.json"
            path.write_text(
                json.dumps(
                    {
                        "mcpServers": {
                            "other": {"command": "other-server"},
                            "legal_sources": {"command": "old-python"},
                        }
                    }
                ),
                encoding="utf-8",
            )

            with mock.patch.object(
                setup_environment,
                "python_command",
                return_value=("python3", []),
            ):
                setup_environment.write_mcp_config(path)
            config = json.loads(path.read_text(encoding="utf-8"))

        self.assertEqual(config["mcpServers"]["other"]["command"], "other-server")
        self.assertEqual(
            config["mcpServers"]["legal_sources"]["command"],
            "python3",
        )

    def test_rejects_malformed_existing_mcp_json(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / ".mcp.json"
            path.write_text("{", encoding="utf-8")
            with self.assertRaises(json.JSONDecodeError):
                setup_environment.write_mcp_config(path)

    def test_docker_is_optional_for_mcp_and_q_and_a_setup(self):
        with (
            mock.patch.object(setup_environment.shutil, "which", return_value=None),
            redirect_stdout(io.StringIO()),
        ):
            self.assertTrue(setup_environment.check_docker())

    def test_does_not_pull_image_when_docker_daemon_is_unavailable(self):
        compose_ok = CompletedProcess([], 0, stdout="Compose v2\n", stderr="")
        daemon_down = CompletedProcess([], 1, stdout="", stderr="daemon unavailable")
        with (
            mock.patch.object(setup_environment.shutil, "which", return_value="docker"),
            mock.patch.object(
                setup_environment.subprocess,
                "run",
                side_effect=[compose_ok, daemon_down],
            ) as run,
            redirect_stdout(io.StringIO()),
        ):
            self.assertFalse(setup_environment.check_docker(pull_image=True))
        self.assertEqual(run.call_count, 2)


if __name__ == "__main__":
    unittest.main()
