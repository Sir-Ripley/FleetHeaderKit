"""Command-line interface for Fleet Header Kit."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from . import __version__
from .builder import (
    DEFAULT_ACCENT,
    DEFAULT_BACKGROUND,
    DEFAULT_BRAND,
    DEFAULT_TEXT_COLOR,
    THEMES,
    ConfigError,
    apply_theme,
    build_header_js,
    build_preview_html,
    load_config,
    validate_config,
)

STARTER_CONFIG: Dict[str, Any] = {
    "brand": "My Fleet",
    "brandUrl": "https://example.com",
    "accent": DEFAULT_ACCENT,
    "background": DEFAULT_BACKGROUND,
    "textColor": DEFAULT_TEXT_COLOR,
    "groups": [
        {
            "name": "Main",
            "links": [
                {"label": "Home", "url": "https://example.com"},
                {"label": "Docs", "url": "https://docs.example.com"},
            ],
        },
        {
            "name": "Apps",
            "links": [
                {"label": "Demo", "url": "https://demo.example.com"},
            ],
        },
    ],
    "exclude": ["private.example.com", "*.staging.example.com"],
}


def _configure_stdio() -> None:
    """Ensure UTF-8 and LF line endings on stdout/stderr where supported (e.g. Windows)."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", newline="\n")
            except (OSError, ValueError):
                pass


def _write_text_lf(path: Path, content: str) -> None:
    """Write UTF-8 text with LF line endings on all platforms."""
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(normalized)
    except OSError as exc:
        raise ConfigError(f"Failed to write output file '{path}': {exc}") from exc


def _prompt(label: str, default: Optional[str] = None) -> str:
    suffix = f" [{default}]" if default else ""
    try:
        answer = input(f"{label}{suffix}: ").strip()
    except EOFError:
        return default or ""
    return answer if answer else (default or "")


