# EL19A DTC Descriptor / Option Word / SupMask Trace — 2026-12-26

## Scope and result

Target: pinned VERSA f501 / FID 8CMCKRN5, SH7058, 1 MiB ROM. This is a bounded target-side trace of the DTC record block, the adjacent 198-entry pointer list, its pointed-to option words, and the K-line diagnostic enumeration paths.

**Disposition:**
- The DTC record family is 198 × 12 bytes at `0x12E38–0x1377F`.
- The adjacent object at `0x13780–0x13A97` is a 198-entry big-endian pointer list. Its entries point to distinct, even-aligned UWORD option/descriptor words in ROM data at `0x113CC–0x116F4`. This is not an executable handler table.
- Several option-word bits have proven target-side consumers, especially `0x20`, `0x40`, `0x80`, and some secondary bits. The meanings are only partially classified.
- **Static DTC group/subcode SupMask found:** `byte_12844`, an 84-byte ROM vector at `0x12844–0x12897`, indexed by each DTC record's `+0` group byte and `+1` subcode bit. `sub_331E8` applies it before its status/descriptor filters; 127 of 198 records pass this specific selector-7 filter. **A separate runtime/request status mask** analogous to M4R A2L `vDTCMASK` remains unlocated.

No ROM bytes, calibration XML, or XDF definitions were changed.

## 1. Three separate per-slot objects

### A. DTC record

For slot `n`, the record begins at:

`record(n) = 0x12E38 + 12*n`

The complete family is `[0x12E38, 0x13780)`, 198 records. The big-endian DTC code is at record offset `+6..+7`. Record offset `+8` is a separate one-byte flag field, with values in this build:

| Value | Count |
|---|---:|
| `00` | 165 |
| `10` | 20 |
| `20` | 5 |
| `40` | 5 |
| `80` | 3 |

`sub_71F74` computes the slot's record address at `0x71FA0–0x71FAC`, reads record byte `+8` at `0x71FAE`, and tests bit `0x40` at `0x71FB0`. When set, execution is redirected to `sub_722FE` at `0x71FBC`. This is a record-metadata flag with a concrete central-writer consumer; it is **not** the pointed-to UWORD option field and is not proof of a complete DTC status mask.

### B. Descriptor/option pointer list

The table begins immediately after the DTC records:

- Base: `0x13780`
- Extent: `[0x13780, 0x13A98)`
- Geometry: 198 × 4-byte big-endian pointers
- Pointer formula: `0x13780 + 4*slot`
- All 198 pointer values are unique, even-aligned, and resolve to UWORD data in `0x113CC–0x116F4`.

A runtime consumer performs the sequence:

`U32[0x13780 + 4*slot] -> pointer -> U16[pointer]`

Examples:
- `sub_32678`: pointer fetch at `0x326AA` / `0x326F6`, UWORD dereference at `0x326B0` / `0x326FE`.
- `sub_331E8`: pointer fetch at `0x3325C–0x33262`, UWORD dereference at `0x33264`.
- `sub_71F74`: pointer fetch at `0x7201C–0x72022`, UWORD dereference at `0x72024`.

The words are therefore per-slot option/descriptor bitfields. “Descriptor/option pointer list” is the safer label. The older name “code-pointer/handler table” is incorrect: the destinations are data words, not executable code entry points.

### C. Pointed-to UWORD option words

Listing DATA bytes for the 198 targets yield 20 distinct UWORD values. Observed bit populations:

| Descriptor bit | Set entries | Proven/observed use |
|---|---:|---|
| `0x0001` | 58 | Together with bit `0x0002`, selects one of four internal descriptor classes in `sub_98A7C`; class ranking is stored at `FFFFB2E0+0x68`. |
| `0x0002` | 33 | Same two-bit class calculation. |
| `0x0010` | 0 | Tested by `sub_8081C` at `0x8084C`; no current pointed-to word has this bit set. |
| `0x0020` | 187 | `sub_80352` scans all 198 descriptors and calls `sub_80334` for entries with this bit; `sub_80334` clears bit `0x80` in that DTC slot's status byte `+1`. |
| `0x0040` | 67 | Used by `sub_71F74` to choose between DTC status helper paths, including `sub_72884` vs `sub_72A2A` in the resolved branch. |
| `0x0080` | 164 | Excludes a slot from two enumerated DTC-list paths: `sub_32678` and `sub_331E8`. |
| `0x0200` | 54 | No complete semantic classification in this pass. |
| `0x0400` | 4 | Tested by `sub_802BE`; the routine updates diagnostic bookkeeping in `FFFFA378`. Exact option meaning remains open. |
| `0x2000` | 1 | Tested by `sub_70B62` after DTC status-byte checks; it affects the helper's boolean result. Exact option meaning remains open. |

