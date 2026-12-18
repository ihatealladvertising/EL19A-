# WO90332 — 0x100BE / 0x12A0E against M4R key-off throttle-closure and ISC-opening-area hypotheses

**Date:** 2026-12-18  
**Work order:** WO90332 — BOUNDED COMPLETE (RECORD_ONLY)  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH705822N / SH7058, big-endian, 1 MiB  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` (`out/wo90063/el19a.lst`)

**Result in one line:** `0x100BE` and `0x12A0E` are two placements of the same 16 × UWORD payload, read by two different routines with the same AN27 ECT query byte. The M4R-712 `Ctp_tco_clos_it_t` declaration has the best shape and axis-type fit (r = 0.99641, coolant-temperature axis), but functional identity (key-off throttle-closure delay) is **not proven**. Competing `Ctp_l_eng_map_tco` and CF48D ISC-opening-area leads are shape-only. No EL19A name, unit or scale is promoted.

## 1. Inputs used

| Role | Path | SHA-256 / anchor |
|---|---|---|
| Target ROM | `VERSA f501.bin` | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` |
| Target listing | `out/wo90063/el19a.lst` | `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` |
| M4R-746 A2L | `EVIDENCE/renault new/m4r/RD9A0200_INV.A2L` | `bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d` |
| M4R-746 HEX | `EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.hex` | `b6b4b7964e655a3ec9267e4a0eceb0da1c657cfddc0d8c9ba0451e5d1ad8a9b5` |
| M4R-746 S19 | `EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.S19` | same memory map at `0xA0020000..0xA003E3FF` |
| M4R-712 A2L | `EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L` | `46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c` |
| M4R-712 HEX | `EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_2.hex` | `fcdf6500274f610e11f67671118f51d82fb319cff7c9f02e1bcefdf211cf32d9` |
| CF48D ROM | `EVIDENCE/CF48D.bin` | `fceae3e61f6517b1eb287c4938984498bfa5164688c3985d98baeeaaf52b04f1` |
| CF48D XML | `EVIDENCE/CF48D.xml` | repo anchor |
| CF49A XML | `EVIDENCE/CF49A.xml`, `EVIDENCE/CF49A-1.xml` | repo anchors; CF49A ROM data not present |

Reused target evidence: `EVIDENCE/EL19A_WO90228_43_ROOT_RECONCILIATION_V30.md` / `.tsv`, `EVIDENCE/EL19A_WO90191_TRACE_V1.md` and `EVIDENCE/EL19A_WO90135_TRACE_V1.md`. Target bytes and cited PCs were spot-verified in the pinned listing. No full re-trace was done.

Blue-sky generated sidecars named in the WO (`EL19A_research.exploratory.xml`, `EL19A_research.exploratory.hypotheses.json`) are **not present in the repository**. The similarity values from the WO text are navigation anchors only. Correlation values below were recomputed from the pinned target ROM and pinned M4R HEX / CF48D BIN files.

M4R and CF48D are external semantic references only. Every donor row has `is_target_proof=false` and `semantic_equivalence_asserted=false`.

## 2. Target contract (reused from WO90228 V30 / WO90191 / WO90135, spot-verified)

### 2.1 Alias pair

- `0x100BE`: extent `0x100BE–0x100DD`, 32 bytes, 16 × big-endian UWORD. Bytes: `03 CD 03 8A 03 44 02 D1 02 5A 02 13 01 F7 01 F7 01 F7 01 F7 01 F7 01 F7 01 F7 01 F7 01 F7 01 F7`. Values: `973, 906, 836, 721, 602, 531, 503, 503, 503, 503, 503, 503, 503, 503, 503, 503`.
- `0x12A0E`: extent `0x12A0E–0x12A2D`, 32 bytes. **Byte-for-byte identical** to `0x100BE` (same SHA-256 `70593a6435f190b1a568bc2e3a30633c8f14c39621886bda4142090e42e682cd`, same values).
- The two placements are **aliases of one payload**, not two independent calibrations or two independent donor votes.

### 2.2 First reader — `0x100BE`

