#!/usr/bin/env python3
"""Smoke tests for Fleet Header Kit."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "scripts" / "build_header.py"
EXAMPLE_CONFIG = REPO_ROOT / "examples" / "config.example.json"


class TestSmoke(unittest.TestCase):
    def test_script_generates_header_with_exclusions(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg = pathlib.Path(tmpdir) / "config.json"
            cfg.write_text(
                json.dumps(
                    {
                        "brand": "Demo",
                        "groups": [
                            {
                                "name": "Main",
                                "links": [{"label": "Home", "url": "https://example.com"}],
                            }
                        ],
                        "exclude": ["private.example.com"],
                    }
                ),
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), str(cfg)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertIn("private.example.com", proc.stdout)
            self.assertIn("Demo", proc.stdout)
            self.assertIn("fleet-header-bar", proc.stdout)

    def test_example_config_builds_cleanly(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), str(EXAMPLE_CONFIG)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("My Fleet", proc.stdout)
        self.assertIn("private.example.com", proc.stdout)


if __name__ == "__main__":
    unittest.main()