def _run_interactive_wizard() -> Dict[str, Any]:
    """Interactively collect a Fleet Header Kit configuration from the user."""
    print("Fleet Header Kit — Interactive Config Builder", file=sys.stderr)
    print("Press Enter to accept the [default] value.\n", file=sys.stderr)

    brand = _prompt("Brand name", DEFAULT_BRAND)
    brand_url = _prompt("Brand URL (optional, leave blank for none)", "")
    accent = _prompt("Accent color", DEFAULT_ACCENT)
    background = _prompt("Background color", DEFAULT_BACKGROUND)
    text_color = _prompt("Text color", DEFAULT_TEXT_COLOR)

    groups: List[Dict[str, Any]] = []
    print("\nAdd link groups (leave group name blank when done):", file=sys.stderr)
    while True:
        group_name = _prompt("  Group name (or blank to finish)", "")
        if not group_name:
            break
        links: List[Dict[str, str]] = []
        print(f"  Add links for '{group_name}' (leave label blank when done):", file=sys.stderr)
        while True:
            label = _prompt("    Link label (or blank to finish group)", "")
            if not label:
                break
            url = _prompt("    Link URL (e.g. https://app.example.com)", "")
            if not url:
                print("    Skipped link with empty URL.", file=sys.stderr)
                continue
            links.append({"label": label, "url": url})
        groups.append({"name": group_name, "links": links})

    exclude_raw = _prompt(
        "\nExcluded hostnames (comma-separated, e.g. private.example.com,*.staging.example.com)",
        "",
    )
    exclude = [item.strip() for item in exclude_raw.split(",") if item.strip()]

    cfg: Dict[str, Any] = {
        "brand": brand,
        "accent": accent,
        "background": background,
        "textColor": text_color,
        "groups": groups,
        "exclude": exclude,
    }
    if brand_url:
        cfg["brandUrl"] = brand_url
    return cfg


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fleet-header",
        description="Build a shared fleet navigation header JS bundle from a JSON config.",
        epilog=(
            "Examples:\n"
            "  fleet-header examples/config.example.json -o fleet-header.js\n"
            "  fleet-header config.json --theme slate --preview preview.html\n"
            "  fleet-header config.json --check -o fleet-header.js\n"
            "  fleet-header --list-themes\n"
            "  fleet-header --init fleet-header.json\n"
            "  fleet-header --interactive -o fleet-header.js\n"
            "  fleet-header --validate config.json"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "config",
        nargs="?",
        help="Path to JSON config file, or '-' to read JSON from stdin.",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Write generated JS (or check drift with --check) using UTF-8 and LF line endings.",
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate the config and print warnings without emitting JavaScript.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="CI drift check: exit 0 if -o file matches generated JS, exit 3 if missing or out of date.",
    )
    parser.add_argument(
        "--minify",
        action="store_true",
        help="Emit compact single-line JavaScript.",
    )
    parser.add_argument(
        "--theme",
        metavar="NAME",
        help=f"Apply a built-in color theme preset ({', '.join(sorted(THEMES))}).",
    )
    parser.add_argument(
        "--list-themes",
        action="store_true",
        help="List built-in theme presets and exit.",
    )
    parser.add_argument(
        "--preview",
        nargs="?",
        const="fleet-header-preview.html",
        metavar="PATH",
        help="Write a self-contained HTML preview page to PATH (default: fleet-header-preview.html).",
    )
    parser.add_argument(
        "--keep-excluded-links",
        action="store_true",
        help="Keep links in 'groups' even if their hostname matches 'exclude' (default strips them).",
    )
    parser.add_argument(
        "--init",
        nargs="?",
        const="fleet-header.json",
        metavar="PATH",
        help="Write a starter JSON config to PATH (default: fleet-header.json) and exit.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing files when used with --init.",
    )
    parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="Interactively build a config via terminal prompts.",
    )
    parser.add_argument(
        "--save-config",
        type=Path,
        help="When using --interactive, also save the generated JSON config to this path.",
    )
    parser.add_argument(
        "-V",
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.init is not None:
            target = Path(args.init)
            if target.exists() and not args.force:
                raise ConfigError(f"Refusing to overwrite existing file '{target}'. Pass --force to overwrite.")
            _write_text_lf(target, json.dumps(STARTER_CONFIG, indent=2) + "\n")
            print(f"Wrote starter config to {target}", file=sys.stderr)
            return 0

        if args.interactive:
            raw_cfg = _run_interactive_wizard()
            normalized, warnings = validate_config(
                raw_cfg, strip_excluded_links=not args.keep_excluded_links
            )
            if args.save_config is not None:
                _write_text_lf(args.save_config, json.dumps(normalized, indent=2) + "\n")
                print(f"Saved config to {args.save_config}", file=sys.stderr)
        else:
            if args.config is None:
                if not sys.stdin.isatty():
                    raw_cfg = load_config(text=sys.stdin.read())
                else:
                    parser.print_usage(sys.stderr)
                    print(
                        "error: provide a config path, '-' for stdin, --init, or --interactive (run with --help for details).",
                        file=sys.stderr,
                    )
                    return 2
            elif args.config == "-":
                raw_cfg = load_config(text=sys.stdin.read())
            else:
                raw_cfg = load_config(Path(args.config))

            normalized, warnings = validate_config(
                raw_cfg, strip_excluded_links=not args.keep_excluded_links
            )

        for warning in warnings:
            print(f"warning: {warning}", file=sys.stderr)

        if args.validate:
            group_count = len(normalized["groups"])
            link_count = sum(len(g["links"]) for g in normalized["groups"])
            exclude_count = len(normalized["exclude"])
            print(
                f"OK: valid config for '{normalized['brand']}' "
                f"({group_count} group(s), {link_count} link(s), {exclude_count} excluded host(s))."
            )
            return 0

        js_output, _ = build_header_js(
            normalized,
            minify=args.minify,
            strip_excluded_links=not args.keep_excluded_links,
        )

        if args.output is not None:
            _write_text_lf(args.output, js_output)
            print(f"Wrote fleet header JS to {args.output}", file=sys.stderr)
        else:
            sys.stdout.write(js_output)
        return 0
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nAborted.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