- Caller: `loc_4122C` (function entry `0x4122C`); table base R4 loaded at `0x41236`; helper `sub_22E7C` called at `0x41240`.
- Query source and transform: `r6 = word_41294 = FFFF84B4` (`0x41234`); `mov.b @(4,r6), r0` (`0x41238`) reads `U8[FFFF84B8]` (AN27 ECT byte); `extu.b` (`0x4123C`); `shll8` (`0x4123E`) → query = `U8[FFFF84B8] << 8`.
- Query width / axis: 16-bit unsigned query in `0x0000..0xFF00`. Helper `sub_22E7C` (`0x22E7C`): `extu.w r5`; if `query >= 0xF000` it returns entry 15 (`mov.w @(0x1E,r4), r0`); else it jumps to `loc_234EC`, shifts the query right 4 times to form the table index and keeps the low nibble as fraction, reads two adjacent 16-bit entries and interpolates through `sub_231C8`. This is an **implicit uniform 16-point UWORD axis**, index = top nibble of the ECT byte (`index = query >> 12`), step `0x1000` in query (0..0xF000 grid). No physical unit is proven for the axis; the query byte is the AN27 ECT snapshot byte `U8[FFFF84B8]`.
- Result / first consumer: result stored at `FFFF1878` (`0x41248`, `FFFF1860+0x18`), immediately read at `0x4125E`, summed with the `0x100DE` lookup result (`U8[FFFF85A9] << 8` at `0x41254`, `FFFF85A9` = 25 RPM/LSB byte), capped at `0xFFFF`, stored at `FFFF109C` (`0x41270`), then compared with `FFFF10CA` (`0x41272`–`0x4127C`) and `min` stored at `FFFF10CC` (`0x41280`). WO90191 also records a consumer of `FFFF10CC` at `0x68916` feeding `FFFF1630`/`FFFF1632`.

### 2.3 Second reader — `0x12A0E`

- Caller: `loc_68074` (function entry `0x68074`); table base R4 loaded at `0x68080`; helper `sub_23128` called at `0x6808C`.
- Query source and transform: `r6 = word_680E0 = FFFF84B4` (`0x6807E`); `mov.b @(4,r6), r0` (`0x68082`) reads `U8[FFFF84B8]` (same AN27 ECT byte); `extu.b` (`0x68086`); `shll8` (`0x6808A`) → query = `U8[FFFF84B8] << 8`.
- Helper `sub_23128` (`0x23128`) has the same gate (`extu.w`, `cmp/hs 0xF000`, last-entry return) and jumps to `loc_236A4`, which shifts 12 bits for the index and keeps the low nibble as fraction, then interpolates two adjacent 16-bit entries through `sub_231C8`. Same **implicit uniform 16-point UWORD axis** on the same ECT byte.
- Result / first consumer: result stored at `FFFF1726` (`0x68096`, GBR=`FFFF1054`, offset `0x6D2`), then immediately read at `0x680AE`; a second lookup `0x12A2E` (query `U8[FFFF85A9] << 8`, all-zero payload → result `FFFF1728 = 0`) is summed with it, capped at `0xFFFF`, stored at `FFFF172A` (`0x680C4`), clamped with `FFFF10CA` (`GBR+0x76`) at `0x680C6`–`0x680CE`, and stored at `FFFF1736` (`0x680D2`).

### 2.4 What is common and what differs

Common: identical payload bytes; same helper family (16-point implicit UWORD interpolation through `sub_231C8`); same `U8[FFFF84B8] << 8` ECT query; same `0xFFFF` sum cap; same comparison/clamp against `U16[FFFF10CA]`.

Different: separate callers and call PCs (`0x41240` vs `0x6808C`); separate partner sums (`0x100DE` RPM-byte table vs `0x12A2E` zero table); separate intermediate/final RAM (`FFFF1878`/`FFFF109C`/`FFFF10CC` vs `FFFF1726`/`FFFF172A`/`FFFF1736`). The two consumer paths are **not merged**.

## 3. M4R and CF declarations verified

### 3.1 `Ctp_tco_clos_it_t`

