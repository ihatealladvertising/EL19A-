# M4R-712 ULP Region Classification — Calibration Extent vs Additional Flash Payload

**Date:** 2026-12-16  
**Parent:** WO90323  
**Related:** WO90324 (firmware image acquisition/classification), WO90326 (instruction-level path reconstruction)  
**Status:** STRONG CODE-CANDIDATE LEAD — not yet disassembled or processor-confirmed.

## 1. Exact M4R-712 A2L memory declarations

The correctly decoded M4R-712 A2L `RD96C000_INV.A2L` (Git blob SHA-1 `320f1a81f4f18dbe93032cd5d085a783471fd8f9`; SHA-256 `46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c`) declares:

- `ADDR_EPK 0xA0020008`
- `EPK "RD96C0"`
- `MEMORY_SEGMENT _ROM "CAL" DATA FLASH INTERN 0xA0020000 0x1E400`
- `MEMORY_SEGMENT _RAM_CAL "WP" DATA RAM EXTERN 0xAFF20000 0x1E400`
- `MEMORY_SEGMENT _INT_RAM "DRAM" VARIABLES RAM INTERN 0xD0000000 0x8000`
- `MEMORY_SEGMENT _OVRAM "OVRAM" VARIABLES RAM INTERN 0xC0000000 0x1000`
- `MEMORY_SEGMENT _REVIVAL_RAM VARIABLES RAM INTERN 0xD0001A00 0x5BFF`
- `MOD_COMMON ... BYTE_ORDER MSB_LAST`

Therefore the A2L's declared calibration flash extent is exactly:
`0xA0020000 .. 0xA003E400` (end-exclusive), length `0x1E400 = 123,904 bytes`.

The same memory declaration exists for the M4R-746 A2L, with the same calibration FLASH base/size and EPK address, but different EPK identifier `RD9A02` and different RAM extents.

## 2. Proper ULP S-record decode

The raw ULP file `EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS.ULP` has Git blob SHA-1 `2fe577586ef311a16acd420a4f31347d4f90254b`; canonical container SHA-256 `5440d64ef8e825b21830ee7fc55270125e5741120c991178be3956c3f8b027a0`; canonical decoded image SHA-256 `c4c8a275f49157de6878ad32dc32ea29d4e6a3f4facb6abc85074026226839f2`.

Independent decoding after stripping base64 line wrapping confirms:
- 27,556 S2 data records.
- 909,312 bytes of record payload, 909,312 unique record-covered addresses, no record overlaps, no invalid S-record lines or checksum failures.
- 871,758 of the record-covered bytes are non-0xFF; this is the non-erased-byte count, not the total record coverage.
- Unique address coverage in **two distinct regions**:
  1. `0x00020000–0x0003E400` (end-exclusive), exactly 123,904 bytes.
  2. `0x00040000–0x000FFC00` (end-exclusive), exactly 785,408 bytes.
- The S8 termination record declares entry address `0x000000`; do not interpret this as proof of a reset entry point without confirming the record's format semantics and TriCore address mapping.
- After normalizing direct offsets to the loader's `0xA0000000` logical base, the two regions map to `0xA0020000–0xA003E400` and `0xA0040000–0xA00FFC00`.

The first region exactly matches the A2L calibration segment in start/end/size. The second region is **outside the A2L-declared CAL segment**, separated by an unpopulated gap `0xA003E400–0xA0040000` (7,168 bytes).

## 3. Cross-state overlap confirms the first region

Comparing ULP bytes in the first region with the three smaller M4R S19 state files after normalizing the 0xA0000000 base:

| Comparison S19 | Shared bytes | Identical bytes | Different bytes |
|---|---:|---:|---:|
| M4R-712 ED_2 | 123,904 | 123,859 | 45 |
| M4R-712 carti_RR | 123,904 | 123,872 | 32 |
| M4R-746 DOSMOT | 123,904 | 27,500 | 96,404 |

The full first-region address coverage is shared in all three comparisons. The 32/45-byte changes across M4R-712 states are consistent with small state/version differences; do not treat them as separate code versions. M4R-746 differs substantially as a different calibration variant.

This proves that the first ULP region is the same A2L-defined calibration extent represented by the short S19 calibration-state images.

## 4. The second region is now the key code-content candidate

The additional `0x40000–0xFFC00` region contains 785,408 bytes that are not represented in the A2L's `_ROM "CAL"` segment and are absent from the short M4R S19 calibration-state files.

Its byte distribution is materially different from the calibration region:
- Calibration segment: entropy ~4.70 bits/byte; ~46.5% zero bytes.
- Additional region: entropy ~6.38 bits/byte; ~16.3% zero bytes and ~4.4% 0xFF bytes.
- The first 0x1000 bytes of the additional region are zero-filled; nontrivial mixed bytes occur by offset 0x41000.

These facts make the additional region a **strong firmware/code candidate**. They do not prove that it is executable code: a calibration extension, tables, embedded constants or mixed flash segment remain possible. Its location outside the A2L CAL segment is supporting structural evidence, not a substitute for disassembly.

## 5. Address and processor boundary

The A2L has no `CPU_TYPE` declaration; the relational manifest reports `processor_identity=null`. The `0xA0000000` flash alias and `0xD0000000/0xC0000000` RAM regions are consistent with the TriCore-oriented EMS3110 analysis hypothesis, but do not uniquely identify TC1766.

Third-party EMS3110 family support references list TC1766; retain this as a family-level prior, not instance-specific silicon proof. Before assigning TriCore/TC1766 disassembly:
1. confirm the controller marking or exact hardware part;
2. validate the S-record normalization against A2L memory segments;
3. establish whether `0xA0040000` is a program-flash/code region using a verified derivative memory map;
4. disassemble representative windows with a TriCore decoder and validate instruction-boundary plausibility, vector tables and cross-references;
5. prove code coverage/completeness and identify missing boot/loader sections.

## 6. Required next step

WO90324 should no longer treat the whole ULP as an undifferentiated 909,312-record-covered-byte image (871,758 non-0xFF bytes). Record three separate source classes:
- A2L-mapped calibration segment: 123,904 bytes.
- Unmapped additional flash candidate: 785,408 bytes.
- Unpopulated gap: 7,168 bytes.

WO90326 may move from BLOCKED only after the additional region is confirmed as executable code and the actual MCU/derivative is pinned. Until then, status remains STRONG CODE-CANDIDATE LEAD / UNCLASSIFIED.

No code, calibration or ROM bytes were modified. No target-side EL19A definition semantics were promoted.
