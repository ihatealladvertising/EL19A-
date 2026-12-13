# UNM_083 — paired-byte reader trace

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO97.

## Correct object geometry

ROM bytes at 0x09680–0x09689: `00 5B 00 64 06 00 00 80 00 20`.
The target byte 0x80 is at 0x09687. It is the low byte of UWORD_BE[0x09686] = 0x0080 and the high byte of UWORD_BE[0x09688] = 0x0020 is not 0x80; the 0x80 appears only as the low byte of the first UWORD. The "paired bytes" are therefore the two adjacent UWORDs at 0x09686 (0x0080) and 0x09688 (0x0020), whose middle boundary is the target byte 0x09687.

## Actual readers (data-read PCs, not pointer loads)

1. sub_39B10 at 0x39B14 (pointer load) / 0x39B18 (actual read): `mov.w @r5, r2` with r5 = off_39BB0 = 0x09688. Reads UWORD[0x09688] = 0x0020. Compares (cmp/hs) against UWORD[FFFF8534+0x24]. If threshold >= query, returns immediately; otherwise writes byte 0x7F to FFFF1EBD (via r6=0x8B1C, offset 0x7F). Sink: U8[FFFF1EBD] = 0x7F on the below-threshold path.

2. sub_599AE at 0x59FA4 (pointer load) / 0x59FA8 (actual read): `mov.w @r4, r6` with r4 = off_5A018 = 0x09686. Reads UWORD[0x09686] = 0x0080. Used as an additive term: r6 = UWORD[FFFF1D36] + 0x0080. Compared against (U8[FFFF869A] << 8). On the above path, r6 is replaced by (U8[FFFF869A] << 8). Result stored as UWORD to FFFF1D36 at 0x59FF2. Sink: U16[FFFF1D36].

## Branch conditions

- sub_39B10: gate is `cmp/hs r2, r6` where r6 = U16[FFFF8534+0x24] and r2 = U16[0x09688] (0x0020). Below-threshold (r2 > r6? actually cmp/hs r2,r6 true means r2>=r6) branch returns; the write path executes when r2 < r6 (threshold below query).
- sub_599AE: multiple branches (loc_59F9A, loc_59FC4, loc_59FE6) feed loc_59FF2; the 0x09686 read path is one alternative gated by entry conditions not fully resolved here. The 0x0080 acts as an additive offset/clamp input, not a standalone threshold.

## Role of 0x80

0x80 is the low byte of UWORD[0x09686]. It is consumed as a numeric value (0x0080) added to a RAM UWORD and compared/clamped against a byte-derived shifted limit. It is not evidenced as a bitmask, limit or sentinel by itself; its use is arithmetic within the sub_599AE path. The adjacent 0x0020 (UWORD[0x09688]) is used as a threshold in sub_39B10.

## Unresolved boundary

- Callers/reachability of sub_39B10 and sub_599AE not fully traced.
- Whether the 0x80 byte is ever read directly as a UBYTE (vs. as part of UWORD 0x0080) is not evidenced.
- Physical meaning of FFFF1EBD and FFFF1D36 consumers not established.
- Donor bytes not compared; no XML changes.

## Disposition

RECORD_ONLY. No formal FND/REC. Guardrails preserved.
EOF
echo done