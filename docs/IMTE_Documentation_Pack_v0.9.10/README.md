# Voyager IMTE Logger — v0.9.10

This pack documents the current **v0.9.10** baseline.

- **Scope**: IMTE usage logging with calibration preview and backsearch.
- **Cal refresh**: Button uses the shared helper to export from GAGEpack **or** CSV.
- **Calibration master location (current)**: next to the EXE (PyInstaller build) or next to `app.py` in source runs.
- **Known good path**: CSV refresh works and updates **Last Cal** / **Next Due** via flexible header synonyms.
- **.gpg import**: Connects via ODBC if `pyodbc` + *Microsoft Access Driver* are installed; otherwise offers CSV fallback.

> Note: Future work (v0.9.11) is tracked in `ROADMAP.md`.

## What's new in v0.9.10
- Fixed startup crash caused by missing `_refresh_cal_from_gagepack` method.
- Added robust CSV header mapping for **Last Cal**/**Cal Date** and **Next Due**/**Cal Due**.
- Improved `.gpg` import path: bundles `pyodbc` in build and shows clearer ODBC driver guidance/fallback to CSV.
