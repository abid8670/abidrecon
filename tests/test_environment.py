"""Tests for the live dependency audit, reports, SEO and Vercel files."""

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]

try:  # package import when run from the parent workspace
    from recon_web import run as launcher
    from recon_web.app import app
    from recon_web.environment import environment_report
except ImportError:  # repo-root import (cloned GitHub repo / Vercel)
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    import run as launcher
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

    def test_homepage_is_simple_and_points_to_setup(self):
        client = app.test_client()
        html = client.get("/").get_data(as_text=True)
        self.assertIn('href="/setup"', html)
        self.assertIn('href="/about"', html)
        self.assertIn("RECON_TOOLS", html)
        self.assertIn("Open the console", html)
        for leaked in ("envGrid", "tool-details", "install_windows", "RECON_ENV"):
            self.assertNotIn(leaked, html, leaked)

    def test_setup_page_documents_dependencies_and_steps(self):
        client = app.test_client()
        response = client.get("/setup")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        for text in (
            "SETUP &amp; DEPENDENCIES",
            "python run.py",
            "requirements.txt",
            "Re-run audit",
            "Vercel",
            'href="/about"',
            "Add python.exe to PATH",
            "google_translate_element",
        ):
            self.assertIn(text, html)
        self.assertEqual(html.count('class="env-card"'), 10)
        for item in environment_report()["tools"]:
            self.assertIn(f'id="tool-{item["tool"]}"', html)
            self.assertIn(item["requirement"], html)
            self.assertIn(item["fallback"], html)

    def test_about_page_explains_app_and_maker(self):
        client = app.test_client()
        response = client.get("/about")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        for text in (
            "About <span class=\"gradient\">AbidRecon</span>",
            "Abid Iqbal",
            "ISO/IEC 27001",
            "Authorized testing only",
            "Python",
            "Flask",
            "python run.py",
            'href="/setup"',
            'href="/"',
            "google_translate_element",
        ):
            self.assertIn(text, html)

    def test_sitemap_lists_all_pages(self):
        client = app.test_client()
        body = client.get("/sitemap.xml").get_data(as_text=True)
        for path in ("/</loc>", "/setup</loc>", "/about</loc>"):
            self.assertIn(path, body)

    def test_html_report_endpoint_carries_maker(self):
        client = app.test_client()
        payload = {
            "target": "example.com",
            "results": [
                {
                    "tool": "dns",
                    "title": "DNS Lookup",
                    "target": "example.com",
                    "status": "ok",
                    "duration": 0.2,
                    "summary": "2 A",
                    "data": {"a_records": ["104.20.23.154"]},
                    "raw": "A records:\n104.20.23.154",
                }
            ],
        }
        response = client.post("/api/report", json=payload)
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response.headers["Content-Disposition"])
        html = response.get_data(as_text=True)
        self.assertIn("Abid Iqbal", html)
        self.assertIn("example.com", html)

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
        for name in ("vercel.json", "api/index.py", "requirements.txt", "run.py", ".python-version"):
            self.assertTrue((REPO_ROOT / name).is_file(), name)
        config = json.loads((REPO_ROOT / "vercel.json").read_text(encoding="utf-8"))
        self.assertNotIn("builds", config)
        self.assertEqual(config["rewrites"][0]["destination"], "/api")
        self.assertEqual(config["functions"]["api/index.py"]["maxDuration"], 60)
        excluded = config["functions"]["api/index.py"]["excludeFiles"]
        self.assertNotIn("templates", excluded)
        self.assertNotIn("static", excluded)
        requirements = (REPO_ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
        self.assertIn("fpdf2", requirements)
        self.assertIn("flask", requirements)
        report = environment_report()
        self.assertIn("fpdf", report["packages"])

    def test_launcher_reports_missing_packages(self):
        with mock.patch.object(launcher.importlib.util, "find_spec", return_value=None):
            self.assertEqual(launcher.missing_packages(), ["Flask", "requests", "fpdf2"])
        with mock.patch.object(launcher.importlib.util, "find_spec", return_value=object()):
            self.assertEqual(launcher.missing_packages(), [])

    def test_launcher_auto_installs_missing_dependencies(self):
        with mock.patch.object(
            launcher.importlib.util, "find_spec", return_value=None
        ), mock.patch.object(
            launcher.subprocess, "check_call"
        ) as check_call, mock.patch("builtins.print"):
            launcher.ensure_dependencies()
        check_call.assert_called_once()
        command = check_call.call_args.args[0]
        self.assertEqual(command[1:5], ["-m", "pip", "install", "--disable-pip-version-check"])
        self.assertIn("-r", command)
        self.assertTrue(command[-1].endswith("requirements.txt"))

    def test_launcher_skips_install_when_dependencies_exist(self):
        with mock.patch.object(
            launcher.importlib.util, "find_spec", return_value=object()
        ), mock.patch.object(launcher.subprocess, "check_call") as check_call:
            launcher.ensure_dependencies()
        check_call.assert_not_called()


if __name__ == "__main__":
    unittest.main()
