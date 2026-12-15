# SH705x ROM Tool — Reconciled Implementation Architecture

**Status:** RECONCILED BASELINE v1.0 — Gate 1 closed (2026-11-29); implementation work orders may now be allocated
**Owner:** Worker 3 (`git-ide-worker3-architecture`) — WO70055
**Authority:** `CONTROL/active_work_orders.md` for lifecycle; `CONTROL/WORKER_PROTOCOL.md` for execution; this document for architecture only

## 1. Purpose and standing

`CONTROL/WORKER_PROTOCOL.md` ("Current architecture gate") and `CONTROL/SH705X_ROM_TOOL_PLAN.md` §7/§9 both require the four Gate-1 architecture reports to be reconciled into one implementation-ready architecture before any implementation work order is allocated. All four are CLOSED and no reconciliation existed, so every SH705x implementation workstream was blocked.

This document is that reconciliation. It is the architecture authority for the shared-code boundary, the canonical interchange contracts and invariants, the separation of target facts from heuristics and donor hypotheses, and the bounded implementation sequence with its acceptance gates. It does not authorize implementation: each sequence item still needs its own registered work order with its own authorized paths.

## 2. Ingested sources and identities

| Source | Role | git blob | SHA-256 (16-hex prefix) |
|---|---|---|---|
| `CONTROL/WO70020.md` | tool inventory, migration boundaries | `93665e4482d874e0ebc3a3c223f4e18369b6bdaf` | `d78c76577037262d` |
| `CONTROL/SH705X_TOOL_INVENTORY.tsv` | 46-row / 17-path disposition matrix | `0439090eef76ad82e9cc5dff9035b94ae7f56e3d` | `0a21740c081bcd5a` |
| `CONTROL/WO70021.md` | data model report | `1485e75cede05fae793fc4586f4b7a168d40244f` | `bd0e611cea1326a1` |
| `CONTROL/SH705X_DATA_MODEL_SPEC.md` | `spec:sh705x-datamodel-v1.0.0` | `5f5a51eeea69974b7a51f2fb39ba12fd48550f36` | `f5a81567670fce45` |
| `CONTROL/WO70022.md` | runtime / test / CI readiness audit | `9a7430923a2f9cdbed347890c8873d3b9c821939` | `f9defaa17179f2ee` |
| `CONTROL/SH705X_PYTHON_TEST_MATRIX.tsv` | per-script runtime/dependency matrix | `d4e8cf34111a887bc83f4391b1f255c6206ec8e8` | `5aacd2ed5258b172` |
| `CONTROL/WO70023.md` | scanner→catalogue integration contract | `6527bdc4444377b8d7e7f7d904d5e01aac391786` | `c6ae6f5608d80901` |
| `CONTROL/SH705X_SCANNER_INTEGRATION_MATRIX.tsv` | 96-row / 13-column field contract | `81150c0dad58aaa40f5b865e874f6ff31b4cca5d` | `274c08abede24d8d` |
| `CONTROL/SH705X_ROM_TOOL_PLAN.md` | charter v0.3, gates 1–5 | `1aee8936825a65031024141a024af5d870a2d8df` | `d6b4006140a9cb13` |
| `CONTROL/SH705X_WORKBENCH_INTEGRATION_PLAN.md` | workbench integration v0.2 | `f87c1b4e5461071a4443a86da3a8a88a4ff768a4` | `1b77e150aa2ecbd0` |

Verification baseline: `main` at `4ba16ac95f1bd1598fab9151f60b5f1617d91dce`.

## 3. Verified drift: the four reports no longer fully describe `main`

Every row below was re-checked against current source rather than inherited from the reports.

