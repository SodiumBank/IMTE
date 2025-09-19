# Master Document — SIPOC Suite
P25-08-16_

This document is the human-readable companion to **Master_Index.xlsx**. It describes the project structure,
versioning rules, update procedure, and how we account for every file on each update.

## Project structure (current snapshot: SNAP-20250816-165529)
Base path: `/mnt/data`

### Files
Total files: **19**

Key artifacts:
- **Workbooks**: master SIPOC & Lean sheets (`*.xlsx`)
- **Apps/Scripts**: Tkinter apps, estimators, Hermes bridge (`*.py`, `*.bat`)
- **Configs**: runtime settings (`*.json`)
- **Docs**: readme/how-to and integration notes (`*.md`, `*.txt`)

> The authoritative list with checksums lives in `Master_Index.xlsx` → **Files_Current**.

## Versioning & naming
- Use semantic-ish suffix on important files: `*_vMAJOR.MINOR.xlsx` (e.g., `Master_SIPOC_v0.5.xlsx`).
- Scripts should embed a `__version__` string when practical.
- When a file supersedes another, update **Files_Current.Supersedes** / **Superseded_By** (or let the audit fill it via rules).

## Update procedure (every change)
1. Place or modify files under the project base.
2. Run `run_file_audit.bat` (or `python file_audit.py`).  
   - This creates a new **Snapshot_ID**, diffs against the previous snapshot, and appends **Changes_Log**.
   - **Files_Current** is refreshed to the latest scan; the prior state is preserved under a time-stamped sheet.
3. For formal releases, tag the snapshot in the **Snapshots** sheet and paste a short changelog below.

## What the audit tracks
- **Adds**: new file path appears (logged with `Change_Type=Added`)
- **Removes**: prior file path missing (logged as `Removed`)
- **Modifies**: same path, checksum changed (logged as `Modified`)
- Size, modified timestamp, and digest changes are captured for traceability.

## RACI (fill in Owners sheet)
- **Owner**: process engineer / program manager for the file
- **Role**: e.g., Quality, Manufacturing Eng, Test, Supply Chain
- **Email**: who signs off on updates

## Quick reference
- Index of all files: `Master_Index.xlsx` → **Files_Current**
- Change history: `Master_Index.xlsx` → **Changes_Log**
- Snapshot list: `Master_Index.xlsx` → **Snapshots**

