# WO90304 — Exact-payload cross-ROM match audit

**Status:** BOUNDED COMPLETE  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH705822N  
**Target decoded SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**V22:** `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml`; sweep manifest records SHA-256 `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553`, size 373,537 bytes.  
**Scope:** Existing 292-row corpus reconciliation only. No new corpus scan, XML edit, or semantic promotion.

## Executive result

The current V2 join is reproducible from the committed 292-row TSV and the downloaded scanner workflow artifact:

| Join status | Rows |
|---|---:|
| Exact same-role target extent and payload match | **268** |
| No scanner counterpart | **21** |
| Cross-role address-only overlap | **3** |
| Extent/payload conflicts | **0** |
| **Total** | **292** |

The 268 exact matches comprise 178 V22 table roots and 90 V22 raw axes. The three address-only cases are table-root leads at 0x10BD8, 0x12B9E and 0x12BDE that overlap scanner axis objects at the same numeric offsets; they are not exact same-role matches.

The 21 no-counterpart rows comprise 19 roots and two axes. The existing residual-21 audit provides target-side dispositions for all 21. They are not 21 newly unknown calibration tables; they are known subsystem objects, branch/call extraction misses, direct-indexed data, packed sub-vectors, or existing owned investigations.

## 1. Reproduction and target identity

Read and parsed:
- `EVIDENCE/EL19A_CORPUS_LEADS_SCANNER_JOIN_V2.tsv` (292 data rows).
- `EVIDENCE/EL19A_CORPUS_LEADS_SCANNER_JOIN_V2.md`.
- `EVIDENCE/EL19A_CORPUS_RESIDUAL_21_DISPOSITION_V1.md`.
- Scanner workflow artifact `el19a-corpus-enabled-scan-d310ba28bd882c2aff68ac42a63a7e18661f3c54`, run 48999830448, artifact ID 16628090069.

The downloaded ZIP was extracted and its four payload artifacts were SHA-256 checked against `run_manifest.json`:
- `catalogue.json`: `c81b7ded4473f85c37da714b64c917f2f94114ad7a0fe25220540aaa90238de0`.
- `evidence_dossier.json`: `ea245c01d8bb6d51ffd7610234d508080c40be2d8a96b4a446e48f8530c59b6d`.
- `scan_export.json`: `f890dc8fd7b590279dfd7cb5268b6c6133bfc86bc26b393ab0987baad3f54bd7`.
- `run_logs.json`: `fef5c3d3da8f7aefea3448d96aabcf29735bc5e919c9f647a102cc0a76f462c2`.

The scanner run manifest records:
- target ROM decoded SHA-256 exactly matching the required value;
- 1,048,576-byte target image;
- FID 8CMCKRN5 / SH705822N / SH7058 profile;
- run exit status 0, no errors;
- 293 table candidates, 147 axes, 377 observations, 369 resolved calls and eight unresolved calls.

The V2 corpus join and scanner dossier both reproduce 268 / 21 / 3. The dossier records 292 rows and the same three-way count. All four downloaded artifact hashes matched the run manifest.

## 2. What an exact match means

The join is role-aware and uses the target scanner's `file_offset` address space. Exact matching requires the same role (table root to table candidate; raw axis to axis), byte extent/length and payload SHA-256. The source index records element type/width, dimensions and byte order as separate geometry/representation fields. A same-address, same-shape, same-name or similar routine is not sufficient.

The 268 exact rows divide into:
- 178 exact table-root joins, each attached to a target scanner candidate with target observations (249 target observations across those candidates).
- 90 exact raw-axis joins, attached to target scanner axis objects.

This establishes exact byte/extent correspondence at the target address and a target-side structural candidate/axis. It does **not** by itself establish the same physical function, semantic equivalence, safe tunability, or engineering units.

The three address-only rows have no exact same-role target counterpart. Their scanner targets are axes at the same numeric offsets; preserve them as cross-role overlaps.

## 3. Donor identity and evidence policy

