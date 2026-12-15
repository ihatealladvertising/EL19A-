# WO90311 Phase E Correction — Width-Aware CFG Candidate Screening V2

**Date:** 2026-12-15  
**Status:** Corrected screening produced; semantic classification remains unresolved  
**Pinned target:** `VERSA f501.bin`, 1,048,576 bytes, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Why the prior Phase E result is withdrawn

The earlier `gen_quarantine_v22_actual.py` did not perform width-aware element screening. It:
- Read a fixed 32-byte window at each CFG-absent address.
- Counted distinct byte values with `len(set(next_32))`.
- Labelled a window `CANDIDATE_TABLE` when the number of distinct bytes was between 8 and 20.
- Did not decode `uint16` elements, use the helper dimensions to select the full decode span, or record/validate byte order.
- Read ROM bytes from `EVIDENCE/VERSA f501.bin`; that path is not present in the current repository (GitHub contents lookup returned 404). The actual pinned target is the root file `VERSA f501.bin`.

Consequently, the old values `15_vals` and `18_vals` are only distinct-byte counts in 32-byte windows. They do not establish element diversity or table structure. The old `CANDIDATE_TABLE` labels and the conclusion that both remaining addresses are structured calibration tables are withdrawn. The old TSV remains preserved as historical output, not as an accepted width-aware screen.

## Corrected bounded decode

Added `tools/v22_cfg_candidate_screen.py`. It requires an explicit ROM path, CFG reconciliation TSV, output path, and expected ROM SHA-256. It rejects a ROM hash mismatch and out-of-bounds helper-shaped windows. It decodes values using the CFG row's `dim1`, `dim2`, and `elem_type`, with explicit SH7058 big-endian order.

Command:

```sh
python3 tools/v22_cfg_candidate_screen.py \
  --rom "VERSA f501.bin" \
  --reconciliation EVIDENCE/EL19A_CFG_V22_ACTUAL_ADDRESS_RECONCILIATION_V1.tsv \
  --out EVIDENCE/EL19A_CFG_CANDIDATE_SCREENING_V2.tsv \
  --expected-rom-sha256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a \
  --endian big
```

The helper dimensions/type are used only as a bounded decode shape. They are **not independently validated object extents** in this screening task. Each row therefore states `extent_status=CFG_HELPER_SHAPE_ONLY_NOT_INDEPENDENTLY_VERIFIED`, `candidate_table_status=NOT_ESTABLISHED`, and `semantic_disposition=UNRESOLVED`.

## Results

| Address | CFG status | Helper shape | Bytes decoded | Distinct bytes | Distinct U16 BE elements | Element range | Result |
|---|---|---:|---:|---:|---:|---:|---|
| `0x0D8D6` | HOLD | 16×16 U16 | 512 | 125 | 149 | 32182–34434 | NONFLAT_ELEMENT_PAYLOAD |
| `0x0DAB6` | ROOT_ABSENT | 16×1 U16 | 32 | 18 | 10 | 32182–34066 | NONFLAT_ELEMENT_PAYLOAD |

Payload SHA-256:
- `0x0D8D6`: `f04d825538a11d50f9ffae07606adb8cb2df5dea058fb8485fad9e2a071e00be`
- `0x0DAB6`: `7f8fa86afee605c58c0b9f28320044314d2cd14fffe107bc2b2c338d18f64ff6`

These counts are payload-diversity observations under the CFG helper-described shapes. They do not prove tunability, a calibration-table role, or the exact memory extent. In particular, `0x0D8D6` remains a structural HOLD; `0x0DAB6` remains a root absent from V22. Neither is promoted by this work.

## Reproducibility and tests

Added:
- `tools/v22_cfg_candidate_screen.py`
- `tests/test_v22_cfg_candidate_screen.py`
- `EVIDENCE/EL19A_CFG_CANDIDATE_SCREENING_V2.tsv`

The focused test module covers U16 big-endian element counting, the difference between byte diversity and element diversity, and rejection of an out-of-bounds helper-shaped window. Repository CI execution is pending; no test pass is claimed until the isolated workflow is updated and run.

## Supersession

This note supersedes Phase E's `CANDIDATE_TABLE` interpretations in `EVIDENCE/EL19A_WO90311_PHASE_B_E_RECONCILIATION_V1.md` and its companion manifest. It does not alter the Phase D V22 membership result (289 ROOT_MATCH, 134 AXIS_MATCH, one HOLD, one ROOT_ABSENT among 425 unique addresses), nor does it authorize V23 staging or semantic promotion.
