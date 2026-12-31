import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class ReportPipelineTests(unittest.TestCase):
    def test_report_and_session_directories_are_present_and_ignored(self):
        ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertTrue((ROOT / "reports").is_dir())
        self.assertTrue((ROOT / "audit_sessions").is_dir())
        self.assertIn("reports/*", ignore)
        self.assertIn("audit_sessions/*", ignore)


if __name__ == "__main__":
    unittest.main()
