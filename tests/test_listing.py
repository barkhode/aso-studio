"""Store fields are validated offline using synthetic, unpublished metadata."""

import json
import tempfile
import unittest
from pathlib import Path

from scripts import listing


class ListingTest(unittest.TestCase):
    def setUp(self):
        self.plan = {
            "locale": "en-US",
            "build": "1.2",
            "brand": "Needle",
            "first_release": True,
            "apple": {
                "name": "Needle: Stitch Counter",
                "subtitle": "Track your rows",
                "keywords": "knit,yarn,work in progress",
                "primary_category": "Productivity",
                "description": "Count your stitches.\nPick up where you left off.",
                "support_url": "https://needle.demo/support",
                "privacy_url": "https://needle.demo/privacy",
            },
            "play": {
                "title": "Needle: Stitch Counter",
                "short_description": "Track your rows",
                "full_description": "Count stitches across projects.",
                "category": "Productivity",
                "tags": ["Crafts", "Tracking"],
                "privacy_url": "https://needle.demo/privacy",
                "contact_email": "support@needle.demo",
            },
        }

    def test_store_limits_and_unicode_units(self):
        # Count characters for copy and UTF-8 bytes for Apple's keyword budget.
        limits = [
            ("apple", "name", "ñ", 30),
            ("apple", "subtitle", "漢", 30),
            ("apple", "keywords", "é", 50),
            ("apple", "promotional_text", "ñ", 170),
            ("apple", "description", "é", 4000),
            ("play", "title", "漢", 30),
            ("play", "short_description", "ü", 80),
            ("play", "full_description", "ñ", 4000),
        ]
        for store, key, char, count in limits:
            with self.subTest(store=store, field=key):
                original = self.plan[store].get(key, "")
                self.plan[store][key] = char * count
                report, _ = listing.audit(self.plan)
                self.assertFalse(report["errors"])
                field = report["fields"][f"{store}.{key}"]
                self.assertEqual(field["count"], field["max"])
                self.plan[store][key] += char
                report, _ = listing.audit(self.plan)
                self.assertTrue(any(f"{store}.{key}" in e for e in report["errors"]))
                self.plan[store][key] = original

    def test_invalid_fields_block_both_stores(self):
        bad = [
            ("apple", "keywords", "knit,,yarn"),
            ("apple", "name", "N"),
            ("apple", "description", "<p>Formatted</p>"),
            ("apple", "support_url", "https://127.0.0.1/help"),
            ("apple", "support_url", "https://needle.demo/help?token=sample"),
            ("play", "privacy_url", "https://needle.demo/policy.pdf"),
            ("play", "privacy_url", "https://guest@needle.demo/policy"),
            ("play", "contact_email", "missing-domain@"),
            ("play", "tags", ["a", "b", "c", "d", "e", "f"]),
            ("play", "video_url", "https://youtu.be/sample?t=60"),
        ]
        with tempfile.TemporaryDirectory() as temp:
            for index, (store, key, value) in enumerate(bad):
                with self.subTest(store=store, key=key, value=value):
                    plan = {**self.plan, store: {**self.plan[store], key: value}}
                    dest = Path(temp) / str(index)
                    report, code = listing.run(plan, dest)
                    self.assertEqual((code, report["status"]), (2, "invalid"))
                    self.assertEqual(list(dest.iterdir()), [dest / "audit.json"])
                    self.assertNotIn("token=sample", json.dumps(report))

    def test_release_notes_depend_on_release_type(self):
        self.plan["first_release"] = False
        report, _ = listing.audit(self.plan)
        self.assertIn("apple.whats_new", report["missing"])
        self.plan["apple"]["whats_new"] = "Resume an unfinished row."
        self.assertEqual(listing.audit(self.plan)[0]["status"], "review_required")
        self.plan["first_release"] = True
        self.assertEqual(listing.audit(self.plan)[0]["status"], "invalid")

    def test_export_preserves_newlines_and_existing_work(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp) / "store"
            report, code = listing.run(self.plan, dest, strict=True)
            self.assertEqual(code, 0, report)
            self.assertFalse(report["published"])
            copy = dest / "apple" / "description.txt"
            self.assertEqual(copy.read_bytes(), self.plan["apple"]["description"].encode())
            self.assertEqual((dest / "play" / "tags.txt").read_bytes(), b"Crafts\nTracking")
            with self.assertRaises(ValueError):
                listing.run(self.plan, dest)
            self.assertEqual(copy.read_bytes(), self.plan["apple"]["description"].encode())

    def test_draft_allows_missing_fields_but_strict_reports_them(self):
        self.plan["apple"].pop("support_url")
        self.plan["apple"]["keywords"] = "KNIT,knit,stitch"
        self.plan["play"]["../unexpected"] = "must stay out of the export"
        with tempfile.TemporaryDirectory() as temp:
            for strict, expected in [(False, 0), (True, 1)]:
                dest = Path(temp) / str(strict)
                report, code = listing.run(self.plan, dest, strict=strict)
                self.assertEqual(code, expected)
                self.assertIn("apple.support_url", report["missing"])
                warnings = " ".join(report["warnings"]).lower()
                self.assertIn("knit", warnings)
                self.assertIn("stitch", warnings)
                self.assertFalse((dest / "unexpected.txt").exists())
