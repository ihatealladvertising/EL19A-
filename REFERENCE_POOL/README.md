# EL19A Master Cross-Reference Pool

**Purpose:** a source-preserving, searchable reference corpus for the EL19A / Nissan Versa MR18DE project. This is a logical conglomeration and indexed cross-reference of the existing material, not a merged binary or a new calibration definition.

## Target identity and authority boundary

The target anchor is `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB, SHA-256:

`bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

Target-side ROM/listing/reader evidence decides EL19A semantics. Donor sources can suggest names, structure, axes, units, architecture or candidate correspondences, but are never promoted to target proof by name similarity, same numeric address, table geometry, or platform family alone.

## Pool structure

| Layer | Purpose | Primary files |
|---|---|---|
| Source inventory | One record per unique content hash; aliases retained | `generated/source_registry.tsv`, `generated/source_aliases.tsv` |
| A2L declarations | CHARACTERISTIC, AXIS_PTS and MEASUREMENT records, with source-local axis and conversion references | `generated/a2l_declarations.jsonl.gz` |
| A2L COMPU_METHODs | Full source-pinned method declarations, raw six coefficients, units, declared direction and both affine directions where invertible | `generated/a2l_compu_methods.jsonl.gz` |
| XDF items | Tables, constants, flags, data placements, dimensions, axes, equations and category tags | `generated/xdf_items.jsonl.gz` |
| WinOLS/DAMOS | Embedded symbol records, value/axis storage, dimensions, units and scaling | `generated/ols_damos_records.jsonl.gz` |
| Diagnostic schema | EMS3110 DIDs, live-data records, requests, devices and auto-identifications | `generated/ems3110_ddt_records.jsonl.gz` |
| RomRaider XML | Donor/target XML documents, nested axes, scaling and ROM identity metadata | `generated/romraider_xml_documents.jsonl.gz` |
| Cross-reference groups | Exact-name and same-numeric-address candidate groups; explicitly non-promoting | `generated/xref_groups.tsv`, `generated/xref_group_members.tsv` |
| Guide navigation | Heading-level index for the 19BE2A HTML tuning guide | `generated/19be2a_guide_sections.tsv` |
| PDF text | Page-level text and term-to-page index for local PDF manuals/patents | `generated/pdf_text_pages.jsonl.gz`, `generated/pdf_term_index.tsv` |
| External literature | UpRev/EcuTek manuals and Nissan patent reference metadata | `external_references.tsv` |
| Existing specialist products | Curated relational graphs, crosswalks, template library and target evidence | `xref_assets.tsv` |
| Seed crosswalks | Explicitly documented cross-source leads and their limits | `seed_crosswalks.tsv` |

The original source files remain in their existing repository locations. Generated records carry both SHA-256 and Git blob SHA-1 and a source path; exact duplicates become aliases rather than separate independent observations.

## Source families and their boundaries

- **M4R-746 / M4R-712:** primary MR-family functional reference. The two are related variants and correlated evidence; do not count them as two independent confirmations.
- **Juke RFCC / V6 RFCC:** Nissan-native SH7058RFCC donor material. Keep the RFCC hardware/application identities intact.
- **V4Y713 FCC:** a separate SH7058FCC sibling application; do not merge it with RFCC because names overlap.
- **`p_659_r19e1.a2l`:** additional Nissan ignition/reference A2L. Its exact source identity and conversion/processor metadata are to be resolved by the canonical parser.
- **`19BE2A.xdf` and `19BE2A_tuning_guide.html`:** VQ40DE / SH7058 donor pair. The guide's [OK]/[~]/[?]/[!] tags are specific to that definition; they do not confer confidence on EL19A.
- **Juke Nismo RS `.ols`:** WinOLS container with embedded 1TV1B DAMOS. Reuse the established parser and 7,267-record catalog; every match remains a donor hypothesis.
- **EMS3110 JSON:** diagnostic definitions, not calibration maps. Keep DIDs, live-data schemas, requests, devices and auto-identifiers in a distinct namespace.
- **UpRev/EcuTek manuals:** tuning/diagnostic procedure and strategy context. Preserve exact manual edition, model and application scope.
- **Nissan patents:** historical design disclosures. They support architectural categories (knock detection, ignition correction, electronic-throttle fail-safe), not claims that EL19A implements the exact patented claims.

