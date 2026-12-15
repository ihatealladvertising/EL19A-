# UNM_073 — paired thresholds read by sub_66CDC for a state gate

Date: 2026-12-05
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90043.

## Target words and pointer/read distinction

UNM_073 spans 0x091EE–0x091F1 and contains two UWORD_BE thresholds:
- U16[0x091EE] = 0x015E
- U16[0x091F0] = 0x02FC

They exactly duplicate the pair at 0x113C4–0x113C7, previously traced in FND-000060 / REC-000061 for a different caller path. Do not transfer that path's query or semantics to this reader.

The pointer literals off_67060 (value 0x091EE) and off_67064 (value 0x091F0) are not the data-read PCs. The actual reads are:
- 0x66FA4: mov.w @r4,r6, reading U16[0x091EE].
- 0x66FDA: mov.w @r5,r2, reading U16[0x091F0].

Both occur in sub_66CDC.

## Caller and staged threshold use

loc_66C80 calls sub_66CDC at 0x66C86 and is present in the routine table at 0x2189C. sub_66CDC sets GBR to FFFF1054.

The first threshold is compared at 0x66FA6 against the UWORD loaded at 0x66FA2 from r10+0x2A. The local routine does not establish r10's absolute base, so the first query's absolute RAM address remains unresolved.

The second threshold is compared at 0x66FDE against U16[FFFF1000], loaded through r11. These are staged comparisons, not an axis lookup or interpolation over the two constants:
- If the first query is below 0x015E, the path sets bit 7 in the status byte at FFFF3589 and bypasses the second threshold.
- If the first comparison passes, later state checks can reach the 0x02FC comparison against U16[FFFF1000]. That comparison controls whether the status bit is cleared or the later path is taken.

The threshold-controlled status-byte write occurs at 0x66FEC (to FFFF3589). The routine then stores a UWORD output at FFFF10EC at 0x6702E. Other gates include the initial 8CCA.bit1 bypass and status checks involving FFFF85FF+1, 8B51, 8CD3 and FFFF986A. The pair does not by itself determine the final output.

## Disposition

Established: both target words, exact duplicate at 0x113C4/0x113C6, actual read PCs, caller-table entry, staged comparisons, status sink FFFF3589.bit7 and output sink FFFF10EC.

Unresolved: absolute base/query source for r10+0x2A, producer of U16[FFFF1000], physical units and external consumers of FFFF10EC.

Keep UNM_073 as a raw two-word threshold pair. No XML change and no physical label.
