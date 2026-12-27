# EL19A Z17 child RAM contracts and Z13 r3+0x784 re-trace — V16

Date: 2026-12-26  
Disposition: RECORD_ONLY / additive target-LST dataflow correction. No ROM, LST, calibration definitions, XML/XDF, A2L, scalings, scanner/tool source, zone boundaries or work-order lifecycle changed.

**Target:** Nissan VERSA `f501.bin`, 1 MiB, FID `8CMCKRN5`, SH7058 / SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Executive result

This pass completes the requested four-child Z17 progression at the RAM-contract level, corrects an earlier threshold-reader attribution, and repairs a function-boundary error in the V15 Z13/Z14 note.

- `sub_A05A4` is a guarded one-bit qualification/latch stage. It tests mode, status and arithmetic predicates, then sets or clears bit 3 of `FFFF3564`; it does not issue a peripheral command.
- `sub_A0946` reads both UWORD thresholds at ROM `0x09660` and `0x09662`, compares them (shifted left 16) against `U32[FFFFA6DC]`, and updates shared monitor/state flags.
- `sub_A0CBA` is **not** a reader of the `0x09660/0x09662` pair. It uses the separate `0x931A`, `0x9334` and `0x93E8` UWORD family, stages a selected word at `FFFF11E6`, and updates mode/monitor state.
- `sub_A1090` reads the second member `U16[0x09662]`, compares it (shifted left 16) against `U32[FFFFA6DC]`, and updates a separate set of state fields. It also stages a second mode-selected threshold at `FFFF11E8`.
- The `FFFF8E22` transfer does **not** belong to `sub_644B2`. It occurs in the preceding routine, at PCs `0x6442A–0x64434`, which returns at `0x644AE`. The actual `sub_644B2` begins at `0x644B2` and is a distinct small record-scaling helper using caller-supplied `r7`.
- In the preceding routine, the `r3+0x784` source resolves to `U16[FFFF28D4]`. That word is also a raw query operand for the target lookup at `0x0F8BE` / axis `0x0F9C2`; the lookup result is staged at `FFFF1170`. Physical identity and units remain open.

## 2. Z17 — four individual RAM contracts

The routines are called in sequence by the state-gated `sub_A6B30` task fanout. These are global-RAM consumers/producers, not conventional functions with a fully documented parameter list. Each selects its own GBR frame. The contracts below list the directly observed operands and writes relevant to the function; they do not assign physical sensor names based on address proximity.

### 2.1 `sub_A05A4` — one-bit qualification stage

**Entry / frame:** PC `0xA05A4`; saves/restores GBR and selects `GBR=FFFF34C1`.

**Inputs and predicates:**
- `U8[FFFF1D7C].bit2`; when clear, the routine sets `FFFF34FA.bit7`.
- Requires `U8[FFFF34E8].bit4`; otherwise it returns after the possible `FFFF34FA.bit7` update.
- Tests `FFFF3564.bit6`, `FFFF354B.bit5`, and `FFFF34FA.bit7`.
- Reads `U16[FFFF1054+0x2FE]` (`FFFF1352`) and ROM byte `U8[0x860D]`; performs a scaled arithmetic comparison using a `0x6400` constant.
- Further qualification gates: `U8[FFFF1D7C+5].bit6`; `FFFF1D99+0x34.bit0`; `+0x48.bit4`; `+0x3D.bit5`; `+0x0F.bit0`; `+0x3F.bit6`; and `FFFF3571.bit5`.

**Outputs:**
- The final decision changes only bit 3 of `U8[FFFF3564]`: set with `OR 0x08` when the full prerequisite chain passes, otherwise clear with `AND 0xF7`.
- Other bits in `FFFF3564` are preserved.
- No DTC slot record write or peripheral/MMIO output appears in this routine.

**Interpretation:** a conditional qualification/latch, not an actuator command. The physical meaning of the gate bundle and the `FFFF1352` operand is not established here.

### 2.2 `sub_A0946` — paired-threshold and state qualification

**Entry / frame:** PC `0xA0946`; selects `GBR=FFFF34B3`. It exits early unless `FFFF34E8.bit4` is set.

