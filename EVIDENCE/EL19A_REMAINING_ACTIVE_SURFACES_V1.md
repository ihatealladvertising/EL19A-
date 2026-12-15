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

1. 47 remaining uncatalogued tables still need callsite xref. `0x10146` is dispositioned by FND-000042; `0x10BAE` by FND-000043/REC-000046; and `0x10BC8`/`0x10BD8` by FND-000044/REC-000047. The original 168-row TSV and its 50-row baseline count are retained unchanged.
2. 97 scalar/flag runs need per-scalar semantic assignment (mostly in known helper families).
3. V2 XML rollup blocked on WO90042 closure.
4. VTC/rev-limit/speed-limit/sensor-curve checklist (WO acceptance item 3) not individually verified in this pass; these surfaces are among the uncatalogued tables and scalar runs above and require a dedicated pass.
EOF
echo done

## Additive elimination checkpoint — V7 axis correction and existing target findings (2026-12-05)

This checkpoint reconciles the original 168-row unmapped-target export with current Findings and the dimension-specific query corrections. It prevents already-classified configuration/diagnostic structures from being counted again as calibration-map candidates.

### Finite-space exclusions / no-repeat set

| Address group | Target-side disposition | Evidence / action |
|---|---|---|
| `0x0B6A2`, `0x0B6FC` + `0x099F0`, `0x09A1D` | Paired 5×9 UWORD parameter matrices and UBYTE gate matrices; branch-selected by `FFFF861D.bit0`, columns selected by `FFFF1054+0x1E7`; each target row is column-constant. Not demonstrated to be calibration maps or gear/transmission tables. | `FND-000039`, `WO70090`, `WO70093`; retain as raw/provisional configuration surfaces, no physical labels, no repeat trace. |
| `0x09392–0x0939F` | Seven-UWORD selector/adjustment parameter block; first five selected words are flat in EL19A and last two are increment/decrement operands. Not an axis-backed map. | `FND-000039`; source-only parameter block, no map promotion. |
| `0x09A66–0x09ADD` | 30×4-byte configuration/descriptor records. Earlier 11×4 description is superseded; readers classify records and set status bits. | `FND-000039` / `REC-000040`; exclude from calibration definitions. |
| `0x0B002` | Existing 4×4 inline-indexed UBYTE fixture; do not repeat discovery. | `FND-000028` / WO70033. |
| `0x0AFF2` | 4×4 UBYTE object is all zero in EL19A; keep quarantined as a constant surface despite all 16 EL13A bytes differing. Both axes are raw in V7 because their query is the FFFF85A4 fixed-255 candidate. | `FND-000028`, WO90089, V7. |
| `0x10146` | 8×1 UWORD_BE, all `0xFFFF`; helper `sub_22E60` uses `q=min(U8[FFFF8531]×0x0800,0xFFFF)` and returns only `0xFFFF` (raw 0–27) or `0xE000` (raw 28–255); result stages at `FFFF169C` and gates `FFFF1E44.bit6` under `FFFF8617.bit3` | `FND-000042`; retain in V7 as raw/non-tunable constant surface; no physical query or state-bit identity promoted |
| `0x10C28–0x10C37` | Eight UWORD zeros, read by `sub_22E60` helper path and `sub_5CB74` direct selector path; helper output is zero and direct subtraction writes the unchanged U16 value back | `FND-000045` / `REC-000048`; V7 adds as `System & Non-Tunable // Constant Surfaces`, static index 0–7; no physical semantics |
| `0x10BC8–0x10BE7` | Two 8×1 UWORD_BE vectors: data `[8153,8168,81C6,822E,82B6,8360,842B,8516]`; increasing query axis `[100,300,600,800,1000,1200,1400,1600]`. `sub_22F54` endpoint-clamps/interpolates; callers subtract `0x8000` and store at `FFFF1456` / `FFFF2478`. | `FND-000044` / `REC-000047` corrected by WO90204; lookup is live, not effective-zero. Retain raw/provisional pending physical units; 36 M4R-only leads remain quarantined |
| `0x10BAE–0x10BBD` | 8×1 UWORD_BE direct-index vector; selector `U8[FFFF84AE]` is a snapshot of `U8[FFFF84B0]`, whose known writer masks `U8[FFFF301D] & 7`; selected value multiplies `U16[FFFF8510]` then shifts right 15 and stages at `FFFF287E` | `FND-000043` / `REC-000046`; V7 now includes it as raw selector vector 0–7; no physical units or axis semantics promoted; UNM_151's 5×1 diff span is superseded |
| `0x0B422`, `0x0B4A2`, `0x0B522`, `0x0B5A2` | Four direct-indexed 8×8 signed-word surfaces with 16-byte row stride; first consumer and RAM staging are known, but caller-supplied axis pointer and query producers remain unresolved. | `FND-000039`; retain raw/provisional; do not assign units or function from shape. |

