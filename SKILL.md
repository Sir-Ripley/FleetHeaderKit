---
name: fleet-header-kit
description: One shared header across many subdomains and projects, with private-until-ready exclusions. Use when an indie builder runs a fleet of sites that should feel like one product.
version: 1.0
---

# Fleet Header Kit

Indie builders accumulate projects: a portal, tools, demos, apps, each
on its own subdomain, each with its own nav. A shared fleet header
makes them one product - and the exclusion list keeps unfinished work
private until it is ready. From running a 20-project fleet.

## Build the header

```bash
python3 scripts/build_header.py config.json > fleet-header.js
```

Config: brand, accent color, ordered groups of links, and an exclude
list of hostnames that never render the header. Host the generated JS
at one canonical URL on your apex domain; every site includes that one
script tag. Update once, the whole fleet follows.

## Design rules that held up

- **Group by intent**, not by project age: Main, Research, Data, More,
  Apps and Tools last, money-adjacent apps last inside their group.
- **Private until ready is a list, not a vibe.** Excluded projects are
  out of the header, menus, site maps, and directories, and do not
  load the header on their own subdomains. Listing day is one config
  change, everywhere at once.
- **One accent, dark surface, system font.** The header must look
  native on every site it lands on without a CSS framework fight.
- **Current site highlighted** by hostname match, so visitors always
  know where they are in the fleet.
- **Verify rendered, not served.** Check the header in a real browser
  on each site, including mobile width, before calling a rollout done.
  HTML presence is not rendering.

## Rollout

Phase it: canonical asset first, then sites in batches, verify each
batch live, then the next. Keep a fleet inventory (project, subdomain,
listed or private, header yes/no) so no site drifts unnoticed.

## Platform compatibility

macOS, Windows, and Linux. The bundled script is Python 3 standard
library only - no pip installs. On Windows use `python` or `py -3`
instead of `python3`, and quote paths with spaces.

## Package completeness

Everything this skill needs is bundled in the package: SKILL.md, the
script under `scripts/`, and a smoke test under `tests/` you can run
before first use (`python3 tests/test_smoke.py`). No code is downloaded
from outside the package. If a bundled file is missing, stop and report
the incomplete package instead of fetching a substitute.

## Agent and device compatibility

- **Agents:** plain Markdown instructions + Python scripts, so any agent
  that can read files and run shell commands can use this skill (Muse,
  Muse Code, Gemini CLI, Antigravity, Codex-style agents, or a human in
  a terminal). No vendor-specific tool calls are required.
- **Devices/OS:** Windows, macOS, Linux. Python 3.9+, standard library
  only, no pip installs, no admin rights. Windows: `py -3` or `python`;
  macOS/Linux: `python3`.
- **Ease of use:** run `python3 tests/test_smoke.py` first to confirm the
  package works on your machine, then follow the workflow top to bottom.
  Scripts print plain-language results and use exit codes (0 = ok) so
  agents can branch on them.

## Best practices

Version the header asset URL; test excluded hosts after every config change; keep group order stable so returning visitors build muscle memory.
