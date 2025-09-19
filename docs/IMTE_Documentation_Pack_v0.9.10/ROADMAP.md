# Roadmap — v0.9.11

**Planned changes (not yet in v0.9.10):**
1. **Preview polish**
   - Color-code **Due**: green (OK), yellow (Due Soon), red (Expired). Append “(EXPIRED)” when past due.
   - Keep **Status** as equipment status from the CSV (In-Use/Available/etc.).

2. **Cal master location**
   - Move `Calibration_Master.csv` to **SHARE_ROOT** (network logs directory). Continue to fall back to EXE dir if offline.

3. **UI cleanup**
   - Remove the **bottom** “Refresh Cal” button. Keep only the top button.

4. **Entry ID + Search**
   - Change `entry_id` from 12-char hash to **5-digit code**.
   - Extend backsearch to look up by **MWO, Asset, or Entry ID**.
   - (Optional) Show entry ID in bold in the Log Entry area.

If you'd like, I can prep a tiny, safe patch that only touches these areas and nothing else.
