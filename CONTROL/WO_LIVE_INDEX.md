# EL19A — Auto-Generated Work-Order Ownership Dashboard

> **Do not hand-edit this view.** Generated deterministically from `CONTROL/WO*.md` and `CONTROL/registry_pins.json` by `tools/wo_registry.py`.

- **Repository:** `ihatealladvertising/EL19A-` · **Authority branch:** `main`
- **Current Workbook:** `WORKBOOK/EL19A_Master_Reverse_Engineering_Workbook_V58_WO65114_ThinReferenceCloseout_2026-11-21.xlsx` (149 sheets)
- **XML Baseline:** `public/assets/aistudio/EL19A_merged_definition_v3_08a300db.xml` + `EL19A_ignition_decoded_fragment_33ea8e67.xml`
- **Catalog Staging:** `CALIBRATIONS/discovered_tables_catalog.csv`
- **Parsed Records:** `840` total (`45` structured v4, `795` legacy)

## Lane Allocation (Zero-Collision Prefixes)

| Lane | ID Range | Highest Used | Next Free | Session Assignment |
|---|---|---|---|---|
| `git-1` | `WO65200`–`WO69999` | `WO66051` | `WO66052` | Primary Git IDE / coordinator worker lane |
| `aistudio` | `WO70000`–`WO79999` | `WO70081` | `WO70082` | Stateless AI Studio container lane (no local .git; disjoint files only) |
| `git-2` | `WO80000`–`WO89999` | — | `WO80000` | Secondary Git IDE / parallel external worker lane |
| `reserve` | `WO90000`–`WO99999` | — | `WO90000` | Reserved synthesis / coordinator batch lane |

## Active Claims & Lease Health

_No active CLAIMED work orders._

## Target Scope Lock Table

_No active hex/key scope locks held._

## Structured Queue & Dependency Unblocking

