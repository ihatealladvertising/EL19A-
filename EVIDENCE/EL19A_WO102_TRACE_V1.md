# WO102 — FFFFB2E2 serial/indirect alternative

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO102.

## Result

No direct code reference to FFFFB2E2 was found in the pinned listing. The only occurrences are four data words at 0x150E0, 0x15120, 0x17028 and 0x1706C that hold the pointer value 0xFFFFB2E2, and the RAM declaration `FFFFB2E2 .res.b 1`. No `mov.l off_..., rX ; h'FFFFB2E2` instruction or dereference was identified. The sub_5D2AC call sites at 0x3DA98/0x3DAA6/0x4C622/0x4C628/0x4C630/0x4C666 do not visibly reference FFFFB2E2 in the inspected windows.

## Boundary

The serial/indirect alternative feeding FFFF9932/FFFF9936 could not be traced to FFFFB2E2 from this listing alone. The pointer constants exist but their consumers (if any) are not captured by a literal search; they may be reached through computed/aliased addressing or indirect call tables not resolved here.

## Disposition

RECORD_ONLY (bounded negative). No formal FND/REC. No XML changes.

## Unresolved

- Whether FFFFB2E2 is read at all, and by whom.
- Relationship to sub_5D2AC and the FFFF9932/FFFF9936 candidate-selection chain.
EOF
printf 'WO102\tFFFFB2E2\t(no direct reader found)\t(none)\tUNRESOLVED\tbounded negative: no code reference to FFFFB2E2 in pinned listing\tCONFIRMED\n' > EVIDENCE/EL19A_WO102_TRACE_V1.tsv
echo done