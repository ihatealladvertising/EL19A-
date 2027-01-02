# Path-B State-6 selector-0x21 and selector-0x22 return contracts — V30

Date: 2027-01-02  
Status: RECORD_ONLY; full flash chain remains NO-GO.  
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Dispatch scope

V18's count-below-2 State-6 primary-selector map dispatches:
- selector `0x21` to `sub_2EF6C` at `0x2EF6C`;
- selector `0x22` to `sub_2E97C` at `0x2E97C`.

The dispatcher stores each returned R0 into `U32[FFFF821C]` in its caller delay slot. This report traces the child function's final R0, not temporary helper returns or response bytes.

## Selector 0x21 — sub_2EF6C

### Direct status-byte exits

The child loads `FFFF9BFF` into R14 at `0x2F042–0x2F046`. SH-2 `TST` sets T when the masked result is zero, so the following `BT` instructions branch when their tested bits are **clear**:

- `TST #0x80` / `BT loc_2F08E` at `0x2F048–0x2F04A` branches directly to the second gate when bit 7 is clear. If bit 7 is set, execution continues to the bit-6 test.
- With bit 7 set, `TST #0x40` / `BT loc_2F080` at `0x2F04C–0x2F04E` calls `sub_2B792(R4=0x21,R5=0x78)` when bit 6 is clear. The child then reloads `FFFF9BFF` at `0x2F08A–0x2F08C`; the helper's R0 is not the child return.
- If both bits are set, neither BT is taken. The block at `0x2F050–0x2F07E` updates related bytes and masks R14 with `0x3F`, writing that reduced value back to `FFFF9BFF`. This clears bit 6 and feeds the subsequent processing path; it is **not** a direct return of the masked value.
- At `loc_2F08E`, `TST #0x40` / `BT loc_2F098` at `0x2F090–0x2F092` continues normal processing when bit 6 is clear. When bit 6 is set, the branch is not taken and `0x2F094` exits through the epilogue, preserving R14 in R0.

Therefore the direct raw-byte return occurs when the byte reaching `loc_2F08E` has bit 6 set:
- initially, bit 7 clear and bit 6 set: raw `FFFF9BFF` value in `0x40–0x7F`;
- after the `sub_2B792` path, if the reloaded `FFFF9BFF` has bit 6 set: raw value in `0x40–0x7F` or `0xC0–0xFF`.

These raw return classes are outside outer states 0–8. If the helper path reloads a byte with bit 6 clear, or the masked update path clears bit 6, processing continues instead of returning the raw byte. The valid producer/domain and meaning of `FFFF9BFF` remain unassigned.

### Explicit R0 = 1 path

The bounded pointer/table validation loop reaches the error edge at `0x2F10E–0x2F120` when its address checks reject the candidate. It calls `sub_30830(R4=0x21,R5=0x12)`, but that helper result is then deliberately superseded:

- `0x2F122`: `R11 = 1`;
- `0x2F124–0x2F128`: `R0 = R11` and branch to `loc_2F138`;
- `0x2F138–0x2F140`: the nonzero R11 condition takes the direct cleanup branch to `loc_2F2F6`.

The child therefore returns explicit **1** on this validation-error route. It does not return the temporary generic `sub_30830` result. This is the only identified selector-0x21 return class inside the outer 0–8 numerical domain; its state meaning is not assigned.

### Generic response exits and epilogue

Other completed response/error paths call:
- `sub_2B734` at `0x2F01E` or `0x2F2E0`;
- `sub_30830` at `0x2F2F2`.

The common epilogue `0x2F2F6–0x2F306` restores stack/GBR/PR and callee-saved registers without assigning R0. Under the V20 generic-return proof, the helper-finalized paths propagate `message_update_state` output: either E2 with bit 4 set (`0x10–0xFF)) or SCI1 SCR1 OR `0x84` (`0x84–0xFF`). Those generic classes are outside outer states 0–8.

The `sub_2B792` calls at `0x2F080` and `0x2F142` are not by themselves child returns: the first is followed by a status-byte reload, while the second continues into the response/data path.

**Selector-0x21 conclusion:** the child has a mixed return contract: raw `FFFF9BFF` byte classes, an explicit `1` validation-error return, and generic out-of-domain message/SCI returns. Do not classify the child globally as out-of-domain, and do not assign meaning to the raw status byte without tracing its producer and valid value domain.

## Selector 0x22 — sub_2E97C

### Generic finalizer paths

The child has one common epilogue at `loc_2EF4C` (`0x2EF4C–0x2EF56`). Most data-response and error/default branches reach it after one of two generic finalizers:

- `sub_2B734`: `0x2EA50–0x2EA58`, `0x2EBD4–0x2EBD8`, `0x2ECAA–0x2ECB2`, `0x2ED8A–0x2ED92`, `0x2EE52–0x2EE5A`, and `0x2EF30–0x2EF34).
- `sub_30830`: `0x2E9B4–0x2E9BA`, `0x2EA7C–0x2EA84`, `0x2EAA6–0x2EAAE`, `0x2ECB8–0x2ECC0`, `0x2ED98–0x2EDA0`, `0x2EE60–0x2EE68`, and `0x2EF48–0x2EF4A`.