| WO | Declared Status | Effective State | Priority | Depends On | Title |
|---|---|---|---|---|---|
| [WO70048](WO70048.md) | `RESERVED` | READY | P1 | `WO70017`, `WO70026`, `WO70039` | Recursive EVIDENCE XML inventory and cross-ROM calibration-source reconciliation |
| [WO70061](WO70061.md) | `RESERVED` | READY | P1 | `WO70055`, `WO70056`, `WO70060` | Implement multi-donor scalar alignment and duplicate safeguards |
| [WO70064](WO70064.md) | `RESERVED` | WAITING_DEPS | P3 | `WO70056`, `WO70058`, `WO70059`, `WO70061`, `WO70063` | Refactor workbench command boundaries after regression hardening |
| [WO70067](WO70067.md) | `RESERVED` | READY | P1 | `WO70055`, `WO70056`, `WO70066` | Implement the R1 synthetic regression foundation for canonical SH705x data contracts |
| [WO70068](WO70068.md) | `RESERVED` | WAITING_DEPS | P2 | `WO70055`, `WO70067` | Retire duplicate A2L parsers and the matcher fixed-buffer ROM loader |
| [WO70069](WO70069.md) | `RESERVED` | WAITING_DEPS | P2 | `WO70055`, `WO70067` | Extract the SH705x processor backend and Nissan ECU profiles |
| [WO70070](WO70070.md) | `RESERVED` | WAITING_DEPS | P1 | `WO70041`, `WO70042`, `WO70043`, `WO70044`, `WO70067`, `WO70069` | Specify Reader Trace v0.2 control-flow and per-call provenance |
| [WO70071](WO70071.md) | `RESERVED` | WAITING_DEPS | P1 | `WO70067`, `WO70069`, `WO70070` | Implement Reader Trace v0.2 bounded CFG and per-call state propagation |
| [WO70072](WO70072.md) | `RESERVED` | WAITING_DEPS | P2 | `WO70051`, `WO70055`, `WO70059`, `WO70065`, `WO70067` | Specify deterministic EL19A 1.0 definition provenance and build manifest |
| [WO70073](WO70073.md) | `RESERVED` | WAITING_DEPS | P2 | `WO70006`, `WO70058`, `WO70059`, `WO70065`, `WO70067`, `WO70072` | Implement deterministic EL19A 1.0 build and provenance manifest |
| [WO70074](WO70074.md) | `RESERVED` | WAITING_DEPS | P2 | `WO70031`, `WO70051`, `WO70055`, `WO70059`, `WO70066`, `WO70067` | Specify a deterministic evidence-gap and investigation work-order generator |
| [WO70075](WO70075.md) | `RESERVED` | WAITING_DEPS | P2 | `WO70059`, `WO70067`, `WO70074` | Implement the deterministic evidence-gap analyzer and draft-WO generator |
| [WO70076](WO70076.md) | `RESERVED` | WAITING_DEPS | P3 | `WO70055`, `WO70058`, `WO70059`, `WO70067`, `WO70069` | Implement hash-validated optional evidence providers for the SH705x workbench |
| [WO70077](WO70077.md) | `RESERVED` | WAITING_DEPS | P3 | `WO70074`, `WO70075`, `WO70076` | Design the optional AI advisory and local-model integration boundary |
| [WO70078](WO70078.md) | `RESERVED` | READY | P1 | `WO70031`, `WO70051`, `WO70053`, `WO70054`, `WO65323`, `WO65324` | Reconcile every target EL19A map against the ROM and X/Y axis-link inventory |
| [WO70079](WO70079.md) | `RESERVED` | WAITING_DEPS | P1 | `WO70078` | Complete unresolved EL19A map reader, query-domain and physical-axis classification |
| [WO70080](WO70080.md) | `RESERVED` | WAITING_DEPS | P1 | `WO70079`, `WO70053`, `WO70054`, `WO70051`, `WO70031` | Reconcile the exact deferred 185 EL19A one-axis curves and their stored axes |
| [WO70081](WO70081.md) | `RESERVED` | WAITING_DEPS | P1 | `WO70080` | Complete reader, query-domain and supported physical-axis evidence for the deferred 185 EL19A curves |

## Recent Closed Structured Work Orders

