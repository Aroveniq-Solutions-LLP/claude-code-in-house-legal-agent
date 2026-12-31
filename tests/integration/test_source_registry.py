import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "check_sources", ROOT / "scripts" / "check_sources.py"
)
check_sources = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_sources)


class SourceRegistryTests(unittest.TestCase):
    def test_registry_urls_are_https_and_unique(self):
        sources = check_sources.load_sources()
        self.assertEqual(len(sources), len({source_id for source_id, _ in sources}))
        self.assertTrue(all(url.startswith("https://") for _, url in sources))

    def test_invalid_non_https_registry_url_is_rejected(self):
        original = check_sources.REGISTRY
        try:
            check_sources.REGISTRY = ROOT / "tests" / "fixtures" / "invalid_registry.json"
            with self.assertRaises(ValueError):
                check_sources.load_sources()
        finally:
            check_sources.REGISTRY = original

    def test_https_url_outside_publisher_allowlist_is_rejected(self):
        self.assertFalse(check_sources.is_allowed_source_url("https://example.test/legal.pdf"))
        self.assertFalse(check_sources.is_allowed_source_url("https://indiacode.nic.in.example.test/"))
        self.assertTrue(check_sources.is_allowed_source_url("https://www.owasp.org/"))


if __name__ == "__main__":
    unittest.main()