| Field | M4R-746 (RD9A0200_INV.A2L) | M4R-712 (RD96C000_INV.A2L) |
|---|---|---|
| Symbol | `CHARACTERISTIC Ctp_tco_clos_it_t` at `0xA0024FCC` | `CHARACTERISTIC Ctp_tco_clos_it_t` at `0xA00247C8` |
| Text | "Table of duration of the throttle closure temporization at the key off." | same |
| Type / record | CURVE, `_REC_A1CUR_20_u2_u2` (`FNC_VALUES 1 UWORD COLUMN_DIR DIRECT`), 16 UWORD, DP_BLOB size 32 | same |
| COMPU | `_CNV_A_R_LINEAR_____32_CM`, RAT_FUNC, unit `s`, COEFFS `0 100. 0. 0 0 1`, declared 0..655.35 | `_CNV_A_R_LINEAR_____34_CM`, RAT_FUNC, unit `s`, COEFFS `0 100. 0. 0 0 1`, declared 0..655.35 |
| Axis | COM_AXIS `Vxx_tco`, 16 points, -40..200, `AXIS_PTS_REF Ctb_tco`, axis COMPU `_CNV_A_R_LINEAR_____110_CM` (unit °C, COEFFS `0 10. 400. 0 0 1`) | COM_AXIS `Vxx_tco`, 16 points, -40..200, `AXIS_PTS_REF Ctb_tco`, axis COMPU `_CNV_A_R_LINEAR_____54_CM` (unit °C, COEFFS `0 10. 400. 0 0 1`) |
| Axis points `Ctb_tco` | `0xA002D4AC`, 16 UWORD, raw bytes `10 00 64 00 C8 00 2C 01 90 01 F4 01 58 02 BC 02 20 03 84 03 E8 03 4C 04 B0 04 14 05 78 05 DC 05 40 06` (count 16 then 100..1600), declared "16 engine coolant temperature breakpoints" | `0xA002DFF8`, identical raw bytes |
| Input measurement | `MEASUREMENT Vxx_tco` "Engine coolant temperature", UWORD, ECU_ADDRESS `0xD0004308`, same °C conversion | `MEASUREMENT Vxx_tco` "Engine coolant temperature", UWORD, ECU_ADDRESS `0xD00033E0`, same °C conversion |
| Function relation | `FUNCTION AsMafCtl > AsMafCtl_Itsptxx` DEF_CHARACTERISTIC includes `Ctp_tco_clos_it_t` (also listed under `AsMafCtl`); companion measurements `Vbx_clos_it_dly_stop` / `Vbx_clos_it_stop` exist in same A2L | same membership in `AsMafCtl > AsMafCtl_Itsptxx`; companion measurements exist |
| Stored payload | Declared address `0xA0024FCC` is **all zero bytes** in the pinned HEX and S19 (32 × `00`) | `55 00 50 00 4B 00 46 00 41 00 3C 00 3C 00 3C 00 3C 00 3C 00 3C 00 3C 00 3C 00 3C 00 3C 00 3C 00`; big-endian values `21760, 20480, 19200, 17920, 16640, 15360 ×11` |

### 3.2 `Ctp_l_eng_map_tco`

| Field | M4R-746 | M4R-712 |
|---|---|---|
| Symbol | `CHARACTERISTIC Ctp_l_eng_map_tco` at `0xA00352CC` | `CHARACTERISTIC Ctp_l_eng_map_tco` at `0xA002B8F4` |
| Text | "Minimum maniflod pressure in function of the coolant temperature" | same |
| Type / record | CURVE, `_REC_A1CUR_20_u2_u2`, 16 UWORD | same |
| COMPU | `_CNV_A_R_LINEAR_____115_CM`, unit `hPa`, COEFFS `0 1. 0. 0 0 1`, declared 0..20000 | `_CNV_A_R_LINEAR_____57_CM`, unit `hPa`, COEFFS `0 1. 0. 0 0 1`, declared 0..20000 |
| Axis | COM_AXIS `Vxx_tco`, 16 points, -40..200, `AXIS_PTS_REF Ctb_tco`, `_CNV_A_R_LINEAR_____110_CM` | COM_AXIS `Vxx_tco`, 16 points, -40..200, `AXIS_PTS_REF Ctb_tco`, `_CNV_A_R_LINEAR_____54_CM` |
| Function relation | `FUNCTION TqLimMnt_Engtqxx` DEF_CHARACTERISTIC includes `Ctp_l_eng_map_tco`; OUT_MEASUREMENT includes `Vxx_l_eng_map` | same membership in `TqLimMnt_Engtqxx` |
| Stored payload | `DC 00 D7 00 D2 00 CD 00 C8 00 C3 00 BE 00 B9 00 B9 00 B9 00 B9 00 B9 00 B9 00 B9 00 B9 00 BE 00`; big-endian values `56320, 55040, 53760, 52480, 51200, 49920, 48640, 47360 ×8, 48640` | `FA 00 F0 00 E6 00 DC 00 C8 00 B4 00 B4 00 B4 00 B4 00 B4 00 B4 00 B4 00 B4 00 B4 00 B4 00 BE 00`; big-endian values `64000, 61440, 58880, 56320, 51200, 46080 ×10, 48640` |

