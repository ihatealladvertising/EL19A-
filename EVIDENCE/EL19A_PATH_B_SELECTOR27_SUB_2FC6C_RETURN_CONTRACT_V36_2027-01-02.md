# Path-B State-6 selector-0x27 sub_2FC6C return contract — V36

Date: 2027-01-02  
Status: RECORD_ONLY; full flash chain remains NO-GO.  
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Dispatch condition

V18's count-below-2 State-6 primary-selector map dispatches primary selector `0x27` to `sub_2FC6C` at `0x2FC6C` (dispatcher compare/target load/call at `0x2C532–0x2C53A`). The child reads the secondary selector byte from `FFFF8004` (`FFFF8003+1`) at `0x2FC6E`.

- Secondary `1` enters the first child path at `loc_2FC88`.
- Secondary `2` enters the second child path at `loc_2FD90`.
- Any other secondary byte tail-branches to `sub_30830(R4=0x27,R5=0x11)` at `0x2FC82–0x2FC86`.

## Secondary selector 1 — validation-error returns versus explicit success 1

### Validation gates

The secondary-1 route evaluates these conditions in order:

1. `FFFF99F1.bit7` must be set. If clear, the generic error call is `sub_30830(R4=0x27,R5=0x21)` (`0x2FC94–0x2FC9E`).
2. `U8[FFFF8602+0x0B].bit5` must be clear. If set, generic error tag `R5=0x94` (`0x2FCA0–0x2FCAC`).
3. `U8[FFFF8534+0x56]` must be unsigned greater-than-or-equal to the ROM byte at `0x8F22`. If below, generic error tag `R5=0x92` (`0x2FCAE–0x2FCC0`).
4. `U8[FFFF1D12+0x36]` must be zero. A nonzero value takes generic error tag `R5=0x93` (`0x2FCC2–0x2FCD0`).
5. `U8[FFFF8602] & 0x11` must equal zero. If either tested bit is set, generic error tag `R5=0x95` (`0x2FCD2–0x2FCDE`).
6. `U8[FFFF371E+0x83]` must be zero. A nonzero value takes generic error tag `R5=0x37` (`0x2FCE0–0x2FCF0`).
7. `U32[FFFF844C]` must be less than 2. A value greater than or equal to 2 takes generic error tag `R5=0x36` (`0x2FCF2–0x2FCFC`).

All validation-failure branches converge on `loc_2FCFE`, call `sub_30830(R4=0x27,R5=tag)`, and branch to the child epilogue at `loc_2FD86`. The helper result is not overwritten by the child's remaining instructions.

### Accepted success path

When all gates pass, the child builds a response using the ATU capture register pair and `FFFFB2E0) data, appends response fields, and calls `sub_2B734` at `0x2FD78`. The delay slot copies the helper R0 to R4; the child then calls `sub_31382` at `0x2FD7E`.

After those helpers, the child explicitly loads **`R0=1`** at `0x2FD82` and writes that literal to `U32[FFFF8440]` at `0x2FD84`. The common epilogue (`0x2FD86–0x2FD8E`) preserves R0. Thus the successful secondary-1 path returns exactly **1**, not either helper's result.

### Secondary-1 return classes

- Validation failure: generic `message_update_state` output from `sub_30830` (V20: E2 bit4-set byte or SCI1 SCR1 OR `0x84`), outside 0–8.
- Accepted path: explicit `R0=1`, numerically inside outer states 0–8; semantic meaning remains unassigned.

## Secondary selector 2 — explicit zero errors versus E2-derived response result

### State/progression discriminator

The child reads `U32[FFFF8440]` at `0x2FD98`:

- If it equals 2, execution selects the response route by setting `R2=1` at `loc_2FE14`.
- Otherwise, if it equals 1, execution checks `U32[FFFF844C]` at `0x2FDAC).
  - If `FFFF844C >= 2`, it calls `sub_30830(R4=0x27,R5=0x36)` and then sets `R2=0` in the branch delay slot at `0x2FDBE`.
  - If `FFFF844C < 2`, it composes the four staged bytes `FFFF8005..FFFF8008` into a 32-bit value and compares it with `U32[FFFF8448]` (`0x2FDCE–0x2FDF2`). A match selects the response route. A mismatch increments `U32[FFFF844C]`, stores byte `0x64` at `FFFF371E+0x83`, calls `sub_30830(R4=0x27,R5=0x35)`, then sets `R2=0` and writes zero to `U32[FFFF8440]` (`0x2FDF4–0x2FE12`).
