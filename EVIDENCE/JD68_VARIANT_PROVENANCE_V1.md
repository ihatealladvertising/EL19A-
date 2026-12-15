# JD68 Variant Provenance Report (`WO90291`)

## Executive Conclusion

Both reported `JD68` programming images (`23710JD68D.dat` and `23710JD68E.dat`) are **Bosch `EDC16+ / EDC16CP33` (`MPC561/RevD`, 32-bit Big-Endian PowerPC)** flash containers—not Hitachi/Renesas `SH705520N` (`512` KiB `4CMCB1PDM1`) images—and are **strictly excluded from the `JD60`–`JD67` `MR20DE` cohort (`WO90290`)**.

They share only the Nissan `JD68` identifier stem with `E1JD60D`–`E1JD67D`. Their `64`-byte KWP payload blocks (`0x040000..0x1FE000`) are **unencrypted PowerPC machine code and calibration data**, and the legacy 2026-11-27 mass-scan SHA-256 values (`af96d3fe...` and `42586f10...`) are exact artifacts of passing those unencrypted Bosch payloads through Hitachi's 32-bit Consult `.dat` Feistel cipher (`decrypt_consult_dat_word()`).

Exhaustive search across all repository CSV/TSV cross-reference tables (`REPR_*.csv`, `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/*`) and archived bundles found **zero Nissan vehicle/model-year cross-reference rows** for `23710JD68D`, `23710JD68E`, `JD73A`, `JD73B`, `1037537759`, `1037537760`, or `EDC16CP33`. Vehicle/engine attribution therefore remains **`UNATTRIBUTED_NO_NISSAN_REPR_CSV_ROW`**.

---

## 1. Source Container & Manifest Provenance

| Property | `23710JD68D.dat` | `23710JD68E.dat` |
|---|---|---|
| Local archive source | `bins.zip` (`23710JD68D.dat`) | `bins.zip` (`23710JD68E.dat`) |
| Historical inventory path (`WO90023_input_manifest.tsv`) | `E:/Nissan Consult/ReproProgramming\23710JD68D.dat` | `E:/Nissan Consult/ReproProgramming\23710JD68E.dat` |
| Input size (bytes) | `1,652,996` | `1,652,996` |
| Input MD5 | `a635a09149dede214e78d9fbee57dceb` | `795e1e78dcbf8b48ae061002db45f64a` |
| Input SHA-256 | `2a8e3d28a6a22e41b68aef0a1ed5c82b437af94feaf5d8d6b8512f0cfa056ae2` | `a91236556f6ded5d0d9661523c0f2138b6e87b6efc753d7a2705f01b3545a668` |
| `0x00..0x24` container header (37 B) | `a115004a44363844213033378200000001d2b1832b1d3a409001104a443733418200000159` | `a115004a44363845213033378200000001d2b1833b1d3b409011104a44373342820000017c` |
| Header ASCII stem / secondary ID | `JD68D!037` / `JD73A` | `JD68E!037` / `JD73B` |
| `tools/sh705x_rom_loader.py` (`load_dat_bytes`) | Rejects: `Unsupported Hitachi ECM-CAN frame prefix at 0x25: 8015fc48348204000040` | Rejects: `Unsupported Hitachi ECM-CAN frame prefix at 0x25: 8015fc48348204000040` |

---

## 2. KWP Framing & Reconstructed Flash Space

From `0x25` through EOF (`0x193904`, `1,652,959` bytes), both `.dat` files contain **`21,467` contiguous `77`-byte frames** (`bad_prefix=0`, `bad_csum=0`):

`80 15 FC 48 34 82 <3-byte BE address> 40 <64-byte plaintext payload> <2-byte per-frame check> <1-byte mod-256 sum>`

Each `2`-byte per-frame check at frame bytes `[74:76]` varies strictly with `(address, payload)`: across all `21,467` frame pairs (`JD68D` vs `JD68E`), `21,172` frames with identical payloads have identical `[74:76]` checks (`0` mismatches) and `295` frames with differing payloads have differing `[74:76]` checks (`0` collisions).

Reassembling all `21,467` frames into a `0xFF`-padded `0x1FE000`-byte (`2,088,960`-byte) address space populates **`1,373,888` payload bytes** across **`8` spans**:

| Span Range | Length (bytes) | `JD68D` vs `JD68E` Diff Bytes | Role Observed in Payload |
|---|---:|---:|---|
| `0x040000..0x0400C0` | `192` | `4` | Code block header (`0xFADECAFE` sentinel, Bosch SW string, checksum word) |
| `0x040100..0x048B40` | `35,392` | `0` | Boot/code span (`BOSCHFCMCLCFCMDIAPL` at `0x0485D5`, PowerPC code) |
| `0x048C40..0x04CE00` | `16,832` | `0` | PowerPC executable span |
| `0x04CF00..0x04D600` | `1,792` | `0` | PowerPC executable span |
| `0x04D700..0x14EC80` | `1,054,080` | `0` | Main Bosch ASW / PowerPC code (`BOSCH EDC16+/EDC16CP33 MPC561/RevD ...` at `0x04F5DC`) |
| `0x15FF40..0x160000` | `192` | `132` | Code block signature / checksum footer |
| `0x1B0000..0x1F0C00` | `265,216` | `8,052` | Calibration block (`1037537759`/`60`, `1D3A`/`B`, `JD73A`/`B`, dataset maps) |
| `0x1FDF40..0x1FE000` | `192` | `135` | Calibration block signature / checksum footer |