## Build

From the repository root, using Python 3.11+ and the existing repository dependencies/modules:

```bash
python tools/build_master_xref_pool.py --root . --out REFERENCE_POOL/generated
```

The builder:
1. scans all loose A2L files and all `.a2l` members inside ZIP, RAR, 7z, TAR and tar.gz archives (using `bsdtar` for non-ZIP containers);
2. similarly scans loose and archived XDF/OLS files, and page-indexes PDFs in supported archives;
3. uses the repository's existing canonical relational A2L parser, XDF parser and WinOLS DAMOS parser;
4. flattens the specified EMS3110 JSON into separate diagnostic record classes;
5. reuses the RomRaider XML corpus parser;
6. indexes exact-name and numeric-address collisions without asserting semantic equivalence;
7. records parser failures and source hashes instead of silently dropping a source.

All writes are confined to the generated output directory. PDF/manual files are inventoried by hash and location in this initial build; local PDF text is extracted page-by-page with Poppler `pdftotext`; blank pages are tagged `NO_TEXT_REQUIRES_OCR_REVIEW` rather than silently treated as searchable. EcuTek online manual indexes remain external links until exact model-specific PDFs are added. No OCR is run automatically. The workflow in `.github/workflows/master-xref-pool.yml` builds and packages the generated pool as an Actions artifact.

## First-pass coverage and known next expansions

- The tracked repository inventory contains six distinct loose A2L contents at this checkpoint, with duplicate copies represented as aliases. The build script also discovers A2L members embedded in the repository's ZIP corpus, so the actual count is expected to grow.
- The two local UpRev PDF contents and duplicate paths are retained by hash: one legacy copy whose exact revision still needs verification, plus the explicitly named Rev. 2 document. Do not label either file Rev. 8 merely from a chat reference.
- The repository includes the official EcuTek ProECU Nissan 370Z (2008-on) Tuning Manual PDF at `EVIDENCE/Nissan 370z - Tuning.pdf`; it is a VQ37VHR comparator, not EL19A calibration proof. EcuTek's RaceROM Custom Maps manual remains an external linked reference until its exact PDF is added.
- The patent seed list includes US4313412A (fuel pulse-width/correction architecture), US4630584A (octane-responsive ignition), US5092160A and US5115779A (knock detection), US5884605A (ignition timing), US6209518B1 and US6276331B1 (ETC fail-safe), and US6276333B1 (torque/throttle constraint control). Expand with exact family/claim records when a patent review requires them.
- Patent PDF already in the repository: `EVIDENCE/US6276333.pdf`. Patent US6276331B1 is the separate single-sensor fail-safe ETC patent; do not confuse the two adjacent patent numbers.
- Existing M4R relational exports, Juke DAMOS catalog, Nissan template library, target crosswalks and evidence reports are linked in `xref_assets.tsv`, not copied or mutated.
- This is the **v1 pool architecture and reproducible builder**. The workflow emits the full first generated index; it does not alter V23/V24 XML/XDF, ROM bytes, calibration values, or existing evidence artifacts.

## Confidence and evidence classes

Use the following classes in downstream queries:

- `TARGET_PROVEN`: direct EL19A ROM/listing/reader/writer evidence.
- `VEHICLE_XREF`: platform service-manual/connector evidence, not an ECU die-pin map.
- `DONOR_A2L_DECLARATION`, `DONOR_DAMOS_HYPOTHESIS`, `DONOR_OR_TARGET_XDF_METADATA`: source-specific calibration definitions only.
- `DIAGNOSTIC_SCHEMA_METADATA`: DIDs/live-data/request/device definitions, not ECU execution semantics.
- `ARCHITECTURE_CONTEXT`: manuals, patents and tuning strategy material.
- `CANDIDATE_CROSS_REFERENCE`: matching names, geometry, addresses or patterns that still require adjudication.
- `CONFLICT_UNRESOLVED`: evidence currently supports competing interpretations; neither side is silently selected.

