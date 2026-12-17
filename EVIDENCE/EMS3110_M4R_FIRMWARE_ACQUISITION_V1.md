# EMS3110 / M4R Firmware Acquisition and Platform Baseline V1

**Date:** 2026-12-16  
**Work order:** WO90324 (IN_PROGRESS)  
**Parent:** WO90323  
**Scope:** Read-only repository and public-catalogue triage. No ECU purchase, read, programming or binary modification.

## Executive result

A code-complete EMS3110 image matching the M4R-746 A2L has **not** yet been established. However, the initial evidence now identifies a more promising local candidate than the small M4R-746 S19: the paired M4R-712 `.ULP` image. The canonical M4R relational exporter decodes it as an S-record image with 909,312 record-covered bytes across raw addresses 0x00020000–0x000FFC00 (1 MiB buffer), of which 871,758 bytes are non-0xFF. That makes it a priority for executable-content testing, but it does **not** yet establish that the image contains executable code, reset vectors, or a complete flash address map.

The exact M4R-746 A2L is also not sufficient to establish the processor: its relational manifest records `processor_identity: null`. Public ECU programming catalogues consistently associate the Continental EMS3110 family with Infineon TC1766, and the TC1766 is therefore the leading processor hypothesis for planning tools and memory-map checks. Instance-level confirmation remains mandatory.

## Pinned local sources

| Source | SHA / identity | Current interpretation |
|---|---|---|
| M4R-746 A2L `EVIDENCE/renault new/m4r/RD9A0200_INV.A2L` | SHA-256 `bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d` | Primary NA M4R A2L source; A2L processor identity absent |
| M4R-746 S19 `D9A0201653_DOSMOT.S19` | Decoded SHA-256 `2283cc8efc3d290fdf85eca0f1b2c05ec7d5cd41cb5c4fe8bfc305f59a24fa22` | 3,872 S-record data records; 123,904 record-covered bytes in the 1 MiB buffer, of which 118,728 are non-0xFF; raw address span 0xA0020000–0xA003E3FF. Not code-complete on current evidence |
| M4R-712 A2L `EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L` | SHA-256 `46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c` | Correlated M4R variant; not an independent confirmation of M4R-746 semantics |
| M4R-712 ULP `D96C002553_B_ED_BMS.ULP` | Git blob SHA-1 `2fe577586ef311a16acd420a4f31347d4f90254b`; decoded SHA-256 `c4c8a275f49157de6878ad32dc32ea29d4e6a3f4facb6abc85074026226839f2` | Canonical exporter: 871,758 populated bytes, 27,556 records, raw address span 0x00020000–0x000FFC00, 1 MiB buffer. **Potential code-bearing image; classification unresolved** |
| M4R-712 ED_2 S19 | Git blob SHA-1 `7ec066fe4670b161f7bc79170386dc4d9543c817` | Separate calibration state, preserve separately |
| EMS3110 RS250 OLS `Renault_Megane_III_RS_250_EMS3110_RD9A197000000__(Original).ols` | 4,639,358 bytes; Git blob SHA-1 `d25b158860e211a4803add46cf0c7fb3618aebba` | OLS project contains `RD9A197000000` and `F4R876` identifiers. Public EMS3110 catalogue identifies it as Megane III RS250 2.0T F4R876. Secondary EMS3110 comparator, not M4R NA |
| Megane 2.0 TCE Continental original | 2,132,105 bytes; Git blob SHA-1 `b2b3eafc2cb21a6b25b37efa44614369053bbad4` | Identifiers CARD9692 / 0233R0311R / 371003758220072542. Treat as separate EMS31xx application; exact EMS3110 identity not established |

**Important address interpretation:** the M4R-712 exporter stores a 1 MiB calibration buffer based at 0xA0000000 but reports record addresses as offsets 0x00020000–0x000FFC00. Do not silently add/subtract aliases or call those raw offsets full CPU addresses. The exact memory-map transformation must be established from A2L address-extension declarations, file format and device memory documentation.

## External code-image acquisition lead

OriginalECU currently lists a Renault Fluence 2.0 140 hp Continental EMS3110 original stock read with:
- HW `9A300010188605AA`
- SW `371013968020108100`

The same catalogue separately lists another Fluence 2.0 140 hp EMS3110 pair:
- HW `1395RV0010269R`
- SW `1561RV0010269R`

These are **acquisition candidates, not exact matches** for the M4R-746 `CARD9A02/RD9A0200` source. The listing describes an original stock read only, not a full backup or EEPROM; it also warns that file size varies by tool/read method. The page currently prices the candidate at €18. No purchase is authorized by this WO. Exact software identity, calibration alignment and engine code must be checked before treating either candidate as M4R-746.

Source:
- https://originalecu.com/file/1hwjthu-renault-fluence-2-0-140hp-continental-ems3110-9a300010188605aa-371013968020108100
- https://originalecu.com/make/renault/fluence/continental-ems3110/

## Processor and toolchain assessment

