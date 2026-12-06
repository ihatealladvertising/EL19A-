# EL19A UNM_155 / UNM_156 / UNM_161 — scalar offset and threshold gates in loc_67D94 V1

**Target:** EL19A / FID 8CMCKRN5 / SH7058 big-endian  
**Pinned disassembly:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Parent:** WO90043  
**Disposition:** one UBYTE subtractive scalar, two independent UWORD thresholds, and one UWORD zero threshold are read by the same state routine. These are not a 2×1 calibration curve.

## Target data

| ID | Address | Target value | EL13A comparison |
|---|---|---:|---:|
| UNM_155 | `0x11370` | UBYTE `0xFF` | `0x00` |
| UNM_156A | `0x113C4–0x113C5` | UWORD_BE `0x015E` | `0x0000` |
| UNM_156B | `0x113C6–0x113C7` | UWORD_BE `0x02FC` | `0x0000` |
| UNM_161 | `0x11738–0x11739` | UWORD_BE `0x0000` (the changed byte is low byte at `0x11739`) | `0x0019` |

The pinned LST data blocks confirm:
- `0x11370 = FF`;
- `dword_113B4+0x10 = 01 5E` and `+0x12 = 02 FC`;
- `dword_1171C+0x1C = 00 00` at `0x11738).

## Reader attribution correction

The frozen UNM rows attribute these reads to `sub_67D0C` and/or the literal-pool locations `0x68000`, `0x6800C`, `0x68014`, `0x68018`. Those are not the actual data-reader PCs. `sub_67D0C` is a separate short RAM-initialization routine ending at `0x67D60`. The readers are in the later routine beginning at `loc_67D94`:
- UNM_161 pointer load at `0x67E28`, UWORD read at `0x67E2E`;
- UNM_155 pointer load at `0x67E5A`, UBYTE read at `0x67E60`;
- UNM_156A pointer load at `0x67ED2`, UWORD read at `0x67ED8`;
- UNM_156B pointer load at `0x67F20`, UWORD read at `0x67F22`.

The addresses `0x68000), `0x6800C), `0x68014), and `0x68018` are literal-pool entries holding pointers to the target data.

## UNM_161 — zero UWORD gate

At `0x67E2E`, the routine reads UWORD `0x11738 = 0` and compares it with UWORD query `FFFF84FE` at `0x67E30). If the query is greater than zero, it branches to `loc_67E8E), which sets R6 to zero and bypasses the subsequent adjustment path. Only query value zero continues through the additional state and calculation gates.

Thus the target's changed low byte makes the full UWORD threshold zero; the code does not read `0x11739` as an independent UBYTE.

## UNM_155 — unsigned subtractive offset in a capped calculation

The routine reads UBYTE `0x11370 = 0xFF` at `0x67E60`. In the same path it reads UWORD `FFFF84E2` and UBYTE `0x11384`. The pinned LST data block shows `U8[0x11384]=0x00`. Their product is therefore zero, and `sub_21AC0` is called with denominator R0=`100` and numerator R1=`0`, returning quotient zero.

The caller subtracts the zero-extended UBYTE `0xFF` from that quotient, producing `−255`. It then compares this negative candidate with `U16[FFFF1026] − R13`, selects the smaller candidate, and clamps negative results to zero. Thus this target path stores `FFFF1700=0`; it then adds that zero to R13, caps at `0xFFFF`, and stores the unchanged/capped R13 value at `FFFF1702`.

Therefore UNM_155 is read as an unsigned subtractive offset of 255, not as signed `−1`; together with the adjacent zero factor at `0x11384`, it forces the adjustment term to zero on this path.

## UNM_156 — two independent threshold comparisons feeding a state bit

The routine reads `U16[0x113C4] = 0x015E` at `0x67ED8) and compares it against `U16[FFFF84FE]`:
- if `FFFF84FE < 0x015E`, it sets bit 5 in the local state byte and writes that byte to `FFFF34C1−0x15 = FFFF34AC` at `0x67F34`;
- if `FFFF84FE >= 0x015E`, it follows the alternate checks beginning at `loc_67EF8`.

On one of those alternate paths, the routine reads `U16[0x113C6] = 0x02FC` at `0x67F22) and compares it with UWORD `FFFF1052`:
- if `FFFF1052 > 0x02FC`, it branches to `loc_67F3C` without clearing bit 5;
- otherwise it reaches `loc_67F2A), clears bit 5, and writes the updated state byte to `FFFF34AC`.

These are two distinct comparisons against different operands. The available evidence does not justify treating the values as a conventional lower/upper pair or assigning physical units. Subsequent code compares `FFFF34AC.bit5` with a bit-7 state at `FFFF3489` and may clear both; preserve that additional gate.

## Conclusion and disposition

UNM_155 is an unsigned byte offset of `0xFF) in a quotient-minus-offset calculation. UNM_156 consists of two independent UWORD thresholds (`0x015E`, `0x02FC`) feeding conditional set/clear logic for `FFFF34AC.bit5`. UNM_161 is a UWORD zero threshold at `0x11738) that gates the same routine using query `FFFF84FE`.

Keep these as separate scalar/threshold objects, not a 2×1 curve. The inventory's reader-function and pointer-literal PCs require correction; the frozen inventory itself remains unchanged. No physical meanings or XML edits are made.

**Confidence:** HIGH for bytes, reader PCs, query operands, comparisons and RAM effects; MEDIUM for the complete call/reachability context of `loc_67D94`; LOW / unresolved for physical meaning.

**No-repeat boundary:** do not repeat the scalar and threshold values or their immediate comparisons. Reopen only for the external producer/domain of `FFFF84E2`, `FFFF84FE`, `FFFF1052`, or the state bits.
