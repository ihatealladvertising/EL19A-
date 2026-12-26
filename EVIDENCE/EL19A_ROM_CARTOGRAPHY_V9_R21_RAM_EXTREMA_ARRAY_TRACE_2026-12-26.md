# EL19A f501 ROM cartography — R21 RAM-extrema pointer-array trace (V9)

Disposition: RECORD_ONLY / focused R21 follow-through, 2026-12-26. This pass resolves the field types, pointer membership, termination rules, comparison direction and RAM accumulator destinations for the three arrays previously grouped at 0x150A0, 0x150E0 and 0x15120. It also finds the companion 0x15060 list in the final 64 bytes of R20, which is part of the same routine and logical structure.

Target: VERSA f501.bin, 1,048,576 bytes, FID 8CMCKRN5, SH7058 / SH705822N.
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.
ROM MD5: 46991697c502052752a2cabcb84c9e27.
Pinned listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst.
Listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## 1. Main result

loc_815B0 is not one homogeneous pointer/threshold structure. It walks four 16-slot pointer lists, with an early zero terminator where present, dereferences the selected RAM addresses at byte or word width, compares each sample with a corresponding accumulator in the FFFFA378 RAM structure, and conditionally replaces that accumulator.

The four lists are paired extrema samplers:

| ROM list | Active entries | Sample type | Stored accumulator | Update condition |
|---|---:|---|---|---|
| 0x15060 | 3, then zero terminator | UBYTE | FFFFA6AA–FFFFA6AC | replace when sample is greater (maximum) |
| 0x150A0 | 16 | UBYTE | FFFFA69A–FFFFA6A9 | replace when sample is smaller (minimum) |
| 0x150E0 | 16 | UWORD_BE | FFFFA6DA–FFFFA6F9 | replace when sample is greater (maximum) |
| 0x15120 | 9, then zero terminator | UWORD_BE | FFFFA6BA–FFFFA6CB | replace when sample is smaller (minimum) |

Thus the original R21 trio is now resolved:
- 0x150A0: 16 UBYTE pointer entries, minimum accumulator.
- 0x150E0: 16 UWORD pointer entries, maximum accumulator.
- 0x15120: 9 active UWORD pointer entries, minimum accumulator; remaining seven slots are zero.
The 0x15060 byte-maximum list is physically in R20, immediately before the R21 boundary at 0x150A0, but is called by the same routine and belongs to the same logical min/max structure.

## 2. Reader loop and pointer validation

At 0x815BC–0x815C6 the routine initializes:
- r4 = 0 (entry index);
- r9 = 0x10 (16-entry maximum);
- r12 = 0xFFFF0000 (lower accepted RAM address);
- r10 = 0xFFFFBFFF (upper accepted RAM address);
- r11 is loaded per list with the accumulator offset.

Each loop scales the index by four and loads one BE32 pointer from the ROM list. It accepts a pointer only when it lies within the inclusive interval FFFF0000–FFFFBFFF. A nonzero out-of-range pointer is skipped and iteration continues. A zero pointer terminates that list early. The loop otherwise stops after index 15.

The word-pointer paths at 0x8163C and 0x8167C clear bit 0 with AND 0xFFFFFFFE before validating and dereferencing. Every encoded address in the two word lists is already even, so the mask changes none of the current table values; do not infer an active low-bit tag from this code alone.

All active encoded pointer values in the four lists are inside the accepted RAM interval.

## 3. Exact ROM list contents

### 3.1 R20 companion list at 0x15060 — UBYTE maximum, 3 active entries

This list lies inside the large dword_14DF0 data run rather than having its own standalone label. The pinned ROM/listing bytes at offset 0x15060 decode as:

| Index | Pointer |
|---:|---|
| 0 | FFFF324D |
| 1 | FFFFA583 |
| 2 | FFFF9944 |
| 3–15 | 00000000 |

