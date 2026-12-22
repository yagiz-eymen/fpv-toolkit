"""End-to-end CLI smoke tests for fpv-toolkit."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestCLI(unittest.TestCase):
    def _run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-m", "fpv_toolkit.cli", *args],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )

    def test_doctor_cli_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            diff_file = Path(tmp) / "diff.txt"
            diff_file.write_text(
                "# Betaflight / STM32F405 2026.12.0\nfeature GPS\nset vtx_pit_mode = ON\n",
                encoding="utf-8",
            )
            res = self._run_cli("doctor", "--diff-file", str(diff_file), "--json")
            self.assertEqual(res.returncode, 0, res.stderr)
            data = json.loads(res.stdout)
            ids = {i["id"] for i in data["issues"]}
            self.assertIn("BF-2026-12-GPS-CRASH", ids)
            self.assertIn("VTX-THERMAL-PIT-GUARD", ids)

    def test_blackbox_synthetic_cli_json(self) -> None:
        res = self._run_cli("blackbox", "--synthetic", "o4_jello", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual(data["analysis"]["o4_jello_level"], "HIGH")

    def test_migrator_check_hw_cli_json(self) -> None:
        res = self._run_cli("migrator", "--check-hw", "GX12", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["elrs4_status"], "SUPPORTED")


if __name__ == "__main__":
    unittest.main()
