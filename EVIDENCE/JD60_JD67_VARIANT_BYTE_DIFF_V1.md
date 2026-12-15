# JD60–JD67 MR20DE Application-Variant Cross-ROM Comparison (WO90290)

**Date:** 2026-12-15  
**Work order:** `WO90290`  
**Scope:** Read-only full-image (`524,288`-byte) comparison of `E1JD60D.dat` through `E1JD67D.dat` extracted in-memory from `bins.zip`. Zero modifications to ROMs, A2L, XML, calibration definitions, scanner code, or shared family index.

## 1. Source Container & Decoded Image Identity Verification

All eight DAT files inside `bins.zip` match the exact source container SHA-256 and `524,288`-byte (`0x80000`) decoded SH705520N SHA-256 hashes pinned in `CONTROL/WO90290.md` (decoded via `tools/sh705x_rom_loader.py:load_dat_bytes`):

| Image | Nissan App String (`REPR_1_ECM_J10+2_MR20_Final.csv`) | Factors | Source Bytes | Verified Source SHA-256 | Verified Decoded SHA-256 (`524,288` B) |
|---|---|---|---:|---|---|
| `E1JD60D.dat` | `J10_MR20DE_MT_2WD_VDC_ASCD` | MT / 2WD / VDC | `645,965` | `bbb9408c33a1fea4f1f2378372d6d48b75f67428cf61935ee78a9a6112b26330` | `7af167c5d0aac16e2c0d8714bea51c3d4d481cfa21a095bf2f364a96e4034c5d` |
| `E1JD61D.dat` | `J10_MR20DE_MT_2WD_ASCD` | MT / 2WD / no-VDC | `645,965` | `13207db06d1da8517ec8982306242350f6eb91a1adc5935fc5b265a56b4f4ed9` | `3eb5f83df2dfe93910bddebaefa9a232fe9211b9d6aa387794cd66d8758859fc` |
| `E1JD62D.dat` | `J10_MR20DE_CVT_2WD_VDC_ASCD` | CVT / 2WD / VDC | `645,955` | `0cd818593b88eccd642d89df11d520989a3485b408da88afce82e532274dc9a8` | `4ece77960076f477495d92cde115a2a544546975793a48873cf6af91fc6ed79a` |
| `E1JD63D.dat` | `J10_MR20DE_CVT_2WD_ASCD` | CVT / 2WD / no-VDC | `645,955` | `cda229b55bcd00617b84003a24987102775e7fe48aa0a4df796a135e03c6f832` | `db45f370e69c208480dc1df2c7157b104b01bf881a4a677acf6a83f91938ca61` |
| `E1JD64D.dat` | `J10_MR20DE_MT_4WD_VDC_ASCD` | MT / 4WD / VDC | `645,965` | `b1dc5f549f5a9c9e6a82bc5ca12e34f54fd026a182f6c3e42d651b95ce0268ed` | `2c3254770bf6b5ad22e09abadba06f1c69620f59b23e29e3034eed620100cb29` |
| `E1JD65D.dat` | `J10_MR20DE_MT_4WD_ASCD` | MT / 4WD / no-VDC | `645,965` | `d8bd791eca34fafa5955024b1e84931c5ab927895b513ebdda86d084282f919d` | `eba34eb5ceb1b11934fa7231c46834baf8bb96e7818bc20adde7cf17fd96b19a` |
| `E1JD66D.dat` | `J10_MR20DE_CVT_4WD_VDC_ASCD` | CVT / 4WD / VDC | `645,955` | `002b41882e58c6542732d5528fd7bb6385a809c99ac93d97315a59a0529e3ce0` | `b7d479335843e353dcd0635ddca1fe73b46690b6f2caf27936d9345c228fead0` |
| `E1JD67D.dat` | `J10_MR20DE_CVT_4WD_ASCD` | CVT / 4WD / no-VDC | `645,955` | `63d0f97539267e3b67372c63515170e947b547339892faa5ea7c7e4091aa5c76` | `c25834d673dfa5a946eb9025062ac49cfb6afed6b9c458442a95b88786f6e136` |

## 2. Executive Finding — Complete Executable-Code Identity