**Inputs:**
- Selector/state inputs: `FFFF352A`, `FFFF3548`, `FFFF34B4.bit6`, `FFFF3515.bit2`, `FFFF3569` bits 0/1/2, `FFFF350E.bit4`, `FFFF34B5.bit5`, `FFFF3564.bit3`, `FFFF354B.bit5`.
- Snapshot/data inputs include `U16[FFFF9860+0x88]` (`FFFF98E8`), `U16[FFFF9860+0x8A]` (`FFFF98EA`), `U16[FFFF9860+0x90]` (`FFFF98F0`), `U8[FFFF84D4+0x4C]` (`FFFF8520`), `U8[FFFF84D4+0x5D]` (`FFFF8531`), and `U8[FFFF84B4+3]` (`FFFF84B7`).
- Additional ROM comparator bytes include `0x861B`, `0x861C`, `0x8662+0x0D`, `0x8607`, `0x8604`, `0x8678` and `0x8675`.
- Reads the threshold pair `U16[0x09660]` and `U16[0x09662]), and `U32[FFFFA378+0x364]` = `U32[FFFFA6DC]`.

**Threshold mechanics (target-proven):**
- `U16[0x09660]` is read at `0xA0B7C` and again at `0xA0C1A`.
- `U16[0x09662]` is read at `0xA0BAA`.
- Both UWORD values are zero-extended, shifted left 16, and compared against `U32[FFFFA6DC]`. Target values are `0x0038/0x0038`; donor EL13A values are `0x0046/0x0046`. The resulting comparison boundary is `0x00380000` for each target word.

**Outputs:**
- Updates qualification/state bits in `FFFF352A`, `FFFF3548`, `FFFF3510`, `FFFF34B5`, `FFFF34E8` and `FFFF3563`.
- On the event/status branch, sets bit 3 at `FFFF2150+0x534 = FFFF2684` and bit 0 at `FFFF2150+0x532 = FFFF2682`.
- Some branches call `sub_A091A`; its side effects are not folded into this direct-write contract.
- No direct peripheral/actuator register write is present.

**Interpretation:** a multi-input monitor/state qualification path. The two ROM words are threshold operands, not an axis. Their physical function remains unresolved.

### 2.3 `sub_A0CBA` — separate mode-selected threshold/state path

**Entry / frame:** PC `0xA0CBA`; selects `GBR=FFFF34B0`. It also exits if `FFFF34E8.bit4` is clear.

**Inputs:**
- `FFFF34B4.bit6` selects a ROM UWORD from `0x931A` / `0x9334`; the selected value is copied to `U16[FFFF1054+0x192] = FFFF11E6`.
- Reads `U16[FFFF8494+0x0A] = FFFF849E`, and uses bytes from `FFFF84D4+0x4C` (`FFFF8520`) and `FFFF84D4+0x5D` (`FFFF8531`), plus `FFFF84B4+2/+3` (`FFFF84B6/FFFF84B7`) on comparison branches.
- Uses UWORD values at ROM `0x931A`, `0x9334`, and `0x93E8` to build and compare threshold expressions; selector bits `FFFF3512.bit6` and `bit4` control the `0x93E8` addend branches.
- Other qualification inputs include `FFFF3564.bit3`, `FFFF354B.bit5`, `FFFF3563.bit6`, `FFFF34BB.bit6`, `FFFF3515.bit2`, `FFFF3569.bit1/bit2`, and `FFFF350E.bit4`.
- Reads `U32[FFFFA378+0x364] = U32[FFFFA6DC]` on its own branch, along with snapshot/history bytes around `FFFFA378+0xBFC`.

**Outputs:**
- Stages the selected UWORD at `FFFF11E6).
- Changes selector/state bits in `FFFF3512), `FFFF34F9), `FFFF34B2), `FFFF34E8), `FFFF3521), `FFFF3563), `FFFF3564), and `FFFF3560).
- On its status branch, sets `FFFF2684.bit3` and `FFFF2682.bit0`.
- Writes monitor/history state including `FFFF371E+0x14F = FFFF386D` and `FFFF363C+0xD4 = FFFF3710`; a branch also increments/stores at `FFFFA378+0xC02 = FFFFAE7A), with `FFFFA378+0xBFC = FFFFAE74` as the associated preceding read.
- No direct peripheral/actuator register write or DTC slot-record write is established.

**Correction:** this routine does **not** read the `0x09660/0x09662` pair. Its threshold family is `0x931A/0x9334/0x93E8`. The older attribution of the `0x09662` access to `sub_A0CBA` is withdrawn.

### 2.4 `sub_A1090` — second threshold family member and separate state outputs

**Entry / frame:** PC `0xA1090`; selects `GBR=FFFF34B0`. Requires `FFFF34E8.bit4`.

**Inputs:**
- `FFFF34B4.bit6` selects `U16[0x9336]` or `U16[0x931C]`, staged at `U16[FFFF1054+0x194] = FFFF11E8`.
- Reads `U16[FFFF849A+4] = FFFF849E); `FFFF3512.bit5/bit3` control whether `U16[0x93E8]` is added during the respective comparisons against `0x931C` and `0x9336`.
- Reads `U16[0x09662]` at PC `0xA1180), shifts it left 16, and compares it against `U32[FFFFA378+0x364] = U32[FFFFA6DC]`.
- Other gates include `FFFF3628+1 = FFFF3629.bit1`, `FFFF1D12+0x20 = FFFF1D32`, ROM `0x83C9`, `FFFF84D4+0x5D = FFFF8531`, `FFFF859C+0x0D = FFFF85A9`, `FFFF84B4+2 = FFFF84B6`, `FFFF860B.bit3), and mode/state bits in `FFFF3519`, `FFFF350F`, `FFFF3508`, `FFFF3509`, `FFFF3565`, `FFFF34B5`, `FFFF356E), `FFFF3569), `FFFF3563).

**Outputs:**
- Stages the selected `0x931C/0x9336` UWORD at `FFFF11E8); updates `FFFF3512.bit5/bit3` from the corresponding threshold comparisons.
- In gated branches, writes ROM byte `U8[0x8679]` to `FFFF371E+0xCA = FFFF37E8), and ROM byte `U8[0x84AF]` to `FFFF371E+0xB7 = FFFF37D5).
- Writes `IVECT1` sentinel values into monitor/status words including `FFFF2150+0x8F2 = FFFF2A42), `FFFF2150+0x79A = FFFF28EA), `FFFF2150+0x54D = FFFF269D), and `FFFF2150+0x328 = FFFF2478) on their respective guarded branches.
- Another branch stores into `FFFF3A98+0x1A = FFFF3AB2). It also changes `FFFF3563/FFFF3564/FFFF3565/FFFF356E), `FFFF34E8), and `FFFF1D99+0x1C) state.
- No direct peripheral/actuator register write or DTC slot-record write is established.

