"""Exercise the public CLI and private file boundaries without credentials."""

import hashlib
import json
import os
import plistlib
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts import scan


ROOT = Path(__file__).resolve().parents[1]


class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name).resolve()

    def write(self, name, content):
        path = self.work / name
        path.parent.mkdir(exist_ok=True, parents=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
        return path

    def cli(self, *args, entry="scripts/studio.py", stdin="", expected=0):
        result = subprocess.run(
            [sys.executable, "-B", ROOT / entry, *args],
            cwd=self.work,
            capture_output=True,
            input=stdin,
            encoding="utf-8",
            timeout=30,
        )
        self.assertEqual(result.returncode, expected, result.stderr or result.stdout)
        return result.stdout.splitlines()


class SourceScanTest(WorkspaceTest):
    def test_release_candidates_are_distinct_from_test_only_screens(self):
        self.write(
            "app/ios/Main.swift",
            "@main struct MainApp: App {}\n"
            "struct CartView: View {\n"
            "    NavigationLink(destination: PaywallView())\n"
            "    requestReview()\n"
            "}\n",
        )
        self.write("app/ios/UITests/Sample.swift", "struct MockView: View {}")
        self.write(
            "app/ios/Info.plist",
            plistlib.dumps({"CFBundleDisplayName": "Private name"}, fmt=plistlib.FMT_BINARY),
        )
        self.write("app/android/AndroidManifest.xml", '<application android:label="@string/app_name"/>')
        self.write("app/android/Main.kt", "class HomeActivity: ComponentActivity() {}")
        self.write("app/android/res/values-es-rMX/strings.xml", '<string name="app_name">Tienda</string>')
        self.write("app/pubspec.yaml", "dependencies:\n  flutter:\n    sdk: flutter")
        self.write("app/main.dart", "class CartPage extends StatelessWidget {}")
        self.write("app/package.json", '{"dependencies":{"expo":"1","react-native":"1"}}')
        self.write("app/screens.tsx", "export const OrdersScreen = () => <View/>")
        self.cli("scan", "app", "--out", "scan.json")
        index = self.work / "scan.json"
        self.assertEqual(stat.S_IMODE(index.stat().st_mode), 0o600)
        raw = index.read_text(encoding="utf-8")
        result = json.loads(raw)
        self.assertTrue(
            {"Apple candidate", "Android candidate", "Flutter", "Expo", "React Native"}
            <= set(result["stacks"])
        )
        features = {item["candidate"]: item for item in result["features"]}
        self.assertTrue({"HomeActivity", "CartPage", "OrdersScreen"} <= features.keys())
        self.assertEqual(features["MockView"]["state"], "test_only")
        self.assertEqual(features["CartView"]["state"], "unverified")
        self.assertEqual(features["CartView"]["line"], 2)
        self.assertIn("es-MX", result["locales"])
        self.assertTrue({"route", "review", "paywall"} <= result["signals"].keys())
        self.assertNotIn("Private name", raw)
        self.assertNotIn("Tienda", raw)
        self.cli("scan", "app", "--out", "scan.json", expected=2)
        self.assertEqual(index.read_text(encoding="utf-8"), raw)

    def test_sensitive_directories_and_links_stay_out_of_index(self):
        hidden = "struct ExcludedView: View {}"
        for folder in ("node_modules", "Pods", "secrets", ".hidden", "build"):
            self.write(f"app/{folder}/Bad.swift", hidden)
        self.write("app/Good.swift", 'struct SafeView: View { let text = "private sample" }')
        outside = self.write("private/Outside.swift", hidden)
        app = self.work / "app"
        os.link(outside, app / "Hard.swift")
        (app / "Linked.swift").symlink_to(outside)
        (app / "More").symlink_to(outside.parent, target_is_directory=True)
        report = json.dumps(scan.scan(app))
        self.assertIn("SafeView", report)
        self.assertNotIn("ExcludedView", report)
        self.assertNotIn("private sample", report)

    def test_scan_will_not_follow_an_output_symlink(self):
        self.write("app/Main.swift", "struct HomeView: View {}")
        untouched = self.write("existing.txt", "Keep me")
        (self.work / "out.json").symlink_to(untouched)
        self.cli("scan", "app", "--out", "out.json", expected=2)
        self.assertEqual(untouched.read_bytes(), b"Keep me")


class ApiTest(WorkspaceTest):
    def test_json_lines_recovers_after_bad_input(self):
        self.write("app/Main.swift", "struct HomeView: View {}")
        requests = [
            "{",
            '{"id":"duplicate","op":"scan","op":"init","args":["unused"]}',
            '{"id":"unknown","op":"unsupported"}',
            '{"id":"bad-args","op":"scan","args":"app"}',
            '{"id":"ok","op":"scan","args":["app"]}',
        ]
        for entry in ("scripts/studio.py", "ASO-Studio.py"):
            with self.subTest(entry=entry):
                lines = self.cli("api", entry=entry, stdin="\n".join(requests) + "\n")
                answers = [json.loads(line) for line in lines]
                self.assertEqual(len(answers), len(requests))
                self.assertEqual([a["code"] for a in answers], [2, 2, 2, 2, 0])
                self.assertFalse((self.work / "unused").exists())
                self.assertEqual(answers[-1]["id"], "ok")
                self.assertTrue(answers[-1]["ok"])
                self.assertEqual(answers[-1]["result"]["features"][0]["candidate"], "HomeView")

    def test_standalone_metadata_batch_from_a_different_directory(self):
        self.write("inputs/batch.json", '{"listing":"copy.json"}')
        self.write(
            "inputs/copy.json",
            '{"locale":"en-US","brand":"Needle","build":"12","apple":{"name":"Needle"}}',
        )
        self.cli("build", "inputs/batch.json", "review", entry="ASO-Studio.py")
        out = self.work / "review"
        manifest = json.loads((out / "manifest.json").read_bytes())
        self.assertIn("apple.privacy_url", manifest["review"])
        self.assertIn("review.html", manifest["files"])
        self.assertEqual((out / "metadata/apple/name.txt").read_bytes(), b"Needle")
        for name, digest in manifest["files"].items():
            self.assertEqual(hashlib.sha256((out / name).read_bytes()).hexdigest(), digest)
        self.cli("build", "inputs/batch.json", "review", expected=1)

    def test_batch_rejects_escaped_inputs_before_rendering(self):
        self.write("outside.json", '{"locale":"en-US","build":"1","play":{"title":"Sample"}}')
        self.write("inputs/batch.json", '{"listing":"../outside.json"}')
        self.cli("build", "inputs/batch.json", "review", expected=1)
        self.assertFalse((self.work / "review").exists())

    def test_batch_cannot_mix_builds_or_languages(self):
        self.write("inputs/batch.json", '{"listing":"copy.json","creative":["art.json"]}')
        self.write("inputs/copy.json", '{"locale":"en-US","build":"1","play":{"title":"Sample"}}')
        for build, locale in (("2", "en-US"), ("1", "fr-FR")):
            with self.subTest(build=build, locale=locale):
                art = dict(platform="play", device="phone", build=build, locale=locale, source_kind="demo")
                self.write("inputs/art.json", json.dumps(art))
                self.cli("build", "inputs/batch.json", "review", expected=1)
                self.assertFalse((self.work / "review").exists())
