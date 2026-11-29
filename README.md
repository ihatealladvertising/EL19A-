# EL19A ECU Reverse-Engineering Project

Private repository for the Nissan EL19A / SH7058 ECU reverse-engineering project and NissanDefinitions-compatible RomRaider XML development.

## Project identity
- Target: 2008 Nissan Versa / Sentra C11X, manual transmission
- ROM: `VERSA f501.bin`, 1 MiB
- MD5: `46991697c502052752a2cabcb84c9e27`
- CPU: Renesas SH7058 / SH705822N, SH-2 big-endian
- FID: `8CMCKRN5`
- ROM base: `0x00000000`

## Current project pointers
- [Project state](PROJECT_STATE.md)
- [Operational work-order control — single source of truth](CONTROL/active_work_orders.md)
- [Current worker protocol](CONTROL/WORKER_PROTOCOL.md)
- [Current project direction](CONTROL/PROJECT_DIRECTION_2026-11-26.md)
- [SH705x ROM tool plan](CONTROL/SH705X_ROM_TOOL_PLAN.md)
- [Dedicated EL19A Axis Completion plan](CONTROL/EL19A_AXIS_COMPLETION_PLAN.md)
- [Authority and snapshot conflicts](CONTROL/authority_and_conflicts.md)
- [Current V58 Master Workbook](WORKBOOK/EL19A_Master_Reverse_Engineering_Workbook_V58_WO65114_ThinReferenceCloseout_2026-11-21.xlsx)
- [V53 historical source manifest](WORKBOOK/V53_SOURCE_MANIFEST.md)
- [Artifact migration queue](MIGRATION_QUEUE.md)
- [Calibration register guide](CALIBRATIONS/README.md)

## Programme objective

The project has two co-equal deliverables: a usable, progressively more tuneable EL19A / MR18DE MT RomRaider definition, and a reusable, deterministic SH705x ROM engineering toolkit. The definition must advance with existing tools and evidence now; completion of the generic toolkit is not a prerequisite.

A structurally verified raw/provisional calibration object may be included with honest index axes and raw scaling even when physical semantics remain unresolved. Practical tuneability additionally requires defensible operating-cell selection and an observable relationship to the intended response. Do not let incomplete semantic knowledge block useful definition progress, and do not represent unknown axes or conversions as established facts.

The dedicated [EL19A Axis Completion workstream](CONTROL/EL19A_AXIS_COMPLETION_PLAN.md) is coordinator-owned and independent of generic tool development. It completes all map X/Y axis structures and reader/query domains, then the exact deferred 185 one-axis curve cohort, using target ROM/code as authority and Nissan donor definitions only for targeted cross-checks.

## Authority and evidence policy
- `CONTROL/active_work_orders.md` on GitHub: sole operational authority for work-order lifecycle, assignments and FIFO order.
- `CONTROL/PROJECT_DIRECTION_2026-11-26.md`: current strategic direction and priority standard.
- `CONTROL/WORKER_PROTOCOL.md`: current worker execution rules.
- Former OneDrive Control Notebook: superseded historical archive; leave unchanged.
- Master Workbook and Findings: technical archive for accepted evidence and decisions; use their current repository pointers.
- Original ROM/LST/XML/reports/scripts: source artifacts with their own provenance.
- Chat: temporary working context.
- Preserve conflicting snapshots; never silently merge or promote a hypothesis.
- Structural inclusion requires target-backed address, storage, extent and geometry. Full reader/consumer proof is required only when making the corresponding semantic claim or establishing a specific practical tuning relationship. Donor names/scaling are not target proof.

## Repository layout
- `CONTROL/` — operating protocol, work-order state and continuity notes.
- `EVIDENCE/` — evidence decisions and open leads.
- `CALIBRATIONS/` — provisional candidate register and definitions.
- `ANALYSIS/` — reusable scripts, tools and reports.
- `DISASSEMBLY/` — immutable source exports and separately versioned annotations.
- `WORKBOOK/` — workbook releases and migration manifests.

## Migration status
GitHub operational control is maintained in `CONTROL/active_work_orders.md`; re-read it for current lifecycle and FIFO state. The current Master Workbook pointer is V58 in that register. The former OneDrive Control Notebook is retained unchanged as a historical archive. Earlier V53–V57 workbook releases remain historical; use V58 for the current engineering archive. Original ROM/LST/A2L files and other protected evidence must retain their own provenance and must not be modified as part of definition generation.

## Safeguards
- Repository is private.
- Do not commit credentials, tokens or personal data.
- Preserve original ROM, listings, workbooks and scripts unchanged.
- Assess large listings for Git LFS.
- Do not alter or upload project files to OneDrive/Library without explicit authorization.
- No XML or workbook edits unless explicitly requested.
