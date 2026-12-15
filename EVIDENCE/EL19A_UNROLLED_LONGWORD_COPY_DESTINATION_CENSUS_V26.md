# EL19A unrolled longword-copy helper destination census — V26

Date: 2026-12-05
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
Pinned annotated listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## 1. sub_21FFC — four executable call sites

The helper at 0x21FFC dispatches to an unrolled longword-copy stub. Arguments are R0=byte length (multiple of four), R1=destination base, R2=source base.

| Call PC | Length | Source range | Destination range |
|---|---:|---|---|
| 0x20AAA | 0x20 (32) | FFFF2CEC..FFFF2D0B | FFFF2D0C..FFFF2D2B |
| 0x20B98 | 0x10 (16) | FFFF180C..FFFF181B | FFFF181C..FFFF182B |
| 0x20F08 | 0x28 (40) | FFFF85C4..FFFF85EB | FFFF859C..FFFF85C3 |
| 0x20F70 | 0x28 (40) | FFFFA34C..FFFFA373 | FFFFA324..FFFFA34B |

The R1 value at 0x20F08 is explicitly set to FFFF859C at 0x20EFA; it is not inherited from the preceding 0x60-byte copy. All four destination spans are outside FFFF1E54..FFFF1E6F.

## 2. sub_22008 — one executable call site

The helper at 0x22008 uses the same unrolled longword-stub table with a different preload arrangement. Its sole executable call is at 0x20F5A:
- R0=0x1C (28 bytes)
- R1=FFFF2134 destination
- R2=FFFF2118 source
- source range FFFF2118..FFFF2133
- destination range FFFF2134..FFFF214F

The operation is a 28-byte longword copy from the source record to the adjacent destination record. The destination does not intersect the FFFF1E54..FFFF1E6F gate region.

## 3. Combined copy-helper result

Together with V25:
- copy_longwords_by_size: one executable call, 96 bytes FFFF8534 -> FFFF84D4;
- sub_21FFC: four executable calls, all destinations in FFFF2D0C, FFFF181C, FFFF859C or FFFFA324;
- sub_22008: one executable call, destination FFFF2134.

None of these named longword-copy helper callsites writes to FFFF1E54..FFFF1E6F. This is a bounded exact-symbol census; computed/indirect aliases, other copy routines, fill loops and DMA-style writes remain open.

sub_2245C still has a broader callsite/argument-provenance census pending. Preserve the distinction between FFFF1E55 and FFFF1E64.bit0.

## 4. Guardrails

No RPM, Hz, elapsed-time or physical signal interpretation. No XML, ROM, LST, A2L, scanner or production-definition changes. Preserve all six successor-only axis corrections and leave 0x0ADF2 unchanged. WO90091 remains independent.
