# Module: Approvals (QA/Admin)

## Rules (v9.4.9)
- No self-approval: the creator of a base entry cannot approve it.
- End time/date required to approve.
- All fields must be populated; actual duration is computed if missing.
- PIN verification via `session.verify_pin(pin)`.

## Next steps (optional)
- Enforce specific roles (e.g., only QA or Admin may approve) using `session.role`.
- Add audit display (who approved, when).
