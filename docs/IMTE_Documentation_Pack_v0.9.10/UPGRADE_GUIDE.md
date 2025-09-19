# Upgrade Guide

## Drop-in patching
1. Close the app.
2. Overwrite the patched files (e.g., `tabs/imte_usage.py`, `tabs/bakeouts.py`, `common/integrity.py`, `tools/verify_logs.py`).
3. Delete `tabs/__pycache__` and any related `__pycache__` folders.
4. Relaunch (or rebuild your EXE if you package).

## Approvals flow alignment
- The finalized expired-tool gating uses `common.auth.verify_login()` identical to `app.py`.
- If you revert to a **network-only** user store (no local fallback), ensure `common.auth` respects that and the `users.csv` is present on the share.

## Expected files per month
- `2025-08_IMTE.csv` + `.sig`
- `2025-08_BAKEOUTS.csv` + `.sig`

## Troubleshooting quickies
- Approve button appears “dead”: run from console, watch for errors; confirm trace lines in `logs/imte_usage_trace.log`.
- Approvals not turning green (Bakeouts): ensure approvals write an overlay row with `approved_by/approved_ts` and the list refresh uses the **effective rows** aggregation.