**Interpretation:** a second, distinct threshold/state qualification routine. The threshold value is a raw UWORD operand; no unit or physical monitor name is assigned.

## 3. Z13/Z14 — corrected caller and source trace

### 3.1 Repair the function boundary

The V15 report attributed the `FFFF8E22` store at PCs `0x6442A–0x64434` to `sub_644B2`. That is a function-boundary error.

- The store sequence occurs **before** the named `sub_644B2:` entry at `0x644B2`.
- The preceding routine's epilogue is at `0x644AE–0x644B0`; the separate `sub_644B2` starts at `0x644B2).
- Actual `sub_644B2` callers found here are at `0x61410` and `0x6144C). In those callsites, `r3` is loaded with the **code address** `0x644B2`; `r7` is the record pointer (`FFFFB66E` or `FFFFB682`). These calls are unrelated to the `r3+0x784` data-source transfer.

### 3.2 Actual `sub_644B2` helper contract

The named helper at `0x644B2–0x644FC` operates on the record addressed by `r7`:

1. Reads `U8[r7+5]`; if that byte is nonzero or caller flag `r5` is nonzero, selects existing `U16[r7+2]`; otherwise selects caller fallback `r4`.
2. Stores the selected word at `U16[r7+6]`.
3. If `r5 >= 1`, multiplies `U16[r7+6]` by the low byte of `r6`, shifts the product right 7, and stores the UWORD result at `U16[r7+8]`.
4. If `r5 < 1`, reads `U8[0x8984]`, scales it by 1024, and stores at `U16[r7+8]`.
5. Writes `U8[r7+5]=r5`, copies `U16[r7+6]` back to `U16[r7+2]`, and returns `U16[r7+8]` in `r0`.

This is a caller-supplied record scaler/update helper, not the `FFFF8E22` writer.

### 3.3 The `r3+0x784` source belongs to the preceding routine

In the preceding routine:

- PC `0x640C4` loads `r3 = FFFF2150`.
- The instruction sequence through PC `0x64430` contains no intervening write/redefinition of `r3`.
- PC `0x6442A` loads destination pointer `r5 = FFFF8E22`.
- PC `0x6442E` loads `r0 = 0x784`.
- PC `0x64430` reads `U16[r3+r0]`; PC `0x64434` stores it to `U16[FFFF8E22]`.

Therefore the exact transfer is:

```
U16[FFFF8E22] = U16[FFFF2150 + 0x784]
              = U16[FFFF28D4]
