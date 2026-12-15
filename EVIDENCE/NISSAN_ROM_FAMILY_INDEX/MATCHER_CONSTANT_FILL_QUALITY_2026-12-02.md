# Constant-byte payload classification in the calibration-lineage matcher — 2026-12-02

**Work order:** WO90014 — CLOSED  
**Final technical run:** [SH705x Scanner & Workbench Regression Tests #46907558203](https://github.com/ihatealladvertising/EL19A-/actions/runs/46907558203)  
**Final commit:** 5bc1d0c257e0760433a23d2e2699ea811fcc4c03  
**Disposition:** RECORD_ONLY — payload information-quality annotations, not calibration semantics.

## Implementation

The existing calibration-lineage matcher now classifies each candidate endpoint using only the exact payload SHA-256 and positive extent. It compares the source digest against SHA-256 for each repeated byte value from 0x00 to 0xFF, using 64 KiB chunks so full payload extents are not allocated. Hash maps are cached by extent; classifications are cached by exact (extent_bytes, payload_sha256).

Candidate rows contain explicit uniform true/false, checked true/false and two-digit byte-value fields for both endpoints. Invalid/missing extent or digest remains unchecked and is not mislabeled as checked non-uniform. Per-ROM-pair TSV summaries and run-level JSON manifests contain reconciled row and endpoint counters; per-pair byte-value distributions are emitted as a JSON-text column.

The MR18 adapter no longer performs its own duplicate repeated-byte hash scan. Both cohorts use the shared matcher implementation.

## Validation

Final run #46907558203 completed SUCCESS. Compile, MasterROM regression tests, 14 focused calibration-lineage tests, the full synthetic regression suite, bounded MR18 build/upload, bounded G35 build/upload and the MasterROM provider build/upload all passed.

Two intermediate validation defects were corrected before final acceptance: internal JSON-only summary fields initially leaked into the pair-summary TSV schema, and a test fixture used a literal backslash-t rather than a tab. The final run after both corrections passed.

## G35/VQ35DE clean-year pilot

Exactly four images / 872 table observations / six ROM pairs were used. Candidate rows and IDs are unchanged from the original WO90013 output.

| Matcher basis | Rows | Both non-uniform | Both uniform | Exactly one uniform |
|---|---:|---:|---:|---:|
| Exact payload + compatible geometry | 2,104 | 711 | 1,393 | 0 |
| Exact payload + representation conflict | 1,200 | 0 | 1,200 | 0 |
| Same address/geometry, payload changed | 16 | 4 | 0 | 12 |
| **Total** | **3,320** | **715** | **2,593** | **12** |

The 6,640 candidate endpoints comprise 5,198 uniform, 1,442 checked non-uniform and zero unchecked endpoints. All six pair summaries reconcile to the detailed rows.

Artifact g35-vq35de-clean-year-table-candidates (ID 15618474242) is 357,465 bytes; ZIP integrity passed; archive SHA-256 894ea029609e0651a132afdbd25d29f34895781c69ade95c0e6e991dc07f237f. It contains the 3,320-row detailed TSV, six-row pair summary and run manifest. All output hashes/lengths/row counts match the manifest.

## MR18 EL19A/EL13A/8W83B mini-pilot

Exactly the same three decoded ROM images were used: EL19A, EL13A and 8W83B; 872 observations / three ROM pairs. Candidate rows and IDs are unchanged from WO70122.

| Matcher basis | Rows | Both non-uniform | Both uniform | Exactly one uniform |
|---|---:|---:|---:|---:|
| Exact payload + compatible geometry | 1,792 | 727 | 1,065 | 0 |
| Exact payload + representation conflict | 1,263 | 0 | 1,263 | 0 |
| Same address/geometry, payload changed | 45 | 29 | 4 | 12 |
| **Total** | **3,100** | **756** | **2,332** | **12** |

The 6,200 candidate endpoints comprise 4,676 uniform, 1,524 checked non-uniform and zero unchecked endpoints. The 756 both-nonuniform rows include 727 exact-compatible and 29 same-address/geometry changed-payload hypotheses. Representation-conflict rows are all both-endpoint uniform fills.

Artifact mr18-table-cohort (ID 15619112960) is 353,986 bytes; ZIP integrity passed; archive SHA-256 b3584bee064465fc14c2b42ee590c25df802ad4df741bcb0a87e895aeade546d. It contains the MR18 cohort/run JSON, 3,100-row detailed TSV and three-row pair summary; all manifest hashes/lengths/row counts match.

## Stability and independent verification

An independent audit recomputed repeated-byte SHA-256 values across all 256 possible byte values at each endpoint's exact extent. Every output flag and byte value matched. Every endpoint was checked; every candidate retained semantic_equivalence_asserted=false.

Comparison with both original artifacts confirms:
- G35: 3,320 old / 3,320 new pair IDs; zero missing or extra.
- MR18: 3,100 old / 3,100 new pair IDs; zero missing or extra.
- Existing matcher-basis row counts are unchanged in both cohorts.
- No candidate row was dropped or added; no candidate asserts semantic equivalence.
- No 541-image scan, ROM rescan, axis conversion, physical naming or evolution-event generation was performed.

**Next technical focus:** join the 715 G35 and 756 MR18 non-uniform pair hypotheses to exact source-row, axis, query, XML-independence, reader/RAM and consumer evidence. Do not promote them directly into calibration evolution.
