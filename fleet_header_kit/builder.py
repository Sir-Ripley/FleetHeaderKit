"""Core configuration validation and JavaScript header builder."""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

DEFAULT_BRAND = "Fleet"
DEFAULT_ACCENT = "#38e1ff"
DEFAULT_BACKGROUND = "#0a1128"
DEFAULT_TEXT_COLOR = "#ffffff"

THEMES: Dict[str, Dict[str, str]] = {
    "midnight": {"background": "#0a1128", "accent": "#38e1ff", "textColor": "#ffffff"},
    "slate": {"background": "#0f172a", "accent": "#38bdf8", "textColor": "#f1f5f9"},
    "paper": {"background": "#f8fafc", "accent": "#0284c7", "textColor": "#0f172a"},
    "forest": {"background": "#062c24", "accent": "#34d399", "textColor": "#ecfdf5"},
    "sunset": {"background": "#1f1224", "accent": "#fb923c", "textColor": "#fff7ed"},
    "obsidian": {"background": "#09090b", "accent": "#a78bfa", "textColor": "#fafafa"},
}

_CSS_COLOR_RE = re.compile(
    r"^(?:"
    r"#[0-9a-fA-F]{3,4}"
    r"|#[0-9a-fA-F]{6}"
    r"|#[0-9a-fA-F]{8}"
    r"|[a-zA-Z]{1,32}"
    r"|(?:rgb|rgba|hsl|hsla)\([0-9.,%\s/+-]+\)"
    r")$"
)

_HOST_PATTERN_RE = re.compile(r"^(?:\*\.)?[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)*$")


class ConfigError(ValueError):
    """Raised when a Fleet Header Kit configuration is invalid."""


def _is_safe_css_color(value: str) -> bool:
    return bool(_CSS_COLOR_RE.match(value.strip()))


def _validate_url(url: str, field_name: str) -> str:
    cleaned = url.strip()
    if not cleaned:
        raise ConfigError(f"{field_name} must be a non-empty URL.")

    parsed = urlparse(cleaned)
    if parsed.scheme:
        if parsed.scheme.lower() not in ("http", "https"):
            raise ConfigError(
                f"{field_name} has unsupported URL scheme '{parsed.scheme}'; "
                "only http://, https://, or relative paths are allowed."
            )
        if not parsed.netloc:
            raise ConfigError(f"{field_name} '{cleaned}' is missing a host.")
    elif not (cleaned.startswith("/") or cleaned.startswith("./") or cleaned.startswith("../")):
        raise ConfigError(
            f"{field_name} '{cleaned}' must be an http(s) URL or a relative path starting with '/', './', or '../'."
        )
    return cleaned


def _normalize_exclude_pattern(raw: Any, index: int) -> str:
    if not isinstance(raw, str):
        raise ConfigError(f"exclude[{index}] must be a string hostname, got {type(raw).__name__}.")
    host = raw.strip().lower()
    if not host:
        raise ConfigError(f"exclude[{index}] must be a non-empty hostname.")
    if "://" in host or "/" in host:
        raise ConfigError(
            f"exclude[{index}] ('{raw}') must be a hostname (e.g. 'private.example.com' or '*.staging.example.com'), not a full URL."
        )
    if host != "localhost" and not _HOST_PATTERN_RE.match(host):
        raise ConfigError(f"exclude[{index}] ('{raw}') is not a valid hostname or '*.domain' pattern.")
    return host


def host_matches_exclude(hostname: str, exclude_patterns: List[str]) -> bool:
    """Return True if a hostname matches any exact or wildcard exclude pattern."""
    host = hostname.strip().lower()
    if not host:
        return False
    for pattern in exclude_patterns:
        if pattern.startswith("*."):
            suffix = pattern[1:]  # '.domain'
            if host.endswith(suffix) and len(host) > len(suffix):
                return True
        elif host == pattern:
            return True
    return False