### Per-view query-domain corrections now present in V7

- `0x0A0E2` Y / `0x0E006` is raw: its callsite query is `U8[FFFF85A4]`, distinct from `0x0A272` which shares the same ROM axis vector but queries `U16[FFFF85DA]`. The X view remains the existing load-percent display.
- `0x0A272` Y remains diagnostic RPM ×50; its separate query path is not overwritten by the fixed-query correction.
- `0x0AFF2` X/Y and `0x0B012/0x0B112/0x0B212` Y remain raw fixed-query candidate axes; do not call these RPM.
- `0x0A552` Y uses ×4 only as a raw query-coordinate transform; its X remains raw.
- The three ignition maps retain their established PID-derived load/RPM display axes. `0x0B756` X and `0x0B956` Y retain the separate PID 0x0C diagnostic RPM ×12.5 display. `0x0B756` / `0x0B7D6` are same-point, separate additive contributions, not alternate mode maps (`FND-000036`, `FND-000041`).

### V7 checkpoint

- Published `CALIBRATIONS/EL19A_SH7058_tunable_v7.xml` as an additive successor of v6; all 316 v6 roots preserved plus three new roots (319 total roots, 346 axes, 665 inline scaling declarations): raw vectors 0x10BAE/0x10BD8, reclassified 0x10BC8, and non-tunable all-zero 0x10C28.
- Published `CALIBRATIONS/EL19A_SH7058_tunable_v7_manifest.md`.
- Added `test_tunable_v7_rejects_unproven_rpm_axes_and_preserves_query_coordinates` to `tools/test_romraider_xml_export.py`.
- Remote readback verified all three files. The axis-only V7 revision passed in Actions run #477 (ID `47589452145`); the current 0x10BAE addition has its own updated regression and is awaiting the next CI run. A fresh target-ROM `xml-audit` and RomRaider desktop GUI import remain unverified.
- v1–v6 and the conservative release line remain unchanged. RomRaider desktop GUI import remains unverified.

### Remaining high-value work after these exclusions

The original 168-target file remains the immutable baseline; 48 uncatalogued table/axis structures remain unresolved after FND-000042 and FND-000043/REC-000046 dispositioned `0x10146` and `0x10BAE`. The next discriminator should prioritize candidate groups with a concrete target caller and a plausible physical sink, not the largest byte-difference count alone. In particular, continue the WO90041 unresolved fuel cluster (`0x0C0D6`, paired UWORD curves, injector latency/K multiplier and fuel-cut cluster) and the remaining VTC/limiter/sensor candidates only where the target reader/query chain is recoverable. Do not treat the 5×9 branch matrices, descriptor records, checksum words or option byte as tuneable calibration surfaces.


## Correction published with WO90204 — 2026-12-07

The former `0x10BC8/0x10BD8` effective-zero summary above was based on incorrect target payload values. WO90204 revalidated the exact EL19A image (`bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f9d64fd6a`) and corrected the address-specific evidence: `0x10BC8` is `8153 8168 81C6 822E 82B6 8360 842B 8516`; `0x10BD8` is the increasing axis `100,300,600,800,1000,1200,1400,1600`. Two target callers perform endpoint-clamped interpolation and subtract `0x8000`, storing at `FFFF1456` and `FFFF2478`. Physical role and units remain unresolved. V7 XML was not changed in WO90204's no-XML scope and still requires separate synchronization.
