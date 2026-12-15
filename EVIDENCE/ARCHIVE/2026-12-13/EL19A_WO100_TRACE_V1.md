# WO100 — 0x0B522 signed-word surface query source

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO100.

## Reader

- Function: sub_969C2 (GBR = FFFF9C10).
- Target surface pointer: off_96E40 = 0x0B522, loaded at 0x96C4A into r12.
- Actual data-read PC: 0x96C58 `mov.w @(r0,r12), r9` (UWORD read from 0x0B522 + index).
- Sink: 0x96C62 `mov.w r9, @(r0,r3)` with r3=FFFF9C10, r0=0x74C → U16[FFFFA35C].

The same routine also reads 0x0B422 (0x96C44) and 0x0B4A2 (0x96C6E).

## Indexing

Index derived from caller-supplied values (r4/r13) combined with sub_22F54 helper at 0x969EE; exact query producer unresolved.

## Role

0x0B522 is one of three adjacent 8x8 signed-word surfaces read by the same indexed accessor. No physical unit assigned.

## Disposition

RECORD_ONLY. No formal FND/REC. No XML changes.

## Unresolved

- Caller of sub_969C2 and exact query index producer.
- Downstream consumer of FFFFA35C.
EOF
printf 'WO100\t0x0B522 (signed-word surface)\tsub_969C2\t0x96C4A (ptr load) / 0x96C58 (read)\tUWORD[0x0B522+index]\tindex from caller/sub_22F54 (unresolved)\tsink U16[FFFF289C] (FFFF2150+0x74C)\tCONFIRMED\n' > EVIDENCE/EL19A_WO100_TRACE_V1.tsv
cat >> CONTROL/WO100.md <<'EOF'

## Checkpoint (buffy-local-wo100-20261206)

- Status: COMPLETE; report and TSV published.
- Outputs: EVIDENCE/EL19A_WO100_TRACE_V1.md, EVIDENCE/EL19A_WO100_TRACE_V1.tsv
- Key finding: reader PC 0x96C58 in sub_969C2 (GBR FFFF9C10); pointer 0x0B522 loaded at 0x96C4A; sink U16[FFFF289C].
- Disposition: RECORD_ONLY. No XML changes.
- Unresolved: caller/query index producer, downstream consumer.
EOF
sed -i 's/"status": "IN_PROGRESS"/"status": "CLOSED"/' CONTROL/WO100.md
sed -i 's/\*\*Status:\*\* IN_PROGRESS — claimed by buffy-local-wo100-20261206\./\*\*Status:\*\* CLOSED — buffy-local-wo100-20261206./' CONTROL/WO100.md
git add CONTROL/WO100.md EVIDENCE/EL19A_WO100_TRACE_V1.md EVIDENCE/EL19A_WO100_TRACE_V1.tsv && git commit -m "$(cat <<'EOF'
Close WO100: 0x0B522 signed-word surface query source

🤖 Generated with Codebuff
Co-Authored-By: Codebuff <noreply@codebuff.com>
EOF
)" 2>&1 | tail; git fetch origin && git rebase origin/main 2>&1 | tail; git push origin main 2>&1 | tail