### 3.3 CF48D / CF49A ISC-opening-area declarations

- `EVIDENCE/CF48D.xml` (Nissan 350Z, SH7058, Pytrex v1.0) declares name and address only: `ISC Opening Area Upper Limit Table` → `0xC9C0`; `ISC Opening Area Upper Limit Table (RPM Compensation)` → `0xC9E0`; `ISC Opening Area Upper Limit Table 2` → `0xDEC2`; `ISC Opening Area Upper Limit Table 2 (RPM Compensation)` → `0xDEE2`. The XML rows have **no axis, scaling, conversion, dimensions or function relation**.
- CF48D.bin at `0xC9C0` (and identical at `0xDEC2`): `04 E8 04 99 04 46 03 C9 03 47 03 2C 03 2C 03 2C 03 2C 03 2C 03 2C 03 2C 03 2C 03 2C 03 2C 03 2C`; big-endian UWORD values `1256, 1177, 1094, 969, 839, 812 ×11`.
- `EVIDENCE/CF49A.xml` / `CF49A-1.xml` declare `ISC Opening Area Upper Limit Table` → `0xC98C` and `(RPM Compensation)` → `0xC9AC`, again name/address only. No CF49A ROM data is present in the repository.
- No `CF40D` package or XML is present in the repository (`NOT_FOUND`).

## 4. Comparison and adjudication

Recomputed Pearson values against the target UWORD sequence `973, 906, 836, 721, 602, 531, 503 ×10` (identical for both target placements):

| Donor vector | Variant | Pearson r | WO anchor |
|---|---|---|---|
| `Ctp_tco_clos_it_t` | M4R-712 | 0.9964125 | ~0.996408 |
| `Ctp_tco_clos_it_t` | M4R-746 | NOT_COMPUTABLE (stored payload all zero) | ~0.996408 |
| `Ctp_l_eng_map_tco` | M4R-712 | 0.9902134 | ~0.990271 |
| `Ctp_l_eng_map_tco` | M4R-746 | 0.9705802 | — |
| CF48D `ISC Opening Area Upper Limit Table` @`0xC9C0` (BE UWORD) | CF48D | 0.9911640 | ~0.991249 |

The WO anchors match the pinned data closely. All values are **shape-only** correlations of 16-point vectors.

### 4.1 `Ctp_tco_clos_it_t`

- Shape: high correlation for M4R-712 (0.99641). The target payload is `16 × UWORD`, descending then flat at `503` from index 6; M4R-712 is descending then flat at `15360` from index 5. M4R-746 stored payload is zero at the declared address in both pinned HEX and S19, so no shape comparison is possible for M4R-746. The two M4R variants are not independent votes.
- Axis type: M4R declares axis `Vxx_tco` (engine coolant temperature, 16 breakpoints `Ctb_tco`), and the target query is the AN27 ECT byte `U8[FFFF84B8] << 8`. This is a qualitative **axis-type agreement** (temperature-indexed curve). The axis grids differ: target uses an implicit uniform 16-point grid (`index = query >> 12`), donor uses explicit `Ctb_tco` breakpoints. The target does not prove the `U8[FFFF84B8]` scaling matches `Ctb_tco`.
- Function: donor text says "duration of the throttle closure temporization at the key off" (unit `s`, declared range 0..655.35), in `AsMafCtl_Itsptxx`, with companion state bits `Vbx_clos_it_dly_stop` / `Vbx_clos_it_stop`. Target has no proven key-off gate on either reader path; both readers run inside normal routines that also sum with RPM-keyed tables and clamp against `FFFF10CA`. Target output unit/time scale is not established.
- Disposition: **SUPPORTED AS A LEAD** for M4R-712 (axis-type + shape fit; functional identity **UNRESOLVED**). **UNRESOLVED** for M4R-746 (declaration verified; declared payload is zero in pinned files; shape not verifiable). Not proof of key-off timer semantics.

