# ChatGPT Notes — Voyager IMTE Logger

This document captures **context, constraints, and gotchas** discovered while assisting on the project. Keep it with the repo so future helpers can get up to speed quickly.

## Project Scope
- IMTE usage logging and Bakeouts tracking with **AS9100** controls.
- **Tamper-evident** monthly CSVs using HMAC hash chains.
- **Approvals**: certain actions require admin/qa approval (username + PIN).
- UI built with Tkinter, deployed stand-alone or via PyInstaller.

## Key Constraints (as stated by stakeholder)
- **No local users CSV** for operators to view or rely on; prefer **network** user DB.
- For IMTE expired approvals, the stakeholder ultimately asked to **match app.py login exactly** (i.e., use `common.auth.verify_login()`).
- PIN must remain **masked** (no “show PIN”).

## Major Issues Observed & Solutions
1) **Approve button looked “dead” in packaged builds.**  
   - Root cause: nested imports/scope in the dialog and value resolution from the combobox/PIN variable.  
   - Fix: call `common.auth.verify_login(username, PIN)` directly (same as `app.py`) and add robust UI bindings.  
   - Added a small trace log on the share (`logs/imte_usage_trace.log`) with safe breadcrumbs.

2) **Combobox resolved empty username.**  
   - Cause: initial selection not set, or filtered list empty.  
   - Fix: always preselect first entry; always resolve to a username (fallback to first item).

3) **PIN not captured reliably.**  
   - Cause: rare mismatch between `StringVar` and entry content.  
   - Fix: read from `StringVar`, then fall back to `Entry.get()` before validation. Keep PIN masked.

4) **CSV signature mismatches.**  
   - Cause: missing `.sig` or not signing both local & share files.  
   - Fix: wrap all writes in a helper that writes CSV headers when needed and calls `update_sig_for_csv()` after each row.

5) **Users CSV schema drift (headers vary).**  
   - Insight: Normalize or rely on `verify_login()` pipeline. If you must parse CSV directly, normalize case/spacing and allow Latin-1 fallback.

## File/Folder Contracts
- `SHARE_ROOT/YYYY/MM/<month>_IMTE.csv(.sig)`, `<month>_BAKEOUTS.csv(.sig)`
- `SHARE_ROOT/logs/imte_usage_trace.log` for diagnostics
- `LOCAL_ROOT/audit_secret.key` for signing HMAC

## Support Playbook
- If approvals fail:
  1. Run from console to view exceptions.
  2. Check `imte_usage_trace.log` for `approve_ok user=…, role=…` then `save:writing_row`.
  3. Confirm the `users.csv` has the approver, active, and correct role.
  4. If network-only is mandated, ensure `common.auth` reads only from the share for login.

## Future Improvements
- Migrate CSV + `.sig` to a **signed SQLite** table with per-row HMAC and a monthly root.
- Centralize auth on the share or an internal service; drop local fallback for good.
- Add audit viewer that highlights signature breaks or mismatches visually.
- Automated nightly `verify_logs.py` run with email/Teams alerts.
