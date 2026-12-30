"""The optional rendering test uses a generated signal and never accesses a device."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import capture, creative, video


class MediaGuardTest(unittest.TestCase):
    def test_apple_duration_is_checked_before_rounding_and_encoding(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            plan = root / "video.json"
            for duration in (14.99, 30.01):
                with self.subTest(seconds=duration):
                    spec = dict(platform="apple", device="iphone", source_kind="demo",
                                build="1", locale="en-US", clips=[{"duration": duration}])
                    plan.write_text(json.dumps(spec), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "duration"):
                        video.render(plan, root / "result")
                    self.assertFalse((root / "result").exists())

    def test_image_and_video_sources_must_stay_under_plan_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            allowed = root / "inputs"
            allowed.mkdir()
            image = root / "private.png"
            image.write_bytes(b"\x89PNG\r\n\x1a\n")
            (allowed / "picture.png").symlink_to(image)
            (root / "private.mp4").touch()
            with self.assertRaises(ValueError):
                creative.img(allowed, "picture.png", {})
            with self.assertRaises(ValueError):
                video.local(allowed, "../private.mp4", [".mp4"])

    @patch.object(capture, "run")
    def test_ambiguous_simulator_requires_selection(self, run):
        devices = [{"state": "Booted", "udid": i} for i in ("one", "two")]
        run.return_value = json.dumps({"devices": {"ios": devices}}).encode()
        with self.assertRaises(ValueError):
            capture.target("ios", None)
        self.assertEqual(capture.target("ios", "two"), "two")

    @patch.object(capture, "run")
    def test_unauthorized_android_device_is_excluded(self, run):
        run.return_value = b"List of devices attached\nserial1 unauthorized\nserial2 device\n"
        self.assertEqual(capture.target("android", None), "serial2")
        with self.assertRaises(ValueError):
            capture.target("android", "serial1")


@unittest.skipUnless(os.getenv("ASO_TEST_MEDIA") == "1", "Set ASO_TEST_MEDIA=1 to render locally")
class MediaRenderTest(unittest.TestCase):
    def test_synthetic_demo_remains_separate_from_device_outputs(self):
        from playwright.sync_api import sync_playwright

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=540x960:rate=30",
                    "-t", "2", "-c:v", "libx264", "sample.mp4",
                    "-frames:v", "1", "-threads", "1", "sample.png",
                ],
                check=True, cwd=root, timeout=30,
            )
            common = dict(platform="play", device="phone", source_kind="demo", locale="en-US", build="1")
            plan = root / "video.json"
            clips = [{"file": "sample.mp4", "duration": 1.5}]
            plan.write_text(json.dumps(dict(common, clips=clips)), encoding="utf-8")
            qa = video.render(plan, root / "preview")
            self.assertTrue(all(qa["checks"].values()))
            self.assertEqual(qa["status"], "DEMO_ONLY")
            self.assertTrue((root / "preview/demo-preview.mp4").is_file())
            self.assertTrue((root / "preview/poster.png").is_file())
            art = dict(common, shots=[
                {"file": "sample.png", "headline": "Check colors", "alt": "Test signal"},
                {"file": "sample.png", "headline": "Read labels", "alt": "Repeated signal"},
            ])
            with sync_playwright() as browser:
                result = creative.render(browser, art, root, root / "art")
            screen = result["files"]["screen-01.png"]
            self.assertEqual((screen["width"], screen["height"]), (1080, 1920))
            self.assertTrue((root / "art/demo-only/screen-01.png").is_file())
            self.assertFalse((root / "art/draft").exists())
