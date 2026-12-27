# EL19A P0605 status-bitmap and trigger-path trace — 2026-12-27

## Scope

This addendum resolves five duplicate P0605 slots that had been conflated by P-code-only reasoning. It separates a status-bitmap read in `sub_9908A` from three actual fault-trip paths found in the previously zero-writer rows 82–84.

Target: VERSA `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
Pinned ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
Pinned annotated listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. `sub_228F0` is a status-slot reader, not a DTC trigger

At `0x228F0–0x22916`, `sub_228F0` loads the three-byte-slot base `FFFFA074`. For an ordinary nonnegative slot argument in `r4`, it computes:

`slot_status = FFFFA074 + 3 × slot`

It reads byte `slot_status+1` at `0x22906`, tests bit `0x80` at `0x22908`, materializes the test result with `movt` at `0x2290A`, then XORs with 1 at `0x2290C`. Its returned Boolean is therefore **1 when status byte +1 bit 7 is clear, and 0 when that bit is set**. Argument `-1` is a sentinel path returning `IVECT1` (zero), not a slot lookup.

## 2. Five P0605 rows are consumed by the `sub_9908A` status bitmap

The indexed readers already present in the atlas lead to `sub_9908A`, which calls `sub_228F0` and packs the returned status Booleans into bytes based at GBR=`FFFF9CEC`.

| Slot | P-code | `sub_228F0` selector | Packed destination | Interpretation |
|---:|---|---:|---|---|
| 64 | P0605 | `0x40` | `FFFF9CEC+0xBB`, bit 3 | Existing slot status reflected in bitmap |
| 68 | P0605 | `0x44` | `FFFF9CEC+0xBB`, bit 2 | Existing slot status reflected in bitmap |
| 82 | P0605 | `0x52` | `FFFF9CEC+0xBD`, bit 6 | Existing slot status reflected in bitmap |
| 83 | P0605 | `0x53` | `FFFF9CEC+0xBD`, bit 5 | Existing slot status reflected in bitmap |
| 84 | P0605 | `0x54` | `FFFF9CEC+0xBD`, bit 4 | Existing slot status reflected in bitmap |

This explains why `sub_9908A` appears as an indexed reader for all five atlas rows. It is a **status aggregator/bitmap builder**. Its read of a slot's already-maintained status does not prove that `sub_9908A` detects P0605, qualifies a new fault, or writes the DTC slot.

## 3. Three actual P0605 trip writers were missed by the previous crosswalk

All three call `sub_71F74` using an indirect tail-jump through a ROM pointer. Their delay-slot argument is the decimal slot number in `r4`. In each of these three paths, the matching static SupMask bit is **negative-polarity**: when the bit is set, execution branches around the writer; a clear bit is required to continue toward it. This is a local result for these paths, not a global polarity rule for the whole vector.

### Slot 82 — P0605, record `0x13210`, SupMask `0x12865.bit3`

- `sub_828D0` tests the bit at `0x82CAC–0x82CB0` (`tst #8`; `bt locret_82D18`). A set bit bypasses the slot-82 writer.
- Dynamic qualification checks `FFFF3628+5.bit1`, `FFFF3614.bit6`, `FFFF99F0.bit7`, and `FFFF860B.bit5`. The path must avoid the marker-setting exits; the marker byte `FFFF38DF+0x13E` must still be zero at the final check.
- It takes the absolute difference of `U16[FFFF1054+0x5BC]` and `U16[FFFF1054+0x726]`, stores the result at `FFFF2150+0x2CE`, and requires the raw difference to be greater than `0x51E`.
- The writer is the indirect tail-jump at `0x82D0C`; delay slot `0x82D0E` loads `r4=0x52` (slot 82).

### Slot 83 — P0605, record `0x1321C`, SupMask `0x12865.bit2`

- The separate path beginning at `0x82D48` tests the bit at `0x82D4C–0x82D50` (`tst #4`; `bt locret_82DCC`). A set bit bypasses the slot-83 writer.
- Dynamic qualification uses `FFFF3628+5.bit1`, `FFFF99F0.bit7`, `FFFF3614.bit6`, and `FFFF860B.bit5`; the associated marker byte is `FFFF38DF+0x12C` and must be zero at the final check.
- It takes the absolute difference of `U16[FFFF1D12+0x60]` and `U16[FFFF1054+0x73C]`, stores it at `FFFF2150+0x2D4`, and requires the raw difference to be greater than `0x64`.
- The writer is the indirect tail-jump at `0x82DBE`; delay slot `0x82DC0` loads `r4=0x53` (slot 83).

### Slot 84 — P0605, record `0x13228`, SupMask `0x12865.bit1`

- `sub_827F2` tests the bit at `0x827F6–0x827FA` (`tst #2`; `bt loc_82818`). If set, it stores zero to `FFFF92A4`; the following `sub_82820` / `sub_82850` path then bypasses the writer. A clear bit is required.
- The same first-stage qualification requires `FFFF3614.bit6`, `FFFF99F0.bit7`, and `FFFF860B.bit5` to be clear. The shared `FFFF3628+5.bit1` condition must be set to avoid writing the marker byte.
- `sub_82820` takes the absolute difference of `U16[FFFF1054+0x474]` and `U16[FFFF1054+0x700]`, storing it at `FFFF2150+0x2D2`. `sub_82850` requires that raw difference to be greater than `0x38`, sets `FFFF92A5=1`, and the final path also requires `FFFF38DF+0x12A=0`.
- The writer is the indirect tail-jump at `0x8289C`; delay slot `0x8289E` loads `r4=0x54` (slot 84).

