# EL19A generic-copy helper destination census — V25

Date: 2026-12-05
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
Pinned annotated listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## 1. copy_longwords_by_size has one executable call site

The listing contains one executable call to copy_longwords_by_size at PC 0x20EF0. Argument setup:
- R0 = 0x60 (96-byte copy count; delay slot at 0x20EF2)
- R1 = FFFF84D4 (destination, loaded at 0x20EEC)
- R2 = FFFF8534 (source, loaded at 0x20EEA)

The helper at 0x21F3C compares the count against 0x40. For R0=0x60 it takes the generic loop at 0x21FDC, which copies U32 longwords in pairs from [R2] to [R1], advancing source/destination by eight bytes per iteration until the requested byte count is covered. This call copies the range FFFF8534..FFFF8593 into FFFF84D4..FFFF8533. The destination does not intersect FFFF1E54..FFFF1E6F.

A search for the helper symbol returned its definition, its pointer literal and this single executable callsite. This is a bounded exact-symbol census, not proof that no aliases or alternate implementations exist.

## 2. sub_2245C remains a broader open census

sub_2245C at 0x2245C is a byte-copy helper (R0 count, R1 destination, R2 source). The listing search returns many references, including a large number of code/data cross-references; the callsite/argument-provenance census is not complete. Inspected examples include:
- 0x20E20 / 0x20E36 local-structure copies with R0=0x0A;
- 0x20ECC, R0=7, copying into FFFF84CD from an R14-relative source;
- 0x20F16, R0=0x28, FFFF1000 -> FFFF102A;
- 0x20F1E, R0=0x2A, FFFF1C6C -> FFFF1C72;
- 0x5F488, R0=8, destination R1=stack pointer and source R2=ROM table pointer.

These inspected spans do not intersect FFFF1E54..FFFF1E6F. Do not generalize that negative to every sub_2245C caller; continue tracing computed destinations and aliases.

## 3. Gate-region copy/fill conclusion

V25 closes only the named copy_longwords_by_size callsite: its known 96-byte transfer is between FFFF8534 and FFFF84D4. It does not write FFFF1E64 or any byte in FFFF1E54..FFFF1E6F.

The complete gate-region writer census remains open for:
- remaining sub_2245C callsites;
- sub_21FFC and sub_22008 table-dispatched copies;
- other byte/word/longword copy and fill loops;
- computed pointer, GBR-relative, and DMA-style destinations.

No change to V17's conclusion: FFFF1E55 and FFFF1E64.bit0 are distinct bytes.

## 4. Guardrails

No RPM, Hz, elapsed-time or physical signal interpretation. No XML, ROM, LST, A2L, scanner or production-definition changes. Preserve all six successor-only axis corrections and leave 0x0ADF2 unchanged. WO90091 remains independent.
