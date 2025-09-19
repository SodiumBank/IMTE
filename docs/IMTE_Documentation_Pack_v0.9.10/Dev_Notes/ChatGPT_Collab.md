# ChatGPT Collaboration Notes (what to remember)

## Project structure (must not change)
- Run from project **root**; `app.py` at root.
- All tabs in `tabs/` with `__init__.py` (package imports like `from tabs.imte_usage import ...`).
- Windows dev path typically: `C:\Users\danie\Desktop\IMTE`.

## Bakeouts tab guardrails
- Top-row layout fixed: **MWO**, **Oven Asset**, **S/N**, **Temp**, **Duration (hr)**, **Start**, **End**, **Comments**.
- UI uses hours for duration; storage uses **minutes**.
- **Two duration columns** in grid: Entered vs Actual; Actual stays blank until computed.
- **Search** must be case-insensitive and use **effective** rows.
- **MWO→Asset** filtering is mandatory; enforce at save.
- **Approval**: no self-approval; end time required; all fields present; compute actual duration if missing.
- **Refresh** dropdowns + grid on tab-selected (`<<NotebookTabChanged>>`).

## Data rules
- `BAKEOUTS.csv` gains `duration_entered_min` and `duration_actual_min` (append-only). Keep **legacy** `duration_min` updated.
- Correction rows use `parent_entry_id` and `correction_reason` (`end`, `approval`, `set_duration_actual`).

## Near-term next steps
- Print F09003 (auto-fill & print), optional PDF export.
- Role-based approval restriction to QA/Admin if requested.
- Multi-month search.
