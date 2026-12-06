# WO99 — 0x0B4A2 signed-word surface query source

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO99.

## Reader

- Function: sub_969C2 (GBR = FFFF9C10).
- Target surface pointer: off_96E44 = 0x0B4A2, loaded at 0x96C60 into r12.
- Actual data-read PC: 0x96C6E `mov.w @(r0,r12), r8` (UWORD read from 0x0B4A2 + index).
- Sink: 0x96C76 `mov.w r8, @(r0,r3)` with r3=FFFF9C10, r0=0x74A → U16[FFFFA35A] (FFFF9C10+0x74A).

The same routine also reads 0x0B422 (at 0x96C44) and 0x0B522 (at 0x96C58) in the same indexed pattern, staging into FFFF9C10+0x74E and +0x74C respectively.

## Indexing

The index is derived from caller-supplied values (r4/r13) combined with a sub_22F54 helper call at 0x969EE; exact query producer remains unresolved. The surface is consumed as a signed-word (UWORD read, used in signed comparisons downstream) value.

## Role

0x0B4A2 is one of three adjacent 8x8 signed-word surfaces read by the same indexed accessor. No physical unit assigned; query producer not traced.

## Disposition

RECORD_ONLY. No formal FND/REC. No XML changes.

## Unresolved

- Caller of sub_969C2 and exact query index producer.
- Downstream consumer of FFFFA35A.
- Donor comparison not performed.
EOF
echo done