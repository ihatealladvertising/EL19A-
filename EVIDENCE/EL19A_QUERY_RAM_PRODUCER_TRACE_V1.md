# EL19A query RAM producer trace — FFFF13D8 / FFFF196C

Date: 2026-12-05  
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058  
Pinned annotated LST: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Result

The earlier WO90091 statement that the producers of FFFF13D8 and FFFF196C were unresolved is superseded at the immediate-store level. Both are written by `sub_3964C`; FFFF196C also has an earlier 0x20 initialization/default write. Their source words and physical domains are not both resolved, and alternate-writer/freshness coverage remains open.

## Exact producer: sub_3964C

The function prologue at 0x3964C saves GBR, loads FFFF859C into R0 at 0x3964E, then sets GBR=FFFF859C at 0x39650.

| PC | Target RAM word | Source / transform | Evidence |
|---|---|---|---|
| 0x39652–0x39664 | FFFF13D8 | Read UWORD [FFFF859C+0x10] = FFFF85AC; unsigned compare against 0x20; use 0x20 if below; store the resulting UWORD through base FFFF1054 + 0x384 | 0x39652 read; 0x39654–0x3965C floor; 0x39660 move; 0x39662 load FFFF1054; 0x39664 store |
| 0x39666–0x39678 | FFFF196C | Read UWORD [FFFF859C+0x26] = FFFF85C2; unsigned compare against 0x20; use 0x20 if below; store the resulting UWORD through base FFFF1860 + 0x10C | 0x39666 read; 0x39668–0x39670 floor; 0x39672 move; 0x39674 load FFFF1860; 0x39678 store |

The exact effective addresses are therefore:
- FFFF1054 + 0x384 = **FFFF13D8**
- FFFF1860 + 0x10C = **FFFF196C**

Both values are UWORDs with a proven lower clamp of 0x20. This proves the immediate producer and raw storage behavior, not RPM, load, temperature, or any other physical unit.

## Invocation path

The pointer table begins at 0x2187C. Its entry at 0x21890 (zero-based entry 5) is `loc_3964C`. The annotated LST identifies `sub_20DCE` as the state-update routine called from `INT_TRAPA62`; it invokes 122 callbacks through this table. Thus `sub_3964C` is a scheduled callback in that state-update path. This establishes a dispatch relationship, not an exact timebase or freshness guarantee relative to every consumer.

## Additional source lineage: FFFF85AC

The earlier source attribution for FFFF85AC requires correction: the computed update at 0x69B6E writes FFFF8570, not FFFF85AC. The snapshot path is separately confirmed below: sub_20DCE calls sub_21FFC with source FFFF85C4, destination FFFF859C and length 0x28, mapping source FFFF85D4 to destination FFFF85AC.

1. **Direct conditional writer:** `sub_69B24` sets GBR=FFFF8534 at 0x69B2E. If bit 7 of ROM byte 0x8CD3 is set, it reads UWORD [0x9534] and U32 [FFFF2150+0xAC8], performs arithmetic shifts and a `sub_21AC0` helper calculation, clamps the result to UWORD range, and stores it at 0x69B6E via GBR-relative effective byte offset +0x3C = FFFF8570 (opcode C1 1E; encoded disp 0x1E words × 2). The wrapper at 0x69C2A calls `sub_69B24` and then `sub_69C0A`.
2. **Snapshot path already recorded:** the `sub_20DCE` 40-byte snapshot copy maps source FFFF85D4 into destination FFFF85AC. The earlier work identifies FFFF85D4 as U16[FFFF8596] >> 5. This is a distinct write path from the direct `sub_69B24` store.

The direct writer means the earlier timer/counter snapshot lineage is not a complete writer census. The callback ordering, gate freshness, and precedence between these writers are still open. Do not assign a physical unit to FFFF85AC based on either path alone.

## Remaining unresolved source: FFFF85C2