When an xref appears to disagree with target code, retain all competing candidates and their evidence. Never rewrite an established target-side result because a donor label looks more familiar.


## Target metrology and conversion-direction supplement (2026-12-30)

The following curated target-side supplements are additive to the source-preserving v1 build:

- `target_metrology_register_v1.tsv` — selected EL19A query axes, physical-domain hypotheses, scalar candidates, target evidence and confidence boundaries.
- `rat_func_direction_audit_v1.tsv` — raw A2L coefficient records, source pins, standards-direction formulae and current-indexer direction discrepancies.
- `../EVIDENCE/EL19A_METROLOGY_AND_RAT_FUNC_DIRECTION_AUDIT_V1_2026-12-30.md` — explanatory report and target-specific dispositions.

**RAT_FUNC direction — canonical parser v1.3.0:** ASAM MCD-2 MC defines `RAT_FUNC` as `INT=f(PHYS)`. The parser now records this explicitly in `rat_func_physical_to_internal_*` fields and emits the analytic inverse in the retained `linear_formula`, `linear_scale` and `linear_offset` fields (internal/raw → physical), only when the affine form is invertible. Raw six-coefficient declarations and source provenance are preserved. The generated pool artifact must be rebuilt with this parser version before consuming its derived fields; the source-pinned audit table remains available as a worked example.


## RAT_FUNC direction correction and current generated build (2026-12-30)

The earlier `rat_func_direction_audit_v1.tsv` and its explanatory V1 report preserve the state of the investigation when parser direction was in dispute. They are historical as-of-run evidence; their old-parser comparison column is not the current implementation status. Use the corrected table `rat_func_direction_audit_v2.tsv` and completion report `../EVIDENCE/EL19A_RAT_FUNC_DIRECTION_CORRECTION_V2_2026-12-30.md` for the current parser result.

