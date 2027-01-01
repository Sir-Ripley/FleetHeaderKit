# Fleet Header Kit

One shared navigation header across many subdomains and projects, with private-until-ready exclusions. Use when an indie builder runs a fleet of sites that should feel like one product.

- **Zero external dependencies** — Python 3.9+ standard library only.
- **Cross-platform** — Tested for Windows, macOS, and Linux with consistent UTF-8 and LF line endings.
- **Safe & resilient** — Validates configs, blocks `javascript:`/`data:` URLs, strips excluded-host links at build time, safely waits for `DOMContentLoaded` if loaded in `<head>`, and prevents duplicate injection.

## Quick Start

Run directly with Python 3.9+ (no installation required):

```bash
# Generate JS to a file (UTF-8 + LF)
python3 scripts/build_header.py examples/config.example.json -o fleet-header.js

# Or write to stdout
python3 scripts/build_header.py examples/config.example.json > fleet-header.js
```

On Windows, use `py -3` or `python` in place of `python3`.

### Optional Package Install

If you want the `fleet-header` command on your `PATH`:

```bash
pip install .
fleet-header examples/config.example.json -o fleet-header.js
```

## CLI Usage

```text
fleet-header [config] [-o OUTPUT] [--validate] [--minify]
             [--keep-excluded-links] [--init [PATH]] [--force]
             [-i | --interactive] [--save-config PATH] [--help] [--version]
```

Common workflows:

- **Create a starter config:** `python3 scripts/build_header.py --init fleet-header.json`
- **Interactive wizard:** `python3 scripts/build_header.py --interactive -o fleet-header.js --save-config fleet-header.json`
- **Read from stdin:** `cat config.json | python3 scripts/build_header.py - -o fleet-header.js`
- **Validate without building:** `python3 scripts/build_header.py --validate config.json`
- **Minified output:** `python3 scripts/build_header.py config.json --minify -o fleet-header.min.js`

## Configuration Schema

```json
{
  "brand": "My Fleet",
  "brandUrl": "https://example.com",
  "accent": "#38e1ff",
  "background": "#0a1128",
  "textColor": "#ffffff",
  "groups": [
    {
      "name": "Main",
      "links": [
        { "label": "Home", "url": "https://example.com" },
        { "label": "Docs", "url": "https://docs.example.com" }
      ]
    }
  ],
  "exclude": [
    "private.example.com",
    "*.staging.example.com"
  ]
}
```

- `brand` (string, default `"Fleet"`): Brand title displayed on the left of the header.
- `brandUrl` (string, optional): Turns the brand title into a link when provided.
- `accent` (CSS color, default `"#38e1ff"`): Color for the brand and active-site link.
- `background` (CSS color, default `"#0a1128"`): Header background color.
- `textColor` (CSS color, default `"#ffffff"`): Default link and text color.
- `groups` (array): Ordered list of `{ "name": string, "links": [{ "label": string, "url": string }] }`.
- `exclude` (array of hostnames): Exact hostnames (`private.example.com`) or wildcard subdomains (`*.staging.example.com`). Matching hosts never render the header, and links pointing to excluded hosts are stripped from the generated bundle by default.

## Embedding on Your Sites

Host the generated `fleet-header.js` at one canonical URL and include it on every site:

```html
<script src="https://example.com/fleet-header.js" defer></script>
```

## Testing

```bash
python3 -m unittest discover -s tests -v
```

## Documentation & License

- Full agent skill and rollout runbook: [SKILL.md](SKILL.md)
- License: Mozilla Public License 2.0. See [LICENSE](LICENSE).
