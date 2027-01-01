# Examples

Build the example header to a file (UTF-8, LF line endings):

```bash
python3 scripts/build_header.py examples/config.example.json -o fleet-header.js
```

Or validate the example config first:

```bash
python3 scripts/build_header.py --validate examples/config.example.json
```

Run the test suite:

```bash
python3 -m unittest discover -s tests -v
```
