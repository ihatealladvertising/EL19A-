# EL19A query RAM producer trace V2 — FFFF13D8 / FFFF196C

Date: 2026-12-05  
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058  
Pinned annotated LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

V2 supersedes V1's incomplete FFFF85AC writer inventory. V1 remains historical; no physical-unit claims are introduced.

## 1. Query-word producer: sub_3964C

At 0x3964C, the routine saves GBR, loads FFFF859C at 0x3964E, and sets GBR=FFFF859C at 0x39650.

| PC | Source | Transform | Store |
|---|---|---|---|
| 0x39652–0x39664 | UWORD [FFFF859C+0x10] = FFFF85AC | unsigned floor at 0x20 | UWORD [FFFF1054+0x384] = FFFF13D8 |
| 0x39666–0x39678 | UWORD [FFFF859C+0x26] = FFFF85C2 | unsigned floor at 0x20 | UWORD [FFFF1860+0x10C] = FFFF196C |

Exact effective-address arithmetic:
- FFFF1054 + 0x384 = **FFFF13D8**.
- FFFF1860 + 0x10C = **FFFF196C**.

Both outputs are UWORD raw query values with a proven lower clamp of 0x20. This is not evidence of RPM, load, temperature, or another physical unit.

## 2. Invocation path

The callback pointer table starts at 0x2187C; entry at 0x21890 (zero-based entry 5) is `loc_3964C`. `sub_20DCE` is the INT_TRAPA62 state-update routine and invokes 122 callbacks through this table. This proves scheduled callback membership, not exact timebase or ordering relative to all consumers and writers.

## 3. FFFF85AC source and alternate writers

The source UWORD FFFF85AC is not a single-producer snapshot field. The previous four-path list conflated FFFF85AC with neighboring source-bank words. Correct destination reconciliation is appended below; this report's old writer inventory is superseded for FFFF85AC.

| Path | PC(s) | Write behavior | Conditions / evidence |
|---|---|---|---|
| Computed update | sub_69B24, 0x69B6E | Writes helper-derived UWORD to FFFF8570 | GBR=FFFF8534; opcode C1 1E encodes word displacement 0x1E, effective byte offset +0x3C. ROM byte 0x8CD3.bit7 must be set. Inputs include UWORD[0x9534], U32[FFFF2150+0xAC8] (arithmetically shifted), and sub_21AC0. Result is upper-clamped to UWORD range. |
| Status clear A | sub_B3864, 0xB389C | Writes 0 to FFFF8570 | GBR=FFFF8534; `word_8570-h'8534` is effective byte offset +0x3C, encoded as C1 1E. Requires 0x8CD3.bit7 set, 0x87C8.bit7 set, and FFFF3616[6].bit2 clear. |
| Status clear B | sub_B38B2, 0xB38DE | Writes 0 to FFFF8570 | indexed byte offset 0x3C from FFFF8534. Requires 0x8CD3.bit7 set, 0x87C8.bit7 clear, and FFFF3616[6].bit2 clear. |
| Snapshot copy | sub_20DCE path | Copies source FFFF85D4 into destination FFFF85AC | Previously documented 40-byte snapshot copy; FFFF85D4 is itself derived from U16[FFFF8596] >> 5. |

The two status-clear helpers are selected by the status dispatcher around 0xB04D2:
- second-phase event 0x4A80 selects `sub_B38B2` at 0xB0528;
- second-phase event 0x4A60 selects `sub_B3864` at 0xB0532.

Both clear FFFF85AC to zero. The downstream `sub_3964C` floor then maps a zero source to query value 0x20 if that value is still present when the callback runs.

The computed update and two status-clear stores above target FFFF8570, not FFFF85AC. The FFFF85D4-to-FFFF85AC snapshot copy is separately confirmed in `sub_20DCE`: at 0x20F06–0x20F0A it calls `sub_21FFC` with R2=FFFF85C4, R1=FFFF859C, and length 0x28; source+0x10 therefore maps FFFF85D4 to FFFF85AC. The distinct 0x60-byte bulk copy FFFF8534 → FFFF84D4 is a separate operation.

