# EL19A Project Direction and Priority Plan — 2026-11-26

**Status:** Technical-priority guidance snapshot. Its queue/ownership examples are historical and non-operational; current assignments and execution rules come only from `CONTROL/active_work_orders.md` and `CONTROL/WORKER_PROTOCOL.md`. This document is not a substitute for individual evidence records.  
**Repository:** `ihatealladvertising/EL19A-`, branch `main`  
**Source snapshot reviewed:** `0f5e21718d17655a01c57d2bb24e499ea1232d60`  
**Authority:** `CONTROL/active_work_orders.md` controls WO lifecycle and assignments; `CONTROL/WORKER_PROTOCOL.md` controls worker execution; `CONTROL/INTEGRATION_STATUS.md` controls shared-main publication.

## Objective

Deliver two connected, co-equal outcomes:

1. **A genuinely usable Nissan EL19A / MR18DE MT RomRaider definition.** This is a concrete, reachable project deliverable in its own right—not merely a byproduct of generic tool development. Build it in small, verifiable releases from the substantial target-ROM, reader, cross-ROM, catalogue, workbook, Findings and existing XML evidence already available.
2. **A deterministic, modular, read-only SH705x ROM engineering toolkit.** Continue the reusable SH7055/SH7058 tooling programme, using EL19A as its first end-to-end validation corpus and reusing existing proven tools rather than rebuilding them wholesale.

> **2026-12-05 Override (`CONTROL/DEFINITION_PROGRESS_POLICY.md` §9):** Full end-to-end target traces are **no longer** required before promoting tunable names, `COMPU_METHOD` scalings, and axes into working XMLs. Use `sub_20DCE` RAM snapshot-alias propagation, **same-architecture SH7058 consensus** (`[SH7058-CONSENSUS]` from `EE310`, `8W83B`, `EL13A`, `CF48D`, V6/Juke A2Ls, `STAGE3_EL19A_UNIFIED_LEADS`), finite-space elimination (`[CONST/FLAT]` quarantine, `EL19A` vs `8W83B`/`EL13A` diff), and sink-first Fuel/Ignition/VTC/ETC traces—while banning cross-arch M4R shape-only promotions (`id_knks_thd_add`). Do not invoke §"Working evidence standard" item 2 below to strip consensus tables back to `Raw_UBYTE` / `Axis_Raw`.

Neither track is allowed to hold the other indefinitely. The current workbench, scanner, indexes, donor datasets and manual bounded analysis may advance the EL19A definition now; generic architecture/tool work should progressively automate and improve that work, not become a prerequisite for every definition release. Preserve target-side ROM facts separately from donor/A2L hypotheses and preserve unresolved semantics explicitly.

The goal is a definition that is structurally correct, honestly labelled, useful in RomRaider and progressively more tuneable—not a claim that every ECU algorithm, physical axis, unit or actuator path must be fully reverse-engineered first. Avoid open-ended tracing of internal status networks unless it resolves a specific high-value definition or tuning question.

## Programme decision — usable definition plus reusable toolkit (effective 2026-11-29)

The EL19A definition track proceeds independently and in parallel with the SH705x toolkit track. Do not wait for the complete generic architecture, universal scanner coverage, or a perfect semantic model before releasing a structurally sound EL19A definition. Use the strongest existing tools and evidence immediately; automate repeatable work as the shared toolkit matures.

**Definition-ready is not the same as fully semantically solved or automatically safe to tune.** A release-eligible object needs target-backed address/address-space, storage type and width, byte order, exact extent and geometry. Use a supported physical axis and conversion only where target-side evidence supports them. Otherwise use raw scaling and clearly labelled sample-index or raw-query axes, generic/provisional names and explicit confidence/limitations. Exclude or hold only when the address, storage, extent or geometry is materially unresolved or conflicting—not merely because a reader's complete physical meaning or downstream consumer is unknown.

**Practical tuneability is a higher, object-specific bar.** To present a table as physically tuneable, the operating domain/cell selection must be understood well enough to identify the intended region, either from a supported physical axis/query path or from a repeatable empirical relationship to an observable operating point and response. Complete knowledge of the ECU's full control algorithm, MBT strategy or every downstream internal state is not a universal prerequisite. Conversely, a correctly addressed raw table with unknown operating domain must not be portrayed as a known RPM/load/temperature tuning control. Prioritize axis/scaling/reader work when it unlocks a specific useful object or safe cell selection; do not require exhaustive axis completion for every object.

