# WO105 — Peripheral sample scheduling and freshness

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO105.

## Chain addresses (RAM)

- FFFF2CAC / FFFF2CAE (paired samples)
- FFFF9932 / FFFF9936 (candidate selection)
- FFFF9858 (signed-word comparison, 0x01C6 threshold)
- FFFF992E, FFFF9878 (downstream)

## Result

The chain addresses are referenced widely across the listing (FFFF9858 appears in 22+ code sites). A full scheduling/freshness/interrupt-context trace is beyond a single bounded pass; the listing does not expose a single scheduler or priority mask for these bytes. Mixed-generation observation risk cannot be ruled in or out from this evidence.

## Disposition

RECORD_ONLY (bounded negative on scheduling specifics). No XML changes.

## Unresolved

- Interrupt/callback context and refresh cadence for FFFF2CAC/FFFF2CAE.
- Whether readers can observe mixed-generation values.
