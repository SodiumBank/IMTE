# Printing: F09003 Bake Out

## Goal
Auto-fill and print the **F09003 Bake Out.xlsm** form using selected bakeout data.

## Field mapping (proposed)
- MWO → MWO field
- Oven Asset → Oven/Chamber field
- S/N → Serial Number field
- Temp (°C) → Set Temperature
- Start Time / End Time → Start/End on form
- Duration (hr) → use **Actual** if present else blank
- Comments → Notes

## Implementation plan
1. Read the macro-enabled workbook via `openpyxl` or `win32com.client` (Windows; to preserve macros).
2. Populate fields, compute derived durations where needed.
3. Save to a temp path (`.xlsx` or `.xlsm`) and trigger print via COM.
4. Optional: Export PDF next to the CSV month folder for archive.

## Next steps
- Wire a **Print** button under the Search pane (prints the selected row’s MWO set).
- Add validation and a preview step if required.
