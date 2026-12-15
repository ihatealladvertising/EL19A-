# EL19A query-source provenance — UWORD FFFF98D8 (V2)

**Status:** Snapshot path and both FFFF998E writer alternatives identified. The principal FFFF2284 source is now traced to a target-side weighted lookup/clamp cascade; some upstream inputs and runtime ordering remain unresolved.

## Pinned target and evidence

- ROM: VERSA f501.bin
- ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
- Annotated V16 LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
- Corrected opcode/effective-address xref blob: 2e7771338842e6700874ca00bfafea5fe8f1ceee
- Address correction report: EL19A_FFFF2284_2286_GBR_ADDRESS_CORRECTION_V1.md

## FFFF98D8 consumer and snapshot producer

The active FFFF345E producer reads UWORD FFFF98D8 at PC 0x7001C in sub_6FF48. A second direct reader is at 0x70354 in sub_70168.

The value is copied into FFFF98D8 by sub_20DCE at PC 0x20F48:
- Source start: FFFF9916
- Destination start: FFFF9860
- Length: 0xB6 bytes
- Offset of destination FFFF98D8: +0x78
- Corresponding source: FFFF9916 + 0x78 = FFFF998E

Thus the exact field transfer is UWORD FFFF998E -> UWORD FFFF98D8. Transfer mechanics and byte range are reused from WO65103. The schedule does not prove this snapshot always refreshes before every consumer.

## FFFF998E writer path 1 — UWORD FFFF2284 copied at 0x6CA36

At 0x6CA30, sub_6C4DC reads UWORD FFFF2284 using R6=FFFF2150 and R0=0x134. At 0x6CA2E the register offset is constructed from 0x4D << 2. The later store at 0x6CA36 writes R2 to UWORD FFFF9916+0x78 = FFFF998E. This path is gated by the status conditions recorded in WO65389.

**New correction:** FFFF2284 is not read-only. The corrected xref and pinned listing establish a direct UWORD writer at 0x6F866:
- GBR=FFFF2150
- PC 0x6F866: raw opcode C1 9A, mov.w r0,@(h'134,gbr)
- Effective address: FFFF2150 + 0x134 = FFFF2284

The LST label loc_6F69E identifies the calculation routine; WO65305 establishes its prologue and GBR/r11 context. The selected R6 value is copied to R0 at 0x6F864 and stored at 0x6F866.

### Source calculation for FFFF2284

The calculation reuses target-side evidence in WO65193 and WO65305:
1. Map 0x0C3D6 at 0x6F6DC produces the Q15 blend weight UWORD FFFF28E6 from the FFFF84EA row query. With the pinned payload, the second query does not affect the result.
2. FFFF1E13.bit3 selects the normal map pair 0x10206/0x10226 or Trustful alternate pair 0x10CC2/0x10CE2. Their results are staged in FFFF2B4E and FFFF2B50.
3. The two curve results are blended using FFFF28E6. The Q15 blend is clamped to UWORD and stored by the instruction at 0x6F7D0. The corrected destination is **FFFF2286**, not FFFF23BC.
4. When FFFF8617.bit3 is set, map 0x10246 supplies a further Q15 factor staged at FFFF29AC; otherwise the factor is 0x8000. This factor is applied to FFFF2286, then the result is multiplied by UWORD FFFF28F8 and bounded against 0x320.
5. The subsequent selection path reads UWORD FFFF9878 and UWORD FFFF278A. When FFFF355E.bit3 is set, it instead loads UWORD FFFF278C at 0x6F862.
6. The selected R6 value is stored to UWORD FFFF2284 at 0x6F866. It is then transformed by the 0x2D7/0x320 arithmetic and sub_21AC0 into UWORD FFFF1000 at 0x6F884.

The raw path and branch inputs are established. No physical unit is assigned to FFFF2284, FFFF2286, or the selected result. Exact upstream producers for FFFF28F8, FFFF278A/278C and the controlling status bits are outside this bounded trace.

## FFFF998E writer path 2 — sub_21AC0 clamp result at 0x6CACA

A separate sub_6C4DC path reads FFFF1908 or FFFF190A under distinct status conditions, calls sub_21AC0, clamps the result to 0x320, and stores the result to UWORD FFFF998E at 0x6CACA. The branch-specific reads and helper callsites are documented in WO65377 and WO65389. This remains a distinct alternative writer; it is not merged with the FFFF2284 copy path.

## Additional reader of FFFF998E

At 0xC21F4, sub_C1F78 reads UWORD FFFF998E and uses it in a separate calculation that writes UWORD FFFF187A at 0xC2228. This is a reader, not a third FFFF998E writer.

## Corrected FFFF2284 / FFFF2286 address interpretation

The corrected xref verifies:
- 0x6F7D0, opcode C1 9B: write UWORD FFFF2286.
- 0x6F7EC, opcode C5 9B: read UWORD FFFF2286.
- 0x6F866, opcode C1 9A: write UWORD FFFF2284.
- 0x6FF60 and 0x70198 read UWORD FFFF2284.

This supersedes the previous interpretations FFFF23BC for 0x6F7D0/0x6F7EC and FFFF23B8 for 0x6F866. WO65401's earlier classification of 0x6F866 as a read/no-writer result is also superseded. See the dedicated address-correction report for the full reconciliation.

## Current source graph

FFFF2286 (weighted curve blend)
  -> optional 0x10246 factor / FFFF28F8 scaling / 0x320 bound
  -> selected UWORD FFFF2284 at 0x6F866
  -> conditional copy at 0x6CA36 -> FFFF998E
  -> sub_20DCE block snapshot at 0x20F48 -> FFFF98D8
  -> max(U16[FFFF84E0], U16[FFFF98D8]) -> U16[FFFF345E] at 0x7002C

A separate FFFF998E writer at 0x6CACA receives the FFFF1908/FFFF190A sub_21AC0 clamp result. Both writers remain conditional. Snapshot freshness and ordering of the writer branches relative to the 0x20F48 copy and later readers are unproven.

## Reused evidence / no-repeat

- WO65103: 0x20F48 block copy bases, length and offset.
- WO65377 / WO65389: both FFFF998E writer paths and the 0xC21F4 read.
- WO65193: C3D6 row-ramp payload, FFFF28E6 Q15 weight and curve crossfade.
- WO65305: selected curve variants, blend and downstream clamp/selection arithmetic.
- WO65275: 0x6F884 FFFF1000 transform/store; source cascade reused.
- WO65803 corrected xref and pinned V16 listing: corrected FFFF2284/2286 effective addresses.
- WO65401 / WO65425 / WO65275: historical address statements retained but superseded at the specific PCs named above.

No broad RAM census was repeated. No calibration XML, donor A2L, conversion, physical unit or RomRaider semantic was promoted.

## Remaining boundary

1. Trace producers for FFFF28F8, FFFF278A/FFFF278C and the controlling gates only when a bounded discriminator is available.
2. Retain the two conditional FFFF998E paths as distinct writer alternatives.
3. Determine whether the FFFF1908/FFFF190A clamp writer or FFFF2284 copy writer most recently updates FFFF998E before each 0x20F48 snapshot.
4. Establish snapshot scheduling relative to the FFFF98D8 consumers.
5. Retain all associated physical domains as unresolved.