The first zero at index 3 terminates the loop. Each sampled byte is compared against FFFFA378+0x932+index; a larger sample replaces the accumulator. The three active accumulator bytes are FFFFA6AA, FFFFA6AB and FFFFA6AC.

### 3.2 R21 list at 0x150A0 — UBYTE minimum, all 16 entries active

| Index | Pointer | Index | Pointer |
|---:|---|---:|---|
| 0 | FFFF1FA7 | 8 | FFFF2038 |
| 1 | FFFF207B | 9 | FFFF3A2A |
| 2 | FFFF9944 | 10 | FFFF3A1D |
| 3 | FFFF39C8 | 11 | FFFF3A0B |
| 4 | FFFF39CD | 12 | FFFF3927 |
| 5 | FFFF39F4 | 13 | FFFF3A09 |
| 6 | FFFF39B6 | 14 | FFFF39A7 |
| 7 | FFFF3A0C | 15 | FFFF2BDD |

The list has 16 nonzero entries. For each index i, it reads U8[pointer[i]], compares it with U8[FFFFA378+0x922+i], and writes the sample only when sample < stored value. The accumulator vector is FFFFA69A–FFFFA6A9.

### 3.3 R21 list at 0x150E0 — UWORD maximum, all 16 entries active

| Index | Pointer | Index | Pointer |
|---:|---|---:|---|
| 0 | FFFFB2E2 | 8 | FFFF2410 |
| 1 | FFFFB2E4 | 9 | FFFF2414 |
| 2 | FFFFB344 | 10 | FFFF241E |
| 3 | FFFFB346 | 11 | FFFF2424 |
| 4 | FFFF2A00 | 12 | FFFF2438 |
| 5 | FFFF2A02 | 13 | FFFF2422 |
| 6 | FFFF2B40 | 14 | FFFF2426 |
| 7 | FFFF2B42 | 15 | FFFFB2B4 |

For each index i, the routine reads U16_BE[pointer[i]], compares it with U16_BE[FFFFA378+0x962+2*i], and writes the sample only when sample > stored value. The accumulator vector is FFFFA6DA–FFFFA6F9.

### 3.4 R21 list at 0x15120 — UWORD minimum, 9 active entries

| Index | Pointer |
|---:|---|
| 0 | FFFFB2E2 |
| 1 | FFFFB2E4 |
| 2 | FFFFB344 |
| 3 | FFFFB346 |
| 4 | FFFF3B5C |
| 5 | FFFF3B40 |
| 6 | FFFF3B3A |
| 7 | FFFF3B30 |
| 8 | FFFF20E2 |
| 9–15 | 00000000 |

The zero at index 9 terminates the loop; seven trailing zero slots are not active samples. For each active index i, the routine reads U16_BE[pointer[i]], compares it with U16_BE[FFFFA378+0x942+2*i], and writes the sample only when sample < stored value. The nine active accumulator words occupy FFFFA6BA–FFFFA6CB.

The first four UWORD pointers in this minimum list duplicate the first four pointers in the maximum list at 0x150E0. They therefore participate in both a minimum and maximum accumulator path, but the reset interval and downstream consumers of those extrema remain unproven.

## 4. Comparison direction — instruction evidence

The update directions follow the actual SH-2 branches, not names inferred from table shapes:

- 0x815E4–0x815EE: UBYTE list at 0x15060 uses CMP/HI with sample as Rn and branches to the write only when sample > accumulator.
- 0x8161E–0x81628: UBYTE list at 0x150A0 uses CMP/HS and skips the write when sample >= accumulator; it therefore writes only when sample < accumulator.
- 0x8165E–0x8166A: UWORD list at 0x150E0 uses CMP/HI and writes only when sample > accumulator.
- 0x8169E–0x816AA: UWORD list at 0x15120 uses CMP/HS and writes only when sample < accumulator.

The accumulator locations are calculated from the FFFFA378 base plus one of four literal offsets:
- +0x922 for the 16-byte minimum vector;
- +0x932 for the 3-byte maximum vector;
- +0x942 for the UWORD minimum vector;
- +0x962 for the UWORD maximum vector.

