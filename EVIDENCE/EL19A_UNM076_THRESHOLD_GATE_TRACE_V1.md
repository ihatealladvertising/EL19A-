# UNM_076 — UWORD threshold gate in sub_46744

Date: 2026-12-05
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90043.

## Threshold and actual reader

UNM_076 spans 0x09372–0x09373 and is UWORD_BE:
- Target U16[0x09372] = 0x0140 (320)
- EL13A donor U16[0x09372] = 0xFFFE (65534)

The pointer literal off_46B80 at 0x46B80 contains 0x00009372 and is loaded at 0x4693E. It is not a second reader. The actual data read is 0x46942 in sub_46744: mov.w @r5,r2 reads U16[0x09372].

The direct caller is loc_467CE at 0x467D0 (BSR sub_46744). The caller then invokes sub_43CA0, sub_43D3E and sub_43D5C.

## Query and gate

sub_46744 loads U16[FFFF85AC] at 0x46940 and compares it against the ROM threshold at 0x46944. The branch at 0x46946 proceeds only when U16[FFFF85AC] is strictly greater than the threshold; otherwise it exits through loc_46B9C.

Therefore the target threshold admits the state path for inputs above 0x0140, while the donor threshold 0xFFFE admits it only at the extreme UWORD value 0xFFFF. This is a large threshold change, not an axis or a unit conversion.

The enabled path is further gated by a byte test at effective address FFFF1F94, FFFF3614.bit7, a comparison between U8[FFFF84D4+0x5D] and U8[r10+4] (the absolute r10 base remains unresolved), and status bits at FFFF860F / FFFF860B.

## First RAM sinks and GBR annotation caveat

sub_46744 sets GBR to FFFF1EBD at 0x46748. The first conditional state write after the threshold gate is at 0x46990. Its encoded GBR displacement is 0x4A, so the effective address is FFFF1F07; the listing's symbolic annotation based on FFFF1D98 is not a reliable absolute address for this function. The earlier read at 0x4694E uses displacement 0xD7, effective address FFFF1F94, with the same annotation-base mismatch.

The path then writes U16[FFFF1372] at 0x46998 and U8[FFFF1215] at 0x469A0. These writes occur only after the threshold and additional state gates pass.

## Disposition

Established: target/donor UWORD threshold, actual read PC, direct caller, strict greater-than gate, and first conditional RAM sinks. The pointer literal at 0x46B80 is not a reader. Keep as a raw threshold scalar; no physical units, no XML change.