**Work-order priority rule:** preserve all currently registered FIFO assignments and dependencies. When a lane has capacity and new work is considered, favour bounded tasks that directly remove a release blocker, validate high-value map/axis/scalar objects, reconcile existing evidence, or automate a repeated step that materially accelerates those outcomes. Generic toolkit work remains important, but it must not displace a definition-critical task merely because it is more general. Do not create filler WOs or reorder current assignments through this direction note.

The current release scope remains versioned and bounded. Keep explicitly deferred families (including the planned later 1D-table, DTC/CID and immobilizer work) deferred unless the user changes the release scope. A usable staged definition is the immediate goal; later releases can add depth and coverage without invalidating earlier, well-labelled structural facts.

## Dedicated EL19A Axis Completion workstream (effective 2026-11-29)

A separate **EL19A Axis Completion** workstream is now active, independent of generic SH705x tool-development WOs. Its purpose is to finish target-side map-axis and query-domain evidence, then carry the same method through the deferred 185 one-axis curves. This is a finite definition-completion workstream, not an invitation to repeat broad scans or chase every internal ECU status path.

Authoritative plan: [CONTROL/EL19A_AXIS_COMPLETION_PLAN.md](EL19A_AXIS_COMPLETION_PLAN.md).

Coordinator-owned sequence outside Worker 1/2/3 FIFOs:
- **WO70078:** reconcile all target multidimensional map candidates against the target ROM and axis-link inventory; establish X/Y axis address, width, count, endian, raw values, orientation/order and sharing, or record a precise unresolved/held state.
- **WO70079:** trace only unresolved map readers and classify direct ROM-axis, transformed RAM, timer-derived, inline-index or implicit/fixed query domains; promote physical units/conversions only where EL19A arithmetic supports them.
- **WO70080:** reproduce the exact deferred 185-curve membership from source records and verify every curve's data extent, raw values, ROM-backed breakpoint vectors and sharing/linked relationships. Reconcile the four ETC schedules rather than assuming a count by subtraction.
- **WO70081:** complete reader/query-domain and supported physical conversion classification for all 185 curves, reusing prior traces and batching by helper family.

CF48D, CF49A, V6 and other Nissan definitions are targeted discovery/cross-check sources only. They may suggest what to investigate but cannot substitute for EL19A target ROM/code proof or populate an unproven physical axis. Raw/index/timer/RAM-domain axes remain explicitly labelled when physical units cannot be recovered.

This workstream is coordinator-owned, is not a dependency of generic SH705x tool implementation, and does not change existing worker assignments or FIFO order. Structural inclusion and the progress of the current usable definition remain independent of full semantic completion.

## Current execution — preserve the live queue

At the reviewed repository snapshot, the live register showed no ACTIVE WO and these five READY assignments:

| Lane | FIFO |
|---|---|
| Worker 1 | `WO70008` |
| Worker 2 | `WO70007 → WO70010` |
| Worker 3 | `WO70009 → WO70011` |

These assignments are already registered. Do not reassign, reorder, duplicate or pause them to implement this plan. Workers may start their assigned work immediately; a publication lock only pauses writes to shared `main`, not technical work or local pending preparation.

- **WO70007:** correct the Release 1 `0x0FEE0` object to the target-required 64 UWORD big-endian entries / 128-byte extent and verify the complete payload. Preserve the unresolved query grid. A 0–63 sample-index display is safer than an unverified physical breakpoint grid.
- **WO70008:** target-side validation of the dual-donor `mQTBL` structural lead at `0x0FEE0`; donor identity remains a hypothesis.
- **WO70009:** verify target-side geometry, axes and caller constellation for the `0x0D856` and `0x0C2D6` 8×8 UWORD maps; donor names remain hypotheses.
- **WO70010:** verify the `0x0F3EE` 16-point UBYTE curve and its reader/query/axis before considering the `mTTWISC` donor candidate.
- **WO70011:** reconstruct the six-call constellation around `0x77616`. Its report's initial five-address list conflicts with the workbench documentation's six-address list, which includes `0x0ECEE`; reconcile from target code rather than forcing a one-to-one mapping.

Do not create placeholder work merely to keep lanes occupied. Create the next WO only after a lane becomes available and a distinct, bounded payoff and dependency are clear.

## Next priority after the five allocated WOs

### 1. Consolidate proven corrections into a controlled Release 1.1

This is the shortest route to making the current definition more accurate using evidence already in the Findings system. Reconcile each item against the actual current XML, scope matrix, catalogue and manifest before editing; do not infer that a particular file is still stale without checking it.