def validate_config(
    raw: Any,
    *,
    strip_excluded_links: bool = True,
) -> Tuple[Dict[str, Any], List[str]]:
    """Validate and normalize a Fleet Header Kit configuration dictionary.

    Returns (normalized_config, warnings).
    """
    if not isinstance(raw, dict):
        raise ConfigError(f"Configuration root must be a JSON object, got {type(raw).__name__}.")

    warnings: List[str] = []

    brand = raw.get("brand", DEFAULT_BRAND)
    if not isinstance(brand, str) or not brand.strip():
        raise ConfigError("'brand' must be a non-empty string.")
    brand = brand.strip()

    raw_brand_url = raw.get("brandUrl", raw.get("brand_url"))
    brand_url: Optional[str] = None
    if raw_brand_url is not None:
        if not isinstance(raw_brand_url, str):
            raise ConfigError("'brandUrl' must be a string URL when provided.")
        if raw_brand_url.strip():
            brand_url = _validate_url(raw_brand_url, "brandUrl")

    accent = raw.get("accent", DEFAULT_ACCENT)
    if not isinstance(accent, str) or not _is_safe_css_color(accent):
        raise ConfigError(f"'accent' must be a valid CSS color (e.g. '#38e1ff'), got {accent!r}.")
    accent = accent.strip()

    background = raw.get("background", DEFAULT_BACKGROUND)
    if not isinstance(background, str) or not _is_safe_css_color(background):
        raise ConfigError(f"'background' must be a valid CSS color (e.g. '#0a1128'), got {background!r}.")
    background = background.strip()

    raw_text_color = raw.get("textColor", raw.get("text_color", DEFAULT_TEXT_COLOR))
    if not isinstance(raw_text_color, str) or not _is_safe_css_color(raw_text_color):
        raise ConfigError(f"'textColor' must be a valid CSS color (e.g. '#ffffff'), got {raw_text_color!r}.")
    text_color = raw_text_color.strip()

    raw_exclude = raw.get("exclude", [])
    if not isinstance(raw_exclude, list):
        raise ConfigError(f"'exclude' must be a list of hostnames, got {type(raw_exclude).__name__}.")
    exclude: List[str] = []
    seen_exclude = set()
    for idx, item in enumerate(raw_exclude):
        normalized_host = _normalize_exclude_pattern(item, idx)
        if normalized_host not in seen_exclude:
            exclude.append(normalized_host)
            seen_exclude.add(normalized_host)

    raw_groups = raw.get("groups", [])
    if not isinstance(raw_groups, list):
        raise ConfigError(f"'groups' must be a list, got {type(raw_groups).__name__}.")

    groups: List[Dict[str, Any]] = []
    for g_idx, group in enumerate(raw_groups):
        if not isinstance(group, dict):
            raise ConfigError(f"groups[{g_idx}] must be an object, got {type(group).__name__}.")
        g_name = group.get("name")
        if not isinstance(g_name, str) or not g_name.strip():
            raise ConfigError(f"groups[{g_idx}].name must be a non-empty string.")
        g_name = g_name.strip()

        raw_links = group.get("links")
        if not isinstance(raw_links, list):
            raise ConfigError(f"groups[{g_idx}].links must be a list.")

        links: List[Dict[str, str]] = []
        for l_idx, link in enumerate(raw_links):
            if not isinstance(link, dict):
                raise ConfigError(f"groups[{g_idx}].links[{l_idx}] must be an object.")
            label = link.get("label")
            if not isinstance(label, str) or not label.strip():
                raise ConfigError(f"groups[{g_idx}].links[{l_idx}].label must be a non-empty string.")
            raw_url = link.get("url")
            if not isinstance(raw_url, str):
                raise ConfigError(f"groups[{g_idx}].links[{l_idx}].url must be a string.")
            url = _validate_url(raw_url, f"groups[{g_idx}].links[{l_idx}].url")

            parsed = urlparse(url)
            link_host = (parsed.hostname or "").lower()
            if strip_excluded_links and link_host and host_matches_exclude(link_host, exclude):
                warnings.append(
                    f"Removed link '{label.strip()}' ({url}) from group '{g_name}' because host '{link_host}' is in 'exclude'."
                )
                continue

            links.append({"label": label.strip(), "url": url})

        if links or not raw_links:
            groups.append({"name": g_name, "links": links})
        else:
            warnings.append(f"Omitted group '{g_name}' because all of its links were excluded.")

    normalized: Dict[str, Any] = {
        "brand": brand,
        "accent": accent,
        "background": background,
        "textColor": text_color,
        "groups": groups,
        "exclude": exclude,
    }
    if brand_url is not None:
        normalized["brandUrl"] = brand_url

    return normalized, warnings