These calls do not all represent the final R0 in the child; the special override below occurs after a `sub_2B734` call. The common epilogue itself only adjusts the stack and restores GBR, PR, R14 and R13. It does not normalize R0.

### Selector-0x11 response-marker override

Within the child-primary-selector `0x11` branch, a valid table/data response is finalized by `sub_2B734` at `0x2EA50–0x2EA58). The child then performs an additional gate:

1. At `0x2EA5C–0x2EA60`, it reads the response marker from `FFFF2150 + 0x80B` and compares it with `0x46`.
2. If the marker is not `0x46`, it branches to the common epilogue and preserves the generic helper result.
3. If the marker is `0x46`, it reads `FFFF8460` at `0x2EA68–0x2EA6C`. A zero value takes the generic-return branch; a nonzero value reaches `loc_2EA74`.
4. At `0x2EA74`, the child explicitly loads `R0 = 0x5AA`; the delay-slot store at `0x2EA7A` uses the I-VECT byte at indexed offset `0x5AA` from the `FFFF2150` base. It then returns through the common epilogue.

Thus the marker-match plus nonzero-`FFFF8460` case returns fixed **`0x5AA`**, not the earlier generic `sub_2B734` value. This value is outside outer states 0–8. Its use as an indexed store offset is established; its broader semantic token meaning is not assigned.

### Return-domain conclusion

Every traced completed selector-0x22 path returns either:
- generic `message_update_state` output through `sub_2B734` or `sub_30830`; or
- the fixed `0x5AA` override described above.

By V20, both generic helper families propagate the message-state result without conversion into states 0–8. The fixed `0x5AA` value is also outside that range. No explicit 0–8 return was identified for selector 0x22.

## Outer-state interpretation and limits

The State-6 caller writes child R0 into `U32[FFFF821C]`. On the next outer `sub_2B4A4` invocation, values outside 0–8 miss the explicit state comparison chain and reach its no-match exit. This is a static control-flow consequence, not proof of a live failure or malformed transaction.

Selector 0x21 requires separate treatment because its raw status-byte exits can numerically overlap 0–8, and one validation-error branch explicitly returns 1. Selector 0x22's traced return classes are all outside 0–8. An intentional response-complete/idle sentinel convention remains possible; no such semantics are asserted here.

No selector reception, message transmission, dynamic helper execution, flash erase/program operation, ECU state transition, or hardware event is claimed. No ROM, calibration, XML/XDF, A2L, tooling, ECU state or vehicle hardware changed.

## Exact listing anchors

- State-6 count-below-2 selector dispatch: V18 `0x2C37A–0x2C392`.
- Selector-0x21 entry and status-byte gate: `0x2EF6C–0x2F08E`.
- Selector-0x21 direct raw-byte exit: `0x2F08E–0x2F096`; common epilogue `0x2F2F6–0x2F306`.
- Selector-0x21 validation-error helper and explicit R0=1 override: `0x2F10E–0x2F140`.
- Selector-0x21 response finalizers: `0x2F014–0x2F020`, `0x2F2D8–0x2F2E2`, `0x2F2EE–0x2F2F4`.
- Selector-0x22 entry and primary/secondary dispatch gates: `0x2E97C–0x2E9C4`.
- Selector-0x22 generic response-marker path and `0x5AA` override: `0x2EA50–0x2EA7A`.
- Selector-0x22 common epilogue: `0x2EF4C–0x2EF56`.
- Generic helper return proof and outer no-match behavior: V20 and V19.

Disposition: selector 0x21 is mixed / partially state-domain-overlapping; selector 0x22 is out-of-domain on every traced completed exit. Both remain RECORD_ONLY; full flash chain NO-GO.
