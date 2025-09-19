# CSV Signing & Verification

## What’s signed
- Every monthly CSV (`*_IMTE.csv`, `*_BAKEOUTS.csv`) has a `.sig`:
  - Line 1: `HEADER,<HMAC(header)>`
  - Line 2+: `ts,entry_id,<HMAC(prev_hash|joined_row)>`

`joined_row` is the entire data row with `|` separators. Each signature depends on the previous one, forming a hash chain.

## Secret Key
- Stored locally at `LOCAL_ROOT/audit_secret.key` (32 random bytes). If missing, a new one is generated.
- No secrets are kept on the share.

## Verifying
```bash
python tools/verify_logs.py
```
- Walks both `LOCAL_ROOT` and `SHARE_ROOT` folders.
- Fails if: CSV missing, `.sig` missing, header mismatch, row count mismatch, or any chain break.

## Notes
- Signature files are **append-only**; do not rewrite historical lines.
- If a correction is needed, append an overlay row that references the original `entry_id`.