- If `U32[FFFF8440]` is neither 1 nor 2, the child calls `sub_30830(R4=0x27,R5=0x22)`, then sets `R2=0` and writes zero to `U32[FFFF8440]` (`0x2FDA0–0x2FE12`).

The two generic-error branches set `R2=IVECT1` (zero) after the helper call. The `FFFF844C >= 2` branch also sets R2 to zero in its branch delay slot. These routes enter `loc_2FE16` with R2 equal to zero; `extu.b r2,r0` at `0x2FE16` therefore establishes final **`R0=0`**, and the condition at `0x2FE18–0x2FE1A` skips the success response builder. The helper's generic return is intentionally not propagated on these paths.

### Accepted response route

The success route enters `loc_2FE16` with `R2=1`. It appends response marker `'g'` and a status byte, then calls `sub_2B734` at `0x2FE3C`. The delay slot increments R5 only.

After the helper returns:
- `0x2FE40–0x2FE44` sets `U32[FFFF8440]=2`;
- `0x2FE46` reads `U8[FFFF82E2]` into R0;
- `0x2FE48` ORs `0x08` into R0;
- `0x2FE4A` stores the modified byte back to `FFFF82E2).

The child epilogue at `0x2FE4C–0x2FE52` preserves R0. The successful secondary-2 return is therefore **`U8[FFFF82E2] | 0x08`**. The returned byte always has bit 3 set, so its possible numeric values include `0x08`; the source byte's actual domain is not established here. This return class cannot safely be described as wholly outside 0–8.

### Secondary-2 return classes

- Invalid state/progression/header: explicit `R0=0` after helper return (the generic helper result is overwritten).
- Accepted response: `U8[FFFF82E2] | 0x08`, a byte with bit3 set; it may numerically equal 8, and its exact producer domain remains unresolved.

## Function epilogues and outer-state interpretation

The secondary-1 route has its epilogue at `0x2FD86–0x2FD8E`; the secondary-2 route has its epilogue at `0x2FE4C–0x2FE52`. Both preserve R0. The unsupported-secondary path tail-branches to `sub_30830` directly.

The selector-0x27 child is therefore **mixed and numerically overlaps the outer state domain**:
- secondary 1: generic out-of-domain failure returns or explicit 1 on success;
- secondary 2: explicit 0 on rejection or an E2-derived bit3-set response byte on acceptance, which may equal 8;
- unsupported secondary: generic out-of-domain `sub_30830` return.

The State-6 caller stores the raw child R0 in `U32[FFFF821C]`. A value outside 0–8 misses the outer explicit state comparison chain on the next `sub_2B4A4` invocation. Values 0, 1 or 8 numerically enter that comparison domain, but this report does not assign their outer-state semantics. No live failure or malformed transaction is inferred.

No ROM, calibration, XML/XDF, A2L, tooling, ECU state or vehicle hardware was changed or tested. RECORD_ONLY; full flash chain NO-GO.

## Exact listing anchors

- State-6 selector-`0x27` dispatch: `0x2C532–0x2C53A`.
- Secondary selector split and unsupported-secondary helper: `0x2FC6C–0x2FC86`.
- Secondary-1 validation and error tags: `0x2FC88–0x2FCFE`.
- Secondary-1 accepted response, helpers, and explicit `R0=1`: `0x2FD06–0x2FD84`.
- Secondary-1 epilogue: `0x2FD86–0x2FD8E`.
- Secondary-2 state/progression gates and generic errors: `0x2FD90–0x2FE16`.
- Secondary-2 accepted response and `E2 | 0x08` return: `0x2FE16–0x2FE4A`.
- Secondary-2 epilogue: `0x2FE4C–0x2FE52`.
- Generic `sub_30830` and `sub_2B734` return proof: V20.

Disposition: selector `0x27` / `sub_2FC6C` is mixed; returns 0, 1, generic out-of-domain bytes, or an E2-derived bit3-set byte that can numerically equal 8. Do not promote a single global return-domain classification or assign undocumented state semantics. RECORD_ONLY; full flash chain NO-GO.
