# Operations Guide

## Calibration refresh (current behavior in v0.9.10)
- **Refresh Cal Data… (top button)** opens a dialog:
  - Choose a **GAGEpack DB** (`.gpg/.mdb/.accdb`) → app tries ODBC export via pyodbc.
  - Choose a **CSV** → app reads and rewrites `Calibration_Master.csv` directly.
- **Destination of Calibration_Master.csv** (v0.9.10): next to the EXE or `app.py`.
  - This will move to **SHARE_ROOT** in v0.9.11 (see ROADMAP).

## Calibration preview
- Type an **IMTE Asset** and the preview shows:
  - **Status** (equipment status from CSV, e.g., *In-Use*, *Available*)
  - **Last** (last calibration date)
  - **Due** (next due date)
  - **Make, Model, SN**

## Backsearch (right pane)
- Enter an **MWO** and click *Find Assets* to see historical usages across months.

### Refresh Calibration (v0.9.10 behavior)
- **Refresh Cal Data…** supports two paths:
  1) **GAGEpack DB** (`.gpg/.mdb/.accdb`): requires `pyodbc` + a working **Microsoft Access ODBC** driver. If connect fails, you'll be prompted to use CSV.
  2) **CSV export from GAGEpack**: always supported; headers like **Last Cal/Cal Date** and **Next Due/Cal Due** are recognized.

**Where the file goes now**: `Calibration_Master.csv` is written next to the EXE. (Will move to `SHARE_ROOT` in v0.9.11.)