The three immediate thresholds `0x51E`, `0x64`, and `0x38` are retained as raw comparison constants. The two compared words' physical identities, engineering units, and upstream producers are not established here. The runtime status/qualifier bits and marker bytes are also not assigned physical meanings.

## 4. Crosswalk correction and disposition

The previous matrix recorded slots 82–84 as `NO_WRITER_SITE_IN_CROSSWALK`. That was an index miss: the three calls use `jmp @r2` tail-jumps through `sub_71F74` pointer literals, rather than conventional `jsr` call instructions. The matrix now records one helper-writer path for each row:

- slot 82: `sub_828D0@0x82D0C->sub_71F74`, `r4=0x52`;
- slot 83: `sub_828D0@0x82DBE->sub_71F74`, `r4=0x53`;
- slot 84: `loc_827E0@0x8289C->sub_71F74`, `r4=0x54`.

They are now three additional manually confirmed static SupMask trigger gates. The matrix census becomes **11 confirmed gates, 84 same-function candidates still requiring review, 76 writer-bearing rows without an exact fixed-bit join, and 27 rows with no writer in the current crosswalk**. The indexed-writer population increases from 168 to 171 slots. The 27 remaining no-writer rows are still not global negatives.

## 5. Boundaries

- P0605 duplicate slots 64, 68, 82, 83 and 84 remain separate records. Do not merge them by P-code.
- The `sub_9908A` bitmap reader proves existing status consumption only. It is not the monitor root for any of the five rows.
- Slots 82–84 have a confirmed local SupMask gate-to-writer path, but the exact fault semantics, the producer/units of the compared words, dynamic qualifier producers, clear/recovery behavior, alternate monitor roots, and all other P0605 slot paths remain open.
- A confirmed gate on one writer is not a guarantee that clearing a SupMask bit globally disables that DTC. Every alternate writer and bypass path must still be accounted for.
- No ROM bytes, calibration XML, XDF, or stock SupMask values were changed.

## Provenance

- Target ROM and annotated listing are the pinned EL19A inputs identified above.
- Instruction windows reviewed: `0x228F0–0x22916`, `0x827E0–0x828A2`, `0x82CA8–0x82D18`, `0x82D48–0x82DCC`, and the indexed `sub_9908A` slot readers.
- Related evidence: `EVIDENCE/EL19A_DTC_MASK_TO_WRITER_MATRIX_2026-12-26.tsv`, `EVIDENCE/EL19A_DTC_198_SLOT_ATLAS_2026-12-26.tsv`, `EVIDENCE/EL19A_DTC_SCI2_SERIAL_DTC_TRIGGER_TRACE_2026-12-27.md`, and `FINDINGS/records/FND-000037.md`.


## 6. Follow-up control-flow ownership check — slot 84 is a separate callback entry

The full listing window resolves a naming/ownership ambiguity around the slot-84 tail-jump:

- `sub_8272C` ends at `0x827B0`. Its entry test at `0x82732` checks `0x12865.bit0` (the adjacent slot-85 selector), and its own writer is the ordinary `jsr sub_71F74` at `0x827A0`, with delay-slot argument `r4=0x55` (slot 85).
- The slot-84 path starts separately at `loc_827E0`. The listing contains the address `0x000827E0` in a ROM address table beginning at `0x219C0`; the table's higher-level dispatch purpose is not named here. `loc_827E0` calls `sub_827F2`, `sub_82820`, and `sub_82850`, then continues through `loc_82888` to the tail-jump at `0x8289C` with `r4=0x54`.
- `sub_827F2` tests the correct slot-84 selector, `0x12865.bit1`. When set, it stores zero to `FFFF92A4`; `sub_82820` then skips the difference calculation, and `sub_82850` takes its non-ready branch and writes the marker `0x14` to `FFFF38DF+0x12A`. The final `loc_82888` check rejects that nonzero marker before the writer. Thus the set SupMask bit is shown to block this downstream slot-84 writer through the helper-return/marker chain, not by a same-function branch directly to the tail-jump.
- When the static bit is clear, the helper chain can continue only if its other runtime qualifiers pass; the absolute difference must exceed raw `0x38`, `FFFF92A5` must be 1, and the marker must be zero before the writer is reached.

The slot-84 ownership label in `INDEX/dtc_198_and_writers.tsv` and `INDEX/dtc_198_crosswalk.tsv` is corrected to `loc_827E0`. The slot-84 matrix row remains a confirmed local trigger gate, but its `same_function_writer_gate_candidates` field remains `-` because the SupMask test is in a called helper and the bypass is enforced by the subsequent state/marker chain. Slot 85 remains a separate row with its own writer at `0x827A0`; it is not folded into slot 84.

## 7. Result of the control-flow recheck

The three matrix entries are no longer zero-writer entries: slots 82, 83 and 84 each have one indexed `sub_71F74` helper-writer tail-jump. Slots 82 and 83 have direct local SupMask branch-to-return gates in `sub_828D0`; slot 84 has an interprocedural helper/state/marker gate from `loc_827E0`. The 198-slot matrix totals remain 11 confirmed gates, 84 same-function candidates, 76 writer-bearing rows without an exact fixed-bit join, and 27 rows with no writer in the current crosswalk.

This confirms each of these three specific gate-to-writer paths. It does **not** certify global suppression completeness for each P0605 code: alternate trip roots, clear/recovery behavior, and the physical meaning and units of the comparison inputs remain open.
