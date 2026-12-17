"""Tests for the live dependency audit, reports, SEO and Vercel files."""

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

try:  # package import when run from the parent workspace
    from recon_web.app import app
    from recon_web.environment import environment_report
except ImportError:  # repo-root import (cloned GitHub repo / Vercel)
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    from app import app
    from environment import environment_report


class TestEnvironment(unittest.TestCase):
    def test_every_tool_is_documented(self):
        report = environment_report()
        self.assertEqual(report["summary"]["total"], 10)
        self.assertEqual(len({item["tool"] for item in report["tools"]}), 10)
        for item in report["tools"]:
            with self.subTest(tool=item["tool"]):
                self.assertTrue(item["requirement"])
                self.assertTrue(item["install_windows"])
                self.assertTrue(item["install_linux"])
                self.assertTrue(item["fallback"])
                self.assertGreaterEqual(len(item["steps"]), 3)
                self.assertIn(item["status"], ("ready", "fallback"))

    def test_api_and_crawler_endpoints(self):
        client = app.test_client()
        response = client.get("/api/environment")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["summary"]["total"], 10)
        self.assertEqual(client.get("/health").json["service"], "AbidRecon")
        self.assertEqual(client.get("/robots.txt").status_code, 200)
        self.assertEqual(client.get("/sitemap.xml").status_code, 200)

    def test_homepage_contains_brand_and_seo(self):
        client = app.test_client()
        html = client.get("/").get_data(as_text=True)
        for text in (
            "AbidRecon",
            "Abid Iqbal",
            "ISO/IEC 27001",
            "application/ld+json",
            "og:title",
            "downloadPdf",
            "google_translate_element",
        ):
            self.assertIn(text, html)

    def test_pdf_report_endpoint(self):
        client = app.test_client()
        payload = {
            "target": "example.com",
            "results": [
                {
                    "tool": "dns",
                    "title": "DNS Lookup",
                    "target": "example.com",
                    "status": "ok",
                    "engine": "native",
                    "duration": 0.2,
                    "summary": "2 A · 0 AAAA",
                    "data": {"a_records": ["104.20.23.154"]},
                    "raw": "A records:\n104.20.23.154",
                }
            ],
        }
        response = client.post("/api/report.pdf", json=payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "application/pdf")
        self.assertTrue(response.data.startswith(b"%PDF"))
        self.assertIn(b"abidrecon_report.pdf", response.headers["Content-Disposition"].encode())

    def test_vercel_ready_files(self):
        for name in ("vercel.json", "api/index.py", "requirements.txt"):
            self.assertTrue((REPO_ROOT / name).is_file(), name)
        config = json.loads((REPO_ROOT / "vercel.json").read_text(encoding="utf-8"))
        self.assertEqual(config["builds"][0]["src"], "api/index.py")
        requirements = (REPO_ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
        self.assertIn("fpdf2", requirements)
        self.assertIn("flask", requirements)
        report = environment_report()
        self.assertIn("fpdf", report["packages"])


if __name__ == "__main__":
    unittest.main()
