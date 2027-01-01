#!/usr/bin/env python3
"""Smoke test: header generation with exclusions."""
import json, pathlib, subprocess, sys, tempfile
script = pathlib.Path(__file__).parent.parent / "scripts" / "build_header.py"
with tempfile.TemporaryDirectory() as d:
    cfg = pathlib.Path(d)/"c.json"
    cfg.write_text(json.dumps({"brand":"Demo","groups":[{"name":"Main","links":[{"label":"Home","url":"https://example.com"}]}],"exclude":["private.example.com"]}))
    out = subprocess.run([sys.executable, str(script), str(cfg)], capture_output=True, text=True).stdout
    assert "private.example.com" in out and "Demo" in out
print("PASS fleet-header-kit")
