# Dev Runbook

## Running
- **Run from project root** (same folder as `app.py`).
- Tabs live in `tabs/` and must be imported as packages (keep `tabs/__init__.py`).

## Common commands (Windows)
```
cd /d C:\Users\<you>\Desktop\IMTE
python app.py
```

## Packaging
- Append-only CSV writes to both LOCAL_ROOT and SHARE_ROOT month files.
- Do not rename tab modules without updating imports.