| # | Report claim | Current `main` | Effect on this baseline |
|---|---|---|---|
| 1 | WO70020: 46 rows over 17 paths is the current toolchain | `tools/*.py` now holds 40 modules; the inventory omits at least `sh705x_rom_loader.py`, `sh705x_discovery_v2.py`, `romraider_ref_index.py`, `romraider_xml_export.py`, `romraider_scalar_alignment.py`, `a2l_address_order_audit.py`, `osiris_rom_inspector.py`, `nissan_rom_family_index.py`, `run_golden_corpus_validation.py`, `export_reader_trace_static_flow.py` and the eight `reader_trace_*` modules | Inventory dispositions bind only to its 17 inventoried paths; it is not a current-toolchain map and must not be used to allocate "new" modules that already exist |
| 2 | WO70020: three duplicate A2L parsers | Five parse entry points across four files: `a2l_structural_matcher.parse_a2l`, `nissan_sh705x_workbench.parse_a2l_rich`, `a2l_address_order_audit.parse_a2l`, `romraider_ref_index.parse_a2l_bytes_relational` / `parse_a2l_relational` | The relational parser is the consolidation target, and consolidation is a retirement job, not a build job (R2) |
| 3 | WO70020: three S19/HEX loaders; `load_any_rom()` a loader candidate | `tools/sh705x_rom_loader.py` (18,658 B, blob `06837ba0daa5a83979d946f81186825dcfe5faf3`) already consolidates BIN/ZIP/S19/HEX/DAT/OLS with explicit rejection diagnostics, and the workbench imports it | Loader consolidation is done on the canonical path; the remaining work is retiring the matcher's fixed-buffer duplicate (R2) |
| 4 | WO70020/WO70022: workbench, matcher, static-index, diagnostic and variant tools have no dedicated tests | `test_nissan_sh705x_workbench.py` exists with 14 tests; `test_sh705x_discovery_v2` 6, `test_romraider_ref_index` 6, `test_romraider_xml_export` 4, plus nine `test_reader_trace_*` / `test_a2l_address_order_audit` / `test_nissan_rom_family_index` suites | The "no tests" gap is closed for the workbench; the residual gap is fixture discipline (synthetic-only, deterministic goldens) and protecting the canonical suites in CI (R1) |
| 5 | WO70022: CI runs only the scanner suite and the registry suite | `sh7058-scanner-tests.yml` runs `python -m unittest -v` over the scanner, workbench, `a2l_address_order_audit`, `sh705x_discovery_v2` and `romraider_ref_index` suites, and prepares pinned Stage-16 windows | WO70022's CI facts are superseded; R1 extends this step rather than adding a parallel runner |
| 6 | WO70022/WO70023: no shared package; layout proposals only | `lib/romtool/address_registry.py` plus `lib/__init__.py` and `lib/romtool/__init__.py` exist (WO70052), with a CLI, tests and PR-CI wiring | The charter's `lib/romtool/` boundary is real; D1 adopts it instead of proposing it |
| 7 | WO70023: `to_per_address_catalogue()` is the next thing to build | `sh705x_discovery_v2.py` (41,054 B) already implements `to_per_address_catalogue(scan_document, *, address_space, processor_profile, donor_leads, optional_indices)` and `build_run_manifest(...)`, with `SCHEMA_CATALOGUE_V1 = "sh705x-per-address-catalogue-v1"` and `DATA_MODEL_VERSION = "sh705x-datamodel-v1.0.0"` | The vertical slice exists; R3 verifies it against the WO70006 gate instead of rebuilding it |
| 8 | WO70023: workbench table ends are inclusive (`t + sz - 1`) versus the scanner's exclusive end | Confirmed live at `nissan_sh705x_workbench.py:L342` (`"end": t + sz - 1`) while the scanner emits `end_exclusive` (`sh7058_cross_rom_scanner.py:L507-L508`, `L619`) | D5 fixes this at the boundary; it is a live off-by-one between two coexisting views, not a historical note |
| 9 | WO70022: no packaging; stdlib only; CI 3.11 vs local 3.12 | Confirmed: no `requirements.txt`, `pyproject.toml` or `setup.py`; workflows pin 3.11 | D2 confirmed unchanged; stay stdlib-only |
| 10 | Charter Gate 4: definition output is the last stage | `CALIBRATIONS/EL19A_1.0.xml`, `EL19A_1.0_manifest.md`, `f501_ETC.xml` and `EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/*` already exist (WO70051–WO70054) | Gates are out of order: a definition shipped before the catalogue/manifest gate closed. R7 reconciles the definition path onto the canonical evidence chain |

**Consequence.** §8's sequence is deliberately not the charter's build order. Three of its six original stages already have working implementations, so what actually unblocks the toolkit is consolidation, fixture and regression discipline, provenance joining and gate verification — not re-implementation.

## 4. Reconciled component boundaries

