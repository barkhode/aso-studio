import json
import unittest

from scripts.critique import evaluate


def gallery():
    captions = ["Interval timer.", "40s on.\n20s off.", "Catch your breath."]
    return [dict(headline=caption, layout=layout, contrast=7, font_ratio=.12, visible=.34,
                 clipped=False, focus_ok=True, brand_match=True, verified=True,
                 evidence="Timer screen on the approved test build", file=f"{layout}.png",
                 alt="Timer on a test workout", custom_art=False, motif="interval")
            for caption, layout in zip(captions, ("dial", "cards", "next"))]


class CritiqueTests(unittest.TestCase):
    def test_realistic_interval_split_is_not_a_rank(self):
        frames = gallery()
        report = evaluate(frames)
        self.assertTrue(report["passed"])
        self.assertTrue(report["human_review_required"])
        self.assertEqual(report["breakdown"], report["weights"])
        self.assertEqual(list(report["weights"].values()), [20, 15, 15, 15, 15, 10, 10])
        self.assertEqual((report["score"], report["target"]), (100, 90))
        self.assertEqual(report, json.loads(json.dumps(evaluate(frames))))
        self.assertEqual(report["retry"], [])

    def test_visual_score_cannot_waive_evidence_or_claims(self):
        for change in ({"verified": False}, {"verified": "true"}, {"verified": 1},
                       {"evidence": ""}, {"evidence": "TODO"}, {"evidence": "N/A"},
                       {"evidence": None}, {"alt": ""}, {"headline": "＃１ timer"},
                       {"copy": "4.9\nSTARS"}, {"copy": "Best HIIT app"}, {"alt": "★★★★★"},
                       {"copy": "Five‑star app"}, {"copy": "4.8/5"},
                       {"copy": "5-star app"}, {"copy": "1M+ downloads"}, {"copy": "FREE today"},
                       {"headline": "Guaranteed results"}, {"headline": "No. 1 app"}):
            with self.subTest(change=change):
                frames = gallery()
                frames[0].update(change)
                report = evaluate(frames, 0)
                self.assertTrue(report["visual_ok"])
                self.assertFalse(report["evidence_ok"])
                self.assertFalse(report["passed"])
                self.assertTrue(report["must_fix"])
                self.assertFalse(report["retry"])

    def test_critical_geometry_even_on_last_frame_blocks_any_target(self):
        for field, value, action in (("clipped", True, "fit"), ("focus_ok", False, "fit"),
                                     ("visible", .09, "enlarge_ui"), ("contrast", 2.9, "boost_contrast"),
                                     ("font_ratio", .064, "enlarge_type")):
            with self.subTest(field=field):
                frames = gallery() * 3 + [gallery()[0]]
                frames[-1][field] = value
                report = evaluate(frames, 0)
                self.assertTrue(report["evidence_ok"])
                self.assertFalse(report["passed"])
                self.assertTrue(report["must_fix"])
                self.assertIn(dict(frame=10, action=action), report["retry"])

    def test_repeated_composition_has_an_actionable_retry(self):
        frames = gallery()
        for frame in frames:
            frame["layout"] = "dial"
        report = evaluate(frames)
        self.assertLess(report["score"], 90)
        self.assertEqual(report["retry"], [{"frame": n, "action": "vary_layout"} for n in (2, 3)])
        self.assertFalse(report["passed"])
        self.assertTrue(evaluate(frames, report["score"])["passed"])

    def test_opening_weakness_matters_and_can_be_repaired(self):
        frames = gallery()
        frames[0].update(contrast=3.2, font_ratio=.072)
        report = evaluate(frames)
        self.assertEqual(report["breakdown"]["thumbnail_readability"], 0)
        self.assertFalse(report["visual_ok"])
        self.assertEqual(report["must_fix"], [])
        frames[0].update(contrast=4.5, font_ratio=.085)
        self.assertTrue(evaluate(frames)["passed"])

    def test_color_shift_and_repeated_capture_reduce_score(self):
        frames = gallery()
        frames[-1].update(brand_match=False, motif="unrelated", file=frames[0]["file"])
        result = evaluate(frames)
        self.assertLess(result["breakdown"]["brand_consistency"], 15)
        self.assertLess(result["breakdown"]["originality"], 20)
        self.assertIn(dict(frame=3, action="match_brand"), result["retry"])
        self.assertTrue(any("repeated capture" in note for note in result["issues"]))

    def test_reject_invalid_measurements_and_empty_gallery(self):
        for bad in (None, [], {}, [None]):
            with self.assertRaises(ValueError):
                evaluate(bad)
        for target in (-1, True, 101, 90.5):
            with self.assertRaises(ValueError):
                evaluate(gallery(), target)
        for field, value in (("clipped", 0), ("brand_match", "false"), ("contrast", float("inf")),
                             ("visible", float("nan")), ("visible", 1.5), ("font_ratio", True),
                             ("copy", {}), ("file", ""), ("headline", "  ")):
            with self.subTest(field=field):
                frames = gallery()
                frames[0][field] = value
                with self.assertRaises(ValueError):
                    evaluate(frames)


if __name__ == "__main__":
    unittest.main()
