# ChatGPT README — SIPOC Suite
_Last updated: 2025-08-16_

## Purpose
Standardize how we use ChatGPT to extend this suite quickly, safely, and consistently.

## Ground rules
- **Source of truth** is the Excel workbook and files tracked in **Master_Index.xlsx**.
- Prefer **data-first** changes (sheets/columns) before UI features.
- For coding: keep dependencies minimal (pandas/openpyxl/matplotlib/Tkinter).
- No external web calls in scripts (offline friendly); vendor docs are referenced separately.
- Always update: `CHANGELOG.md`, `Master_Index.xlsx` (via audit), and `CHATGPT_LOG.md`.

## Prompts that work well
- “Add a new sheet with columns … and wire it into the app UI.”
- “Extend estimator to support parallel stations and batch sizes.”
- “Parse Hermes events into Time_Studies with step mapping.”
- “Generate SPC I-MR chart code; no seaborn; matplotlib only.”

## Release checklist (for ChatGPT tasks)
1. Update or create data structures (sheets/columns).
2. Modify apps/scripts and keep them standalone (no hidden services).
3. Run **file_audit.py** → confirm snapshot updated.
4. Bump version with **patch_release.py** (default: patch).
5. Edit `CHANGELOG.md` under [Unreleased] or the new version section.
6. Append a summary entry to **CHATGPT_LOG.md**.
7. Run **doctor.py** — ensure READY.

## Style
- Python 3.9+, black-ish formatting.
- Write clear in-file docstrings and comments for diffs.
- Keep UI simple and robust (Treeviews + buttons).

