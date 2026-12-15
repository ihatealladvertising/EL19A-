# EL19A query RAM producer trace V3 — default writes and source-path correction

Date: 2026-12-05  
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058  
Pinned annotated LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

V3 adds the previously missed default write to FFFF13D8. V2 remains valid for the FFFF85AC alternate-writer paths, but this V3 report is the current consolidated handoff.

## 1. Both query words have a default 0x20 write in sub_28C36

- **FFFF196C:** at 0x29048, `sub_28C36` stores R2=0x20 through base FFFF1860 with index 0x43<<2 = 0x10C.
- **FFFF13D8:** at 0x29A2C, `sub_28C36` stores R2=0x20 through base FFFF1054 with word offset 0x384.

These are default/floor writes in the same routine, not proof of a physical value.

## 2. Scheduled producer refresh in sub_3964C

At 0x3964C, GBR is set to FFFF859C:
- 0x39652 reads UWORD FFFF85AC (GBR+0x10), clamps to a minimum of 0x20, and 0x39664 stores to FFFF1054+0x384 = **FFFF13D8**.
- 0x39666 reads UWORD FFFF85C2 (GBR+0x26), clamps to a minimum of 0x20, and 0x39678 stores to FFFF1860+0x10C = **FFFF196C**.

The function pointer at 0x21890 (entry index 5 in the table at 0x2187C) points to sub_3964C. sub_20DCE dispatches 122 callbacks from the INT_TRAPA62 state-update path. This is a scheduled callback relationship; exact cadence and ordering against other writers/consumers remain open.

## 3. FFFF85AC alternate writers — four observed paths

1. **Computed conditional update:** sub_69B24 at 0x69B6E writes a helper-derived UWORD to FFFF85AC. GBR=FFFF8534; word displacement 0x3C resolves to +0x78. It is gated by ROM byte 0x8CD3.bit7 and uses UWORD[0x9534], U32[FFFF2150+0xAC8] after arithmetic shifts, and sub_21AC0; the result is upper-clamped to UWORD range.
2. **Status clear A:** sub_B3864 at 0xB389C writes zero to FFFF85AC. It requires 0x8CD3.bit7 set, 0x87C8.bit7 set, and FFFF3616+6.bit2 clear.
3. **Status clear B:** sub_B38B2 at 0xB38DE writes zero to FFFF85AC. It requires 0x8CD3.bit7 set, 0x87C8.bit7 clear, and FFFF3616+6.bit2 clear.
4. **Snapshot copy:** the previously documented sub_20DCE 40-byte copy maps source FFFF85D4 into destination FFFF85AC; FFFF85D4 is derived from U16[FFFF8596] >> 4.

The status dispatcher around 0xB04D2 selects sub_B38B2 for status 0x4A60 and sub_B3864 for status 0x4A80. Both clear the source to zero; sub_3964C subsequently floors that zero to 0x20 if it observes it. The four paths have not been ordered against each other; no exclusive source or physical unit can be assigned.

## 4. FFFF85C2 producer remains unresolved

The only producer-side source read established here is UWORD FFFF85C2 (GBR FFFF859C+0x26) at 0x39666. No writer or physical domain is established. The `dword_85C0+2` symbol in the displacement expression is an address-offset anchor, not a ROM constant substituted for the RAM value.

## 5. Census boundary

The WO65118 xref marks the indexed stores at 0x29048, 0x29A2C, 0x39664 and 0x39678 as `index_not_provable`; manual instruction tracing resolves their exact targets. The index also misses the 0xB38DE store and the snapshot-copy writer. It is therefore not a complete global alternate-writer census.

For the fixed offsets examined, the identified writes are:
- FFFF13D8: default 0x20 at 0x29A2C; callback refresh at 0x39664.
- FFFF196C: default 0x20 at 0x29048; callback refresh at 0x39678.

Dynamic aliases, copy paths, and runtime freshness remain subject to broader coverage. Do not interpret “two identified fixed-offset writes” as proof that no other runtime writer exists.

## 6. v7 constraints

- Treat FFFF13D8 and FFFF196C as UWORD raw query values with lower clamp/default 0x20.
- Apply only the proven reader-specific helper multiplier; no RPM/load/temperature promotion.
- Keep map × dimension × reader × exact query operand joins.
- Successor-only affected views: 0x0A0E2 Y; 0x0AFF2 X/Y; 0x0B012 Y; 0x0B112 Y; 0x0B212 Y.
- Keep 0x0ADF2's constant surface and static raw axes unchanged.
- Do not modify v6 or production XML in this work.
