# Module: IMTE Usage (source for dropdowns)

## Purpose
Provide recent MWO and Asset tags to populate Bakeouts dropdowns, and MWO→Asset mapping.

## Source
- Scans the last ~24 months of `*_IMTE.csv` under LOCAL_ROOT.
- Also folds in current-month Bakeouts to avoid empty dropdowns.

## Mapping
- Builds a dict: **MWO → {valid Oven Assets}**.
- Oven filtering uses calibration master hints (asset names that look like ovens) and preserves Z-tags.

## TODO
- If needed, extend the lookback window or allow selecting a month range.

### Calibration Preview (v0.9.10)
- The preview uses `Calibration_Master.csv` and recognizes the following header variants:
  - **Last date**: `Last Cal`, `Cal Date`, `Last Calibration`, `Last Calibration Date`
  - **Due date**: `Next Due`, `Cal Due`, `Due Date`, `Next Calibration Due`

> Upcoming (v0.9.11): Due date will be color-coded (green/yellow/red) and show `(EXPIRED)` when past due.