The words are not homogeneous masks with one global meaning. They contain several independently consumed option bits. Full value frequencies from the pinned listing are:

`0000:6, 0020:8, 0021:10, 0060:2, 0061:8, 0081:3, 00A0:102, 00C2:2, 00E0:2, 00E1:1, 02A0:1, 02E0:9, 02E3:10, 06A0:1, 06E0:3, 22E0:1, 43E0:1, 43E1:7, 43E2:2, 43E3:19`.

Evidence qualification: pointer and target UWORD populations above were extracted from the pinned annotated listing's DATA rows, whose SHA-256 is `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`. The pointer table's extent and runtime instruction uses are directly visible in the listing. This pass did not independently reopen the original ROM file for a second byte-for-byte extraction of the pointed-to words.

## 2. What the descriptor bits do in target code

### Bit `0x80`: enumeration exclusion

`sub_3188C` routes the diagnostic channel's selector 3 to `sub_31B88`; selector value 3 then calls `sub_32678`. In `sub_32678`:

1. It iterates the 198 DTC slots using the 3-byte RAM status stride.
2. It tests status byte `FFFFA074 + 3*slot + 2`, bit `0x04`.
3. It fetches the slot's descriptor pointer and tests pointed-to UWORD bit `0x80` at `0x326B0–0x326B6`.
4. The bit-set case skips the slot; eligible slots contribute to the working count at `FFFF2F00+0x413`.
5. A second pass applies the same status/descriptor gates, selects up to four entries, obtains the DTC code from the `0x12E38 + 12*slot` record family, and appends the code via `sub_33E18` at `0x3272C–0x32742`.

A second selector path, `sub_331E8` (selector 7), also checks the slot's status byte `+2` bit `0x08` and descriptor bit `0x80` at `0x33256–0x3326A`, then appends selected DTC data through `sub_33E18`. This path additionally uses record byte `+1` and a lookup against `0x12844`.

These are target-proven DTC enumeration/filter paths. The current listing does not establish their external service/subfunction names, so they are not labelled as a standardized UDS `ReadDTCInformation` implementation.

### Bit `0x40`: DTC status-helper routing

In `sub_71F74`, after the record `+8` test and special code comparisons, the current slot indexes `0x13780` and dereferences its UWORD at `0x7201C–0x72028`. Bit `0x40` participates in selecting the downstream status helper route. Other branches test fixed descriptor entries at indices `0x284`, `0x288`, `0x28C`, and `0x290`, also using bit `0x40`.

### Bit `0x20`: status-byte clearing sweep

`sub_80352` iterates all 198 descriptor pointers at `0x8035C–0x80376`. If the pointed-to UWORD has bit `0x20`, it calls `sub_80334(slot)`. That helper masks the slot's RAM status byte `+1` with `0x7F`, clearing bit `0x80`. This establishes a descriptor-controlled status-clear population; the broader Nissan status label remains provisional.

### Secondary option bits

- `sub_98A7C` reads bits `0x0001` and `0x0002`, maps the pair to one of four internal classes, and updates a minimum class byte at `FFFFB2E0+0x68`. This is a priority/classification-like consumer, not an OBD status mask.
- `sub_802BE` tests bit `0x0400` and bit `0x2000` on the pointed-to word and updates flags at `FFFFA378+0x386/+0x388`.
- `sub_70B62` checks bit `0x2000` after DTC status-byte `+1` checks; it changes a boolean result.
- `sub_8081C` tests bit `0x0010`, but no current descriptor UWORD in the 198-entry pointer list has that bit set.

## 3. Static DTC group/subcode SupMask found; runtime status mask remains open

A distinct **static ROM SupMask-like vector** is consumed directly by the selector-7 DTC list builder. Its base is `byte_12844 = 0x12844`; the indexed byte range is `0x12844–0x12897` inclusive (84 bytes, group indices `0x00–0x53`). It is separate from the per-slot descriptor UWORDs at pointer targets and from the three-byte runtime status slots.

The target instruction sequence in `sub_331E8` establishes the lookup contract:

1. At `0x3321A–0x3322A`, compute `record = 0x12E38 + 12*slot`; load `record[+1]` into `r6` and `record[+0]` into `r14`.
2. If `record[+1] == 0`, use one-hot mask `0x01` (`0x33230–0x33236`). Otherwise call `sub_220C0` at `0x3323C`; `r0=1` and `r1=record[+1]` in the delay slot, and the helper returns `1 << record[+1]` (`sub_220C0`, `0x220C0–0x2210C`).
3. At `0x33242–0x33248`, zero-extend `record[+0]`, read `U8[0x12844 + record[+0]]`, and test it against the one-hot mask. `bt loc_332A0` skips the DTC when the selected bit is clear.
4. Only after this mask passes does the routine test `U8[FFFFA074 + 3*slot + 2].bit3` (`0x3324C–0x3325A`) and descriptor option UWORD bit `0x80` through `U32[0x13780 + 4*slot]` (`0x3325C–0x3326A`).

Thus this is a **static DTC group/subcode eligibility mask**: record byte `+0` is a group index; record byte `+1` is a bit index; the mask byte at `0x12844 + group` must contain `1 << subcode`. The name `DTC group/subcode SupMask` is appropriate as a provisional semantic label for this selector-7 filter. Do not extend it to all diagnostic services or general DTC monitor enablement.

The independently re-parsed pinned listing contains all 84 vector bytes and all 198 record pairs. Applying the exact target predicate yields **127 eligible / 71 filtered** for this selector-7 list path, with no out-of-range group or subcode values. Examples: P0031 slot 186 has group `0x3D`, subcode `3`, mask `0x0C`, and passes; P0032 slot 187 has group `0x3D`, subcode `2`, mask `0x0C`, and passes; P0447 slot 41 has group `0x10`, subcode `7`, mask `0x00`, and is filtered by this list path. That last result does not mean P0447 is globally unsupported or cannot be diagnosed: its independent DTC monitor/status paths exist.

Raw vector, indexed by group:

```text
00–07: 10 01 02 00 00 0F C0 00
08–0F: 01 20 00 00 00 3F 00 07
10–17: 00 00 00 10 00 00 00 30
18–1F: 3F 00 00 FF 00 00 00 10
20–27: BB 0F 20 20 E6 CF 90 00
28–2F: 00 00 00 F4 00 00 00 00
30–37: 00 03 AA AC 1C CF FF C8
38–3F: 0F A0 F9 FB D0 0C C0 00
40–47: 00 00 00 01 00 00 01 00
48–4F: 00 00 00 04 00 00 00 00
50–53: 00 00 00 08
```

`0x12898–0x1289B` are four zero alignment bytes before `dword_1289C`; the maximum observed DTC group is `0x53`, so the vector's indexed length is exactly 84 bytes.

### 3.0.1 The same bit vector gates actual DTC trigger calls

The vector is **not merely a selector-7 listing filter**. Independent monitor routines read fixed group-byte offsets from the same `0x12844` base and conditionally reach `sub_71F74`, the central DTC slot writer. Two slot-level examples establish the positive-enable polarity:

- **P1217, slot 2:** record bytes `+0/+1 = 01 00` (group `0x01`, subcode bit 0). `sub_48228` loads `U8[0x12845]` at `0x48240`, tests `0x01` at `0x48242`, and branches into the fault path only when that bit is set. The path can call `sub_71F74(slot=2)` at `0x4839A`. Target byte `0x12845=0x01`, so this gate is currently enabled. The crosswalk contains one indexed writer-helper caller for slot 2: `sub_48228@4839A`.
- **P1212, slot 5:** record bytes `+0/+1 = 03 04` (group `0x03`, subcode bit 4). `sub_6DF26` reads `U8[0x12847]` at `0x6DF58`, tests `0x10` at `0x6DF5A`, and branches around the `sub_71F74(slot=5)` call at `0x6DF60` when the bit is clear. Target byte `0x12847=0x00`, so this specific trigger gate is currently disabled. The crosswalk contains one indexed writer-helper caller for slot 5: `sub_6DF26@6DF60`.

The group/subcode pair census was independently recomputed from all 198 pinned DTC records: **198 distinct pairs, zero duplicate pairs**, group range `0x00–0x53`, subcode range `0–7`, with no unassigned/out-of-range pair. Reapplying the same bit predicate yields 127 set/eligible pairs and 71 clear/filtered pairs. These counts describe the static enable vector, not a global verdict on every DTC status or on every possible monitor writer.