- **`0x0FEE0`:** WO70007 owns the immediate XML/Release 1 correction. Integration must verify 64 UWORD cells and extent `0x0FEE0–0x0FF5F`. Do not publish the old `fixed_0_2048_63488` axis as established; exact breakpoints remain unresolved. The complete second half of the ROM payload had not been independently read in FND-000021.
- **`0x0ED64` / `0x0EDA0`:** FND-000018 and REC-000022 establish two 16×1 UBYTE thresholds using the same rescaled coolant-temperature query `U8[FFFF84B8]`, fixed raw query grid `0,16,…,224`, and clamp at query 240. There is no RPM operand. Reconcile the axis/query metadata and any remaining misleading RPM labelling. Keep raw values; do not invent °C or physical threshold units.
- **`0x0EE68` / `0x0F01C`:** FND-000019 and REC-000023 establish two 16×1 UBYTE curves on the same `FFFF84B8` coolant-temperature query and no RPM operand. Row 029's axis/query description is affected. Important exception: REC-000023 expressly distinguishes the unsupported physical RPM interpretation from the owner-directed provisional `Rpm_x25` display choice. Do not silently remove or change that presentation choice; flag it for explicit owner decision while correcting factual query metadata.
- **`0x0F02C`:** FND-000019 establishes a separate four-entry UBYTE bin-floor table, values 38/48/54/62, indexed 0–3. It is not a continuation of `0x0F01C`. It has no current XML/scope/catalogue object; consider a separate raw/provisional entry with an explicit bin-index axis.
- **`0x0DE6E` / `0x0E2ED`:** FND-000022 and REC-000025 establish two separate 16-point UBYTE vectors that each act as the other's axis/data through reciprocal calls. If included, preserve both objects, cross-reference the other vector as the axis and visibly mark them linked/edit-coupled. Do not assign permanent data-vs-axis roles, physical units or names. Treat the outside caller claim `0x05AB5A` as unverified; the recorded target callers are `0x05B23A` and `0x05B26A`. This pair is a later-release candidate, not a reason to delay correction of Release 1.

The known evidence is in `FINDINGS/records/FND-000018.md` through `FND-000022.md` and `FINDINGS/reconciliations/REC-000022.md` through `REC-000025.md`. Preserve their distinctions between target fact, owner presentation decision and unresolved physical meaning.

### 2. Unblock WO70006 only with complete, attributable raw outputs

WO70006 remains BLOCKED at its raw-output gate. The unified workbench is useful but does not, as documented, export complete per-call register/argument reconstruction: `scan --tsv/--json` gives table summaries with aggregated call PCs and axes; `audit --tsv` gives table-level rows; the A2L structural matcher writes console output and has no structured export flags. Do not treat aggregate metrics (293 bases, 115 reported omissions, 76 XML-only objects, cross-ROM counts) as a verified census without the underlying rows.

A sufficient follow-on package should preserve:
- full per-call rows: ROM hash, helper, exact call PC, enclosing function, data base, geometry, element type/width, byte extent, axis argument(s), query source/register/width/signedness, pre-call transform, interpolation/clamp contract, result register and any actually traced immediate consumer;
- explicit unresolved/null fields where the current implementation cannot reconstruct a value—never guessed register provenance;
- a per-input provenance manifest: repository path, exact ROM/A2L/tool hashes, command line, runtime version, output file names and hashes, and complete stdout/stderr;
- a reproducible cross-check from per-call rows to unique table inventory and to the XML, scope matrix and catalogue.

If a full exporter is too large, define the smallest complete bounded output that satisfies WO70006's acceptance gate, then continue manual bounded verification where necessary. Keep WO70006 BLOCKED until its required artifacts exist and can be read back.

### 3. Verify the next strong dual-donor lead: `0x0AFF2` / `0x0E5E8`

The workbench documentation reports a dual V6/Juke structural lead linking `0x0AFF2` (4×4 UBYTE) and `0x0E5E8` (8×1 UBYTE) to donor symbols `mTDATDDS` / `mTDATDPRE`. This is a high-value candidate for a new bounded target-side investigation after the current lane work. First confirm the exact source inputs and declarations; then verify target readers, query/axis roles, extent, and first consumer. Do not promote donor names or units from consensus alone.

### 4. Pivot toward fuel/air and physical outputs

