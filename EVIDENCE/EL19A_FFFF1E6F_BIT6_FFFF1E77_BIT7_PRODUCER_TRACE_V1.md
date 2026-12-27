# EL19A — FFFF1E6F.bit6 / FFFF1E77.bit7 producer trace (V1)

Date: 2026-12-26  
Target: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / SH705822N  
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
Pinned annotated LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
Listing member: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`

## 1. Result

The two bits which jointly suppress the `0x0F0B2` low-side cut-request contribution are written by a paired diagnostic/state evaluator:

- `FFFF1E6F.bit6`: principal bit-level writer is `sub_670A4`; the adjacent follow-on evaluator at `0x671A2–0x672A2` also clears it. The `sub_670A4` path invokes DTC slot `0xAA` (decimal 170), mapped by the target DTC crosswalk to **P2138**.
- `FFFF1E77.bit7`: principal bit-level writer is `sub_67110`. It invokes DTC slot `0xB0` (decimal 176), mapped by the target DTC crosswalk to **P2135**. The follow-on evaluator also clears it.

These are therefore best retained as **provisional diagnostic/operating-state qualification flags associated with the P2138/P2135 paths**, not assigned simple “fault present” or “fault absent” meanings. The helper used for those DTC slots is an inverse-bit DTC helper; this trace does not promote its return polarity into a physical fault-state label.

The cut-request consumer tests the two flags conjunctively. It suppresses only the `0x0F0B2`-controlled local return setter when both bits are set. It does not suppress other independent return setters in `sub_49558`.

## 2. FFFF1E6F.bit6 — P2138-associated producer

### `sub_670A4`, entry `0x670A4`, GBR = `FFFF1E6E`

- `0x670AA–0x670AC`: load and establish GBR = `FFFF1E6E`.
- `0x670B2`: read `U8[FFFF34C1+0x20] = U8[FFFF34E1]`.
- `0x670B6–0x670C6`: compare the byte's bit 1 and bit 0 through a derived predicate.
- On the branch where those two bits are equal, `0x670CA` executes `or.b #0x40,@(1,gbr)`, setting `FFFF1E6F.bit6`. The same branch also updates adjacent state: `0x670D6` can set `FFFF1E6E.bit0`, while `0x670DC` can set `FFFF1E6F.bit7`. Those are separate bits.
- On the alternate path, `0x670E2` calls `sub_228F0` with DTC slot `0xAA` (170 = P2138). If the helper return is nonzero and the additional `U8[FFFF35CB+0x3A].bit1` gate is clear, `0x670F8` sets `FFFF1E6F.bit6` using `or.b #0x40,@(1,gbr)`.
- Otherwise `0x670FE` clears bit6 using `and.b #0xBF,@(1,gbr)`.
- The same alternate-path cleanup clears `FFFF1E6E.bit0` at `0x67102` and `FFFF1E6F.bit7` at `0x67106`; neither operation is the bit6 write.

### Follow-on qualification at `0x671A2–0x672A2`

The adjacent state evaluator re-establishes GBR = `FFFF1E6E` and checks the runtime prerequisites before retaining the paired status:

- `0x671B0–0x671C6`: checks ROM byte `0x85F7.bit7`, `FFFF3628+5.bit2`, and `FFFF99F0.bit7`. When the full gate passes it calls `sub_670A4` at `0x671C8`; otherwise it clears `FFFF1E6F.bit6` at `0x671D6`.
- `0x671E6–0x671FC`: a separate path checks ROM byte `0x85F7.bit6`, `FFFF3628+6.bit1`, and `FFFF99F0.bit7`. It calls the P2135-linked `sub_67110` at `0x671FE` when qualified; otherwise it clears `FFFF1E77.bit7` at `0x6720A`.
- `0x67216–0x6727C`: reads both status bytes and applies an additional combined-state/mode gate.
- The reject path at `0x6727E–0x67290` clears `FFFF1E6F.bit6` at `0x67282` and clears `FFFF1E77.bit7` at `0x67290`.

This follow-on block confirms that retaining either bit depends on more than the DTC helper result alone.

## 3. FFFF1E77.bit7 — P2135-associated producer

### `sub_67110`, entry `0x67110`, GBR = `FFFF1E6E`