A preliminary instruction-level co-occurrence census finds 156 function bodies with a literal load/reference to the `0x12844` base; 69 of those bodies also contain calls to one or more central DTC status helpers (`sub_71F74`, `sub_72A2A`, `sub_802BE`, `sub_80334`, or `sub_A6E1C`). This is a bounded navigation lead, **not** a claim that all 69 use the same bit as a trigger gate. Each routine must be traced from its bit test through its writer call(s), including delay-slot argument setup and bypass paths.

### 3.0.2 Per-slot mask-to-writer matrix (198 slots)

A new row-preserving matrix joins each DTC slot's record pair and static mask bit to the existing indexed writer/helper-writer crosswalk, plus same-function mask-reader/test candidates. File: [`EL19A_DTC_MASK_TO_WRITER_MATRIX_2026-12-26.tsv`](EL19A_DTC_MASK_TO_WRITER_MATRIX_2026-12-26.tsv). Duplicate P-code entries remain separate by slot.

Verified matrix census:

- 198 rows and 198 unique `(group, subcode)` pairs.
- 127 mask bits set / 71 mask bits clear. The matrix column `selector7_filter_result` describes **only the known selector-7 static enumeration filter**; it is not a global monitor enable/disable verdict.
- Existing DTC crosswalk now contains at least one indexed writer/helper-writer site for 171 slots; 27 slots have no writer site in that crosswalk. The latter is an index boundary, not proof of no writer.
- Disposition: 11 manually confirmed trigger gates; 84 slots have a same-function exact-bit reader/test and writer candidate requiring branch/callsite review; 76 have a writer indexed but no exact fixed-bit test joined within the same function; 27 have no writer in the crosswalk.
- The matrix retains 145 distinct exact group/bit reader-test site strings and 175 distinct same-function candidate joins. These are navigation evidence only; the candidate join does not prove control-flow dominance or that the branch protects the specific writer call.

The initial manually confirmed rows were P1217 slot 2 (`0x12845.bit0`) and P1212 slot 5 (`0x12847.bit4`). Later addenda resolve P1610–P1615 (slots 31–36) in the SCI2 periodic routine and P0605 slots 82–84 in separate monitor paths. These traces have both positive- and negative-polarity examples; read the branch at each individual writer path rather than inferring a global polarity.

Useful caution from the matrix: P0031/P0032 slots 186/187 have enabled static bits at `0x12881` but their known P0031/P0032 `sub_86900` writers (`0x86AAE`/`0x86AF2`) have no matching exact fixed mask test identified in that writer function. Therefore their set bits must **not** be presented as proof that the monitor call is gated by the vector. P0447 is duplicated: slot 41 and slot 160 have different group/subcode selectors and separate writer dispositions. Preserve slot+P-code, never P-code alone.

**What remains for a per-DTC trigger-disable decision:** manually review every same-function candidate's branch target and delay-slot argument setup; confirm the bit test lies on every path to the writer; search for additional writer/helper paths outside the current indexed crosswalk (especially the 27 remaining no-writer slots); check alternate monitor roots and indirect/helper routes; and distinguish a fault-trip setter from status maintenance, recovery/clear, reporting, or service-only code. A mask bit is a complete trigger control for a slot only after all writers are accounted for and every relevant write path is shown to be gated by that bit.

**Working interpretation:** for each DTC record `(group, subcode)`, `U8[0x12844+group] & (1<<subcode)` is a static group/subcode selector bit. Its effective polarity is local to each consuming branch: one path may require the bit set to reach a writer, while another (P0605 slots 82–84) branches around its writer when the bit is set. There is no universal rule that clearing a bit suppresses a DTC. Any decision requires checking every writer, alternate monitor root, and non-trip status-maintenance consumer for the specific slot.

**Do not confuse this with M4R A2L `vDTCMASK`.** In the M4R A2L, `vDTCLEV` and `vDTCMASK` are RAM `UBYTE` measurements at `FFFF3C12` and `FFFF3C13`, described as sub-function and DTC status mask “for Read DTC Information.” Those are M4R-only addresses. In the EL19A listing, `FFFF3C12/FFFF3C13` are only present as `.res.b` declarations, with no proven target-side request producer or consumer. Therefore the static ROM group/subcode SupMask is now found, but a separate runtime/caller-supplied status mask equivalent to M4R `vDTCMASK` remains unresolved.

## 3.1 SupMask false leads and distinct objects

Keep these objects distinct:

- **Record byte `record+8`:** values `00/10/20/40/80`; central `sub_71F74` tests bit `0x40`.
- **Descriptor UWORD:** pointed-to per-slot options; multiple routines consume different bits (`0x20/0x40/0x80` and others).
- **Runtime DTC status slot:** three bytes at `FFFFA074 + 3*slot`; consumers test and update bits per slot.
- **Working enumeration counter:** `FFFF2F00+0x413 = FFFF3313`; initialized in `sub_31B88`, incremented/decremented in enumeration paths. It is a count, not a mask.
- **Diagnostic dispatcher selector:** `byte_8469` is a state selector read by `sub_31B88`; its reset-to-zero writes in `sub_33E90` / `sub_33EDA` do not make it a status mask.
- **OBD Mode $01 PID-support masks:** the `0xDFC0` family and related Mode $01 structures describe supported PIDs, not supported DTC statuses.
- **CID-like table:** `0x14664–0x148A3` is 144 × 4 bytes of `UWORD_BE + 00 + FF`; no reader or CID-to-mask interpretation is established. The fixed `00 FF` trailer is not a proven SupMask.

M4R A2L `vDTCMASK` (“DTC Status Mask (for Read DTC Information)”) and `vDTCLEV` are useful vocabulary/roadmap clues only. Their M4R RAM addresses and semantics must not be transplanted into EL19A without a target-side producer/consumer match.

## 4. Request-path boundary

The relevant internal K-line diagnostic path is:

- `sub_3188C` dispatches an internal channel selector from `FFFF8466`.
- Its channel 3 path enters `sub_31B88`.
- `sub_31B88` dispatches `byte_8469` to different routines. Value 1 calls `sub_31DAA`, which the existing diagnostic extractor identifies as an OBD Mode $01 PID handler. Value 3 calls `sub_32678`; value 7 calls `sub_331E8`.
- `sub_32678` and `sub_331E8` use the DTC record, descriptor pointer, and per-slot RAM status objects as described above.

This proves target DTC enumeration/filter behavior, but it does not yet prove an external standardized Read-DTC-Information service or a caller-supplied status-mask byte. `sub_31DAA` must not be relabelled as Read-DTC-Information merely because it sits in the same dispatcher family.

## 5. Next unresolved boundary

The remaining focused task is narrower: trace whether any independent runtime/request status-mask byte is supplied to the DTC status/enumeration machinery. The static group/subcode SupMask at `0x12844` is identified; only the separate M4R-style `vDTCMASK` equivalent remains **unresolved**, not proven absent.

## Provenance

- Pinned target: VERSA f501, FID `8CMCKRN5`, ROM MD5 `46991697c502052752a2cabcb84c9e27`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Pinned annotated listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Reused structures: `CONTROL/WO90353.md`, `CONTROL/WO70095.md`, `INDEX/dtc_198_crosswalk.tsv`, `INDEX/dtc_198_and_writers.tsv`, `EVIDENCE/EL19A_DOMAIN_DISPOSITION/diagnostic_record_layouts_v1.tsv`.


### 3.0.3 P0605 status-reader and trip-writer resolution (2026-12-27)

The P0605 duplicate slots are now separated by role. `sub_9908A` uses `sub_228F0` to consume already-existing status for slots 64, 68, 82, 83 and 84 and packs those Boolean results into `FFFF9CEC+0xBB` / `+0xBD`. `sub_228F0` computes `FFFFA074+3×slot`, reads status byte +1, and returns 1 when bit 7 is clear. This is status aggregation, not evidence that `sub_9908A` is a P0605 monitor.

Three previously unindexed trip writers were found as indirect `jmp @r2` tail-jumps through `sub_71F74`: slot 82 at `0x82D0C` (`r4=0x52`), slot 83 at `0x82DBE` (`r4=0x53`), and slot 84 at `0x8289C` (`r4=0x54`). Each tests its `0x12865` SupMask bit, and in each of these three branches the set bit bypasses the writer. Their runtime qualifiers, marker bytes, difference calculations and raw threshold constants are documented in [the P0605 status-bitmap and trigger trace](EL19A_DTC_P0605_STATUS_BITMAP_AND_TRIGGER_TRACE_2026-12-27.md).

This brings the crosswalk to 11 confirmed gates, 84 same-function candidates, 76 writer-bearing rows with no exact fixed-bit join, and 27 no-writer rows. The P0605 thresholds `0x51E`, `0x64` and `0x38` remain raw; physical input identities, units, dynamic qualifier producers, and recovery/clear behavior are unresolved. No ROM bytes or tune-definition artifacts were changed.