| WO | Lane | Priority | Owner | Closed/Claimed Timestamp | Title |
|---|---|---|---|---|---|
| [WO70066](WO70066.md) | `aistudio` | P1 | `aistudio-sh705x-worker1` | `2026-11-29T07:18:18Z` | Specify the remaining R1 synthetic regression matrix for canonical SH705x modules |
| [WO70065](WO70065.md) | `aistudio` | P1 | `aistudio-sh705x-worker1` | `2026-11-29T07:03:44Z` | Prove or bound the EL19A file-offset versus ROM-effective-address domain |
| [WO70063](WO70063.md) | `aistudio` | P2 | `aistudio-workbench-worker2` | `2026-11-29T07:48:37Z` | Build a non-destructive legacy work-order metadata sidecar |
| [WO70062](WO70062.md) | `aistudio` | P2 | `aistudio-workbench-design-worker1` | `2026-11-29T06:52:40Z` | Audit safe structured-metadata backfill for legacy work orders |
| [WO70060](WO70060.md) | `aistudio` | P1 | `aistudio-workbench-design-worker1` | `2026-11-29T06:40:10Z` | Specify donor-independence and scalar-alignment safeguards |
| [WO70059](WO70059.md) | `aistudio` | P1 | `aistudio-workbench-worker2` | `2026-11-29T08:05:00Z` | Implement the read-only address dossier command |
| [WO70058](WO70058.md) | `aistudio` | P1 | `aistudio-workbench-worker2` | `2026-11-29T07:08:44Z` | Correct the workbench half-open span boundary contract |
| [WO70057](WO70057.md) | `aistudio` | P1 | `aistudio-workbench-design-worker1` | `2026-11-29T06:24:22Z` | Specify the address dossier contract and source joins |
| [WO70056](WO70056.md) | `aistudio` | P1 | `aistudio-workbench-worker2` | `2026-11-29T06:48:38Z` | Add XML audit coverage and synthetic workbench regression foundation |
| [WO70055](WO70055.md) | `aistudio` | P1 | `git-ide-worker3-architecture` | `2026-11-29T05:47:08Z` | Reconcile WO70020/WO70021/WO70022/WO70023 into one implementation-ready SH705x architecture baseline |
| [WO70054](WO70054.md) | `aistudio` | P1 | `aistudio-el19a-definition-integrator` | `2026-11-29T05:19:33.737Z` | Upgrade EL19A 1.0 to a user-facing tuning definition with the complete ETC set |
| [WO70053](WO70053.md) | `aistudio` | P1 | `aistudio-el19a-release1-builder` | `2026-11-29T04:11:49Z` | Build EL19A RomRaider 1.0 maps-and-scalars definition |
| [WO70052](WO70052.md) | `aistudio` | P1 | `aistudio-el19a-coordinator` | `2026-11-29T03:52:08Z` | Build the reusable ROM address-registry reader and EL19A profile validator |
| [WO70051](WO70051.md) | `aistudio` | P1 | `aistudio-el19a-coordinator` | `2026-11-29T03:44:30Z` | Freeze EL19A calibration addresses and publish the canonical target register |
| [WO70050](WO70050.md) | `aistudio` | P1 | `aistudio-findings-reconcile-worker1` | `2026-11-29T06:11:50Z` | Reconcile 0x848A/0x848B object identity and the 0x8550 mDSHCUT contradiction |
| [WO70049](WO70049.md) | `aistudio` | P1 | `aistudio-romindex-worker2` | `2026-11-29T04:54:02Z` | Implement exact XML-table payload crosswalk across the Nissan ROM corpus |
| [WO70047](WO70047.md) | `aistudio` | P1 | `aistudio-readertrace-worker1` | `2026-11-28T13:55:02Z` | Resolve EL19A 0x0F10E grid wording and Stage-16 listing provenance |
| [WO70046](WO70046.md) | `aistudio` | P2 | `aistudio-readertrace-worker2` | `2026-11-28T15:40:00Z` | Reproduce donor A2L address-order alphabetical correlation |
| [WO70045](WO70045.md) | `aistudio` | P1 | `aistudio-el19a-coordinator` | `2026-11-28T13:55:00Z` | Reconcile Release 1 scalar alignment against the scope matrix and shipped XML |
| [WO70044](WO70044.md) | `aistudio` | P1 | `aistudio-readertrace-integrator` | `2026-11-28T05:30:00Z` | Apply production-backed per-call static flow to EL19A 0x10F8A |
| [WO70043](WO70043.md) | `aistudio` | P1 | `aistudio-readertrace-integrator` | `2026-11-28T05:02:00Z` | Produce exact EL19A 0x0F10E per-call static-flow evidence |
| [WO70042](WO70042.md) | `aistudio` | P1 | `aistudio-readertrace-integrator` | `2026-11-28T04:52:40Z` | Per-call static-flow adapter for Reader Trace v0.1 |
| [WO70041](WO70041.md) | `aistudio` | P3 | `aistudio-readertrace-worker2-audit` | `2026-11-28T05:22:08Z` | Advisory audit of SH-2 reader-analysis reuse and test coverage |
| [WO70040](WO70040.md) | `aistudio` | P1 | `aistudio-readertrace-worker1` | `2026-11-28T04:47:27Z` | Reconstruct and evidence-audit the 0x0F10E reader-trace graph |
| [WO70039](WO70039.md) | `aistudio` | P1 | `aistudio-el19a-coordinator` | `2026-11-28T02:32:38Z` | Nissan master-ROM and structural-family index |