Across the full `524,288`-byte (`0x80000`) decoded SH705520N address space:
- **`521,193` bytes (`99.410%`) are 100% bit-identical across all eight images.**
- **Only `3,095` bytes (`0.590%`) differ across the entire cohort**, and **100% of those `3,095` differing bytes lie strictly inside `0x0680C..0x0C22E`** (calibration tables, axes, variant configuration scalars, per-image checksum words at `0x072E4..0x072EF`, and embedded ASCII ID `1JD60D..1JD67D` at `0x098A2..0x098A7`).
- Both surrounding regions are **single-hash bit-identical across all 8 variants**:
  - `0x00000..0x0680C` (`26,636` B — reset/interrupt vectors, `LOADER40`, `4CMCB1PDM1` FID block at `0x03A4C`, all `37` lookup helpers at `0x05A50..0x06150`, and low SH-2 prologue routines through `0x067BA`): `unique_hashes = 1` (SHA-256 `7ff697bd97e2be045ffc8f24425841462a18f7137db21f3df4c0c8d2d3624fc2`).
  - `0x0C22E..0x80000` (`474,578` B — entire main executable SH-2 firmware `0x11EF8..0x7BDE4`, literal pools, jump tables, and `0xFF` padding after `0x7FF88`): `unique_hashes = 1` (SHA-256 `f690f1e194ea3b9a1b379bcb277b1ca2b3246e5485a9a38330248d0c442dbc91`).
- **Implication:** **One image (`E1JD60D.dat`, or any member) serves validly as a common executable code reference** for SH705520N firmware/CFG analysis, while all eight images remain distinct calibration/configuration/checksum variants inside `0x0680C..0x0C22E`.

## 3. Pairwise Byte-Difference Matrix (`524,288` Bytes)

| | JD60 | JD61 | JD62 | JD63 | JD64 | JD65 | JD66 | JD67 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **JD60** (MT/2WD/VDC) | 0 | 18 | 3,076 | 3,083 | 49 | 56 | 3,088 | 3,095 |
| **JD61** (MT/2WD/no) | 18 | 0 | 3,083 | 3,076 | 56 | 49 | 3,095 | 3,088 |
| **JD62** (CVT/2WD/VDC) | 3,076 | 3,083 | 0 | 18 | 3,069 | 3,077 | 22 | 30 |
| **JD63** (CVT/2WD/no) | 3,083 | 3,076 | 18 | 0 | 3,077 | 3,069 | 30 | 22 |
| **JD64** (MT/4WD/VDC) | 49 | 56 | 3,069 | 3,077 | 0 | 18 | 3,058 | 3,066 |
| **JD65** (MT/4WD/no) | 56 | 49 | 3,077 | 3,069 | 18 | 0 | 3,066 | 3,058 |
| **JD66** (CVT/4WD/VDC) | 3,088 | 3,095 | 22 | 30 | 3,058 | 3,066 | 0 | 18 |
| **JD67** (CVT/4WD/no) | 3,095 | 3,088 | 30 | 22 | 3,066 | 3,058 | 18 | 0 |

## 4. Factor Decomposition of the `3,095` Differing Bytes

| Factor / Offset Class | Bytes | % of `0x80000` | Key Addresses & Observations |
|---|---:|---:|---|
| `ALL_8_IDENTICAL` | `521,193` | `99.410%` | `0x00000..0x0680B`, `0x0C22E..0x7FFFF`, and `19,979` B inside `0x0680C..0x0C22E` |
| `PURE_MT_VS_CVT` | `3,039` | `0.580%` | Dominant cohort differentiator (`98.2%` of all diffs): spans `34` calibration tables (`0x08066..0x08366`, `0x0906A..0x0926A`, `0x0B9A4..0x0BBA4`, `1D/2D` curves) + config blocks (`0x084B6..0x0856A`, `0x0926A..0x0946A`, `0x0B9C5..0x0BE24`) |
| `MULTI_FACTOR_MT_CVT+2WD_4WD` | `27` | `0.005%` | `0x06F72..0x06F73`, `0x0710E..0x071B1`, `0x07207`, `0x0AA1A..0x0AA29` (`16` B), `0x0B117..0x0B11D` (`3` B mirror of `0x07139..0x071B1`) |
| `PURE_2WD_VS_4WD` | `11` | `0.002%` | `0x06F6E..0x06F6F` (`0000` vs `04B0`), `0x07205` (`00` vs `64`), `0x07376..0x07379` (`05000000` vs `010534A0`), `0x0A90A..0x0A90D` (`FFFFFFFF` vs `027C027C`) |
| `ALL_8_DISTINCT_OR_PER_IMAGE` | `10` | `0.002%` | `0x06E..` (`1` B), `0x072E4..0x072E7` + `0x072EC..0x072EF` (`8` B per-image checksum words), `0x098A6` (`'0'..'7'` in `1JD6xD`) |
| `PURE_VDC` | `7` | `0.001%` | `0x06A84` (`0x44` vs `0x40`), `0x073AA..0x073AD` (`010848A0` vs `05000000`), `0x0BDA4`/`0x0BDA7` (`12..10` vs `10..00`) |
| `MULTI_FACTOR_VDC+MT_CVT+2WD_4WD` | `1` | `0.000%` | `0x06D77` (`22/00/32/10/62/40/72/50` — encodes all three binary flags in one nibble/byte!) |

