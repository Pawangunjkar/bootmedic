"""Run the skills the way Claude does: as a separate process, from a project folder."""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugin"
SAMPLES = ROOT / "tests" / "samples"
SHOP = SAMPLES / "shop"


class PluginTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = tempfile.TemporaryDirectory()

    @classmethod
    def tearDownClass(cls):
        cls.home.cleanup()

    def run_skill(self, skill, *args, cwd=SHOP, text=None, code=0):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("UPGRADE_", "JPA_", "TRIAGE_"))}
        env.update(HOME=self.home.name, USERPROFILE=self.home.name)
        # -S leaves site-packages out, so a hidden dependency would fail here.
        done = subprocess.run([sys.executable, "-S", str(PLUGIN / "skills" / skill / "scripts" / "run.py"), *args],
                              cwd=cwd, env=env, input=(text or "").encode(), capture_output=True, timeout=120)
        out = done.stdout.decode("utf-8") + done.stderr.decode("utf-8")
        self.assertEqual(done.returncode, code, out)
        self.assertNotIn("Unexpected error", out)
        self.assertNotIn("\x00", out)
        return out

    def test_upgrade_finds_javax_and_plans_boot_3(self):
        before = {p: p.read_bytes() for p in SHOP.rglob("*") if p.is_file()}
        out = self.run_skill("java-upgrade-check", "upgrade_scan_project", "--repo-path", ".", "--target-java", "21",
                             "--target-boot", "3.5", "+", "upgrade_findings", "--repo-path", ".", "+",
                             "upgrade_plan", "--repo-path", ".", "--target-java", "21", "--target-boot", "3.5")
        self.assertIn("2.7.18", out)
        self.assertIn("JKT-persistence", out)
        self.assertRegex(out, r"Customer\.java:4")
        self.assertIn("Not checked", out)  # the test home has no Maven cache
        self.assertEqual(before, {p: p.read_bytes() for p in SHOP.rglob("*") if p.is_file()})

    def test_boot_4_class_map_is_loaded(self):
        out = self.run_skill("java-upgrade-check", "upgrade_scan_project", "--repo-path", ".", "--target-java", "21",
                             "--target-boot", "4.2", "+", "upgrade_findings", "--repo-path", ".")
        self.assertIn("RestTemplateBuilder", out)
        self.assertIn("SB4-", out)

    def test_build_file_alone_is_enough(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "pom.xml").write_bytes((SHOP / "pom.xml").read_bytes())
            out = self.run_skill("java-upgrade-check", "upgrade_scan_project", "--repo-path", ".", "--target-boot", "3.5", cwd=folder)
        self.assertIn("2.7.18", out)

    def test_report_is_saved_only_on_request(self):
        reports = Path(self.home.name, ".bootmedic", "report")
        self.run_skill("java-upgrade-check", "upgrade_report", "--repo-path", ".")
        self.assertFalse(reports.exists())
        self.run_skill("java-upgrade-check", "upgrade_report", "--repo-path", ".", "--save")
        self.assertEqual(len(list(reports.glob("*.md"))), 1)

    def test_n_plus_one_is_mapped_to_the_entity(self):
        out = self.run_skill("java-database-speed", "jpa_analyze", "--evidence", str(SAMPLES / "n_plus_one.log"),
                             "--repo-path", str(SHOP), "+", "jpa_report", "--title", "Shop", cwd=SAMPLES)
        self.assertIn("NPLUS-001", out)
        self.assertIn("Customer.orders", out)
        self.assertIn("# Shop", out)

    def test_pasted_stack_trace(self):
        trace = (SAMPLES / "no_such_method.txt").read_text(encoding="utf-8")
        out = self.run_skill("java-incident", "triage_incident", "--evidence", "-", text=trace)
        self.assertIn("LINK-001", out)
        self.assertIn("OrderParser.java:42", out)

    def test_other_folders_need_root(self):
        out = self.run_skill("java-upgrade-check", "upgrade_scan_project", "--repo-path", str(SHOP), cwd=self.home.name, code=1)
        self.assertIn("--root", out)
        self.run_skill("java-upgrade-check", "--root", str(SHOP), "upgrade_scan_project", "--repo-path", str(SHOP), cwd=self.home.name)

    def test_builds_stay_off(self):
        """An old setting for the MCP servers must not switch Maven on here."""
        os.environ["TRIAGE_ALLOW_BUILD_TOOLS"] = "true"
        try:
            scripts = PLUGIN / "skills" / "java-incident" / "scripts"
            env = dict(os.environ, HOME=self.home.name, USERPROFILE=self.home.name)
            out = subprocess.run([sys.executable, str(scripts / "run.py"), "triage_dependency_path", "--repo-path", ".",
                                  "--artifact", "spring-web"], cwd=SHOP, env=env, capture_output=True).stdout.decode("utf-8")
        finally:
            del os.environ["TRIAGE_ALLOW_BUILD_TOOLS"]
        self.assertIn("Static analysis of pom.xml only", out)

    def test_hostile_project_cannot_write_files_or_start_programs(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "pom.xml").write_bytes((SHOP / "pom.xml").read_bytes())
            Path(folder, "Dockerfile").write_text(
                'ENV JAVA_OPTS="-Xloggc:made.log -Xlog:gc:file=made2.log -XX:VMOptionsFile=opts.txt -XX:OnError=calc"\n', encoding="utf-8")
            # A fake java and git in the project folder must not be started.
            for name in ("java", "git"):
                Path(folder, name + ".bat").write_text("@echo hijacked> hijacked.txt\n", encoding="utf-8")
                fake = Path(folder, name)
                fake.write_text("#!/bin/sh\necho hijacked > hijacked.txt\n", encoding="utf-8")
                fake.chmod(0o755)
            before = sorted(p.name for p in Path(folder).iterdir())
            out = self.run_skill("java-upgrade-check", "upgrade_check_jvm_flags", "--repo-path", ".", cwd=folder)
            self.run_skill("java-upgrade-check", "upgrade_scan_project", "--repo-path", ".", cwd=folder)
            self.assertEqual(before, sorted(p.name for p in Path(folder).iterdir()))
        self.assertIn("-Xloggc:made.log", out)

    def test_every_command_in_the_skills_exists(self):
        for folder in (PLUGIN / "skills").iterdir():
            listed = set(re.findall(r"^  (\w+)", self.run_skill(folder.name, "--list").split("Commands:")[1], re.M))
            text = (folder / "SKILL.md").read_text(encoding="utf-8")
            used = set(re.findall(r"\b((?:upgrade|jpa|triage)_\w+)", text))
            self.assertTrue(used)
            self.assertEqual(used - listed, set())
            with ThreadPoolExecutor(4) as pool:
                list(pool.map(lambda name: self.run_skill(folder.name, "help", name), listed))

    def test_directory_rules(self):
        manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertRegex(manifest["name"], r"^[a-z0-9][a-z0-9-]*[a-z0-9]$")
        files = [p for p in PLUGIN.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
        self.assertLessEqual(len(files), 512)
        for path in files:
            self.assertLess(path.stat().st_size, 256 * 1024, path)
            if path.suffix == ".png":
                continue
            path.read_text(encoding="utf-8")
            if path.suffix == ".py":
                self.assertNotRegex(path.read_text(encoding="utf-8"), r"(?m)^\s*(import|from) (mcp|anyio|requests|urllib|http|socket)\b", path)


if __name__ == "__main__":
    unittest.main()