## 4. FFFF85C2 source remains unresolved

`sub_3964C` reads UWORD FFFF85C2 (GBR FFFF859C + 0x26) and stores its floored value to FFFF196C. No writer or producer/domain for FFFF85C2 is established by this pass. The ROM symbol `dword_85C0+2` in the effective-address expression is an offset anchor; it does not make the RAM source a ROM constant.

FFFF196C also has an earlier 0x20 write at 0x29048 in `sub_28C36`; `sub_3964C` later writes the clamped FFFF85C2 value.

## 5. Index reconciliation and limits

The WO65118 RAM xref marks relevant indexed stores as `index_not_provable`, including 0x29048, 0x39664, and 0x39678. Manual instruction tracing resolves these exact addresses. The xref's 0x69B6E and 0xB389C sites are not FFFF85AC writers after effective-address correction: they update FFFF8570; 0xB389E updates FFFF8562. The earlier purported 0xB38DE FFFF85AC write is likewise FFFF8570. Therefore the global index is not a complete alternate-writer inventory.

For FFFF13D8, 0x39664 is a proven writer; a complete search of all dynamic/indexed aliases is still outstanding. For FFFF196C, 0x29048 and 0x39678 are proven writers; dynamic aliases remain subject to census.

## 6. v7 integration constraints

- Keep FFFF13D8 and FFFF196C as UWORD raw query values with a lower clamp of 0x20; physical domains remain unresolved.
- Use only the exact reader-specific helper multiplier. Do not propagate physical units by shared axis address.
- Preserve map × dimension × reader × exact query operand joins.
- Mandatory successor-only affected views remain: 0x0A0E2 Y; 0x0AFF2 X/Y; 0x0B012 Y; 0x0B112 Y; 0x0B212 Y.
- Keep 0x0ADF2's constant surface and static raw axes unchanged.
- Do not modify v6 or production XML in this work.


## Additive effective-address erratum (2026-12-29)

On SH7058, GBR-relative `mov.w Rm,@(disp,GBR)` scales the encoded displacement by two. The human-readable symbol expression (`word_8570 - 0x8534 = 0x3C`) is the effective byte offset; the opcode carries `disp=0x1E`. Therefore `C1 1E` with GBR=FFFF8534 writes FFFF8570, while `C1 17` writes FFFF8562. This must not be reinterpreted as FFFF85AC (`FFFF859C+0x10`).

The direct source-bank writers at `sub_69B24:0x69B6E`, `sub_B3864:0xB389C/0xB389E`, and `sub_B38B2:0xB38DA/0xB38DE` update FFFF8570 and/or FFFF8562. They are not FFFF85AC writers. The purported `sub_20DCE` FFFF85D4 → FFFF85AC bulk-copy link is not supported by the inspected `sub_20DCE` listing; retain FFFF85AC's producer as unresolved pending an exact destination-proven copy/write.

Event selectors in the second-phase dispatcher: `0x4A80 → sub_B38B2`; `0x4A60 → sub_B3864` (blocked on pinned f501 by ROM[0x87C8].bit7=0).

## Copy/shift closure — FFFF85AC snapshot source (2026-12-29)

The source copy is not the 0x60-byte FFFF8534 → FFFF84D4 operation. `sub_20DCE` separately invokes `sub_21FFC` at 0x20F08 with R2=FFFF85C4, R1=FFFF859C, and R0=0x28 (40 bytes). The unrolled longword-copy helper preserves byte offsets, so source FFFF85D4 at +0x10 becomes destination FFFF85AC at +0x10.

`sub_3470C` sets GBR=FFFF8594; reads U16 FFFF8596 at 0x3471A; shifts the value right four into R13; later executes `shlr r0` at 0x34758 before storing to FFFF85D4 at 0x3475C. Therefore the stored value is `U16[FFFF8596] >> 5`, not `>> 4`.

This preserves the timer/counter-derived raw query lineage for FFFF85AC, while the direct `sub_69B24` and event-handler stores previously attributed to FFFF85AC are corrected to FFFF8570 and/or FFFF8562. Physical timer units and any RPM conversion remain unresolved.