The `0x0F712` / `0x10F8A` pair is reader-verified as a bidirectional 32×1 UWORD transfer pair (FND-000014 / REC-000016), but the MAF/airflow physical interpretation and capture provenance remain unresolved. `FFFF1066` is a computed internal result, not an established physical measurement. The next productive investigation should connect this input-side path toward load/fuel calculation and, separately, work backward from concrete injector, ignition-coil or other physical output writes to their calibration inputs.

Prioritize a bounded chain with a real endpoint over another open-ended survey of internal flags. Do not claim injector pulse width, AFR, trims, true ignition degrees, knock retard or actuator control until target code establishes it. A proven generic/raw calibration object can still be useful before all those physical questions are solved.

### 5. Variant differences are a candidate generator, not semantic evidence

The current workbench documentation reports 37 same-address payload differences between EL19A and EL13A and multiple relocated/non-trivial differences versus 8W83B. Treat those counts as tool-summary leads until per-table provenance is available. Candidate addresses reported outside the current WOs include `0x0AFF2`, `0x0E5E8`, `0x0E658`, `0x0ED8C`, `0x0EE48`, `0x10CC2`, `0x12A4E` and `0x12D18`. A difference is not automatically variant-specific or meaningful; verify helper geometry, payload and target-side use before prioritizing it.


## Tooling integration clarification — 2026-11-26

The current workbench and the separate cross-ROM scanner must be distinguished when assessing WO70006 and future tool work.

- `tools/nissan_sh705x_workbench.py` remains aggregate-oriented at `cmd_scan()` and `cmd_audit()`: its TSVs summarize unique tables and aggregate call PCs. It does not yet expose the scanner's complete call-level records through the workbench interface.
- `tools/sh7058_cross_rom_scanner.py` already implements `build_scan_export()` and `write_machine_exports()`, including per-call, per-table and per-helper JSON/TSV outputs plus source/tool metadata. This is reusable capability and should be wired into the workbench instead of duplicated.
- The scanner export does not prove every call's semantics. Its caller-start field is a nearest-prologue candidate; register reconstruction is a bounded linear-window heuristic; query source, signedness, full transform, interpolation/clamp contract, result register and downstream consumer are not all established by that export.
- The output package still needs a complete external run manifest with hashes of all generated artifacts, complete command/log details and exit status. Merely finding the exporter in source does not satisfy WO70006's required raw-output gate. **WO70006 remains BLOCKED** until its actual registered artifacts and reconciliation are produced and verified.
- `rom_access_indexer.py` and `build_static_indices.py` can supply valuable RAM/ROM access, GBR and consumer context, but their current run paths verify a fixed EL19A ROM and listing. Use hash-validated cached indices or explicitly invoked EL19A providers; do not run full static analysis implicitly from every inspection command and do not present these tools as generic SH705x modules.
- `extract_diagnostic_rosetta.py` and `analyze_el19a_el13a_diff.py` are useful diagnostic/variant evidence providers, but their fixed addresses, pinned source identities and assumptions make them EL19A-specific today. Their outputs should be optional, separately typed candidate context, not target calibration proof.
- Reconcile `RELEASE1_SCOPE_MATRIX.csv`, `RELEASE1_SCOPE_MATRIX_R1.csv`, both current definition baselines, the tiered XML and `candidate_register.csv` as distinct sources. Conflicting scope dispositions, provisional working conversions and owner-selected presentation exceptions (including `Rpm_x25`) must remain visible rather than being silently overwritten.

The detailed source-level integration requirements and recommended sequence are in [SH705X_WORKBENCH_INTEGRATION_PLAN.md](SH705X_WORKBENCH_INTEGRATION_PLAN.md). This clarification does not change the live queue, WO70006 status, calibration definitions or protected evidence.


## Working evidence standard

Use a practical two-layer standard:

1. **Definition-ready structural fact:** the target ROM supports the effective address/address-space mapping, element type/width/signedness, exact bounded byte extent, dimensions/geometry, byte order and payload. Those facts must be reproducible and free of unresolved material geometry conflicts. A scanner base, helper-call record or donor match alone is not sufficient without target-byte extent/geometry validation. **Full reader mechanics, query provenance and downstream consumer tracing are not required** for a raw/provisional RomRaider object. Where physical axes/query domains are not established, use clearly labelled sample-index axes and raw scaling; do not invent engineering units or physical orientation.
2. **Semantic promotion:** a physical name, physical axis/query domain, unit, conversion, strategy role or actuator consequence requires target-side evidence appropriate to that claim—normally the relevant reader/query path and, for runtime function/actuator claims, a supporting consumer/endpoint path. Donor A2Ls, exact-payload or same-geometry cross-ROM matches, value shape and screenshots may strengthen or rank hypotheses but do not substitute for target-side proof.

