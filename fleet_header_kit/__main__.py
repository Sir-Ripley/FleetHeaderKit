"""Allow running Fleet Header Kit as `python -m fleet_header_kit`."""

from __future__ import annotations

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
