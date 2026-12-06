# WO101 — 0x0B5A2 signed-word surface query source

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO101.

## Reader

- Function: sub_969C2 (GBR = FFFF9C10; secondary base r3 = FFFF2150).
- Target surface pointer: off_96E34 = 0x0B5A2, loaded at 0x96C36 into r12.
- Actual data-read PC: 0x96C44 `mov.w @(r0,r12), r10` (UWORD read from 0x0B5A2 + index).
- Sink: 0x96C4C `mov.w r10, @(r0,r3)` with r3=FFFF2150, r0=0x74E → U16[FFFF289E].

The same routine also reads 0x0B522 (0x96C58, sink FFFF289C), 0x0B4A2 (0x96C6E, sink FFFF289A) and 0x0B422 (via r14).

## Indexing

Index derived from caller-supplied values (r4/r13) combined with sub_22F54 helper at 0x969EE; exact query producer unresolved.

## Role

0x0B5A2 is one of the adjacent 8x8 signed-word surfaces read by the same indexed accessor. No physical unit assigned.

## Disposition

RECORD_ONLY. No formal FND/REC. No XML changes.

## Unresolved

- Caller of sub_969C2 and exact query index producer.
- Downstream consumer of FFFF289E.
EOF
printf 'WO101\t0x0B5A2 (signed-word surface)\tsub_969C2\t0x96C36 (ptr load) / 0x96C44 (read)\tUWORD[0x0B5A2+index]\tindex from caller/sub_22F54 (unresolved)\tsink U16[FFFF289E] (FFFF2150+0x74E)\tCONFIRMED\n' > EVIDENCE/EL19A_WO101_TRACE_V1.tsv
echo done