def load_config(path: Optional[Path] = None, *, text: Optional[str] = None) -> Any:
    """Load raw JSON config from a file path or raw text string."""
    if text is None:
        if path is None:
            raise ConfigError("No configuration path or input provided.")
        try:
            content = path.read_text(encoding="utf-8")
        except FileNotFoundError as exc:
            raise ConfigError(f"Configuration file not found: {path}") from exc
        except IsADirectoryError as exc:
            raise ConfigError(f"Configuration path is a directory, expected a JSON file: {path}") from exc
        except OSError as exc:
            raise ConfigError(f"Unable to read configuration file '{path}': {exc}") from exc
    else:
        content = text

    if not content.strip():
        raise ConfigError("Configuration input is empty.")

    try:
        return json.loads(content)
    except json.JSONDecodeError as exc:
        location = f"line {exc.lineno}, column {exc.colno}"
        raise ConfigError(f"Invalid JSON in configuration ({location}): {exc.msg}") from exc


def _safe_json_for_js(data: Dict[str, Any]) -> str:
    """Serialize JSON safely for embedding inside JS or HTML <script> tags."""
    serialized = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return serialized.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


_RUNTIME_JS = """(function(){
  const host = (location.hostname || '').toLowerCase();
  const isExcluded = FLEET.exclude.some(function(pattern){
    const p = String(pattern || '').toLowerCase();
    if (!p) return false;
    if (p.startsWith('*.')) {
      const suffix = p.slice(1);
      return host.endsWith(suffix) && host.length > suffix.length;
    }
    return host === p;
  });
  if (isExcluded) return;
  function mount(){
    if (!document.body || document.getElementById('fleet-header-bar')) return;
    const bar = document.createElement('nav');
    bar.id = 'fleet-header-bar';
    bar.setAttribute('aria-label', 'Fleet navigation');
    bar.style.cssText = 'display:flex;align-items:center;gap:12px 16px;flex-wrap:wrap;padding:10px 16px;box-sizing:border-box;width:100%;background:' + FLEET.background + ';color:' + FLEET.textColor + ';font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;font-size:14px;line-height:1.4';
    const brandEl = document.createElement(FLEET.brandUrl ? 'a' : 'strong');
    brandEl.textContent = FLEET.brand;
    brandEl.style.cssText = 'font-weight:700;text-decoration:none;color:' + FLEET.accent;
    if (FLEET.brandUrl) brandEl.href = FLEET.brandUrl;
    bar.appendChild(brandEl);
    for (const g of FLEET.groups) {
      if (!g || !Array.isArray(g.links) || g.links.length === 0) continue;
      const groupWrap = document.createElement('div');
      groupWrap.style.cssText = 'display:inline-flex;align-items:center;gap:10px;flex-wrap:wrap';
      const label = document.createElement('span');
      label.textContent = g.name + ':';
      label.style.opacity = '0.7';
      groupWrap.appendChild(label);
      for (const l of g.links) {
        const a = document.createElement('a');
        a.href = l.url;
        a.textContent = l.label;
        a.style.cssText = 'color:' + FLEET.textColor + ';text-decoration:none';
        try {
          const linkHost = new URL(l.url, location.href).hostname.toLowerCase();
          if (linkHost && linkHost === host) {
            a.style.color = FLEET.accent;
            a.setAttribute('aria-current', 'page');
          }
        } catch (_) {}
        groupWrap.appendChild(a);
      }
      bar.appendChild(groupWrap);
    }
    document.body.prepend(bar);
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mount, { once: true });
  } else {
    mount();
  }
})();"""


def build_header_js(
    config: Dict[str, Any],
    *,
    minify: bool = False,
    strip_excluded_links: bool = True,
) -> Tuple[str, List[str]]:
    """Validate config and generate the shared fleet header JavaScript.

    Returns (javascript_source, warnings) using LF line endings.
    """
    normalized, warnings = validate_config(config, strip_excluded_links=strip_excluded_links)
    fleet_json = _safe_json_for_js(normalized)

    if minify:
        compact_runtime = " ".join(line.strip() for line in _RUNTIME_JS.splitlines())
        js = f"// Shared fleet header - generated by Fleet Header Kit\nconst FLEET={fleet_json};{compact_runtime}\n"
    else:
        js = f"// Shared fleet header - generated by Fleet Header Kit\nconst FLEET = {fleet_json};\n{_RUNTIME_JS}\n"
    return js, warnings


