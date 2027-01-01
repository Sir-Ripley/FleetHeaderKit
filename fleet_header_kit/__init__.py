"""Fleet Header Kit — shared navigation header generator for multi-subdomain fleets."""

from __future__ import annotations

from .builder import (
    THEMES,
    ConfigError,
    apply_theme,
    build_header_js,
    build_preview_html,
    load_config,
    validate_config,
)

__all__ = [
    "THEMES",
    "ConfigError",
    "__version__",
    "apply_theme",
    "build_header_js",
    "build_preview_html",
    "load_config",
    "validate_config",
]

__version__ = "1.2.0"