Notice the remarkably clean **VDC contrast** (`18` bytes in every `60v61`, `62v63`, `64v65`, `66v67` pair): `7` `PURE_VDC` bytes + `1` `0x06D77` bitfield/config byte + `1` `0x098A6` part-number digit + `8` checksum bytes (`0x072E4..0x072EF`) + `1` config byte (`0x06D74` / `0x06E..`) = `18` bytes!

## 5. Executable Code & Function Boundary Identity (`1,011` Extracted Functions)

Using `sh705x_semantic_context.extract_binary_function_contexts` across all 8 images:
- **Union = Intersection = `1,011` extracted `0x4F22` intervals** across all 8 images (`37` helpers identical, `328` helper call sites / `315` resolved table calls identical).
- **`1,010` of `1,011` functions are 100% bit-identical (`unique_raw_hashes=1`, `unique_shape_hashes=1`) across all eight images.**
- The sole differing interval (`0x06612..0x0976A`, `12,632` B) begins with valid low code `0x06612..0x0680B` (`rts` at `0x0661E, 0x0662A, 0x0671E, 0x06722, 0x067B6, 0x067BA` — **which is 100% bit-identical**) and spills into the calibration data block starting at `0x0680C` only because no second `0x4F22` prologue occurs until `0x0976A`. Thus **zero actual executable instructions differ across `E1JD60D`–`E1JD67D`.**

## 6. Discovered Table Crosswalk (`255` Scanner Tables)

Re-running `tools/sh7058_cross_rom_scanner.py` against all eight verified decoded images yields **identical `255` table addresses** (`328` total calls, `315` resolved calls, `328` unique call PCs), with `147 / 147 / 159 / 159 / 148 / 148 / 160 / 160` tables having `> 2` distinct byte values (explaining the `+12` CVT and `+1` 4WD nontriviality shift matching the `145..158` call-site-association progression in the 2026-11-27 detailed index):
- **`219` tables (`131` nontrivial + `88` flat/low-diversity)** have identical payloads across all 8 images (`218` also have identical axes; `0x08436` has identical root payload across all 8 while its `axis1` `0x0A68E` varies `PURE_MT_VS_CVT`).
- **`34` tables (`29` nontrivial + `5` flat/low-diversity)** vary **`PURE_MT_VS_CVT`** (`0x08066`, `0x08166`, `0x08266`, `0x0906A` + both axes, `0x0B9A4` + both axes, `0x0A9FA` + axis1, and `27` 2D curves).
- **`1` table** varies **`PURE_2WD_VS_4WD`**: `0x0A90A..0x0A91A` (`2D_IMPL uint16 8x1`).
- **`1` table** varies **`MULTI_FACTOR_MT_CVT+2WD_4WD`**: `0x0AA1A..0x0AA2A` (`2D_IMPL uint16 8x1`, flat `0x876C` in MT/2WD vs `0xFFFF` in CVT/4WD).
- **`0` discovered scanner tables** vary by VDC alone (`PURE_VDC` flags sit strictly in non-table configuration/bitfield bytes `0x06A84`, `0x073AA..0x073AD`, `0x0BDA4`, `0x0BDA7`).

## 7. Deliverables & Verification Hashes

- `EVIDENCE/JD60_JD67_VARIANT_BYTE_DIFF_V1.md` (this report)
- `EVIDENCE/JD60_JD67_VARIANT_BYTE_DIFF_V1.tsv` (`1,462` exact contiguous runs covering `0x80000` B; SHA-256 `86a31eef1488d754780d78ba94d9414ffaa528ec70a45f7b2ca1963b4180974c`)
- `EVIDENCE/JD60_JD67_TABLE_VARIANT_CROSSWALK_V1.tsv` (`255` tables; SHA-256 `1f8969e8e4b80aaade218d3a197fb961b69e88906d3380d6b5afbda28caa5c0b`)
- `EVIDENCE/JD60_JD67_FUNCTION_IDENTITY_V1.tsv` (`1,011` extracted functions; SHA-256 `08e3d343e99a7c84d38fa2b24ac0c72aff482f0dc7abae2cbcec7739a9439130`)

## 8. Boundaries & Limitations

- No physical names, units, scalings, or tune claims are asserted from byte/factor covariance alone (`PURE_MT_VS_CVT`, `PURE_2WD_VS_4WD`, `PURE_VDC` report observed covariance only).
- No transfer of MR20DE (`SH705520N` / `4CMCB1PDM1`) semantics into `EL19A` (`MR18DE` / `SH705822N`).
- `JD68` variants remain strictly excluded from this cohort (`WO90291`).