| Layer | Path | Responsibility | State |
|---|---|---|---|
| Shared library | `lib/romtool/` | processor- and ECU-neutral logic: address identity/registry, spans, hashing, serialization, manifest | EXISTS (1 module) — home for all new shared code |
| Commands | `tools/*.py` | independently executable commands; may also host a proven module not yet relocated | EXISTS (40 modules) |
| Canonical loaders | `tools/sh705x_rom_loader.py` | BIN/ZIP/S19/HEX/Consult-DAT/OLS decode, container vs decoded identity, explicit rejection diagnostics | EXISTS — canonical, do not duplicate |
| Canonical discovery | `sh7058_cross_rom_scanner.py` (`discover_helpers`, `extract_calls`, `build_scan_export`, `write_machine_exports`) | helper/call evidence and versioned scan JSON | EXISTS — canonical |
| Catalogue + manifest | `sh705x_discovery_v2.py` (`to_per_address_catalogue`, `build_run_manifest`) | lossless per-address grouping over the scan document; attributable run manifest | EXISTS — pending gate verification (R3) |
| Relational metadata | `romraider_ref_index.py` | relational A2L index, XML corpus index, ROM signature index, typed cross-reference | EXISTS — canonical parser |
| Definition output | `romraider_xml_export.py` | confidence resolver, preview-first XML generator, structural validator | EXISTS — needs evidence-chain reconciliation (R7) |
| Workbench | `nissan_sh705x_workbench.py` | thin command layer over the above | EXISTS — imports all four canonical modules; still carries legacy aggregates (R6) |
| Optional EL19A providers | `rom_access_indexer`, `build_static_indices`, `extract_diagnostic_rosetta`, `analyze_el19a_el13a_diff`, `reader_trace_*` | EL19A-specific, hash-pinned evidence and reader traces | EXISTS — expose only as optional providers (R8) |
| Processor backend | `lib/romtool/processors/sh705x.py` | SH-2 opcode, delay-slot, PC-pool and helper-call semantics | TO BE EXTRACTED (R4) |
| ECU profiles | `lib/romtool/profiles/` | Nissan helper bands, calibration windows, EL19A identities/checksum offsets | TO BE EXTRACTED (R4) |
| Tests | `tests/fixtures/`, `tests/test_*.py` | synthetic, deterministic fixtures for the above | TO BE ADDED (R1) |

Physical relocation of `tools/` modules into `lib/romtool/` is deliberately not part of this sequence (D1): moving 40 interdependent modules that bootstrap `sys.path` buys no functional capability and risks CI that already passes.

## 5. Decisions

Each decision resolves a conflict between at least two reconciled sources and states the test that keeps it honest.

