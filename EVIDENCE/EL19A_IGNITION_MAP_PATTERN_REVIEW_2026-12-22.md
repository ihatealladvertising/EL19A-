# EL19A Ignition Map Payload-Pattern Review — 2026-12-22

**Status:** PARTIAL — existing target-byte comparison reconciled; spatial/contour interpretation remains open.  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Review context:** V23 review branch `review/v23-rpm-axis-corrections-20261222`. This note records analysis only; it does not modify ROM data, map payloads, XML scaling, or production definitions.

## 1. Existing payload comparison — confirmed

The closed `CONTROL/WO90085.md` records exact comparison results for the three 16×16 UBYTE placements:

| Pair | Raw-byte differences | Low-seven-bit differences | Bit-7 differences |
|---|---:|---:|---:|
| `0x09B2E` vs `0x09C2E` | 47 / 256 | 25 | 22 |
| `0x09C2E` vs `0x09DAE` | 0 / 256 | 0 | 0 |

Therefore the three addresses contain **two unique 256-byte payload patterns**, not three. `0x09C2E` and `0x09DAE` are byte-for-byte identical despite being distinct ROM placements and being selected through distinct pointer paths/callsites. The values cannot distinguish those two placements or support different cell-surface roles for them.

The first eight bytes of all three are `40 40 40 3F 3F 3C 32 32`; that prefix is not a useful discriminator.

## 2. Selection-path context — confirmed, semantics bounded

`WO90357_IGNITION_TRACE.md` §1 records the following instruction-level selection in `sub_472DC`:

- `0x09DAE` is loaded as the default map pointer.
- Mode byte `FFFF1D81`, bit 5 set, replaces it with `0x09C2E`; bit 5 clear retains `0x09DAE`.
- A subsequent RPM-index range check selects `0x09B2E` on the documented in-range branch.

All three are passed to the common `sub_22CB8` reader with the same X/Y axis pair. The target-local axis binding is independently documented in `EVIDENCE/WO90360_TARGET_LOCAL_IGNITION_BINDING_PROOF_V1.md`.

Because `0x09C2E` and `0x09DAE` have identical payloads, the mode-bit-5 choice does **not** select a numerically different calibration surface at these placements. It selects a different pointer/call path. Do not infer that the paths are otherwise behaviorally identical: callsite arguments/context may still differ.

## 3. What the numerical evidence does and does not establish

- **Established:** `0x09B2E` is the one payload that differs; it differs from the shared `0x09C2E`/`0x09DAE` payload at 47 cells.
- **Not yet established:** whether those 47 differences form a coherent RPM/load-region contour, a near-constant offset, a localized correction, or a change concentrated in the bit-7 attribute.
- **Not established:** a physical degree conversion or semantic ignition mode such as cold/high-octane/knock. Existing target evidence keeps the map cells as raw UBYTE; the reader's P00 bit-7 carry and downstream low-seven-bit handling prohibit casually treating every byte as a signed or `raw-64` degree value.

## 4. Required next comparison

Use the exact pinned target ROM bytes to produce a reproducible, row/column-aligned comparison artifact for the two unique payloads:

1. Extract all 256 bytes at each of `0x09B2E`, `0x09C2E`, and `0x09DAE`; verify the latter two are identical.
2. Render the arrays as 16×16 matrices using the proven orientation: Y axis `0x0E4BC` is row; X axis `0x0E4AC` is column.
3. Report per-cell changed coordinates, raw-byte delta, low-seven-bit delta, and bit-7 transition separately.
4. Summarize differences by RPM row and load column; compare common contour, regional divergence, gradients and any constant-offset behavior without assigning physical units to map cells.
5. Keep any functional interpretation provisional until it is reconciled with selector predicates and the common reader's bit-7 semantics.

Do not change XML titles, map scaling, or functional labels from this analysis alone.

## 5. Sources reconciled

- `CONTROL/WO90085.md` — exact 47/256 and 0/256 payload comparison; neutral naming and raw-cell presentation.
- `WO90357_IGNITION_TRACE.md` — pointer selection and common-reader call path.
- `EVIDENCE/WO90360_TARGET_LOCAL_IGNITION_BINDING_PROOF_V1.md` — target-local X/Y binding and row/column orientation.
- `CONTROL/WO90366.md` / `EVIDENCE/WO90366_NEW_CALIBRATION_INPUTS.tsv` — confirms ignition map cell unit/degree conversion remains unproven.

**Disposition:** Preserve all three XML placements as separate objects, but recognize that there are only two unique payloads. The immediate value-pattern task is now a focused comparison of `0x09B2E` against the shared `0x09C2E`/`0x09DAE` matrix, not a three-way semantic classification.