`sub_3964C` reads UWORD FFFF85C2 as the source for FFFF196C, but no producer for FFFF85C2 is established here. The symbol expression at 0x39666 resolves the effective RAM address (GBR FFFF859C + 0x26); the ROM label used in the expression is an offset anchor, not evidence that the RAM source equals a ROM constant. Do not interpret its domain.

## Index reconciliation / limits

The WO65118 RAM byte/bit xref lists the relevant register-indexed accesses as `index_not_provable`, including:
- 0x29048, base FFFF1860, `mov.w r2,@(r0,r3)` (the earlier FFFF196C 0x20 write);
- 0x39664, base FFFF1054, `mov.w r6,@(r0,r2)` (FFFF13D8 producer);
- 0x39678, base FFFF1860, `mov.w r6,@(r0,r2)` (FFFF196C producer).

These rows explain why the earlier fixed-address cross-reference did not expose the stores. Manual instruction-level resolution is stronger than the index's unresolved classification for these exact PCs. It does not establish that every alternate writer has been found: broad indexed/GBR/structure-copy coverage and runtime freshness remain open.

## Consequences for WO90091 and WO90043

- Replace the old “FFFF13D8 and FFFF196C producers unknown” statement with: immediate writers and source operands are now established; FFFF85C2 producer/domain remains unknown; FFFF85AC has at least two writer paths and needs precedence/freshness analysis.
- Keep all helper multipliers as raw query-coordinate transforms. Do not promote FFFF13D8 or FFFF196C to a physical unit.
- The six user-specified v7 map × dimension views remain mandatory and separate: 0x0A0E2 Y; 0x0AFF2 X/Y; 0x0B012 Y; 0x0B112 Y; 0x0B212 Y. Keep 0x0ADF2's existing static raw axes unchanged.
- Do not modify v6 or production XML in this work.


## Additive effective-address erratum (2026-12-29)

On SH7058, GBR-relative `mov.w Rm,@(disp,GBR)` scales the encoded displacement by two. The human-readable symbol expression (`word_8570 - 0x8534 = 0x3C`) is the effective byte offset; the opcode carries `disp=0x1E`. Therefore `C1 1E` with GBR=FFFF8534 writes FFFF8570, while `C1 17` writes FFFF8562. This must not be reinterpreted as FFFF85AC (`FFFF859C+0x10`).

The direct source-bank writers at `sub_69B24:0x69B6E`, `sub_B3864:0xB389C/0xB389E`, and `sub_B38B2:0xB38DA/0xB38DE` update FFFF8570 and/or FFFF8562. They are not FFFF85AC writers. The purported `sub_20DCE` FFFF85D4 → FFFF85AC bulk-copy link is not supported by the inspected `sub_20DCE` listing; retain FFFF85AC's producer as unresolved pending an exact destination-proven copy/write.

Event selectors in the second-phase dispatcher: `0x4A80 → sub_B38B2`; `0x4A60 → sub_B3864` (blocked on pinned f501 by ROM[0x87C8].bit7=0).

## Copy/shift closure — FFFF85AC snapshot source (2026-12-29)

The source copy is not the 0x60-byte FFFF8534 → FFFF84D4 operation. `sub_20DCE` separately invokes `sub_21FFC` at 0x20F08 with R2=FFFF85C4, R1=FFFF859C, and R0=0x28 (40 bytes). The unrolled longword-copy helper preserves byte offsets, so source FFFF85D4 at +0x10 becomes destination FFFF85AC at +0x10.

`sub_3470C` sets GBR=FFFF8594; reads U16 FFFF8596 at 0x3471A; shifts the value right four into R13; later executes `shlr r0` at 0x34758 before storing to FFFF85D4 at 0x3475C. Therefore the stored value is `U16[FFFF8596] >> 5`, not `>> 4`.

This preserves the timer/counter-derived raw query lineage for FFFF85AC, while the direct `sub_69B24` and event-handler stores previously attributed to FFFF85AC are corrected to FFFF8570 and/or FFFF8562. Physical timer units and any RPM conversion remain unresolved.