| ID | Decision | Basis and tension | Testable consequence |
|---|---|---|---|
| **D1** | `lib/romtool/` is the canonical home for *new* processor/ECU-neutral shared code. Existing proven modules stay in `tools/` until a dedicated relocation WO provides import shims. No module is implemented twice. | Charter §3 wants `lib/romtool`; WO70020 wants incremental reuse and no wholesale rewrite; WO70052 already created `lib/romtool/address_registry.py` | New shared code lands under `lib/romtool/`; a proposal duplicating a canonical `tools/` module is rejected at review |
| **D2** | Python floor 3.10, CI 3.11, stdlib-only, no packaging file until an explicit packaging WO. | WO70022 recommends 3.10+/CI 3.11; charter §2/§9 confirm stdlib-first and no unapproved dependencies | A dependency or `pyproject.toml` appears only in a registered WO; every module imports on 3.10 |
| **D3** | `unittest` only. New fixtures live under `tests/` but must be wired into an existing workflow step; no pytest, no `conftest.py`, no second runner. | WO70022 proposes `tests/` plus pytest fixtures; current CI and every existing suite are `unittest`; WO70020 warns about behavior drift | The CI command lists the new suites explicitly; runs are reproducible with the stdlib alone |
| **D4** | Canonical interchange is versioned JSON/JSONL: `spec:sh705x-datamodel-v1.0.0` envelope, `sh705x-per-address-catalogue-v1` catalogue. TSV/CSV are derived review views and must carry the spec id in their header. | WO70021 versioning rules; WO70020 §4 (JSON canonical, TSV derived); WO70023 §2.6 | A TSV/CSV without a spec-id header is a defect; no canonical fact exists only in TSV |
| **D5** | Spans are half-open `[start, end_exclusive)` in the model. An inclusive end is a presentation artifact converted only at the render boundary. | Scanner emits `end_exclusive` (L507); workbench still emits `end = t + sz - 1` (L342); WO70023 §5 flags the off-by-one | A regression test asserts `workbench_end + 1 == catalogue.end_exclusive` for the same base, or the inclusive field is removed |
| **D6** | Every address carries an explicit domain (`file_offset` \| `rom_ea` \| `ram_ea`) and translation provenance. Candidate identity is `(decoded_sha256, address_space, base, processor_profile)`. EL19A addresses join the canonical address register instead of being re-derived. | WO70021 §3 forbids silent conflation; the scanner emits decoded-image offsets used as EAs; `to_per_address_catalogue` defaults `address_space="rom_ea"`; WO70051 froze the canonical register | Identity keys include the domain; an unproven domain is recorded as unresolved rather than defaulted; register-join mismatches are reported, not overwritten |
| **D7** | Conflicting observations are retained as variants plus explicit conflict flags. No component selects a winning geometry, width, axis or element type. | WO70021 §4/§5 (duplicates retained); WO70023 §3.3; charter §6 | Duplicate-address, conflicting-geometry and overlapping-span fixtures each yield one record per variant plus a true conflict flag |
| **D8** | CPU behavior belongs to a processor backend; helper bands, calibration windows, EL19A hashes/checksum offsets and layout bands belong to profiles. | WO70020 §3 destination column; charter §6; workbench plan §5 | Generic code contains no EL19A hex constant or expected hash; profile values are data, not conditions |
| **D9** | Optional providers (access/static indices, diagnostics, variants, reader traces) are hash-validated, explicitly typed, and return an explicit `unavailable` state; they never gate a generic command. | WO70020 §7; workbench plan §2.5; `_normalize_optional_index_state()` already implements the state | A missing or stale input yields `unavailable`, never an empty-but-successful result |
| **D10** | One relational A2L parser is canonical (`romraider_ref_index.parse_a2l_bytes_relational`). The other four are retirement candidates, not parallel authorities. | Five parsers exist; WO70020 §2 notes address-keyed overwrite defects; WO70021 §4 requires duplicates as separate records | Retirement requires equivalence tests over the same A2L; no new parser may be added |
| **D11** | Donor evidence is typed `evidence_class="donor"` with `is_target_proof=False`; it may never populate a target name, unit, axis or scaling. | WO70021 §8; WO70023 §6; the reference index already emits this shape | A donor-only match cannot change a displayed name/unit/scale; negative-control test |
| **D12** | The WO70006 raw-output gate needs a real attributable run package, not just the manifest builder. | WO70006 remains BLOCKED; `build_run_manifest()` exists but no published pinned-EL19A package | R3 produces per-call JSON, TSVs, manifest, stdout/stderr and exit status, or reports the exact remaining gap |

## 6. Interface contracts

### 6.1 Catalogue envelope (`sh705x-per-address-catalogue-v1`)

Sections map onto the data model: `manifest` (§9 run), `helpers` (§4 symbols of kind function), `candidates` (§5 calibration objects), `observations` (§7 calls/readers), `axes` (§6), `leads` (§4/§8 donor evidence).

Invariants:

1. One candidate per resolved base; every call row — resolved or unresolved — survives in `observations[]` keyed by `call_pc`.
2. `geometry_variants[]`, `axis1_variants[]` and `axis2_variants[]` with `geometry_conflict` / `axis*_conflict` are always present; never a merged winner.
3. Axes are first-class objects deduplicated by `(address, axis_type, count, end_exclusive, sha256)` and linked from candidates, never re-declared as table bases.
4. Spans are half-open and carry `status`; a truncated or out-of-region extent yields a null payload hash with the candidate retained.
5. `argument_evidence_method` and `argument_evidence_limits[]` propagate to every derived candidate.
6. Overlapping non-identical spans remain separate records.
7. Ordering is fixed (numeric address/PC order, sorted keys), so repeated runs are byte-identical.

### 6.2 Run manifest

Required: container path/size/hash, decoded image size/hash, tool name and source hash, runtime version, exact command line, exit status, captured output, per-output path/exists/size/hash, and the schema id. A manifest is written for every producing command, including failures.

### 6.3 Identity

`rom:<basename>#<sha256>`, `sym:`, `obj:`, `call:`, `ev:` and `run:` per WO70021, with `deterministic_id = sha256(run_id + json_dump(output, sort_keys=True))`. IDs must not rest on absolute addresses alone.

## 7. Evidence-class separation