Canonical parser v1.3.0 has now been regression-tested and the master pool rebuilt:
- A2L parser version in manifest: `1.3.0`.
- `generated/a2l_compu_methods.jsonl.gz`: 5,633 source-pinned COMPU_METHOD declarations from 7 A2Ls, preserving original coefficient text, units, declared direction, and both affine directions where supported.
- `generated/a2l_declarations.jsonl.gz`: 134,410 A2L symbol/axis/measurement declarations.
- 292 unique source contents, 329 path aliases, 189 archives, zero archive scan errors, six known parse errors (incompatible Renault OLS variants).
- Successful build: [Actions run 52822786870](https://github.com/ihatealladvertising/EL19A-/actions/runs/52822786870); artifact ID 18269867837; ZIP SHA-256 `b2462f3dcd42f8609ae87105865ddb27486b3397998ec0851b3ab5c8ed52c775`.

For RAT_FUNC, ASAM defines `INT=f(PHYS)`; parser `linear_formula/linear_scale/linear_offset` are now the analytic internal/raw→physical inverse, while `rat_func_physical_to_internal_*` fields hold the declared A2L direction. The separate V3 target-compu verifier passed 37 focused tests, regenerated 109 records and verified all 71 affine methods in both directions with zero disagreements. This does not promote donor conversion values to EL19A target-unit truth. See `../EVIDENCE/COMPU_METHOD_TARGET_VERIFICATION_V3/verification_summary.json` and the RAT_FUNC completion report.

The pool workflow path filter now includes `tools/romraider_ref_index.py`; a parser change will trigger a fresh pool build rather than leaving derived conversion metadata silently stale.


## Target metrology reassessment V2 (2026-12-30)

Use these current evidence products for EL19A axes, scalar candidates and cold-enrichment fixed-point arithmetic:

- `target_metrology_register_v2.tsv` — source-pinned target/query evidence, corrected 0x0EBE8 query FFFF85A9, scalar candidate unit equations and promotion boundaries.
- `cold_enrichment_fixed_point_audit_v1.tsv` — target-proven two-stage Q6 product equation and comparison with donor 1/128 and 1/64 Z hypotheses.
- `../EVIDENCE/EL19A_TARGET_METROLOGY_REASSESSMENT_V2_2026-12-30.md` — explanation and confidence dispositions.

**Important 0x0EBE8 correction:** The 0x4DB1C instruction is the JSR delay slot for the 0x4DB1A call; it loads R6 from R0 before sub_22EFC begins. Therefore 0x0EBE8 queries U8[FFFF85A9]. The preceding 0x0EBD8 lookup at 0x4DB0C queries U8[FFFF849A]. Historical WO90031 and dependent query-source notes now carry appended errata; their old statements are not current.

**Fixed-point boundary:** The target cold branch computes `((((C*L)>>6)*R)>>6)*U8[FFFF84ED]`. Donor 1/64 factors for L/R are a coherent, medium-confidence factorization; donor 1/128 for C is not demonstrated by the target arithmetic. Keep all three Z arrays Raw_UBYTE until FFFF84ED and the complete normalization are understood.

**Scalar boundary:** V6/4Y713 1/s² and ms conversions remain donor candidates. Target raw values, target read paths and donor conversions are recorded separately; none is promoted to XML display scaling.

## 2026-12-30 follow-up — PID 0x42 input-voltage scale and ASR7 correction boundary

The initial §6 text above contains a stale ASR6 calculation and should not be used. The existing 2026-12-24 follow-up later in this report already corrected it to ASR7 by counting six SHAR operations in sub_223FC plus the SHAR in the RTS delay slot at 0x2240A. The exact expression is:

    D = max(0, 75 + ASR7((175 - U8[FFFF852A]) * 92))

The 2026-12-24 follow-up also traced U8[FFFF852A] to AN0/ADDR0 through FFFF17BA and FFFF858A and the FFFF8534→FFFF84D4 snapshot. The voltage domain is now resolved by the OBD Mode 01 PID 0x42 serializer: the same byte is represented at 0.08 V/count. Therefore 175 counts = 14.00 V.

The corrected conclusion is not that FFFF1D6E is measured in volts or milliseconds. Its **input** is a control-module-voltage representation; 0x08578 is a voltage-dependent slope coefficient and 0x08E64 is the base correction at the 14 V pivot. FFFF1D6E remains an internal additive timer/duration correction. Its downstream DCNT clock is EXTAL/32, but board EXTAL frequency and pin-level injector-on time are not established. Keep both constants Raw_UBYTE and do not apply ms/us scaling.

See EVIDENCE/NISSAN_SH7058_SYNTHESIZED_XML_EXTRACTION_METHOD_V1.md (PID 0x42 / ASR7 reconciliation), EVIDENCE/EL19A_TARGET_METROLOGY_REASSESSMENT_V2_2026-12-30.md, and REFERENCE_POOL/target_metrology_register_v2.tsv.

### 0x0EBE8 RPM axis now target-proven (2026-12-30)

Use `target_metrology_register_v2.tsv` and `rat_func_direction_audit_v2.tsv` for the current disposition. The earlier statement that the donor 25 RPM/count scale was merely a candidate is superseded: WO90232 Action C calibrates the shared U16[FFFF8596] source through OBD PID 0x0C, establishing U8[FFFF85A9] at 25 RPM/count. The V24 reconciled preview applies `Axis_RPM_x25` to its 0x0E09A query axis. Its Z factor remains Raw_UBYTE; the donor 1/64 Z conversion is not promoted.


The 0x0EBE8/0x0E09A query axis is now target-proven RPM x25 using the shared PID0C-calibrated U16[FFFF8596] source; the reconciled noncanonical V24 preview applies Axis_RPM_x25. See the V2 metrology report and validation run 52835817077. This does not alter the raw Z-value disposition.
