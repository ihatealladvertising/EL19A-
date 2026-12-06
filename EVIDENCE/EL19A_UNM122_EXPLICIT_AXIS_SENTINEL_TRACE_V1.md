# EL19A UNM_122 — zero 8-point explicit-axis curve becomes signed -128 sentinel V1

**Target:** EL19A / FID 8CMCKRN5 / SH7058 big-endian  
**Pinned disassembly:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Parent:** WO90043  
**Disposition:** target-read 8×1 UBYTE zero curve with a proven explicit raw axis; interpolation result is exactly zero and is centered to signed `-128`, which is consumed by a positivity gate. Physical meaning unresolved.

## Target data and axis

UNM_122 is `0x0F0C2–0x0F0C9`, 8×1 UBYTE:
- EL19A table: `00 00 00 00 00 00 00 00`.
- EL13A comparison table: `80 80 86 8D A1 B2 B4 C0`.

The pinned listing data block `dword_F0B8` shows `0x0F0C2–0x0F0C9` as eight zero bytes. The target caller loads:
- table pointer `0x0F0C2` from `off_40C60` at `0x40AD6`;
- explicit axis pointer `0x0E3B3` from `off_40C64` at `0x40ADE`.

The eight raw UBYTE axis values at `0x0E3B3–0x0E3BA` are:

`26 30 33 36 3A 3C 3D 40` (hex), or `38,48,51,54,58,60,61,64` (decimal).

They are strictly increasing. The axis is an explicit target-side breakpoint vector, not an inferred physical axis.

## Query and interpolation contract

At `0x40AD8–0x40AE0`, the query is derived from UWORD `FFFF1478`:
- zero-extend UWORD `FFFF1478`;
- shift right eight, then right one;
- resulting UBYTE query is `q = U16[FFFF1478] >> 9`.

At `0x40AE4`, the caller invokes `sub_22EFC` with R4=`0x0F0C2` (table), R5=`0x0E3B3` (axis), and R6=query. `sub_22EFC` calls `sub_233CC`, which searches raw UBYTE breakpoints from index 7 downward and supplies an interval/fraction to `sub_231C8). The observed helper path is an eight-point explicit-axis interpolation; endpoint/equality paths return an endpoint value. The exact physical meaning of the query and axis is not established.

Because all eight table values are zero, every endpoint and every interior interpolation result is exactly zero for any query handled by the helper.

## Result transform and first consumer

- The UBYTE result is zero-extended at `0x40AE8`, then centered by subtracting `0x80` at `0x40AEA`.
- The value is lower-bounded at signed `-128` and stored as SBYTE at `FFFF1000+0x1E = FFFF101E` at `0x40AFE`. With table result zero, the stored value is exactly `-128`.
- The first consumer is at `0x40B38`: the routine reads this signed byte and executes `cmp/pl` at `0x40B3A`. The `bt loc_40BC8` at `0x40B3C` is taken only for a positive value. The target's `-128` is not positive, so that branch is not taken; subsequent gates (including `r14.bit4`) determine the remaining path.

Thus the zero vector does not merely produce a zero-valued sink: it becomes the signed-minimum sentinel `-128` and makes the immediate positive predicate false.

## Unresolved boundaries and disposition

- The source of `FFFF1478` is computed earlier in `sub_40790`; its physical domain is unresolved.
- The function-level conditions controlling entry to the `0x40AD6` table call and the later `r14.bit4` gate remain branch-specific; do not generalize the path to all executions.
- The role of `FFFF101E` and downstream consumers beyond the first positivity gate remain unresolved.
- No V7 XML object exists at `0x0F0C2`. The proven explicit axis could support a raw 8×1 representation with the eight raw breakpoint values, but the all-zero target payload and signed-minimum result make it a non-tunable/provisional object until its function is understood. No XML change is made.

**Confidence:** HIGH for table payload, explicit axis bytes, query source/shift, helper chain, zero result, signed `-128` transform and first consumer; LOW / unresolved for physical meaning and full function semantics.

**No-repeat boundary:** do not repeat the eight zero values or raw axis. Reopen only if producer/consumer evidence changes the semantic disposition.