| Class | Source | May assert | May never |
|---|---|---|---|
| Target observation | ROM bytes, call PC, opcode, delay slot, raw r4/r5/r6, span hash | address, width, extent, payload identity | semantic name or unit |
| Derived structure | grouping, spans, summaries, XML set comparison | candidate structure with method limits | reader semantics |
| Heuristic | nearest-`0x4F22` caller, 56-byte window (128 B opt-in), stub classification, layout bands | a labelled lead with its limitation | proven caller or geometry |
| Donor hypothesis | A2L/XML/catalogue/variant/exact-payload matches | match basis, source hash, confidence tier | target name, unit, axis, scaling |
| Optional provider | EL19A indices, diagnostics, variants, reader traces | typed context when hash-validated | gating a generic command |

## 8. Implementation sequence

Machine-readable form: `CONTROL/SH705X_IMPLEMENTATION_SEQUENCE.tsv`.

| Seq | Work item | Gate | Depends on | Why it is next |
|---|---|---|---|---|
| R1 | Regression foundation and synthetic fixtures | 2 | WO70055 | Every later item changes shared behavior; without fixtures the canonical suites regress silently |
| R2 | Retire duplicate loaders/parsers onto the canonical modules | 2/3 | R1 | Five A2L parsers and a fixed-buffer loader duplicate the canonical ones; equivalence tests come from R1 |
| R3 | Verify the catalogue/manifest vertical slice against the WO70006 gate | 2 | R1 | The slice exists; the gate needs an attributable published run package |
| R4 | Extract processor backend and ECU profiles | 3 | R1 | Moves EL19A constants out of generic code; required before any non-EL19A profile |
| R5 | Prove or bound the EL19A offset-vs-EA address domain | 2 | R1 | Catalogue identity keys and the register join depend on it; it is currently an unproven default |
| R6 | Workbench integration hardening (inclusive end, aggregate loss, unsupported paths) | 2 | R2, R3 | The workbench is the user-facing path and still flattens and off-by-ones what the canonical modules preserve |
| R7 | Reconcile the EL19A 1.0 definition path onto the canonical evidence chain | 4 | R3, R5, R6 | A definition already shipped; it must be reproducible from catalogue + register + Findings, not a parallel build |
| R8 | Optional evidence providers behind hash validation | 3 | R4, R6 | Additive context that must never gate generic commands |

**Gate 2 exit.** A supported SH7058 BIN produces byte-identical per-address JSONL plus derived TSVs/CSV and a complete manifest; every call, unresolved row and conflict is retained; identity is domain-explicit; the synthetic suite and the canonical suites pass in CI; no new dependency.

**Gate 3 exit.** Processor/profile split complete with no EL19A constant in generic code; relational A2L/XML cross-reference emits typed, hash-pinned matches; optional providers degrade to `unavailable`.

**Gate 4 exit.** The definition is regenerable from catalogue + canonical register + Findings state with a build manifest and validation report; the selected baseline is never silently overwritten.

## 9. Non-authorizations and no-repeat boundaries

- This work order implements nothing and registers no follow-on work order.
- Do not re-inventory the 17 inventoried paths (WO70020), re-specify the data model (WO70021), re-audit runtime/CI from scratch (WO70022), or re-derive the scanner field contract (WO70023).
- Do not re-run the 1D scalar/limiter sweep (`0x7800–0x9B00`, WO65090), donor A2L parsing (WO70017), scanner or corpus scans, or static-index generation.
- Do not modify ROMs, LSTs, A2Ls, XMLs, workbooks, catalogues, scope matrices, Findings records or the canonical address register.
- Do not treat `SH705X_TOOL_INVENTORY.tsv` as a current toolchain map (§3 row 1), or the EL19A 1.0 definition as architecture-conformant until R7.

## 10. Residual risks

1. **Un-inventoried modules.** Twelve-plus modules have no inventory disposition; their reuse boundary is asserted here from source and import structure, not from an audited row.
2. **Unproven address domain.** If EL19A offsets are not EAs, every catalogue identity key and register join must change; R5 is a blocker, not a nicety.
3. **Out-of-order gates.** A definition shipped before its evidence chain was reconciled, so its provenance cannot currently be regenerated end-to-end; R7 is a correctness item.
4. **Relocation pressure.** Modules already import each other through `sys.path` bootstraps with `# noqa: E402`; that is workable but brittle, and D1's deferral must not become an excuse to bypass the shared-library boundary for new code.
5. **Heuristic durability.** Nearest-`0x4F22` caller candidates and bounded register windows remain heuristics; every downstream export must keep labelling them as such.