This is a per-entry running low/high envelope update. It is not a set of fixed ROM calibration thresholds: the compared values are stored in RAM and conditionally overwritten by sampled RAM values.

## 5. Initialization and physical semantics caveats

loc_815B0 reads the existing accumulator values and conditionally updates them. It does not initialize or clear the four accumulator vectors. The upstream initialization/reset path and lifetime of these min/max values are not established by this pass. Therefore the routine mechanics are HIGH confidence, but claims about the observation window, reset cadence, diagnostic/report consumer, sensor/actuator identity, engineering units or physical subsystem remain unresolved.

The pointer targets are runtime RAM locations. Most do not have useful direct fixed-address xrefs because they are dereferenced through the ROM pointer lists. A few have independent code references, but this does not justify assigning a shared sensor/actuator meaning to all entries.

The code address 0x815B0 also appears as one member of a ROM function-pointer list at 0x219C0. This establishes a static table reference only; the table's full dispatch semantics and execution cadence are not assigned here.

## 6. Logical and physical cartography update

The complete ROM pointer-list envelope for this routine is [0x15060,0x15160), 0x100 bytes, and crosses the physical R20/R21 boundary:
- R20 [0x144B0,0x150A0): contains the 3-entry UBYTE-maximum list at 0x15060–0x150A0.
- R21 [0x150A0,0x154E0): contains the 16-entry UBYTE-minimum list, 16-entry UWORD-maximum list and 9-entry UWORD-minimum list.
- The previous residual interval [0x15160,0x154D0) is unchanged and remains separate.
- R21 tail curves at 0x154D0 and 0x154D8 are unaffected.
- No physical region boundary, functional-zone boundary or R21 tail object changed.

Logical overlay L22 is expanded from [0x150A0,0x15160) to [0x15060,0x15160) and now includes the complete four-list logical object. The physical region table records the cross-region R20/R21 membership.

## 7. Evidence anchors and stop boundary

Pinned listing windows:
- 0x815B0–0x815FC — UBYTE maximum list at 0x15060, pointer range gate, output offset 0x932 and null termination.
- 0x815FC–0x81636 — UBYTE minimum list at 0x150A0, offset 0x922 and full 16-entry traversal.
- 0x81636–0x81678 — UWORD maximum list at 0x150E0, pointer alignment mask, offset 0x962 and full 16-entry traversal.
- 0x81678–0x816B8 — UWORD minimum list at 0x15120, offset 0x942 and nine-entry null termination.
- 0x15060–0x1515F — ROM pointer-list payloads, including 0x15060 decoded from the dword_14DF0 data run.
- 0x219C0 — static function-pointer table entry referencing 0x815B0.
- FFFFA69A–FFFFA6F9 — RAM address map confirms the four output accumulator areas are RAM, not ROM calibration objects.

Prior evidence reused:
- EVIDENCE/EL19A_ROM_CARTOGRAPHY_V4_R20_R22_2026-12-26.md.
- EVIDENCE/EL19A_RUNTIME_DATA_BLOCK_16678_INVESTIGATION_2026-12-24.md.
- EVIDENCE/EL19A_ROM_CARTOGRAPHY_V4_LOGICAL_OVERLAYS.tsv.
- EVIDENCE/EL19A_ROM_CARTOGRAPHY_V4_REGIONS.tsv.

Stop boundary:
- Resolved all three R21 table field schemas, active entry counts, target addresses, sample widths, comparison directions and RAM accumulator offsets.
- Added the physically adjacent R20 companion list because the same routine reads it.
- Did not identify what physical measurements the RAM bytes/words represent, how/when accumulator RAM is initialized/reset, or the complete consumers of the recorded extrema.
- Did not alter the residual interval [0x15160,0x154D0) or either R21 tail curve.

Disposition: RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration scaling, workbook, scanner/tool source or work-order lifecycle changed.