The 292-row source register retains per-row donor metadata (FID counts, sampled SH7058 FIDs, external XML names, Juke exact-match fields, V6/CF48D/M4R lead fields, source role and lock tier). Among the 268 exact rows:
- 158 have sampled SH7058 FID metadata.
- 51 have a Juke exact-match field populated.
- 135 have V6/CF48D/M4R lead metadata.
- 13 have external XML names populated.

These are source-presence counts, not counts of independently verified equivalent applications. The corpus sweep is a mixed donor corpus; a row's FID/source counts must not be treated as a vote for a specific engine/application without identity resolution.

Machine-checked across all 292 rows in the scanner dossier:
- every row has `evidence_class=donor`;
- every row has `is_target_proof=false`;
- every row has `semantic_equivalence_asserted=false`;
- every row has `physical_units_or_conversions_promoted=false`.

The scanner's own candidate evidence remains target structural evidence, but the donor payload relationship remains donor corroboration. The scanner run did not request a full reader-trace provider; static target observations carry explicit limits on function boundaries, branch alternatives, query source, signedness and downstream consumers. Existing target-side traces must independently support any semantic statement.

## 4. All exceptions

The complete 24-row exception register is delivered in `EL19A_CORPUS_LEADS_SCANNER_EXCEPTION_AUDIT_V1.tsv`.

### Three cross-role address-only cases
- `0x10BD8`
- `0x12B9E`
- `0x12BDE`

Each is a V22 table-root lead whose numeric offset matches a scanner axis object, not a same-role table candidate. No payload/extent match is claimed.

### Twenty-one no-counterpart cases
Nineteen roots and two axes are fully described in the pre-existing `EL19A_CORPUS_RESIDUAL_21_DISPOSITION_V1.md`. They include:
- already-owned ignition/sensor/pedal subsystem objects;
- branch-specific R4 alternatives at shared helper callsites;
- repeated helper invocations missed by first-call-only extraction;
- delay-slot effective pointer updates;
- explicit-axis helper calls;
- direct-indexed parameter blocks and packed sub-vectors.

The existing residual report identifies exact target-side PCs, arguments and owner work orders for these rows. This audit preserves those dispositions and does not duplicate their semantic investigations. In particular, the six-byte overlap between 0x10BAE and the 0x10BB8 axis remains explicit; neither object is merged or discarded.

## 5. Reproducibility and limits

Exact reproduction commands used in this audit:
- Parse the 292-row TSV and count `join_status`.
- Parse `evidence_dossier.json` and count `corpus_lead_reconciliation.rows[].join_status`.
- Check every row's donor/evidence-policy flags.
- SHA-256 the four extracted workflow artifact payloads and compare with `run_manifest.json`.

The original scanner workflow command and source pins are recorded in the artifact manifest. It completed successfully with exit status 0. This audit did not rerun the full corpus sweep or rescan the ROM; it independently checked the committed join and the preserved scanner artifact outputs. No scanner code or corpus input was modified.

**Interpretation boundary:** exact byte identity corroborates payload conservation and structural placement. It does not prove donor/target application identity, common function, physical units, calibration purpose or safe tunability. The 21 no-counterpart results are scanner coverage gaps or already-understood structures, not evidence of absence from firmware.

## 6. Acceptance

- [x] Reproduced 292 rows: 268 exact, 21 no counterpart, 3 address-only, zero conflicts.
- [x] Target ROM identity verified from the scanner run manifest.
- [x] Payload extent, length and SHA-256 join basis confirmed; typed geometry/byte order retained as separate fields.
- [x] Bounded target sample checked through candidate-level dossier; all 178 exact roots have target observations.
- [x] All 24 exceptions accounted for; all 21 no-counterpart rows have existing target-side dispositions.
- [x] Donor identity fields retained without treating corpus counts as semantic votes.
- [x] All 292 rows preserve donor-only policy flags.
- [x] No XML, ROM, LST, A2L, scanner, or unrelated work-order edits.

**Result:** WO90304 bounded objective satisfied. No automatic XML promotion.
