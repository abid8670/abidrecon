"""Tests for the live dependency audit and SEO endpoints."""

import unittest

from recon_web.app import app
from recon_web.environment import environment_report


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
        for text in ("AbidRecon", "Abid Iqbal", "ISO/IEC 27001", "application/ld+json", "og:title"):
            self.assertIn(text, html)


if __name__ == "__main__":
    unittest.main()