## 6. Target-byte matrix analysis — completed 2026-12-22

### 6.1 Exact extraction and integrity

The target ROM was materialized from the preserved Library source and independently checked before slicing:

- ROM: `VERSA f501.bin`, 1,048,576 bytes.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` — PASS.
- ROM MD5: `46991697c502052752a2cabcb84c9e27` — PASS.
- `0x09B2E` payload SHA-256: `588cff998ac404f6c52735522519ee49af83e3b33083b6fc5e415abaed131428`.
- `0x09C2E` payload SHA-256: `f3fe03f015ea7f764c711ea37c1552bea7731bdf19d6d879c0ff06c2d7b7d0f6`.
- `0x09DAE` is byte-identical to `0x09C2E` (same 256-byte payload hash).

The full 256-cell, row/column-aligned comparison is published in `EVIDENCE/EL19A_IGNITION_MAP_CELL_COMPARISON_2026-12-22.tsv`. It contains all three absolute cell addresses, raw byte values, low-seven-bit values, bit-7 values, axis coordinates, and both difference measures for every cell. This is a direct extraction from the pinned ROM, not a donor reconstruction.

### 6.2 There are two independent, spatially coherent difference patterns

The three addresses contain **two unique numerical payloads**. Comparing `0x09B2E` (A) with the shared `0x09C2E`/`0x09DAE` payload (B):

| Difference class | Count | Matrix location | Interpretation of the byte difference |
|---|---:|---|---|
| Low-seven-bit only | 25 | Rows 3–6; columns 8–14, with the edge cells described below | A has a higher low-seven-bit stored value by 1–4 counts |
| Bit-7 only | 22 | Rows 14–15; columns 5–15 | B has bit 7 set where A has it clear; low seven bits are identical |
| Both low-seven and bit 7 | 0 | — | The two effects are disjoint |
| Identical byte | 209 | All remaining cells | No stored-byte difference |

The aggregate 47/256 raw-byte difference count therefore hides two separate structures: a localized numerical patch and a separate high-index bit mask.

**Low-seven-bit patch.** All 25 low-seven-bit changes are positive when expressed as `(0x09B2E & 0x7F) - (0x09C2E & 0x7F)`; none is negative:

- Y rows: stored axis values `24, 32, 40, 52` (supported display: **1,200, 1,600, 2,000 and 2,600 RPM**).
- X columns: stored axis values `72, 80, 88, 96, 104, 112, 120` (supported display: approximately **56.5–94.1%**).
- Row 3 changes columns 8–14 by `+1, +1, +3, +4, +4, +4, +4`.
- Row 4 changes columns 9–14 by `+2, +4, +4, +4, +4, +4`.
- Row 5 changes columns 9–14 by `+1, +4, +4, +4, +4, +4`.
- Row 6 changes columns 9–14 by `+3, +3, +4, +4, +4, +4`.

Eighteen of the 25 cells are exactly `+4`; the other seven are the transition values `+1`, `+2` or `+3`. The other 231 cells have identical low-seven-bit values. This is not a whole-map offset: it is a compact mid-RPM/high-load island in which the 9B2E payload is numerically higher.

**Bit-7 mask.** The 22 bit-7-only changes occupy a different region:

- Y rows 14–15: stored axis values `120` and `128` (supported display: **6,000 and 6,400 RPM**).
- X columns 5–15: stored axis values `48` through `128` (supported display: approximately **37.6–100.4%**).
- At all 22 cells, `0x09C2E`/`0x09DAE` has bit 7 set and `0x09B2E` has bit 7 clear; the low-seven-bit numeric values are equal.

The reader masks bit 7 from all four corners during interpolation and carries the P00 corner's bit 7 separately. The result trace also records different downstream bit-7 handling on different call paths. Consequently this is a spatially coherent high-RPM/load **bit attribute pattern**, not evidence of a +128 numeric increase and not enough to name it a knock-window or other physical flag.

### 6.3 Functional interpretation, using the existing selector/result trace

The surface comparison now supports a more useful statement than “three ignition maps”:

1. `0x09C2E` and `0x09DAE` are distinct ROM placements but one identical calibration surface. The `FFFF1D7D.bit7` pointer selection between them is therefore **result-neutral at the map-data level**; their different callsites may still have different surrounding execution context.
2. `0x09B2E` is the only numerically distinct surface. Its low-seven-bit change is a localized +1…+4-count patch, not a generally higher or lower whole-map surface.
3. The instruction-level result trace documents `0x09B2E` as an input to a conditional multi-read/blend route with the selected `r14` surface. The blend factor is built from `U8[FFFF84BA]` and fixed ROM values `0x8F0A=110` and `0x8F09=120`; the factor is `(U8[FFFF84BA] - 110) / (120 - 110)`, with a clamped byte result. The physical meaning of `FFFF84BA` is unresolved. This means the `0x09B2E` surface is better described as a distinct blend endpoint/variant than as a standalone “cold”, “high-octane” or “high-detonation” map.
4. `FFFF1D81.bit5` is a two-read/three-read path gate, not a direct map-identity selector. The earlier conversational shorthand that described `0x09B2E` as selected by an RPM-index range check was inaccurate: the selector trace compares the separate runtime byte `FFFF84BA` against 110/120. That byte is not proven to be RPM. The map's own lookup axes remain the separate `0x0E4BC` row and `0x0E4AC` column domains.
5. Routine B's paired `0x09C2E` and `0x09DAE` low-seven-bit reads are identical with identical query arguments, so their differential is identically zero. They do not encode a useful two-map differential in this build.

### 6.4 What we can call the maps today

- **`0x09B2E`:** distinct ignition-family lookup/blend endpoint, with a localized positive low-seven-bit patch at roughly 1,200–2,600 RPM and 56–94% on the supported X display, plus a different bit-7 attribute mask at the top two RPM rows.
- **`0x09C2E` and `0x09DAE`:** identical ignition-family lookup surface, used through distinct placements/callsites; no value-based distinction between them is possible.
- **All three:** map-cell values remain raw/internal UBYTE counts. The target trace contains no proven degree offset, degree multiplier, or physical output unit for these map bytes. The regional differences establish *where* the surfaces differ, not whether a larger stored value means more advance, retard, knock margin or another physical quantity.

This is a meaningful functional narrowing, but it does not justify assigning the donor labels Cold / High Octane / High Detonation or changing the XML scaling. The present neutral names and raw-cell scaling remain the defensible presentation.

### 6.5 Source reconciliation and boundary

- `CONTROL/WO70084.md`: complete pointer-caller and selector logic; confirms the bit-7 map-pointer choice is between byte-identical surfaces and the runtime threshold byte is `FFFF84BA`.
- `CONTROL/WO70085.md`: row/column orientation, axis vectors, interpolation and P00 bit-7 carry rule.
- `CONTROL/WO70086.md`: conditional blend arithmetic, path-specific bit handling and zero differential of the 9C2E/9DAE pair.
- `FINDINGS/records/FND-000030.md` / `FINDINGS/reconciliations/REC-000032.md`: target payload hashes and prior cross-ROM correspondence boundary.
- `EVIDENCE/EL19A_IGNITION_MAP_CELL_COMPARISON_2026-12-22.tsv`: all 256 target cell comparisons.

No ROM bytes, map payloads, XML titles, cell scaling, axes or production calibration definitions were changed. This analysis does not assign a physical unit to `FFFF84BA` or to any map cell.


## 6.6 Additive correction — FFFF84BA source lineage (2026-12-22)

The blend input's origin has since been established by the closed target trace `WO90248`; the earlier statement that its producer was unlocated is superseded.

- `U8[FFFF84BA]` is byte +6 of the snapshot `FFFF84B4..FFFF84BA`.
- Its source byte `U8[FFFF84C1]` is generated from ADC channel `0x1B` (AN27), after raw-sample conditioning and the target NTC curve at `0x0F406`.
- The output is filtered/held/failsafe-substituted, written to `FFFF84C1`, then copied by the seven-byte `sub_2245C` snapshot into `FFFF84BA`.
- The sibling `FFFF84B8` is a different normalized/rescaled stage derived through `FFFF84BF`; it must not be substituted for `FFFF84BA`.
- The physical sensor wiring remains unresolved (ECT versus IAT). Keep the absolute temperature/sensor identity boundary explicit.

This refines the interpretation of the 9B2E blend: its blend weight is **NTC-derived and temperature-conditioned**, not evidence of a measured cam/VVT angle. The source-side sensor identity and final ignition-map subtype remain unresolved. Under the project's raw-minus-50 NTC convention, the ROM bounds 110 and 120 are compatible with approximately 60°C and 70°C, but that convention does not establish ECT versus IAT wiring or any ignition map-cell engineering unit.

Source: `EVIDENCE/EL19A_WO90248_FFFF84BA_SOURCE_DISCRIMINATION_V1.md`, `CONTROL/WO65056.md`, and `CONTROL/WO70086.md`.
