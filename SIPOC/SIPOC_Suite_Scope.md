# SIPOC Suite — Scope & Governance
_Last updated: 2025-08-16_

## Vision
A single lightweight suite that maps **SIPOC/COPIS** trees, links processes, logs **KPIs** and **time studies**, estimates effort/cost/lead-time, and
integrates **IPC‑HERMES‑9852** machine data — all backed by an auditable workbook and file index.

## Objectives
- Author master SIPOC trees with linked sub‑processes and feedback loops.
- Attach KPIs, control limits, time studies, and documents to each step.
- Build reusable **Process Library** and **Flow Templates** for rapid planning.
- Quote via estimator using **Median/P95** time studies, **OEE**, **RTY**, and changeover amortization.
- Track and improve operations with **Lean/Six Sigma** (takt, OEE, SPC, PFMEA, SMED, 5S, Kanban).
- Collect machine events via **IPC‑HERMES‑9852** bridge and roll into KPIs/time studies.
- Maintain full traceability through **Master_Index.xlsx** and snapshot diffs.

## Out of scope (for now)
- Full MES/MOM, ERP write‑backs, or PLC control.
- Vendor‑specific machine drivers beyond standard Hermes XML.
- Real‑time SPC alarms (batch updates supported; live hooks later).

## Deliverables (living)
- **Master workbook**: `Master_SIPOC_vX.Y.xlsx` (v0.5+ includes Lean/6σ tabs)
- **Apps**: `sipoc_studio_plus.py`, `sipoc_studio_lean.py`
- **Hermes bridge**: `hermes_bridge.py` + `hermes_config.json`
- **Audit**: `Master_Index.xlsx`, `file_audit.py`
- **Docs**: this Scope, `CHANGELOG.md`, `CHATGPT_README.md`, `CHATGPT_LOG.md`, `Master_Document.md`
- **Tooling**: `run_menu.(bat|sh)`, `doctor.py`, `patch_release.py`, `requirements_all.txt`

## Roles & RACI
- **Process Owner** — maintains SIPOC & control plan, approves changes (A/R)
- **Quality** — SPC, MSA (Gage R&R), PFMEA governance (A/C)
- **Manufacturing Eng.** — library/flows, time studies, SMED, 5S (R)
- **Test Eng.** — FCT/ICT plans, capability limits (R)
- **SCM** — Kanban sizing, lead-times (C)
- **Program Mgmt** — scope, changelog, releases (A)

## Architecture (high level)
- **Data core**: Excel workbook as system-of-record; pandas for IO
- **Desktop UI**: Tkinter apps (Plus/Lean)
- **Telemetry**: Hermes TCP/XML proxy → CSV → Excel appenders
- **Governance**: file audit snapshots, versioning (`VERSION.txt`), changelog

## Milestones (evergreen)
- M1 Setup & baseline (v0.5) — workbook, apps, audit, Hermes bridge
- M2 Estimating excellence — time-study driven quotes + routing export
- M3 Lean rollout — takt/OEE/SPC/PFMEA/5S live usage
- M4 Machine data — Hermes CT → Time_Studies + OEE automation
- M5 Reports — process plans, SPC packs, weekly ops dashboards

## KPIs
- CT vs **TAKT_S**, FPY/RTY, OEE, Cpk on CTQs, Chgover (SMED), 5S, Quote accuracy (±%), Lead-time hit rate