### 4.2 `Ctp_l_eng_map_tco`

- Shape: r = 0.99021 (M4R-712), 0.97058 (M4R-746). Both end with a rise at index 15, which the target payload does not have. The M4R-746 payload differs from M4R-712; variants are related, not independent.
- Axis type: also coolant-temperature `Vxx_tco` / `Ctb_tco`, so axis-type agreement is equal to `Ctp_tco_clos_it_t`. Declaration text is "Minimum maniflod pressure in function of the coolant temperature", unit `hPa`, function `TqLimMnt_Engtqxx`. Target has no pressure-domain evidence on either result path.
- Disposition: **WEAKENED** (shape + axis-type lead only; lower shape fit, no pressure evidence, payload shape mismatch at final point).

### 4.3 CF48D / CF49A `ISC Opening Area Upper Limit Table`

- Shape: CF48D payload r = 0.99116. XML provides name and address only; no axis, unit, scale or function relation. CF48D is a different Nissan platform (350Z) and is not an EL19A implementation donor. CF40D is not in the repository. CF49A declares the same table name at `0xC98C` but no payload data is available.
- Structural remark: target `0x100BE` is summed with `0x100DE` (RPM-byte table) and target `0x12A0E` with the all-zero `0x12A2E`, then both are clamped against `FFFF10CA`. This does not establish ISC opening area or RPM compensation, and the CF48D RPM-compensation table `0xC9E0` has a different shape (r = -0.415).
- Disposition: **WEAKENED** for CF48D (shape-only, name-only XML, different platform); **UNRESOLVED** for CF49A (declaration only, no payload data); **NOT_FOUND** for CF40D.

### 4.4 Functional identity test (key-off delay vs ISC opening limit vs neither)

| Target path | Key-off throttle-closure delay | ISC opening-area upper limit | Neither / unresolved |
|---|---|---|---|
| `0x100BE` → `FFFF1878`/`FFFF109C`/`FFFF10CC` | Compatible in axis type and shape; **no key-off gate or timer evidence** in the reader | Compatible in shape only; summed with `0x100DE` RPM table; no area/throttle evidence | **UNRESOLVED** |
| `0x12A0E` → `FFFF1726`/`FFFF172A`/`FFFF1736` | Compatible in axis type and shape; **no key-off gate or timer evidence** in the reader | Compatible in shape only; summed with zero `0x12A2E`; no area/throttle evidence | **UNRESOLVED** |

The same payload cannot be assigned to two different physical roles, and neither consumer path proves a role. Both results are clamped by the same `FFFF10CA` stage; that common clamp is not physical identity evidence.

## 5. Bounded limits

- Blue-sky sidecar files named in the WO were not present; only the WO anchor values were available.
- `U8[FFFF84B8]` is treated as the AN27 ECT snapshot byte per V30/WO90191; its producer scaling and the physical unit of the uniform 16-point grid are not re-derived here.
- `U16[FFFF10CA]` producer and downstream consumers of `FFFF10CC`, `FFFF1736`, `FFFF1630`/`FFFF1632` stay outside this bounded task beyond the cited anchors.
- M4R-746 stored payload at `Ctp_tco_clos_it_t` declared address is zero in pinned HEX and S19; the reason is not determined.
- No target XML, calibration object, unit, scale, ROM, LST or A2L was changed or promoted.

## 6. Outputs

- `EVIDENCE/EL19A_BLUE_SKY_WO90332_100BE_12A0E_THROTTLE_TIMER_ADJUDICATION_V1.md` (this file)
- `EVIDENCE/EL19A_BLUE_SKY_WO90332_100BE_12A0E_THROTTLE_TIMER_ADJUDICATION_V1.tsv`
