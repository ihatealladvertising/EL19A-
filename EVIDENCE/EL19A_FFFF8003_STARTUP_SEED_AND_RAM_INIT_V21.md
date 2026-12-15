# EL19A FFFF8003 startup seed and RAM-range initialization — V21

Date: 2026-12-05
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
Pinned annotated listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## 1. off_13AE8 is used as a RAM-boundary table in sub_2C74E

The five entries at ROM 0x13AE8 are:
- +0x00: FFFF8000
- +0x04: FFFF8471
- +0x08: FFFF9840
- +0x0C: FFFFA072
- +0x10: FFFF2118

In sub_2C74E, PC 0x2C878 loads the table base. PCs 0x2C87A/0x2C87C load the first two entries into R2/R6. The loop at 0x2C884 stores R6 as a U32 to [R2]; 0x2C888 advances R2 by four; 0x2C8B4 reloads the second entry as the upper bound and loops while R2 is below it.

This produces 285 longword stores at FFFF8000, FFFF8004, ... FFFF8470 inclusive. Each store writes U32 FFFF8471. The covered byte range is FFFF8000..FFFF8473 inclusive.

At 0x2C8BA–0x2C8C2, the routine then reads one ROM byte from FID-adjacent address 0x13AB4 (base 0x13A98 + 0x1C) and overwrites only byte FFFF8000. Therefore the initialized bytes at FFFF8001..FFFF8003 retain the low three bytes of the fill value FF FF 71; specifically, **FFFF8003 is initialized to 0x71**.

This is a static startup/initialization seed. It is not proof that 0x71 remains the live command selector after message processing begins, nor proof of the transport that later updates FFFF8003.

## 2. Related RAM initialization in sub_2C634

The preceding initialization path at 0x2C634 uses additional boundary symbols relative to GBR=FFFF3B86:
- off_13B00 = FFFF8478 as start
- off_13B1C = FFFFB614 as end
- writes U32 zero (IVECT1) every four bytes while the destination is below the end
- then uses off_13B08 = FFFF1000 as a second start and off_13AFC = FFFF3B86 as end, again writing U32 zero every four bytes

It subsequently calls sub_5CF44, configures SCI1 control, and calls sub_2C74E. The ordering shows that these are part of a broader memory/peripheral initialization sequence. The ranges should not be reinterpreted as a command packet layout solely from their addresses.

## 3. FFFF8003 dispatch remains a read-side use

The inspected read-side uses remain:
- sub_2C220 reads FFFF8003 and dispatches selector 0x34 to sub_2C574.
- sub_2C74E reads FFFF8003 after its polling/checksum path and dispatches 0x34 to sub_2C574.
- sub_31070 reads FFFF8003 and tests for 0x34.
- sub_30B2C reads the adjacent FFFF8004 field in a related command/state branch.

V21 identifies the initialization value but not the runtime producer. The exact producer may be an indirect or indexed write into the initialized RAM region; this remains open. SCI1 transmit-side activity remains proven, but an SCI1 RDR1-to-FFFF8003 copy is not.

## 4. Generic copy helper boundary

sub_2245C at 0x2245C is a byte-copy helper, not a longword-copy helper:
- R0 = byte count
- R1 = destination
- R2 = source
- Copies forward byte-by-byte using post-increment on R2 and stores at R1 offsets 0..3, advancing R1 by four per group.
- Returns immediately for R0=0.

Some inspected callers in the 0x20Dxx initialization routine copy between local structures or known RAM blocks, including FFFF1000 -> FFFF102A (0x28 bytes) and FFFF1C6C -> FFFF1C72 (0x2A bytes). These particular copies do not target FFFF1E54..FFFF1E6F. The helper has many additional references/callers; a complete argument-provenance census is not claimed here.

The separate copy_longwords_by_size helper at 0x21F3C is a variable-length longword copy using R0 length, R1 destination and R2 source. It is distinct from sub_2245C.

## 5. Open items

1. Trace all runtime writers to FFFF8003, including computed pointers, indexed stores and indirect callbacks; distinguish the 0x71 initialization seed from later live selector updates.
2. Resolve the code/data role of the FFFF8478 RAM entry reached by the indirect call at 0x2C8C6, and the earlier sub_5CF44 operation.
3. Map all callers and invocation contexts of sub_2C74E/sub_2C220, including whether the command dispatch can run during INT_TRAPA62's service loop.
4. Continue a destination-aware census of sub_2245C and other generic copy/fill helpers, specifically checking for any destination span intersecting FFFF1E54..FFFF1E6F.
5. Keep FFFF1E64.bit0 startup value and first eligible-call state unresolved. Preserve the V17 distinction: FFFF1E55 is not FFFF1E64.bit0.

## 6. Guardrails

No RPM, Hz, elapsed-time or physical signal interpretation. No XML, ROM, LST, A2L, scanner or production-definition changes. Preserve all six successor-only axis corrections and leave 0x0ADF2 unchanged. WO90091 remains independent.
