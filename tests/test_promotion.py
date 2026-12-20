"""Exercise the release dependency graph without credentials or network access."""
import os
import shutil
import subprocess
import unittest
from pathlib import Path

import yaml


class Promotion(unittest.TestCase):
    def test_distribution_and_inventory_require_the_same_windows_lock(self):
        root = Path(__file__).parents[1]
        lock = "build-aux/windows/requirements.txt"
        entries = [line for line in (root / lock).read_text().splitlines() if not line.startswith("#")]
        for row in entries:
            self.assertRegex(row, r"^[A-Za-z0-9._-]+==[A-Za-z0-9.]+ --hash=sha256:[a-f0-9]{64}$")
        for name in ("pyinstaller", "shapely", "pillow", "mcp", "pywin32"):
            self.assertTrue(any(row.lower().startswith(name + "==") for row in entries), name)
        for workflow in ("build", "inventory"):
            source = (root / ".github/workflows" / (workflow + ".yml")).read_text()
            yaml.safe_load(source)
            self.assertIn(f"--require-hashes -r {lock} -r build-aux/engine.txt", source)

    def test_desktop_dependency_signal_and_incomplete_query(self):
        import runpy
        audit = runpy.run_path(str(Path(__file__).parents[1] / "tools/release_inventory.py"))["advisories"]
        desktop = {("PyPI", "desktop-only", "1.0")}
        self.assertTrue(audit(desktop, lambda _: {"results": [{"vulns": [{"id": "TEST-1"}]}]}))
        with self.assertRaises(ValueError):
            audit(desktop, lambda _: {"results": []})

    def test_protection_and_review_preflight_without_repository_access(self):
        bash = shutil.which("bash") if os.name != "nt" else Path(os.environ["ProgramFiles"]) / "Git/bin/bash.exe"
        if not bash or not Path(bash).exists():
            self.skipTest("Git Bash is absent")
        jobs = yaml.safe_load((Path(__file__).parents[1] / ".github/workflows/release.yml").read_text())["jobs"]
        preflight = jobs["version"]["steps"][1]["run"]
        stub = """
        gh() {
            case "$2" in
                */branches/main) echo "$TIP";;
                */environments/release) echo "$REVIEW";;
                *) return 2;;
            esac
        }
        """
        for protected, tip, review, expected in (
            ("true", "target", "required_reviewers", True),
            ("false", "target", "required_reviewers", False),
            ("true", "other", "required_reviewers", False),
            ("true", "", "required_reviewers", False),
            ("true", "target", "wait_timer", False),
        ):
            with self.subTest(protected=protected, tip=tip, review=review):
                env = dict(os.environ, GITHUB_REF_PROTECTED=protected, GITHUB_SHA="target",
                           TIP=tip, REVIEW=review, GITHUB_REPOSITORY="example/app")
                process = subprocess.run([bash, "--noprofile", "--norc", "-c", stub + preflight],
                                         env=env, capture_output=True, check=False)
                self.assertEqual(process.returncode == 0, expected, process.stderr)

    def test_only_verified_artifacts_reach_the_isolated_signer(self):
        jobs = yaml.safe_load((Path(__file__).parents[1] / ".github/workflows/release.yml").read_text())["jobs"]
        from prisma import PUBLIC_KEY

        self.assertRegex(PUBLIC_KEY, r"^[A-Za-z0-9+/]{56}$")
        self.assertIn("from prisma import PUBLIC_KEY", str(jobs["verify"]["steps"]))
        self.assertIn("needs.verify.outputs.verification_key", str(jobs["sign"]))
        self.assertIn("signing-tools.txt", str(jobs["sign"]))
        for filename in ("windows-files.json", "flatpak-files.json"):
            self.assertIn(filename, str(jobs["verify"]))
        self.assertEqual(jobs["sign"]["needs"], "verify")
        self.assertEqual(jobs["sign"]["environment"], "release")
        self.assertEqual(jobs["sign"]["permissions"]["contents"], "read")
        self.assertNotIn("checkout", str(jobs["sign"]))
        self.assertNotIn("python", str(jobs["sign"]))
        self.assertEqual(jobs["publish"]["needs"], "sign")
        self.assertEqual(set(jobs["verify"]["needs"]), {"packages", "security"})
        workflow = Path(__file__).parents[1] / ".github/workflows"
        build = yaml.safe_load((workflow / "build.yml").read_text())["jobs"]
        self.assertEqual(build["checks"]["uses"], "./.github/workflows/test.yml")
        self.assertEqual(jobs["security"]["uses"], "./.github/workflows/security.yml")
        verify = str(jobs["verify"]["steps"])
        self.assertIn("git -C .. archive --format=tar HEAD | cmp -", verify)
        self.assertIn("release_inventory.py audit", verify)
        self.assertIn("required_reviewers", str(jobs["version"]))
        self.assertIn("select(.protected)", str(jobs["version"]))
        self.assertIn("GITHUB_SHA", str(jobs["version"]))
        for name, job in jobs.items():
            if name != "sign":
                self.assertNotIn("secrets.", str(job))
            self.assertNotIn("continue-on-error", str(job))
