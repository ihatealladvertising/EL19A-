# UNM_163 / UNM_164 — bounded no-reader audit within the 0x12844 data region

Date: 2026-12-05  
Target: EL19A / 8CMCKRN5 / SH7058  
Source listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
Pinned LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
Source WO: WO90043.

## Raw target values

- UNM_163: `U16_BE[0x12866]=0x2020`; donor comparison `0x2220` (one byte differs).
- UNM_164: `U16_BE[0x1286C]=0x0000`; donor comparison `0x00FA` (one byte differs).

Both lie in/adjacent to the `byte_12844` data region, but they are separate candidate words.

## Bounded reader search

The pinned LST search finds no exact code reference to `0x12866`; `0x1286C` appears only in its data declaration. The containing base `0x12844` is referenced by multiple routines, so base-pointer presence alone is not evidence that these offsets are read.

The inspected base-relative accesses use other offsets. The generic indexed consumer at `0x33214` computes a `12 × index` displacement from `0x12844`; this stride cannot land on offsets `0x22` or `0x28` corresponding to UNM_163/164. No actual data-read PC, helper contract, query source or RAM consumer can be assigned to either candidate from the current listing.

## Disposition

Keep UNM_163 and UNM_164 as separate raw UWORD_BE candidates with zero reader count and blank reader fields. Do not inherit the UNM_162 flag-mask reader simply because the addresses are in the same broad data region. No XML change. Reopen only if a new exact xref, base+offset path, runtime trace or donor-aligned structural match appears.
