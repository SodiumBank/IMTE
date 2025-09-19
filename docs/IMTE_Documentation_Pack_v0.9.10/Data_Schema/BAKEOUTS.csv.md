# Data Schema: BAKEOUTS.csv

Append-only CSV. Header (current v9.4.9):
```
entry_id, ts, user, role, workstation, app_version,
mwo, oven_asset, temperature, start_ts, end_ts, comments,
approved_by, approved_ts, parent_entry_id, correction_reason,
serial_number, duration_min, duration_entered_min, duration_actual_min
```

## Field notes
- **entry_id**: 12-char hex (base row id)
- **ts**: ISO-8601 timestamp (local)
- **parent_entry_id**: empty on base rows; set on correction rows
- **correction_reason**: e.g., "end", "approval", "set_duration_actual"
- **duration_min**: legacy duration (minutes). We still update this for compatibility.
- **duration_entered_min**: operator-entered duration (stored as min)
- **duration_actual_min**: computed from `start_ts`→`end_ts` (min)

## Effective record merge
- Start with base rows (no `parent_entry_id`).
- Overlay corrections keyed by `parent_entry_id` (ignore "void*" rows).
- Applied fields include: end_ts, comments, temperature, approved_by, approved_ts, serial_number, duration_min, duration_entered_min, duration_actual_min.
