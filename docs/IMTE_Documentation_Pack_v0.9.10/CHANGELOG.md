# Changelog

## v0.9.10
- Fixed startup crash by adding `_refresh_cal_from_gagepack` target for existing Refresh button.
- Added robust CSV loader for calibration: recognizes **Last Cal**, **Cal Date**, **Next Due**, **Cal Due**, etc.
- Build process updated to bundle **pyodbc** and verify installed ODBC drivers.
- .gpg import now connects via ODBC when possible, with clear fallbacks to CSV.

## v0.9.4.9
- Prior baseline with working UI and CSV-only refresh flow.