Do not let semantic uncertainty prevent a safe generic/raw definition when structural facts are adequate. Conversely, do not use a plausible name, unit or conversion to conceal unresolved address, extent, type or geometry. Preserve established user-directed presentation decisions separately from firmware facts.

**Permanent threshold decision — effective 2026-11-27:** reader mechanics and downstream consumer traces are semantic-enrichment evidence, not mandatory gates for including a structurally supported raw/provisional calibration object. This supersedes any earlier wording in this project-direction document that made those traces part of the minimum structural inclusion test.

**Practical tuning distinction — effective 2026-11-29:** structural correctness is sufficient for honest raw/provisional definition inclusion, but not by itself proof that a table is physically tuneable. Physical tuneability requires a defensible operating-domain/cell-selection model or repeatable empirical correlation to an observable operating point and response. Do not require complete ECU-algorithm or MBT understanding where the relevant calibration relationship can be isolated and evaluated; do not guess at the domain where it cannot.

## What this plan does not do

- It does not rewrite existing live WO assignments, FIFO order, dependencies or lifecycle. Future task generation and prioritization must follow the 2026-11-29 programme decision above; this note does not silently reorder current work.
- It does not close, reopen or unblock WO70006.
- It does not authorize changes to protected ROM/LST/A2L evidence, workbook, scanner source, or Release 1 files outside a separately scoped and authorized WO/integration batch.
- It does not make any calibration change suitable for use on a vehicle. All work remains static research/definition engineering.

## Source anchors

- `CONTROL/active_work_orders.md`, current lane table and operational frontier.
- `CONTROL/WORKER_PROTOCOL.md` and `CONTROL/INTEGRATION_PROCEDURE.md`.
- `CONTROL/WO70007.md`–`CONTROL/WO70011.md`.
- `FINDINGS/records/FND-000014.md`, `FND-000018.md`, `FND-000019.md`, `FND-000021.md`, `FND-000022.md`.
- `FINDINGS/reconciliations/REC-000016.md`, `REC-000022.md`–`REC-000025.md`.
- `tools/nissan_sh705x_workbench.md` and `tools/a2l_structural_matcher.md`.


## Historical programme decision — tool first, EL19A definition as byproduct (2026-11-26; superseded 2026-11-29)

Historical note only: on 2026-11-26 the direction was to place the modular ROM tool first and treat the EL19A definition as its byproduct. The user superseded that hierarchy on 2026-11-29 with the co-equal, parallel deliverable decision above. The toolkit scope and already-registered architecture WOs remain valid; the byproduct-only priority is no longer operative.

- **Primary deliverable:** a reusable, deterministic, read-only toolkit for SH7055/SH7058 ROM identification, address-space normalization, helper/call discovery, calibration candidate isolation, structural geometry/extent validation, relational Nissan symbol cross-reference and provenance-complete export.
- **First vertical-slice acceptance:** a supported SH7058 BIN produces a per-address JSONL catalogue, derived CSV/TSV review exports and a run manifest. Every candidate retains individual call evidence, exact checked extent, duplicate/conflicting interpretations and explicit unresolved fields.
- **Target/donor separation:** target-ROM facts and reader evidence are one data layer. A2L/XML donor declarations, sibling-ROM payload/shape matches, variant differences, diagnostic metadata and screenshots are separately typed hypotheses or contextual evidence. They may rank leads but cannot silently rename or rescale target objects.
- **EL19A byproduct:** use the exact EL19A ROM/profile and current Findings/Reconciliation state as the first acceptance corpus. Generate the conservative RomRaider definition as a downstream output, with an auditable build manifest and validation report. Do not overwrite existing baseline XML during generation.
- **Architecture gate:** WO70020, WO70021 and WO70022 remain registered and retain their current FIFO/dependencies. Reconcile their reports before fixing shared APIs or allocating implementation work; do not interrupt or reassign current workers.
- **Scope:** BIN-first and read-only. HEX/S19, Nissan DAT/PDX, decryption/bootblock handling and SH7055-specific expansion require individually validated adapters/profiles. ROM patching, checksum modification and flashing are excluded.

The detailed implementation sequence is in CONTROL/SH705X_ROM_TOOL_PLAN.md and CONTROL/SH705X_WORKBENCH_INTEGRATION_PLAN.md. This priority change does not change the operational queue or authorize edits to protected ROM/LST/A2L evidence or current calibration baselines.