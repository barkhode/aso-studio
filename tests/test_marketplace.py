"""Offline checks for the files a directory user actually installs."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/aso-studio"
SKILL = PLUGIN / "skills/aso-studio"


class MarketplaceTests(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.work = Path(home.name)
        self.installed = self.work / "separate path" / "aso-studio"
        shutil.copytree(SKILL, self.installed)
        self.runner = self.installed / "scripts/studio.py"

    def invoke(self, *args, code=0):
        p = subprocess.run([sys.executable, "-B", *map(str, args)], cwd=self.work,
                           capture_output=True, text=True, timeout=30,
                           env={**os.environ, "HOME": str(self.work), "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(p.returncode, code, p.stderr or p.stdout)
        return p

    def test_discovery_and_publisher(self):
        claude = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
        codex = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text())
        paths = json.loads((ROOT / "skills.sh.json").read_text())["paths"]
        self.assertEqual((ROOT / paths[0]).resolve(), SKILL.parent.resolve())
        self.assertEqual(claude["name"], "barkhode")
        self.assertEqual(codex["name"], "barkhode")
        self.assertEqual(ROOT / claude["plugins"][0]["source"], PLUGIN)
        self.assertEqual(ROOT / codex["plugins"][0]["source"]["path"], PLUGIN)
        for host in ["codex", "claude"]:
            data = json.loads((PLUGIN / f".{host}-plugin/plugin.json").read_text())
            self.assertEqual(data["name"], "aso-studio")
            self.assertEqual(data["author"]["name"], "barKHODE")

    def test_clean_install_builds_review_without_global_runtime(self):
        self.invoke(self.runner, "doctor")
        self.invoke(self.runner, "init", "plans")
        plans = self.work / "plans"
        self.assertEqual(len(list(plans.glob("*.json"))), 5)
        shutil.copyfile(ROOT / "examples/repdeck/listing.json", plans / "listing.json")
        (plans / "batch.json").write_text('{"listing":"listing.json"}')
        self.invoke(self.runner, "build", plans / "batch.json", "review")
        out = self.work / "review"
        self.assertTrue((out / "review.html").is_file())
        self.assertIn("apple.privacy_url", json.loads((out / "manifest.json").read_text())["review"])
        self.assertEqual((out / "metadata/apple/name.txt").read_text(), "Repdeck: Interval Timer")
        self.assertFalse((self.work / ".local").exists())

    def test_directory_package_has_no_device_or_public_lookup_command(self):
        self.assertFalse((self.installed / "scripts/capture.py").exists())
        result = self.invoke(self.runner, "capture", "--help", code=2)
        self.assertIn("invalid choice", result.stderr)
        research = self.invoke(self.runner, "research", "--help").stdout
        self.assertNotIn("--lookup", research)
        self.assertNotIn("urllib.request", (self.installed / "scripts/research.py").read_text())

    def test_market_evidence_is_limited_to_curated_inputs(self):
        for name in ("SKILL.md", "references/stores.md", "references/research.md"):
            with self.subTest(name=name):
                text = (self.installed / name).read_text()
                self.assertIn("owner-approved aggregate counts", text)
                self.assertIn("Never fetch or import raw reviews", text)
                self.assertNotIn("Collect terms from actual reviews", text)

    def test_claude_directory_is_conversation_only(self):
        directory = ROOT / "directory/claude"
        self.assertTrue((directory / "skills/aso-studio/SKILL.md").is_file())
        self.assertFalse(any(p.suffix == ".py" for p in directory.rglob("*")))
        self.assertEqual((directory / "assets/icon.svg").read_bytes(), (PLUGIN / "assets/icon.svg").read_bytes())
        manifest = json.loads((directory / ".claude-plugin/plugin.json").read_text())
        self.assertEqual(manifest["author"]["name"], "barKHODE")
        self.assertFalse({"mcpServers", "hooks", "agents", "commands"} & manifest.keys())

    def test_archives_are_repeatable_scoped_and_runnable(self):
        for target in ("one", "two"):
            self.invoke(ROOT / "tools/marketplace.py", "--out", target)
        packages = sorted((self.work / "one").glob("*.zip"))
        self.assertEqual(len(packages), 2)
        for package in packages:
            self.assertEqual(package.read_bytes(), (self.work / "two" / package.name).read_bytes())
            is_claude = "-claude-" in package.name
            with zipfile.ZipFile(package) as z:
                self.assertEqual(".claude-plugin/plugin.json" in z.namelist(), is_claude)
                self.assertEqual(".codex-plugin/plugin.json" in z.namelist(), not is_claude)
                self.assertIn("skills/aso-studio/SKILL.md", z.namelist())
                if (ROOT / "LICENSE").is_file():
                    self.assertEqual(z.read("LICENSE"), (ROOT / "LICENSE").read_bytes())
                self.assertTrue(all(not Path(n).is_absolute() and ".." not in Path(n).parts
                                    for n in z.namelist()))
                extracted = self.work / package.stem
                z.extractall(extracted)
                self.invoke(extracted / "skills/aso-studio/scripts/studio.py", "doctor")


if __name__ == "__main__":
    unittest.main()