Directly observed PowerPC instructions inside `0x040100..0x14EC80`:
- `mflr r0` (`0x7C0802A6`): **`1,684`** occurrences
- `blr` (`0x4E800020`): **`2,942`** occurrences
- `stwu r1, ...` (`0x9421....`): **`1,758`** occurrences

---

## 3. Root Cause of Legacy Corpus SHA-256 Values & Alias Check

| Metric | `23710JD68D.dat` | `23710JD68E.dat` |
|---|---|---|
| **True unencrypted `2,088,960`-B SHA-256 (`0xFF`-padded)** | `79dfc49748cf79f9c1f1daa76b1ef990602a78ae58ff5ffe99a7ea21d6c53289` | `b473528522094c92818adf43ddb387b8c2c1360d70741f0bc54ec703377345e4` |
| **Legacy Feistel-scrambled `2,088,960`-B SHA-256 (`decrypt_consult_dat_word()` on active spans)** | `af96d3fe2ae040aeea6b8beaa9f16730ee01276eff1f00bfc4ce5564fb9b4f6f` | `42586f10a388e1d3ecef05d84be52132749ca75fa3c0f315b5f772a75d284e98` |
| **Image ID in `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_image_index.tsv`** | `ROMIMG:af96d3fe2ae040ae` (`SUMMARY_ONLY`, `source_count=1`) | `ROMIMG:42586f10a388e1d3` (`SUMMARY_ONLY`, `source_count=1`) |
| **Other filename/hash aliases in 431-image / family index** | `0` (verified by both source SHA-256, raw SHA-256, and legacy SHA-256) | `0` (verified by both source SHA-256, raw SHA-256, and legacy SHA-256) |
| **Bosch SW / Dataset ID (`0x040010` & `0x1B0010`)** | `1037537759576JD2B1` (`1D3A` / `JD73A`) | `1037537760576JD2B1` (`1D3B` / `JD73B`) |
| **Bosch ECU Build Marker (`0x04F5DC`)** | `BOSCH EDC16+/EDC16CP33 MPC561/RevD CC_OFF 66/66/16.5 02.08.2006[F_PA_P_576.15.1.0]` | `BOSCH EDC16+/EDC16CP33 MPC561/RevD CC_OFF 66/66/16.5 02.08.2006[F_PA_P_576.15.1.0]` |
| **Bosch Calibration Stamp (`0x1B039E`)** | `99/1/EDC16CP33/015/C576/X/D2b1_XXX/____________________/19810101/` | `99/1/EDC16CP33/015/C576/X/D2b1_XXX/____________________/19810101/` |

Passing unencrypted Bosch `MPC561` payload bytes through Hitachi's `decrypt_consult_dat_word()` reproduces **`af96d3fe...`** and **`42586f10...`** bit-for-bit. This explains why `historical_mass_scan` logged `cpu_tags=0`, `fid_tags=0`, and `tables=0` for both entries (and indicates the same cipher-mismatch mechanism likely affects other `2,088,960`-byte `SUMMARY_ONLY` Bosch `.dat` rows in `nissan_rom_image_index.tsv`, left untouched outside `WO90291` scope).

---

## 4. `JD68D` vs `JD68E` Delta & Separation from `JD60`–`JD67`

- Across the reconstructed `2,088,960`-byte images, `2,080,637` bytes (`99.602%`) are identical and **`8,323` bytes (`0.398%`, `1,829` runs)** differ:
  - `0x040018..0x04001A` (`2` B): `59` -> `60` (`1037537759` vs `1037537760`)
  - `0x040028..0x04002A` (`2` B): `0xBB58` -> `0xBA61`
  - `0x040100..0x14EC80` (`1,108,096` B): **`0` diff bytes** (identical executable Bosch code)
  - `0x15FF7C..0x160000` (`132` B): code-block footer delta
  - `0x1B0000..0x1F0C00` (`8,052` B across `1,824` runs): calibration dataset delta (`1037537759` vs `1037537760`, `1D3A`/`JD73A` vs `1D3B`/`JD73B`, calibration maps)
  - `0x1FDF78..0x1FE000` (`135` B across `2` runs): calibration footer delta
- **Comparison against `WO90290` (`E1JD60D`–`E1JD67D`):** No map-level or byte-offset alignment is valid (`SH705520N` 512 KiB Hitachi `ECM-CAN` Feistel images vs `MPC561/RevD` 2 MiB-window Bosch `EDC16CP33` unencrypted KWP images).

---

## 5. Exhaustive Cross-Reference Search Results

Checked every `.csv`, `.tsv`, `.md`, `.json`, and `.py` file across the repository plus `el19a_evidence_results_2026-12-13.zip` and `el19a_tools_and_workflow_2026-12-13.zip` (including `REPR_1_ECM_J10_MR20_Final.csv`, `REPR_1_ECM_J10+2_MR20_Final.csv`, `REPR_1_ECM_J11_MR20_Emission.csv`, `EVIDENCE/ARCHIVE/2026-12-13/REPR_*.csv`, `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_external_catalogue_claims.tsv`, and `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/UNMATCHED_23710_PRIORITY_MANIFEST_2026-12-02.tsv`):
- Existing corpus records confirm only `23710JD68D.dat` (`ROMIMG:af96d3fe2ae040ae`) and `23710JD68E.dat` (`ROMIMG:42586f10a388e1d3`) as `NO_EXACT_UPREV_ROM_CODE_MATCH` / `SUMMARY_ONLY`.
- Zero rows mention `JD68`, `JD73`, `1037537759`, `1037537760`, or `EDC16CP33` in any Nissan vehicle/application `REPR` table or external catalogue claims TSV.

## Verification Command

```bash
python3 out/jd60_jd68_work/analyze_jd68.py
```
