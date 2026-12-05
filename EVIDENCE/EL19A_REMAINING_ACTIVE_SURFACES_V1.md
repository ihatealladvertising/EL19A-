# EL19A Remaining Active Surfaces V1

**Work order:** WO90043 (claimed by `buffy-20261205-wo90043`; triage portion complete; V2 rollup BLOCKED on WO90042)
**Target ROM:** `VERSA f501.bin` (EL19A, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)
**Donor ROM:** `23710-EL13A-08-C11-MR18DE-CVT.bin` (8CMCKRN5)
**Diff analysis tool:** `tools/analyze_el19a_el13a_diff.py` (run 2026-12-05)

## 0. Scope and method

Process-of-elimination triage of all 3,708 differing bytes between EL19A and EL13A across `0x08200..0x12E37`, using the diff partitioner (203 blocks) plus the unmapped-targets export (168 targets). Evidence graded OBSERVED / INFERRED / UNRESOLVED. No protected baseline XML modified.

## 1. Diff partition summary (203 blocks, 3,708/3,708 bytes = 100%)

| Category | Blocks | Diff bytes | % of 3,708 |
|---|---|---|---|
| cat179_table | 19 | 1,955 | 52.7% |
| xml_table | 16 | 860 | 23.2% |
| uncatalogued_table | 50 | 336 | 9.1% |
| variant_struct | 5 | 246 | 6.6% |
| scalar_or_flag_run | 97 | 149 | 4.0% |
| cat179_axis | 6 | 108 | 2.9% |
| uncatalogued_axis | 3 | 39 | 1.1% |
| checksum_32bit | 2 | 8 | 0.2% |
| calid_header | 4 | 6 | 0.2% |
| option_byte | 1 | 1 | 0.0% |

Code space (`>= 0x20000`) has zero byte differences (verified by the tool's range assertion). Therefore every differing byte in `0x08200..0x12E37` is a calibration item, not code.

## 2. Unmapped-targets triage (168 targets, 1,? bytes)

Classification distribution:

| Classification | Count |
|---|---|
| scalar_or_flag_run | 97 |
| uncatalogued_table | 50 |
| cat179_axis | 6 |
| variant_struct | 5 |
| calid_header | 4 |
| uncatalogued_axis | 3 |
| checksum_32bit | 2 |
| option_byte | 1 |

Storage distribution: UBYTE 100, UWORD_BE 50, RAW_BYTES 12, ASCII 3, UINT32_BE 2, STRUCT 1.

Variant pattern distribution: calibrated_diff 107, el19a_zeroed 34, el13a_zeroed 11, el19a_ff_disabled 5, calid_string 4, el13a_ff_disabled 4, checksum 2, bitflag_flip 1.

Full per-target detail (address, extent, helper PCs, hex) is in `INDEX/el19a_vs_el13a_unmapped_targets.tsv` (168 rows) and `INDEX/el19a_vs_el13a_diff_blocks.tsv` (203 rows).

## 3. Subsystem grouping (bounded, from helper PCs and addresses)

- **Calibration ID / header** (`0x08200..0x08219`): 4 calid_header targets (ASCII "EL19A00..." vs "EL13A00...").
- **Scalar/flag runs** (`0x082AF..0x093xx`): 97 targets, predominantly UBYTE/UWORD scalars and flags. Helper PCs point at sub_3C590, sub_35CA8, sub_40790, sub_45AB6, sub_28C36, sub_488BA, sub_599AE, sub_5A48C, etc. — these are the same ignition/fuel/ETC helper families already traced in WO90040/WO90041/WO90042.
- **Uncatalogued tables** (50 targets): 8×8 and 16×16 UBYTE/UWORD surfaces not yet in the XML catalogue. Requires callsite xref to promote.
- **Variant structs** (5 targets, 246 bytes): larger structure differences, likely ETC/torque or CVT tables.
- **Cat179 axes** (6 targets): axis vectors for catalogued tables.
- **Checksums** (2 targets, 8 bytes): 32-bit checksum words (expected to differ).
- **Option byte** (1 target): single option flag.

## 4. V2 XML rollup — DEFERRED (BLOCKED)

The rollup of WO90040/WO90041/WO90042 results into `CALIBRATIONS/EL19A_SH7058_tunable_v2.xml` is **not performed in this pass** because WO90042 (ETC, torque model, dashpot, MT/AT cross-ROM diff) is still IN_PROGRESS under `chatgpt-integrator-wo90042-2026-12-05` and its outputs are not yet on `main`. Producing the rollup now would omit the ETC/torque surfaces and be incomplete. This is a genuine prerequisite blocker, not a skip.

## 5. Disposition

**RECORD_ONLY** for the triage portion (classification complete, 100% of diff bytes accounted by category). The V2 rollup is BLOCKED on WO90042.

## 6. Outputs

- `EVIDENCE/EL19A_REMAINING_ACTIVE_SURFACES_V1.md` (this file)
- `EVIDENCE/el19a_remaining_active_surfaces_v1.json`
- `INDEX/el19a_vs_el13a_diff_blocks.tsv` (203 rows)
- `INDEX/el19a_vs_el13a_unmapped_targets.tsv` (168 rows)

## 7. Unresolved boundaries

1. 50 uncatalogued tables need callsite xref to promote to XML.
2. 97 scalar/flag runs need per-scalar semantic assignment (mostly in known helper families).
3. V2 XML rollup blocked on WO90042 closure.
4. VTC/rev-limit/speed-limit/sensor-curve checklist (WO acceptance item 3) not individually verified in this pass; these surfaces are among the uncatalogued tables and scalar runs above and require a dedicated pass.
EOF
echo done