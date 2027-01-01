"""Unit tests for fleet_header_kit.builder."""

from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from fleet_header_kit.builder import (
    DEFAULT_ACCENT,
    DEFAULT_BACKGROUND,
    DEFAULT_BRAND,
    DEFAULT_TEXT_COLOR,
    ConfigError,
    build_header_js,
    host_matches_exclude,
    load_config,
    validate_config,
)


class TestHostMatching(unittest.TestCase):
    def test_exact_and_wildcard_matching(self) -> None:
        patterns = ["private.example.com", "*.staging.example.com"]
        self.assertTrue(host_matches_exclude("private.example.com", patterns))
        self.assertTrue(host_matches_exclude("PRIVATE.EXAMPLE.COM", patterns))
        self.assertTrue(host_matches_exclude("app.staging.example.com", patterns))
        self.assertTrue(host_matches_exclude("a.b.staging.example.com", patterns))
        self.assertFalse(host_matches_exclude("staging.example.com", patterns))
        self.assertFalse(host_matches_exclude("public.example.com", patterns))


class TestValidation(unittest.TestCase):
    def test_defaults_applied(self) -> None:
        cfg, warnings = validate_config({})
        self.assertEqual(warnings, [])
        self.assertEqual(cfg["brand"], DEFAULT_BRAND)
        self.assertEqual(cfg["accent"], DEFAULT_ACCENT)
        self.assertEqual(cfg["background"], DEFAULT_BACKGROUND)
        self.assertEqual(cfg["textColor"], DEFAULT_TEXT_COLOR)
        self.assertEqual(cfg["groups"], [])
        self.assertEqual(cfg["exclude"], [])

    def test_rejects_non_object_root(self) -> None:
        with self.assertRaises(ConfigError):
            validate_config(["not", "an", "object"])

    def test_rejects_javascript_url_and_css_injection(self) -> None:
        with self.assertRaises(ConfigError):
            validate_config(
                {
                    "groups": [
                        {
                            "name": "Main",
                            "links": [{"label": "XSS", "url": "javascript:alert(1)"}],
                        }
                    ]
                }
            )
        with self.assertRaises(ConfigError):
            validate_config({"accent": "#fff;background:red"})

    def test_rejects_url_in_exclude_list(self) -> None:
        with self.assertRaises(ConfigError):
            validate_config({"exclude": ["https://private.example.com"]})

    def test_allows_relative_urls_and_brand_url(self) -> None:
        cfg, warnings = validate_config(
            {
                "brand": "Docs",
                "brandUrl": "/",
                "groups": [
                    {
                        "name": "Nav",
                        "links": [{"label": "Guide", "url": "/guide"}],
                    }
                ],
            }
        )
        self.assertEqual(warnings, [])
        self.assertEqual(cfg["brandUrl"], "/")
        self.assertEqual(cfg["groups"][0]["links"][0]["url"], "/guide")

    def test_strips_excluded_links_by_default(self) -> None:
        raw = {
            "groups": [
                {
                    "name": "Main",
                    "links": [
                        {"label": "Home", "url": "https://example.com"},
                        {"label": "Secret", "url": "https://private.example.com/app"},
                    ],
                }
            ],
            "exclude": ["private.example.com"],
        }
        cfg, warnings = validate_config(raw)
        self.assertEqual(len(warnings), 1)
        self.assertEqual(len(cfg["groups"][0]["links"]), 1)
        self.assertEqual(cfg["groups"][0]["links"][0]["label"], "Home")

        cfg_kept, warnings_kept = validate_config(raw, strip_excluded_links=False)
        self.assertEqual(warnings_kept, [])
        self.assertEqual(len(cfg_kept["groups"][0]["links"]), 2)

    def test_load_config_errors(self) -> None:
        with self.assertRaises(ConfigError):
            load_config(text="")
        with self.assertRaises(ConfigError):
            load_config(text="{bad json")
        with self.assertRaises(ConfigError):
            load_config(pathlib.Path("/nonexistent/path/config.json"))


class TestBuildHeaderJs(unittest.TestCase):
    def test_escapes_script_closing_tags_and_uses_lf(self) -> None:
        js, _ = build_header_js(
            {
                "brand": "</script><script>alert(1)</script>",
                "groups": [],
                "exclude": [],
            }
        )
        self.assertNotIn("</script>", js)
        self.assertIn("\\u003c/script>", js)
        self.assertNotIn("\r\n", js)
        self.assertTrue(js.endswith("\n"))

    def test_minify_produces_two_lines(self) -> None:
        js, _ = build_header_js({"brand": "Mini", "groups": [], "exclude": []}, minify=True)
        lines = js.strip().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn("const FLEET=", lines[1])

    @unittest.skipUnless(shutil.which("node"), "Node.js not available for syntax check")
    def test_generated_js_passes_node_syntax_check(self) -> None:
        for minify in (False, True):
            js, _ = build_header_js(
                {
                    "brand": "Node Check",
                    "brandUrl": "https://example.com",
                    "groups": [
                        {
                            "name": "Main",
                            "links": [{"label": "Home", "url": "https://example.com"}],
                        }
                    ],
                    "exclude": ["private.example.com"],
                },
                minify=minify,
            )
            with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as fh:
                fh.write(js)
                temp_path = pathlib.Path(fh.name)
            try:
                proc = subprocess.run(
                    ["node", "--check", str(temp_path)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            finally:
                temp_path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
