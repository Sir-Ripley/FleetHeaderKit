"""Unit tests for fleet_header_kit.cli."""

from __future__ import annotations

import io
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from fleet_header_kit import __version__
from fleet_header_kit.cli import main

SCRIPT_PATH = REPO_ROOT / "scripts" / "build_header.py"


class TestCli(unittest.TestCase):
    def test_help_and_version(self) -> None:
        help_proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(help_proc.returncode, 0)
        self.assertIn("--output", help_proc.stdout)
        self.assertIn("--validate", help_proc.stdout)

        ver_proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--version"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(ver_proc.returncode, 0)
        self.assertIn(__version__, ver_proc.stdout)

    def test_output_file_utf8_and_lf(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = pathlib.Path(tmpdir)
            cfg = tmp / "config.json"
            out = tmp / "nested" / "fleet-header.js"
            cfg.write_text(
                json.dumps(
                    {
                        "brand": "Ångström Fleet — Demo",
                        "groups": [
                            {
                                "name": "Main",
                                "links": [{"label": "Home", "url": "https://example.com"}],
                            }
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code = main([str(cfg), "-o", str(out)])
            self.assertEqual(code, 0, msg=stderr.getvalue())
            raw_bytes = out.read_bytes()
            self.assertNotIn(b"\r\n", raw_bytes)
            text = raw_bytes.decode("utf-8")
            self.assertIn("Ångström Fleet — Demo", text)

    def test_stdin_dash_input(self) -> None:
        payload = json.dumps({"brand": "Piped", "groups": [], "exclude": []})
        proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "-"],
            input=payload,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("Piped", proc.stdout)

    def test_validate_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg = pathlib.Path(tmpdir) / "config.json"
            cfg.write_text(json.dumps({"brand": "Valid", "groups": []}), encoding="utf-8")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = main(["--validate", str(cfg)])
            self.assertEqual(code, 0)
            self.assertIn("OK: valid config", stdout.getvalue())

            cfg.write_text("{broken", encoding="utf-8")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                bad_code = main(["--validate", str(cfg)])
            self.assertEqual(bad_code, 1)
            self.assertIn("Invalid JSON", stderr.getvalue())

    def test_init_and_force(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = pathlib.Path(tmpdir) / "starter.json"
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code = main(["--init", str(target)])
            self.assertEqual(code, 0)
            self.assertTrue(target.exists())

            # Without --force, refuses to overwrite
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code2 = main(["--init", str(target)])
            self.assertEqual(code2, 1)
            self.assertIn("--force", stderr.getvalue())

            # With --force, overwrites cleanly
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code3 = main(["--init", str(target), "--force"])
            self.assertEqual(code3, 0)

    def test_interactive_wizard(self) -> None:
        responses = iter(
            [
                "Wizard Fleet",
                "https://wizard.example.com",
                "#00ffaa",
                "#111111",
                "#eeeeee",
                "Core",
                "Portal",
                "https://wizard.example.com",
                "",
                "",
                "secret.wizard.example.com",
            ]
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = pathlib.Path(tmpdir)
            out_js = tmp / "header.js"
            saved_cfg = tmp / "saved.json"
            stderr = io.StringIO()
            with patch("builtins.input", side_effect=lambda _: next(responses)), redirect_stderr(stderr):
                code = main(["--interactive", "-o", str(out_js), "--save-config", str(saved_cfg)])
            self.assertEqual(code, 0, msg=stderr.getvalue())
            self.assertIn("Wizard Fleet", out_js.read_text(encoding="utf-8"))
            loaded = json.loads(saved_cfg.read_text(encoding="utf-8"))
            self.assertEqual(loaded["brand"], "Wizard Fleet")
            self.assertEqual(loaded["exclude"], ["secret.wizard.example.com"])


if __name__ == "__main__":
    unittest.main()
