#!/usr/bin/env python3
"""Build a shared fleet header JS from a JSON config.

Usage:
    python3 scripts/build_header.py config.json -o fleet-header.js
    python3 scripts/build_header.py config.json > fleet-header.js
    python3 scripts/build_header.py --help
"""

from __future__ import annotations

import pathlib
import sys

_REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from fleet_header_kit.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
