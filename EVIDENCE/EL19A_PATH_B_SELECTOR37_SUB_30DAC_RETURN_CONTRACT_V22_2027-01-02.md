# Path-B selector-0x37 sub_30DAC return contract — V22

Date: 2027-01-02  
Status: **RECORD_ONLY**; full flash chain remains **NO-GO**.  
Target: stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.  
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
Primary listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Scope and dispatch

The State-6 dispatcher routes primary selector `0x37` to `sub_30DAC@0x30DAC` in its count-dependent tree. This pass resolves the child’s final `R0` classes and the flag polarity at its entry branches. No semantic name is assigned to the FFFF8444/45 control bytes.

`sub_30DAC` sets `GBR=FFFF8440`, so:
- byte offset +4 is `FFFF8444`,
- byte offset +5 is `FFFF8445`.

These are distinct from the other status byte `FFFF82E4`, which is read/written by shared helper `sub_2B792`.

## Branch polarity and return paths

The two early gates use `TST #2` followed by `BT/S`. On SH-2, BT is taken when the T bit is one; TST sets T when the masked result is zero. Thus these branches are taken when the tested bit is **clear**, not set.

### A. FFFF8444.bit1 clear → helper return with explicit out-of-domain values

At `0x30DB6–0x30DBA`, if `FFFF8444.bit1=0`, control branches to `loc_30E24`.

That route:
- copies two staged bytes from `FFFF8005/6` into the `FFFF8448` workspace at offsets +8/+A;
- combines them into the word at `FFFF8454`;
- clears `FFFF8445.bit0`;
- sets `FFFF8444.bit1`;
- calls `sub_2B792` at `0x30E46` with `R4=0x37`, `R6=IVECT1=0), and `R5=0x78`.

For this nonzero-R4 / zero-R6 call, `sub_2B792` has two returns:
- If E3.bit3 is clear, it sets E3.bit3 and enters `loc_2B7FC`; it constructs a response and sets `R0=0x0A` at `0x2B80E`.
- If E3.bit3 is set, it tests the word at `FFFF82EE` (the `aDum+2` field). If that word is zero, it also takes `loc_2B7FC` and returns `0x0A). If it is nonzero, it returns `FFFF82E4 | 0x80` from `loc_2B814–0x2B818`.

Both possible results are outside outer states 0–8: literal 10, or a byte with bit 7 set. `sub_30DAC` makes no later assignment to `R0` on the `loc_30E46` route; it returns that helper result through `loc_30E50).

### B. FFFF8444.bit1 set; FFFF8445.bit1 clear → test FFFF8445.bit0

When the first test falls through, the child reads `FFFF8445` at `0x30DBE`. If `FFFF8445.bit1=0`, the second `TST #2` / `BT/S` enters `loc_30DF8`.

At `0x30DFA`, `TST #1` / `BT` branches to `loc_30E46` when `FFFF8445.bit0=0). That again calls `sub_2B792` with `R4=0x37), `R6=0), and returns one of the explicitly out-of-domain values from Path A.

If `FFFF8445.bit0=1`, the child instead:
- calls `sub_2B792` with `R4=0), `R6=0);
- invokes `sub_30830` with `R4=0x37), `R5=0x91);
- clears `FFFF8444.bit1`;
- reads `FFFF8445), ANDs it with `0xFD`, writes it back, and returns that masked byte at `0x30E1E–0x30E22).

The final return is therefore `FFFF8445 & 0xFD`, preserving all other bits. It is not proven to be restricted to 0–8.

### C. FFFF8444.bit1 set; FFFF8445.bit1 set

If the second `TST #2` also falls through, the child:
- calls `sub_2B792` with `R4=0), `R6=0);
- appends response byte `0x77` ('w') and calls `sub_2B734`;
- sets `U32[FFFF8440]=4`;
- clears `FFFF8444.bit1`;
- reads `FFFF8445), ANDs it with `0xFD`, writes it back, and returns that masked byte.

The child’s final `R0` is again `FFFF8445 & 0xFD`, not the earlier `sub_2B792` or `sub_2B734` result. The `U32[FFFF8440]=4` update is a separate count/progression field; it does not replace the child return stored by the State-6 caller.

## Return-domain summary

| Entry condition | Child final R0 | Classification |
|---|---|---|
| `FFFF8444.bit1=0` | `0x0A` or `FFFF82E4 | 0x80` | Definitely outside outer states 0–8 |
| `FFFF8444.bit1=1`, `FFFF8445.bit1=0`, `FFFF8445.bit0=0` | `0x0A` or `FFFF82E4 | 0x80` | Definitely outside outer states 0–8 |
| `FFFF8444.bit1=1`, `FFFF8445.bit1=0), `FFFF8445.bit0=1` | `FFFF8445 & 0xFD` | Raw byte; not proven in-domain |
| `FFFF8444.bit1=1`, `FFFF8445.bit1=1` | `FFFF8445 & 0xFD` | Raw byte; not proven in-domain |

SH branch polarity is material: the `BT/S` at `0x30DBA` is the **clear**-bit route, and the `BT/S` at `0x30DC2` is also the **clear**-bit route.

## Outer-state consequence and limits

The State-6 caller stores the final child `R0` to `U32[FFFF821C]`. The next outer `sub_2B4A4` invocation recognizes 0–8 only:
- Path A values 10 / bit7-set status are guaranteed no-match values.
- The two Path B/C `FFFF8445 & 0xFD` returns are unclassified until the remaining writer/producer contract for `FFFF8445` is closed.

As in V19/V20, a no-match exit at `0x2B72A` is a static control-flow result, not proof of a runtime lockup. An intentional sentinel/idle convention remains possible. No live command/response or flash action is observed.

## Exact listing anchors

- Parent selector-`0x37` routes: `0x2C496–0x2C52A`.
- Child entry, E4/E5 gates and first helper call: `0x30DAC–0x30DD0`.
- E4.bit1-clear staged-data route and special helper return: `0x30E24–0x30E50`.
- E5-bit gated branch / masked E5 returns: `0x30DF8–0x30E22`.
- Helper `sub_2B792` and its R4-zero / R4-nonzero return split: `0x2B792–0x2B822`.
- Outer-state no-match exit: `0x2B4A4–0x2B72A`.

**Disposition:** selector-`0x37` has guaranteed out-of-domain returns on its special R4=0x37 helper paths, and a raw FFFF8445-derived return on its remaining paths. The raw-byte branch remains open pending FFFF8445 writer/producer analysis. RECORD_ONLY; full flash chain NO-GO.
