# UNM_157 / UNM_158 — bounded no-reader audit and shared UWORD run

Date: 2026-12-05  
Target: EL19A / 8CMCKRN5 / SH7058  
Source listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
Pinned LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
Source WO: WO90043.

## Raw target bytes

The pinned LST data block begins at `0x11454`. Its relevant UWORD_BE run is:
- `U16[0x1145E] = 0x0020` (UNM_157; bytes `00 20`).
- `U16[0x11460] = 0x0020` (middle word; not an unmapped diff candidate in the current inventory).
- `U16[0x11462] = 0x0020` (UNM_158; bytes `00 20`).

The inventory records the first and third words as two-byte differences against the current donor comparison (`0x02E2)); the middle `0x0020` is not listed as a diff.

## Bounded reader/reference search

The pinned LST search for `0x1145E`, `0x11462`, and the containing base `0x11454` finds the data block itself but no code literal, pointer load, direct reader, helper call or RAM consumer. The inventory's `code_ref_count=0` and empty reader field are consistent with the inspected listing.

No query producer, conversion, helper contract, state gate or first RAM consumer can be established from this evidence. Do not infer that the two words are independent calibration scalars merely because the diff inventory lists them separately; they are the first and third members of one adjacent three-UWORD run.

## Disposition

Keep UNM_157 and UNM_158 as separate raw two-byte candidates while preserving their shared physical neighborhood. No XML promotion, no semantic label, and no fabricated reader. Reopen only if a new pointer/base reference, runtime trace or donor-aligned structural match is found.
