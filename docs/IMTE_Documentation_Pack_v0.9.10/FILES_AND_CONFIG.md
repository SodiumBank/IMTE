# Files & Configuration

## Config
- `config.py` must define:
  - `LOCAL_ROOT` (e.g., `C:\ProgramData\VoyagerIMTE`)
  - `SHARE_ROOT` (e.g., `\\server\Shares1`)
  - Optional: `USERS_FILENAME` override

## CSV Names
- IMTE: `YYYY-MM_IMTE.csv`
- Bakeouts: `YYYY-MM_BAKEOUTS.csv`

## Headers (IMTE typical)
- `entry_id, ts, user, role, workstation, app_version, mwo, asset, start_ts, end_ts, comments, approved_by, approved_ts, parent_entry_id, correction_reason, ...`

## Headers (BAKEOUTS typical)
- `entry_id, ts, user, role, workstation, app_version, mwo, oven_asset, temperature, start_ts, end_ts, comments, approved_by, approved_ts, parent_entry_id, correction_reason`

> Always append overlays (corrections/approvals) referencing `parent_entry_id`.
