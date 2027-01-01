"""Fleet Header Kit — shared navigation header generator for multi-subdomain fleets."""

from __future__ import annotations

from .builder import ConfigError, build_header_js, load_config, validate_config

__all__ = [
    "ConfigError",
    "__version__",
    "build_header_js",
    "load_config",
    "validate_config",
]

__version__ = "1.1.0"
