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
