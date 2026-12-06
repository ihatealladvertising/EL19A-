# UNM_165 — 16-point axis read by sub_2360C for the 0x121C4 / 0x123C4 map pair

Date: 2026-12-05  
Target: EL19A / 8CMCKRN5 / SH7058  
Target ROM: `VERSA f501.bin` (GitHub blob SHA `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267`)  
Source listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
Pinned LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
Source WO: WO90043.

## 1. Exact target axis

UNM_165 spans `0x128DE–0x128FD`, 16 UWORD_BE entries:

`0000, 0049, 005C, 0076, 00A8, 00D2, 010D, 013E, 0195, 01D9, 021B, 025A, 028C, 02FC, 02FC, 02FC`.

The 16 words are byte-for-byte identical to the target array at `0x0F6F2`. This establishes an exact target-side duplicate, not shared physical semantics. The sequence is nondecreasing, with a three-entry plateau at the top value `0x02FC`.

## 2. Actual reader and axis-search contract

The literal load at `0x67DBE` supplies pointer `0x128DE); it is not the data-read PC. `loc_67D94` calls `sub_230B0` at `0x67DCA` and `0x67DE8` for map surfaces `0x121C4` and `0x123C4). It passes `0x128DE` as the first axis pointer and `0x12E18` as the second.

`sub_230B0` invokes `sub_2360C` with maximum byte offset `0x1E`, proving 16 UWORD entries. The actual dynamic axis reads occur at:
- `0x2360E`: `U16[base + R4]` (initially the last word at offset `0x1E`).
- `0x23624`: lower/bracketing word after the selected offset is added to the base.
- `0x23626`: adjacent upper/bracketing word.

The helper walks backward in two-byte steps until it finds the query bracket. An exact match returns the current offset without interpolation. Thus query `0x02FC` matches the final entry directly; a query below `0x02FC` and above `0x028C` brackets the `0x028C/0x02FC` transition, skipping the repeated plateau entries. The zero-width division helper `sub_23798` is therefore not invoked for the exact top match.

## 3. Query and first RAM consumers

For both map lookups, the first-axis query is `U16[FFFF1026]`; the second-axis query is `U16[FFFF84FE]`. WO65085 / REC-000071 adds one target-side producer path: `sub_6F8EC` stores a UWORD at `FFFF1000+0x26 = FFFF1026` at `0x6FA6C`, after the bounded lookup/weight calculation. This is one traced producer path, not a unique-writer census; physical units remain unresolved.

The map `0x121C4` result is stored at `U16[FFFF1732]` by `0x67DD6`. The map `0x123C4` result is stored at `U16[FFFF1734]` by `0x67DF0`. The routine then blends these two results using `U16[FFFF158C]` and stores the blended output at `U16[FFFF1028]` by `0x67E16`.

## 4. Disposition

**Established:** exact 16-word target axis; exact duplicate at `0x0F6F2`; 16-entry geometry; actual dynamic read PCs; two map callsites and axis orientation; query RAM inputs; first map-result and blended RAM sinks; top-plateau lookup behavior.

**Established producer path:** `sub_6F8EC@0x6FA6C` writes a UWORD to `FFFF1026` (WO65085 / REC-000071). This does not establish a unique writer. **Unresolved:** physical units/meaning of the query and axis; external consumers of `FFFF1732`, `FFFF1734`, and `FFFF1028`.

Keep UNM_165 as a raw axis with high-confidence geometry and reader attribution. No XML change. The FFFF1026 producer path is recorded in REC-000071; continue with remaining caller-backed candidates and do not assign an RPM/airflow/temperature label from shape alone.