def apply_theme(config: Dict[str, Any], theme_name: str) -> Dict[str, Any]:
    """Return a shallow copy of config with colors overridden by a named preset."""
    key = theme_name.strip().lower()
    if key not in THEMES:
        available = ", ".join(sorted(THEMES))
        raise ConfigError(f"Unknown theme '{theme_name}'. Available themes: {available}.")
    updated = dict(config)
    updated.update(THEMES[key])
    return updated


def build_preview_html(
    config: Dict[str, Any],
    *,
    strip_excluded_links: bool = True,
) -> Tuple[str, List[str]]:
    """Build a self-contained HTML preview page demonstrating the rendered header."""
    normalized, warnings = validate_config(config, strip_excluded_links=strip_excluded_links)
    js_bundle, _ = build_header_js(
        normalized,
        minify=False,
        strip_excluded_links=strip_excluded_links,
    )
    brand_esc = html.escape(normalized["brand"])
    bg_esc = html.escape(normalized["background"])
    accent_esc = html.escape(normalized["accent"])
    text_esc = html.escape(normalized["textColor"])
    group_count = len(normalized["groups"])
    link_count = sum(len(g["links"]) for g in normalized["groups"])
    exclude_list = normalized["exclude"]
    if exclude_list:
        exclude_html = "".join(f"<li><code>{html.escape(host)}</code></li>" for host in exclude_list)
    else:
        exclude_html = "<li><em>None configured</em></li>"

    embed_snippet = html.escape('<script src="https://example.com/fleet-header.js" defer></script>')
    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{brand_esc} — Fleet Header Preview</title>
  <style>
    body {{
      margin: 0;
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      background: #f1f5f9;
      color: #0f172a;
      line-height: 1.5;
    }}
    main {{
      max-width: 780px;
      margin: 32px auto;
      padding: 24px;
      background: #ffffff;
      border-radius: 12px;
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.08);
    }}
    h1 {{ margin-top: 0; font-size: 1.5rem; }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
      gap: 12px;
      margin: 16px 0;
    }}
    .card {{
      padding: 12px;
      border: 1px solid #e2e8f0;
      border-radius: 8px;
      background: #f8fafc;
    }}
    .swatch {{
      display: inline-block;
      width: 12px;
      height: 12px;
      border-radius: 3px;
      vertical-align: middle;
      margin-right: 6px;
      border: 1px solid rgba(15, 23, 42, 0.2);
    }}
    pre {{
      background: #0f172a;
      color: #f8fafc;
      padding: 12px 14px;
      border-radius: 8px;
      overflow-x: auto;
      font-size: 0.875rem;
    }}
    code {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
    ul {{ padding-left: 20px; }}
  </style>
</head>
<body>
  <script>
{js_bundle}
  </script>
  <main>
    <h1>{brand_esc} — Header Preview</h1>
    <p>Generated by <strong>Fleet Header Kit</strong>. The live navigation bar above is mounted using the exact generated JavaScript bundle.</p>
    <div class="grid">
      <div class="card"><strong>Groups</strong><div>{group_count}</div></div>
      <div class="card"><strong>Links</strong><div>{link_count}</div></div>
      <div class="card"><strong>Background</strong><div><span class="swatch" style="background:{bg_esc}"></span><code>{bg_esc}</code></div></div>
      <div class="card"><strong>Accent</strong><div><span class="swatch" style="background:{accent_esc}"></span><code>{accent_esc}</code></div></div>
      <div class="card"><strong>Text</strong><div><span class="swatch" style="background:{text_esc}"></span><code>{text_esc}</code></div></div>
    </div>
    <h2>Excluded Hosts</h2>
    <ul>{exclude_html}</ul>
    <h2>Embed Snippet</h2>
    <pre><code>{embed_snippet}</code></pre>
  </main>
</body>
</html>
"""
    return page, warnings