- AutoTuner's EMS3110 page identifies the ECU family MCU as `TC1766`; Dimsport's supported-ECU catalogue independently lists EMS3110 with CPU TC1766. These are ECU-family-level third-party compatibility references, not evidence that the specific M4R sample carries that exact die.
- Infineon's TC1766 datasheet describes TriCore TC1.3M and 1,504 KiB PFlash, 32 KiB DFlash, 56 KiB local data RAM, 8 KiB overlay RAM and related memory/peripheral structures. These capacities are useful comparison values only after the MCU instance is confirmed.
- IDA supports TC1766/TriCore as an analysis target, but tool selection must be verified against executable instructions and actual image mapping. Decompiler output is not ground truth; validate candidate control flow in disassembly, especially floating-point and interrupt/task code.

Sources:
- https://www.autotuner.com/pages/ecu/continental-ems3110-tc1766
- https://www.mk3.com/images/uploaded/products/product/MK2024/Dimsport_Supported_ECUs-2024.pdf
- https://www.infineon.com/assets/row/public/documents/10/49/infineon-tc1766bd-datasheet-en.pdf

## Candidate ledger status

1. **M4R-712 ULP:** local priority #1 for format, address-map, code-density and reset/vector examination. The larger image size is an opportunity, not evidence of code.
2. **M4R-746 S19:** retain as exact-pair calibration evidence. Its 118,728 unique populated bytes and restricted address span do not establish code completeness.
3. **Fluence 2.0 140 hp EMS3110 reads:** best external naturally aspirated 2.0 EMS3110 acquisition lead; exact HW/SW-to-M4R calibration match unresolved; no purchase.
4. **Megane III RS250 EMS3110 OLS:** valuable same-family code/DAMOS comparator if WO90312 can extract embedded binary versions. Application mismatch F4R876 turbo is explicit.
5. **Megane 2.0 TCE CARD9692 image:** application and EMS31xx family differ; do not treat as EMS3110 M4R.
6. **Kangoo RD89C000 EMS3110:** already registered in existing donor evidence. Use only as an independent application/control comparison; it is not M4R.

## Immediate next technical actions

1. Reconcile M4R-712 ULP format and address mapping against its A2L `ADDR_EPK`, `ECU_ADDRESS_EXTENSION`, `MOD_COMMON`, `IF_DATA` and all memory segment declarations. Do not reuse the old export's “calibration” label as proof that it contains no code.
2. Determine whether raw offsets 0x00020000–0x000FFC00 correspond to a continuous code/data flash partition, and whether the corresponding image has startup vectors, executable sections and references consistent with TriCore.
3. Compare the M4R-712 and M4R-746 S19/ULP image regions and their calibration payloads; use the existing source-pair relation, never count those versions as independent engine/application corroboration.
4. Coordinate OLS binary-version extraction with the already-open WO90312; do not duplicate its corpus parsing.
5. Only after a code image is proven complete enough, build a TC1766 memory map and attempt ignition/injection instruction traces.

## Boundary

No code-complete M4R-746 image is established yet. The M4R-712 ULP is a promising larger-image candidate but remains unclassified as code versus calibration. The TC1766 identification is currently a family prior, not an instance proof. No M4R-derived function, axis, physical scaling or actuator semantics are promoted to EL19A target truth by this report.


## Loader and address-normalization verification (2026-12-16)

The canonical repository loader is `tools/sh705x_rom_loader.py` (Git blob SHA-1 `a1674068831f4020ec6ba07733cdc799dd7157c8`). Its explicit `load_ems3110_cal_bytes()` contract accepts EMS3110 `.s19/.ulp/.hex` calibration **or full-image** dumps whose S-record addresses may be in either:
- the uncached TriCore flash alias `0xA0000000..0xA00FFFFF`, or
- direct offsets `0x000000..0x0FFFFF`.

The loader places direct offsets into a 1 MiB image whose logical base is `0xA0000000`. Therefore M4R-712 offsets `0x00020000–0x000FFC00` map to effective image addresses `0xA0020000–0xA00FFC00` under this loader. It records the image hash and populated-byte count; it does **not** classify bytes as instructions, calibration, constants, vectors or RAM data.

The M4R relational exporter `tools/export_m4r_relational_a2l.py` (blob SHA-1 `a4a199fdebd73542ec0fd71cd704716b9806fe15`) calls this loader and guards the decoded M4R-712 image against SHA-256 `c4c8a275f49157de6878ad32dc32ea29d4e6a3f4facb6abc85074026226839f2`. This confirms reproducible decoding under the repository implementation, not code completeness or exact MCU identity.

Implication: the larger M4R-712 ULP remains the highest-priority local image for *code-content classification*. Inspect its decoded logical address window, identify possible reset/interrupt vector structures using verified TC1766 memory architecture only after MCU confirmation, distinguish executable disassembly from calibration data, and assess whether all required program regions are present. A high populated-byte fraction alone cannot close this test.
