# UNM_162 — two-byte flag mask consumed by sub_ABD58

Date: 2026-12-05  
Target: EL19A / 8CMCKRN5 / SH7058  
Source listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
Pinned LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
Source WO: WO90043.

## 1. Correct width and actual reads

UNM_162 spans `0x1284E–0x1284F`, target bytes `00 00`, donor bytes `FF BF`. It is **two adjacent UBYTE flag masks**, not one UWORD_BE scalar.

`sub_ABD58` loads the containing base `0x12844` at `0xABD62). It reads:
- `U8[0x1284E]` at `0xABD66), then re-reads the same first mask through the per-bit loop (`0xABE66`, `0xABE7C`, `0xABE92`, `0xABEA8`, `0xABEBE`, `0xABED4`, `0xABEEA`).
- `U8[0x1284F]` at `0xABD9C) on the all-bits-set precheck path, and later in the per-bit loop (`0xABF00`, `0xABF14`, `0xABF38`, `0xABF4E`, `0xABF64`, `0xABF7A`).

The initial second-byte read at `0xABD9C` is bypassed for the target because the first byte fails its first-bit check. The later loop still reads the second byte.

## 2. Bit-mask contract

The first byte at `0x1284E` is tested bit-by-bit for bits 7 through 0. Its bits feed helper IDs `0x10–0x17).

The second byte at `0x1284F` is tested for bits 7, 5, 4, 3, 2, 1 and 0; bit 6 is not tested in this routine. Its bits feed helper IDs `0x18–0x1D).

The per-ID path calls `sub_71F74` only when both the corresponding ROM mask bit and the corresponding status bit in `GBR=FFFF9860` are set. The first byte uses status byte `FFFF9869`; the second uses `FFFF986A`. The initial precheck can take a fast return when all required ROM mask bits and associated checks pass; otherwise the routine evaluates the individual bits.

## 3. Target behavior

The target first byte is `0x00`. The initial precheck fails at bit 7, enters the per-bit path, and every first-byte bit test skips its associated `sub_71F74` call. The target second byte is also `0x00`; its later per-bit tests likewise skip calls for IDs `0x18–0x1D). The conditional second-byte precheck at `0xABD9C) is not reached, but the later loop reads the byte.

Therefore, for the UNM_162-controlled IDs `0x10–0x1D`, the target zero masks suppress the per-ID helper calls regardless of the corresponding `FFFF9869/FFFF986A` status bits. Other fields in the larger `0x12844` structure continue through separate checks and are outside this finding.

The caller at `0x70858` invokes `sub_ABD58`; no direct RAM store from these two mask bytes occurs in the traced routine. The first downstream action controlled by the masks is the conditional `sub_71F74` call dispatch. No physical meaning is assigned to the IDs.

## 4. Disposition

Correct the inventory from `UWORD_BE 1D` to `UBYTE[2]`, and replace the pointer/base-only attribution with the actual byte-reader PCs. Keep the two bytes as a raw flag-mask pair; do not promote to XML. Reopen only if the `sub_71F74` per-ID effects or the physical meaning of IDs `0x10–0x1D` become necessary.