```

The Z13 reader `sub_5FA70` at `0x6259C–0x625A4` reads `U16[FFFF8E22]` and stages the word back into `U16[FFFF2150+0x784] = U16[FFFF28D4]`. This establishes the software staging/copy path, not the origin or physical meaning of the value.

### 3.4 Independent consumer of the same source word

The V19 axis-callsite census records the earlier lookup at PC `0x63F3E`:

- `r3 = FFFF2150`; `r0 = 0x784`; the query word is `U16[FFFF28D4]).
- The helper call uses table `0x0F8BE` and axis `0x0F9C2` through `sub_22F54).
- The returned UWORD is staged at `FFFF1054+0x11C = FFFF1170`.

So `FFFF28D4` is a target-proven raw UWORD lookup query. The query units, its upstream producer, and any sensor identity remain unresolved. Do not infer a physical sensor, VVT/VTC, or actuator function from the table location or the U16 transfer alone.

## 4. Endpoint convergence check

### DTC endpoints

- The four Z17 children write monitor/status flags such as `FFFF2684.bit3` and `FFFF2682.bit0`, but those addresses are not in the 198-slot runtime DTC status array at `FFFFA074 + 3*i`.
- The known DTC record array, descriptor pointer index, per-slot status bytes and DTC slot writers remain separate structures. The current bounded trace finds no direct edge from these new Z17 flags or `FFFF28D4` to a DTC slot writer.
- Thus these are monitor/state candidates, not newly proven DTC codes or DTC-disable switches.

### Sensor/input endpoints

- The child routines consume several FFFF84xx / FFFF85xx / FFFF98xx snapshots and `FFFFA6DC`; those values are genuine RAM operands, but their precise physical identities are not established by these four routines.
- Existing target evidence identifies `FFFF84BA` as an AN27-derived snapshot byte in a separate path. The children use neighboring members such as `FFFF84B6`, `FFFF84B7`, `FFFF849E`, `FFFF8520`, `FFFF8531) and `FFFF85A9`; adjacency does not transfer the AN27 identity to them.
- `FFFF28D4` is now proven as a UWORD lookup input, but its producer and physical domain remain open.

### Actuator/output endpoints

- None of the four Z17 children directly writes peripheral/MMIO output registers. Their direct outputs are internal state, monitor/history bytes and intermediate values.
- Existing target actuator investigations identify independent timer/output endpoints (including `FFFFF592`, ATUII BFR7B) and DTC monitor writers. No operand-level join from these four child outputs or `FFFF28D4` to those endpoints is proven here.
- Do not classify these monitor routines as actuator controllers based on their adjacency to engine-control code.

## 5. Corrections and remaining next hops

1. Correct the old V15 statement: the `FFFF8E22` writer is in the routine immediately preceding `sub_644B2`, not in `sub_644B2` itself.
2. Correct the threshold attribution: `sub_A0946` reads `0x09660/0x09662`; `sub_A1090` reads `0x09662`; `sub_A0CBA` does not read either threshold.
3. Keep the `FFFF28D4` query's producer open. The next justified hop is its actual writer/snapshot producer, followed by the producer of the relevant `FFFF2150` block field. Do not broaden to unrelated Z13 branches.
4. Keep convergence claims negative where no exact edge exists: no DTC slot join and no actuator-register join was demonstrated in this pass.

## 6. Supporting artifacts

- Prior Z17 call-order and immediate Z13 handoff note (with the function-boundary wording corrected by this V16): `EVIDENCE/EL19A_ROM_CARTOGRAPHY_V15_Z17_TASK_AND_Z13_PRODUCER_TRACE_2026-12-26.md`.
- Raw UWORD axis/query census: `EVIDENCE/EL19A_WO90258_V19_AXIS_CALLSITE_CENSUS_V1.tsv`.
- Paired-threshold finding and correction: `FINDINGS/records/FND-000079.md`, `FINDINGS/reconciliations/REC-000081.md), `EVIDENCE/EL19A_UNM082_PAIRED_UWORD_THRESHOLD_TRACE_V1.md`.
- Endpoint comparison: `EVIDENCE/EL19A_DTC_SENSOR_ACTUATOR_DEEP_TRACE_2026-12-25.md), `EVIDENCE/EL19A_WO90265_STRUCTURAL_UNBLOCK_V1.md), and V14 detailed zone inspection.

**Disposition:** RECORD_ONLY. This note records target-LST input/output contracts and corrects an earlier routine attribution. It changes no ROM, disassembly, calibration, XML/XDF, A2L, scaling, tooling, boundary or work-order artifact.