- `0x67116–0x67118`: load and establish GBR = `FFFF1E6E`.
- `0x6711E–0x67138`: read `U8[FFFF34C1+0x26] = U8[FFFF34E7]`, test bits 6 and 5, and derive a state-consistency branch.
- On the mismatch branch, `0x67140` executes `or.b #0x80,@(9,gbr)`, setting `FFFF1E77.bit7`; the accompanying branch/delay-slot logic updates the separate `FFFF1E76` byte.
- The routine calls `sub_228F0` with DTC slot `0xB0` (176 = P2135) at `0x67154`.
- If the helper returns zero, the clear path at `0x6718A–0x67190` clears `FFFF1E77.bit7` using `and.b #0x7F,@(9,gbr)`.
- If the helper returns nonzero, the routine checks `U8[FFFF35CB+0x3A].bit1`, requires bits 6 and 5 of `FFFF34E7), and tests `U16[FFFF3ABE+0x12] = U16[FFFF3AD0]`. It then constructs the replacement byte at `0x67182–0x67186`: bit7 is set when the word test is zero and cleared when nonzero. The byte is stored to `FFFF1E77` at `0x67188`.

The return polarity and physical identity of the DTC helper's internal bit remain unassigned. The target proves the slot queried, the gating, and the bit writes—not the meaning of every underlying sensor or mode bit.

## 4. Apparent byte writers eliminated at bit level

The corrected global RAM xref is useful for locating byte writes, but a byte write does not imply that every bit in that byte is changed. These sites are not writers of the two queried bits:

| PC | Routine | Effective operation | Bit actually modified | Why it is excluded |
|---|---|---|---|---|
| `0x6404A` | `sub_5FA70` | write masked byte to `FFFF1E6F` | bit5 (`0x20`) | surrounding AND/OR mask preserves bit6 |
| `0x85A32` | `sub_859AA` | OR `0x01` then store to `FFFF1E6F` | bit0 | not bit6 |
| `0x8102A` | `sub_80FE4` | masked byte store to `FFFF1E77` | bit6 (`0x40`) | not bit7 |
| `0xAF450`, `0xAF45E`, `0xAF464` | `sub_AF410` | OR/AND `0x20` then store to `FFFF1E77` | bit5 | not bit7 |

This corrects the initial byte-only writer interpretation. Those routines may be relevant to neighbouring state, but they do not provide an alternative writer for the suppressor bits.

## 5. Relation to the injector-cut consumer

At `0x4968A–0x49694`, `sub_49558` tests:

```text
FFFF1E6F.bit6 == 1 AND FFFF1E77.bit7 == 1
```

When both are set, it skips the `0x0F0B2)-threshold branch's local-return setter. If either bit is clear, the routine can set that local return when `FFFF1E12.bit3` is clear.

The local return remains only one contributor among several independent `sub_49558` predicates. Do not describe the pair as a global injector-cut enable, and do not infer that it inhibits every cut request.

## 6. Interpretation and unresolved boundary

**Supported:** the two suppressors are runtime qualification bits produced and jointly revalidated by a paired P2138/P2135-associated state path. Their use by the ETC main/mirror lookup code is consistent with their being shared operating/diagnostic qualification state; that consumption does not make them generic main/mirror selectors.

**Not established:**
- the physical circuit/track identity behind every input to the P2135/P2138 helpers;
- whether helper return values mean fault-active, fault-clear, test-passed, or a particular inverse DTC storage polarity without opening the helper contract;
- the reset/startup default values before these routines first execute;
- all possible computed-pointer, bulk-copy, DMA, or external-service writers outside the bounded direct instruction paths;
- whether a particular vehicle event in normal use leaves both bits set.

Do not edit either bit as a calibration or “disable” switch. The target proves that they qualify one cut-request contribution, but their broader safety/diagnostic role and startup lifecycle are not closed.

## 7. Evidence inputs and disposition

- `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv` and `CONTROL/WO65803.md`: corrected global RAM byte/bit access inventory and its unresolved-site limitations.
- `EVIDENCE/EL19A_WO90228_0F0B2_CUT_AGGREGATE_PATH_V22.md`: `sub_49558` lower-side threshold branch and cut-request consumer.
- `EVIDENCE/EL19A_DTC_SENSOR_ACTUATOR_DEEP_TRACE_2026-12-25.md`: DTC slot crosswalk and pedal/diagnostic context.
- `EVIDENCE/EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.md`: main/mirror ETC consumer context.
- Exact target instruction checks used the pinned LST and ROM identities recorded above. No ROM, XML, XDF, calibration or scanner changes were made.

**Disposition: RECORD_ONLY.** This report closes the direct writer and bit-mask interpretation for the two queried bits within the inspected paths. Startup initialization, complete dynamic-writer census, and physical meanings remain unresolved.
