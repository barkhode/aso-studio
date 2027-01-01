"""Verify the published campaign references, downloads and local interactions."""
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import shutil
import unittest
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs"


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in {"href", "src"} and value and not urlsplit(value).scheme:
                self.links.add(value)
            if key == "id":
                self.ids.add(value)


class SiteTest(unittest.TestCase):
    def test_local_references_and_downloads(self):
        page = Page()
        page.feed((SITE / "index.html").read_text(encoding="utf-8"))
        plugin = ROOT / "plugins" / "aso-studio" / ".codex-plugin" / "plugin.json"
        version = json.loads(plugin.read_text(encoding="utf-8"))["version"]
        packages = {"packages/aso-studio-" + host + "-" + version + ".zip"
                    for host in ("claude", "openai")}
        packages.add("packages/SHA256SUMS")
        # Pages creates the archives and checksum file just before deployment.
        self.assertEqual({v for v in page.links if v.startswith("packages/")}, packages)
        for value in page.links - packages:
            if value.startswith("#"):
                self.assertIn(value[1:], page.ids)
            else:
                self.assertTrue((SITE / value).is_file(), value)
        ET.parse(SITE / "media" / "hero.svg")


@unittest.skipUnless(os.environ.get("ASO_TEST_MEDIA") == "1", "Enable ASO_TEST_MEDIA for Chromium")
class SiteInteractionTest(unittest.TestCase):
    def test_gallery_listing_and_install(self):
        from playwright.sync_api import sync_playwright

        executable = os.environ.get("ASO_CHROMIUM") or shutil.which("chromium") or shutil.which("google-chrome")
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=executable)
            page = browser.new_page(offline=True)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto((SITE / "index.html").as_uri())
            for width in (360, 1280):
                page.set_viewport_size({"width": width, "height": 840})
                for name in ("studio", "track", "race"):
                    button = page.locator(f'[data-look="{name}"]')
                    button.click()
                    self.assertEqual(button.get_attribute("aria-pressed"), "true")
                    page.locator("#art").evaluate("img => img.decode()")
                    self.assertEqual(page.locator("#full").get_attribute("href"),
                                     page.locator("#art").get_attribute("src"))
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                page.locator("#compare").click()
                self.assertTrue(page.locator("#gallery").is_visible())
                self.assertEqual(page.locator("#gallery img").count(), 3)
                page.keyboard.press("Escape")
            page.locator("#terms").fill("ñ,á")
            self.assertIn("5 / 100 bytes", page.locator("#kc").inner_text())
            page.locator("#name").fill("X" * 31)
            self.assertIn("2–30", page.locator("#message").inner_text())
            for agent in ("codex", "claude", "cli"):
                page.locator(f'[data-target="{agent}"]').click()
                suffix = "--help" if agent == "cli" else "install --target " + agent
                self.assertTrue(page.locator("#cmd").inner_text().endswith(suffix))
            self.assertEqual(errors, [])
            browser.close()


if __name__ == "__main__":
    unittest.main()
