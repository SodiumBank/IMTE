# Module: Bakeouts Tab

## Purpose
Log bakeouts by MWO and oven asset; capture S/N, temp, start/end times; support approvals.

## Current UI (v9.4.9)
Top row (left → right):
1. **MWO** (readonly dropdown)
2. **Oven Asset** (readonly dropdown, **filtered** by selected MWO)
3. **S/N** (text)
4. **Temp (°C)** (text/number)
5. **Duration (hr)** (text/number; shown/entered as hours, stored as minutes)
6. **Start Time** (hour:minute + AM/PM, with **Now** shortcut)
7. **End Time** (hour:minute + AM/PM, with **Now** shortcut)
8. **Comments**

Buttons: Save New Entry, Edit Selected…, Approve Selected, Reset

Main grid (top): columns
- TS, MWO, OVEN_ASSET, S/N, TEMP, DUR ENTERED (HR), DUR ACTUAL (HR), START, END, APPROVED, USER
- Row colors: **red** (needs approval), **green** (approved)

Search (bottom): enter MWO (case-insensitive) and list bakeouts from **effective** records.

## Behaviors
- **Save requires**: S/N, Temperature, Duration (hr), Start Time. (End time optional at save.)
- **Actual duration** is computed and recorded when End time is set (Edit) or at approval-time fallback. It updates **duration_min** (legacy) and **duration_actual_min**.
- **Approval**:
  - Disallowed if creator == approver.
  - Disallowed if End time missing.
  - Disallowed if any required field missing.
  - Writes an approval correction row with `parent_entry_id` set to the base entry.
- **Dropdown refresh** when the tab is selected (keeps current selections if still valid).
- **Oven Asset** list is restricted to assets tied to the selected **MWO** (from IMTE usage + current Bakeouts).

## Data flow
- New entry writes a **base row** to `BAKEOUTS.csv`.
- Edits/approval write **correction rows** with `parent_entry_id` referencing the base entry.
- Effective view merges base + corrections, ignoring voided entries.

## Known constraints / TODO
- Printing not yet wired: see `Printing/F09003_Bake_Out.md`.
- Role-based approval (QA/Admin only) can be enforced in addition to PIN if desired.
