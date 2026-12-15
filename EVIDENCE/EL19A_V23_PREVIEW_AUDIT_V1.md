# EL19A V23 Staging Preview Audit — V1 (WO90310)

**Date:** 2026-12-15  
**Work order:** `WO90310` (auditing `WO90309` staging preview)  
**Target ROM:** `VERSA f501.bin` / FID `8CMCKRN5` / `SH705822N` (`bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)  
**Pinned V22 XML (unmodified):** `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` (SHA-256 `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553`)  
**Audited preview XML:** `out/v23_staging/v23_preview_v1/EL19A_SH7058_tunable_v23.preview.xml` (SHA-256 `397864cab692c7a7e6666ce5116446b35d706c85523cd74a8a959eb65bfe5449`)  
**Machine-readable report:** `out/v23_staging/v23_preview_v1/preview_audit_report.json` (SHA-256 `46f57aaa0f80eaa3eb754392c4da1e6e70df2ea254f6a671fa10bf30d3487ff3`)  
**Recommendation:** **`READY_FOR_HUMAN_RELEASE_REVIEW`** (evidence-hardened baseline preview; zero unverified table additions)

## 1. Structural & Integrity Verification

| Metric | V22 Pinned Baseline | V23 Staging Preview | Match / Result |
|---|---:|---:|---|
| Root tables | `374` | `374` | Parity (`0` added, `0` removed) |
| Direct child axes | `384` | `384` | Parity (`203` addressed, `181` static) |
| Structural diffs (name/category/type/storage/endian/size/scaling/axes) | — | `0` | Exact preservation |
| Audited description / HOLD diffs | — | `9` | 1-to-1 match with `promotion_ledger.tsv` |
| `CALIBRATIONS/` modified | `false` | `false` | `EL19A_SH7058_tunable_v22.xml` byte-identical |
| Staging baseline copy hash match | `82a279cafe...9b553` | `82a279cafe...9b553` | Exact match |
| Quarantine leakage (`0x0D8D6`, `0x0DAB6`, `6,015` ledgers) | — | `0` leaks | Clean |

## 2. RomRaider XML & Exporter Validator Checks

Executed via `tools/v23_preview_audit.py` (`workbench.audit_romraider_xml` with `swapxy=auto` against `VERSA f501.bin` and `EL19A_SH7058_tunable_v22_reader_source.json`):
- `valid`: `true`
- `error_count`: `0`
- `axis_non_monotonic_count`: `0`
- `known_bad_hit_count`: `0`
- `table_payload_status_counts`: `{"decoded": 374}`
- `axis_payload_status_counts`: `{"decoded": 203, "static_grid_no_storage": 181}`
- `orientation_counts`: `{"consistent": 140, "unverified": 234}`

## 3. Provenance & Ledger Audit (`9` Description Updates + `6,015` Quarantines)

Every preview XML change traces 1-to-1 to a row in `out/v23_staging/v23_preview_v1/promotion_ledger.tsv` and a closed evidence order:
1. `0x0C0D6` (`WO90301`): retains raw uint16 + `[EL13A-DIFF]`; notes verified `sub_22D30` axes (`0x0FBF0`, `0x0FB02`) and rejects unverified 12.5 RPM scaling / `FFFF8494`.
2. `0x0E800` (`WO90302`): corrects obsolete "no code reference" V22 description to verified `sub_22EFC` at `0x46C3A` reading Mode 01 PID `0x0D` VSS (`min(4 * U8[FFFF1215], 255) -> U8[FFFF1214]`), keeping raw UBYTE values.
3. `0x0E904` & `0x0E914` (`WO90301`): explicit `HOLD` notes preserved for alternating `[value, 0]` ROM axis pattern (`0x0FA62`, `0x0FA82`) vs `sub_22FD8` uint16 helper expectation.
4. `0x0F062` (`WO90301` / `WO90302`): notes verified `sub_22F28` lookup (`0x0E0CE` axis), conditional PID `0x32` cross-reference (`FFFFA360 -> FFFFA338`), and downstream divisor use in PID `0x04` (`sub_75BF8 -> FFFF341C`), keeping `mTRPAMB` provisional and raw UBYTE scaling.
5. `0x10206`, `0x10CC2`, `0x12A4E`, `0x12D18` (`WO90303`): documents verified `U16[FFFF9878]` query (`sub_6F69E` / `sub_6F8EC`, `FFFF1E13.bit3` selector) while preserving `[EL13A-DIFF]` raw status and excluding `0x09F7E` from the cohort.

Meanwhile, `6,015` normalized discovery candidates from `out/v23_staging/el19a_repro_v1/` remain cleanly held/quarantined in `rejection_quarantine_ledger.tsv` (`0` silent drops, `0` unverified table promotions, `0` generic grid names or fabricated units added).

## 4. Exact Verification Commands & Results

- `python3 tools/v23_staging_preview.py --out-dir out/v23_staging/v23_preview_v1` -> exit `0`, `audited_description_updates=9`, `new_tables_added=0`, `normalizer_candidates_total=6015`, `silent_drops=0`.
- `python3 tools/v23_preview_audit.py --preview-dir out/v23_staging/v23_preview_v1` -> exit `0`, `recommendation="READY_FOR_HUMAN_RELEASE_REVIEW"`, `failures=[]`.
- `python3 -m unittest -v tests/test_v23_staging_preview.py` -> `Ran 2 tests in 0.341s OK`.

## 5. Disposition

**Audit Result:** PASS (`READY_FOR_HUMAN_RELEASE_REVIEW`). No release file in `CALIBRATIONS/` was modified; `WO90278` evidence remains untouched.
