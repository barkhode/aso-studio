"""Marketing evidence stays scoped to a store, country, locale and time window."""

import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import measure, research


class ResearchTest(unittest.TestCase):
    def analyze(self, *entries):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "market.csv"
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=research.FIELDS)
                writer.writeheader()
                for entry in entries:
                    row = dict(kind="term", store="apple", country="US", locale="en-US",
                               source="product audit", as_of="2026-12-01")
                    writer.writerow({**row, **entry})
            return research.analyze([path], "apple", "US", "en-US", today="2026-12-02")

    def test_shortlist_requires_evidence_and_respects_market(self):
        result = self.analyze(
            dict(term="workout timer", fit="core", proof="F1"),
            dict(term=" Workout TIMER ", metric="impressions", value=123,
                 source="ads", scale="paid count"),
            dict(term="workout timer", country="CA", fit="exclude"),
            dict(term="workout timer", store="play", fit="exclude"),
            dict(term="workout timer", locale="es-US", fit="exclude"),
            dict(term="pace", fit="core"),
            dict(term="sleep", fit="exclude"),
            dict(term="history", fit="adjacent", proof="F2"),
            dict(kind="competitor", app_id="A", title="Older", as_of="2026-11-01"),
            dict(kind="competitor", app_id="A", title="Workout timer"),
            dict(kind="competitor", app_id="B", title="Workout timers"),
        )
        timer, history = result["shortlist"]
        self.assertEqual(result["coverage"]["outside_market"], 3)
        self.assertEqual(timer["matching_app_ids"], ["A"])
        self.assertEqual(len(timer["observations"]), 2)
        self.assertEqual(timer["observations"][1]["scale"], "paid count")
        self.assertTrue(timer["has_reported_metric"])
        self.assertFalse(history["has_reported_metric"])
        self.assertEqual(result["needs_review"][0]["term"], "pace")
        self.assertEqual(result["excluded"][0]["term"], "sleep")
        self.assertNotIn("Older", json.dumps(result))

    def test_conflicting_product_fit_is_held_for_review(self):
        result = self.analyze(
            dict(term="timer", fit="adjacent", proof="F01"),
            dict(term="timer", fit="core", proof="F02"),
        )
        self.assertEqual(result["shortlist"], [])
        self.assertEqual(result["needs_review"][0]["fit"], "conflict")

    def test_ambiguous_or_incomplete_observations_fail(self):
        for row in (
            dict(term="intervals", metric="popularity", value=4),
            dict(term="intervals", source="unknown@example.invalid"),
            dict(term="intervals", as_of="2026-12-03"),
            dict(term="intervals", metric="clicks", value="NaN", scale="count"),
        ):
            with self.subTest(row=row), self.assertRaises(ValueError):
                self.analyze(row)
        with self.assertRaises(ValueError):
            self.analyze(
                dict(kind="competitor", app_id="A", title="Timer"),
                dict(kind="competitor", app_id="A", title="Clock"),
            )

    @patch.object(research, "build_opener")
    def test_lookup_keeps_public_title_but_does_not_guess_language(self, opener):
        record = {"trackId": 101, "kind": "software", "trackName": "Sample", "extra": "discard"}
        opener.return_value.open.return_value = io.BytesIO(json.dumps({"results": [record]}).encode())
        result = research.lookup_apple("101", "us")
        self.assertEqual(result["title"], "Sample")
        self.assertIsNone(result["locale"])
        self.assertNotIn("discard", json.dumps(result))


class MeasurementTest(unittest.TestCase):
    segment = dict(storefront="US", locale="en-US", source="search", variant="control",
                   start="2026-12-01", end="2026-12-07", impressions=1000)
    apple = dict(segment, platform="apple", downloads=90, preorders=10)
    play = dict(segment, platform="play", install_clicks=170, open_clicks=52,
                preregister_clicks=0, any_clicks=204)

    def test_conversion_delta_is_separate_from_relative_lift(self):
        variant = dict(self.apple, variant="clock", downloads=105, locale="en_US")
        report = measure.analyze([self.apple, variant])
        self.assertEqual(report["records"][0]["rates_pct"]["store_conversion"], 10)
        self.assertEqual(report["comparisons"][0]["delta"]["store_conversion"],
                         {"percentage_points": 1.5, "relative_pct": 15})

    def test_click_union_cannot_be_derived_by_adding_actions(self):
        rates = measure.analyze([self.play])["records"][0]["rates_pct"]
        self.assertEqual(rates["any_clicks"], 20.4)
        self.assertEqual(rates["install_clicks"], 17)
        unknown = dict(self.play, any_clicks="")
        self.assertNotIn("any_clicks", measure.analyze([unknown])["records"][0]["rates_pct"])
        for total in (169, 223):
            with self.subTest(total=total), self.assertRaises(ValueError):
                measure.analyze([dict(self.play, any_clicks=total)])

    def test_missing_and_zero_are_distinct(self):
        for field in ("preorders", "downloads", "impressions"):
            with self.subTest(field=field):
                unknown = dict(self.apple, **{field: ""})
                row = measure.analyze([unknown])["records"][0]
                self.assertIsNone(row["rates_pct"]["store_conversion"])
        zero = dict(self.apple, downloads=0, preorders=0)
        variant = dict(self.apple, variant="new")
        report = measure.analyze([zero, variant])
        self.assertEqual(report["records"][0]["rates_pct"]["store_conversion"], 0)
        self.assertIsNone(report["comparisons"][0]["delta"]["store_conversion"]["relative_pct"])

    def test_wrong_store_and_duplicate_records_fail(self):
        for rows in (
            [dict(self.apple, install_clicks=1)],
            [dict(self.play, downloads=1)],
            [self.play, self.play],
        ):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                measure.analyze(rows)

    def test_exposures_must_match_and_mix_changes_are_flagged(self):
        variant = dict(self.apple, source="browse", variant="clock", impressions=3000)
        report = measure.analyze([self.apple, variant])
        self.assertEqual(report["comparisons"], [])
        self.assertIn("mismatched_segments", report["mix_checks"][0]["flags"])
        report = measure.analyze([
            self.apple, variant, dict(self.apple, variant="clock"), dict(self.apple, source="browse"),
        ])
        self.assertEqual(report["mix_checks"][0]["largest_share_shift_pp"], 25)
        self.assertIn("segment_mix_shift", report["mix_checks"][0]["flags"])

    def test_adjacent_periods_must_be_equal_and_nonoverlapping(self):
        for start, end, count in (("08", "14", 1), ("07", "13", 0), ("08", "12", 0), ("09", "15", 0)):
            with self.subTest(start=start, end=end):
                next_week = dict(self.apple, start=f"2026-12-{start}", end=f"2026-12-{end}")
                report = measure.analyze([self.apple, next_week])
                self.assertEqual(len(report["comparisons"]), count)
