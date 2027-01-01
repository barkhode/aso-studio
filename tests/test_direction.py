"""Offline creative briefs, brand isolation and palette guarantees."""
import json
import unittest

from scripts.creative import contrast
from scripts.direction import LIBRARY, recommend


def ids(plan):
    return [item["id"] for item in recommend(plan)]


class DirectionTests(unittest.TestCase):
    def test_every_category_can_lead_and_returns_three_distinct_ideas(self):
        categories = {
            "education": "playful-3d", "journal": "editorial", "navigation": "panorama",
            "utilities": "product", "film": "cinematic", "sports": "swiss",
            "games": "gamified", "jewelry": "luxury",
        }
        self.assertEqual(set(categories.values()), set(LIBRARY))
        for category, first in categories.items():
            with self.subTest(category=category):
                result = recommend({"brand": {"category": category}})
                self.assertEqual(result[0]["id"], first)
                self.assertEqual(result[0]["signals"], ["category"])
                self.assertEqual(len(result), 3)
                self.assertEqual(len({item["id"] for item in result}), 3)
                self.assertEqual(len({item["composition"] for item in result}), 3)
                self.assertEqual(json.loads(json.dumps(result)), result)
                for item in result:
                    for field in ("rationale", "motif", "prompt", "reference", "type", "review"):
                        self.assertTrue(item[field])

    def test_audience_voice_and_screen_copy_each_influence_selection(self):
        self.assertEqual(ids({"brand": {"audience": "Outdoor RUNNERS"}})[0], "panorama")
        self.assertEqual(ids({"brand": {"voice": "Refined, understated."}})[0], "luxury")
        self.assertEqual(ids({"shots": [{"headline": "Track your interval\ntimer"}]})[0], "swiss")
        self.assertEqual(ids({"brand": {"category": "sports"}}), ["swiss", "product", "panorama"])
        self.assertEqual(ids({"brand": {"name": "Pet"}})[0], "playful-3d")
        self.assertEqual(ids({"brand": {"name": "Carpet"}}), ids({}))
        self.assertEqual(ids({"brand": {"category": "sports"}, "shots": [
            {"headline": "Diary", "alt": "journal"}] * 10})[0], "swiss")

    def test_blank_brief_and_ordered_pins_are_reproducible_and_independent(self):
        self.assertEqual(ids({}), ["product", "editorial", "panorama"])
        self.assertTrue(all(item["selection"] == "fallback" for item in recommend({})))
        order = ["cinematic", "luxury", "product"]
        plan = {"directions": order, "brand": {"category": "sports"}}
        self.assertEqual(ids(plan), order)
        current = recommend(plan)
        self.assertTrue(all(item["selection"] == "explicit" for item in current))
        current[0]["palette"]["bg"] = "changed"
        current[0]["signals"].append("changed")
        self.assertNotIn("changed", json.dumps(recommend(plan)))

    def test_brand_precedes_sampled_colors_and_tints_remain_distinct(self):
        plan = {"brand": {"category": "sports", "colors": ["#DAFF4C"]}}
        sampled = ["#111216", "#f9f8f3", "#deff50", "#ad9cfe", "#ad9cfe"]
        palette = recommend(plan, sampled)[0]["palette"]
        self.assertEqual(palette, {"bg": "#111216", "ink": "#f9f8f3",
                                   "accent": "#daff4c", "secondary": "#ad9cfe"})
        self.assertEqual(plan["brand"]["colors"], ["#DAFF4C"])
        self.assertEqual(sampled[2], "#deff50")

    def test_screen_samples_alone_can_drive_palette(self):
        item = recommend({}, ["#fafafa", "#202024", "#2865ce"])[0]
        self.assertEqual(item["palette"]["bg"], "#fafafa")
        self.assertEqual(item["palette"]["accent"], "#2865ce")
        self.assertIn("#2865ce", item["prompt"])

    def test_extreme_and_low_contrast_inputs_across_every_style(self):
        keys = list(LIBRARY)
        for i, style in enumerate(keys):
            order = [style, keys[(i + 1) % len(keys)], keys[(i + 2) % len(keys)]]
            for bg in ["#000000", "#767676", "#808080", "#ffffff"]:
                with self.subTest(style=style, bg=bg):
                    item = recommend({"directions": order}, [bg, "#ffff00", "#091140"])[0]
                    colors = item["palette"]
                    for key, threshold in (("ink", 4.5), ("accent", 3), ("secondary", 3)):
                        self.assertGreaterEqual(contrast(colors["bg"], colors[key]), threshold)

    def test_raw_brand_and_copy_never_enter_art_prompts(self):
        private = "Private-5521"
        plan = {"brand": {"name": private}, "shots": [{"headline": "Journal " + private}]}
        self.assertNotIn(private, json.dumps(recommend(plan)))

    def test_invalid_inputs_raise_actionable_errors(self):
        for bad in [None, "product", ["product"], ["product", "product", "luxury"],
                    ["product", "luxury", "nope"], ["product", "luxury", {}]]:
            with self.subTest(order=bad), self.assertRaisesRegex(ValueError, "directions"):
                recommend({"directions": bad})
        for bad in [None, "#cccccc", ["#fef"], ["#bc4211 "], [2], ["red"], ["#000000;"]]:
            with self.subTest(colors=bad), self.assertRaisesRegex(ValueError, "brand.colors"):
                recommend({"brand": {"colors": bad}})
        for bad in [None, [], {"brand": None}, {"brand": {"voice": []}}, {"shots": "bad"},
                    {"shots": [[]]}, {"shots": [{"alt": 33}]}]:
            with self.subTest(plan=bad), self.assertRaises(ValueError):
                recommend(bad)
        with self.assertRaisesRegex(ValueError, "samples"):
            recommend({}, ["bogus"])


if __name__ == "__main__":
    unittest.main()
