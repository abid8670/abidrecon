"""Unit tests for validation and the tool registry."""

import sys
import unittest
from pathlib import Path

try:  # package import when run from the parent workspace
    from recon_web.config import SETTINGS
    from recon_web.engine import TOOLS_BY_ID, tool_metadata
    from recon_web.utils import is_ip, validate_target
except ImportError:  # repo-root import (cloned GitHub repo / Vercel)
    ROOT = Path(__file__).resolve().parents[1]
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from config import SETTINGS
    from engine import TOOLS_BY_ID, tool_metadata
    from utils import is_ip, validate_target


class TestValidation(unittest.TestCase):
    def test_accepts_domains_and_ips(self):
        self.assertEqual(validate_target("Example.com"), "example.com")
        self.assertEqual(validate_target("  scanme.nmap.org.  "), "scanme.nmap.org")
        self.assertEqual(validate_target("192.168.1.1"), "192.168.1.1")
        self.assertTrue(is_ip("10.0.0.1"))
        self.assertFalse(is_ip("example.com"))

    def test_rejects_injection_and_urls(self):
        for bad in [
            "example.com; whoami",
            "https://example.com",
            "example.com/path",
            "$(id)",
            "a b",
            "",
            "-",
            "a" * 300 + ".com",
        ]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    validate_target(bad)


class TestRegistry(unittest.TestCase):
    def test_ten_tools_registered(self):
        metadata = tool_metadata()
        self.assertEqual(len(metadata), 10)
        ids = {tool["id"] for tool in metadata}
        self.assertEqual(ids, set(TOOLS_BY_ID))

    def test_every_tool_has_a_plain_english_intro(self):
        for tool in tool_metadata():
            with self.subTest(tool=tool["id"]):
                self.assertGreaterEqual(len(tool["description"]), 30)
                self.assertTrue(tool["description"].endswith("."))

    def test_active_tools_are_marked(self):
        active = {t["id"] for t in tool_metadata() if t["category"] == "active"}
        self.assertEqual(active, {"ping", "traceroute", "nmap"})

    def test_tool_result_shape(self):
        result = TOOLS_BY_ID["dns"].fn("localhost", SETTINGS)
        data = result.to_dict()
        for key in ("tool", "title", "target", "category", "status", "data", "raw", "duration"):
            self.assertIn(key, data)


if __name__ == "__main__":
    unittest.main()
