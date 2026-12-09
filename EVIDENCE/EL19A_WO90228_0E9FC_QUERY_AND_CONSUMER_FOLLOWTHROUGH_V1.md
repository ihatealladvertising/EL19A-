# WO90228 — 0x0E9FC query and consumer follow-through (bounded)

Date: 2026-12-09  
Parent: `CONTROL/WO90228.md` — remains IN_PROGRESS  
Target: `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB  
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
Pinned annotated LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Scope and reused evidence

This is a RECORD_ONLY continuation of the 43-root vector register row for ROM object `0x0E9FC`. The V6 register listed one call at `0x7688A`, query `U8[FFFF85A9]`, and an unresolved first consumer. This trace establishes the exact query transform, output slot, first read, joined arithmetic, and bounded downstream boundary.

Reuse:
- WO90228 V24 / Action C: `U8[FFFF85A9]` is the derived RPM snapshot byte `min(U16[FFFF8596] >> 7, 0xFF)`, with the existing target-supported 25 RPM/count presentation. No producer work is repeated here.
- WO90228 V10: the two `0x10A84` calls in the same `sub_76736` routine store to `FFFF1406` / `FFFF1407` and feed their already-documented quotient path to `FFFF1402`. This trace only reuses the `FFFF1402` result as a sibling input.
- WO90228 V16: the earlier `0x0F256` indexed-store attribution to `FFFF1830` / `FFFF1930` / `FFFF11B6` is withdrawn. Those are not the destinations of the three stores in `sub_A8736`; the corrected destinations are `FFFF292C`, `FFFF2A2C`, and `FFFF22B2`. Do not reopen the superseded attribution.

## 1. Exact lookup call and query

The only target callsite recorded for `0x0E9FC` in the V6 43-root register is `0x7688A` in `sub_76736`.

- `0x7674A–0x7674C`: the routine loads `FFFF1054` and establishes it as GBR.
- `0x76874`: R14 is explicitly loaded with `FFFF859C`.
- `0x76878`: `mov.b @(0x0D,R14),R0` reads `U8[FFFF859C+0x0D] = U8[FFFF85A9]`.
- `0x7687A`: zero-extends that byte into R5.
- `0x7687C`: subtracts `0x10`.
- `0x7687E`: `cmp/pz R5`; `0x76880` takes the nonnegative branch. The fall-through instruction `0x76882` sets R5 to zero. Thus the query entering the helper is `max(U8[FFFF85A9] - 16, 0)`.
- `0x76884`: R4 receives table base `0x0E9FC`; R2 receives helper `sub_22E10`.
- `0x7688A`: `jsr @R2`; the SH-2 delay-slot instruction at `0x7688C` zero-extends R5 to UBYTE before the helper executes.

The table is a 16-point UBYTE lookup. The existing V19 static query-axis presentation `Axis_RPM_x25_plus400_Static` is arithmetically consistent with the target path: `FFFF85A9` is 25 RPM/count and the caller subtracts 16 counts (400 RPM) before supplying the residual query coordinate. This report does not change that existing definition or promote any additional unit.

The routine gates this calculation: `0x76756` reads the byte at ROM `0x12844+0x34`; bit 4 causes the early return at `0x7675E`. A separate bit-5 gate on ROM byte `0x8F69` is tested at `0x76764–0x7676E`.

## 2. Result slot and first consumer

- `0x7688E`: moves the helper return R0 into R2.
- `0x76890–0x76892`: loads offset `0x26C` and base R14=`FFFF1054`.
- `0x76894`: stores the UBYTE lookup result to `FFFF1054+0x26C = FFFF12C0`.
- `0x768C4–0x768C8`: reloads the byte at the same base-plus-offset, proving a direct first consumer at `0x768C8`.

Two sibling lookups join this result in the same routine:
- `0x76896–0x7689E`: query byte `U8[FFFF84D4+0x4A] = U8[FFFF851E]` is passed to `sub_22DF8` with ROM table `0x0F12E); `0x768A8` stores that result at `FFFF1054+0x470 = FFFF14C4`.
- `0x768AA–0x768B6`: reads UWORD `FFFFB4A8+0x106`, shifts the value right by eight, and calls `sub_22DF8` with ROM table `0x0EE96`; `0x768C0` stores that result at `FFFF1054+0x34E = FFFF13A2`.

At `0x768CC–0x768E8`, the routine multiplies the `0x0E9FC` result (`FFFF12C0`) by the `0x0F12E` result (`FFFF14C4`), multiplies by the `0x0EE96` result (`FFFF13A2`), shifts right by 24, and clamps to UBYTE. The result is stored at `FFFF1054+0x298 = FFFF12EC` (`0x768EE`).

That composite then joins the separate `0x10A84` quotient already traced in V10:
- `0x768F4` reads `U8[FFFF1402]`.
- `0x768FA–0x76908` multiplies it with the `FFFF12EC` composite and ROM byte `0x8307`, applies the fixed-point extraction, and stores a signed-byte intermediate at `FFFF1054+0x281 = FFFF12D5).
- `0x7690C–0x7691E` applies the ROM byte at `0x8307` to the `FFFF12D5` result and stores another signed-byte result at `FFFF1054+0x40 = FFFF1094`.
- Additional bounded processing later in `sub_76736` writes monitor/state fields including `FFFF1092`, `FFFF1093`, `FFFF12EC`, `FFFF12D5`, and fields in the `FFFFA378` record.

## 3. Downstream boundary and limiter disposition

The routine continues with numerous threshold/state predicates and calls to `sub_224EC`. That helper is a read-side descriptor/status predicate: it indexes the structure rooted at `FFFFA074` by the supplied code and tests status bits; it does not write a hardware actuator. This trace does not reopen or forward-trace the `FFFFA074` callback/event-manager path.

The `sub_76736` return slot at `0x5C+var_58` is initialized to zero in the SH-2 delay slot at `0x7675C`; no other write to that return slot was found in the complete routine body. The function returns that slot at `0x7718E`. Its caller at `0x7625E` copies the return to R13 and R7 before calling `sub_762C6`; the corresponding nonzero-gated reporting branches are therefore not asserted to be activated by this return. Do not describe this table result as an injector-cut request.

No ATU-II compare, ignition timer, throttle output, VTC register, or other physical actuator write appears in the traced `sub_76736` path. The bounded result is an RPM-indexed term in an internal composite/monitor calculation, not evidence of an engine rev limiter or VSL endpoint.

## 4. Denominator and limits

- V6 43-root register: one semantic-context call record for `0x0E9FC`, at `0x7688A`.
- Pinned-listing target verification: one table-base load (`off_769CC` -> `0x0E9FC` at `0x769CC`) and one corresponding `sub_22E10` call (`0x7688A`), with the full enclosing routine inspected through `0x771A4`.
- The trace closes the previously unresolved first result reader and the next composite stores for this call path. It is not a global computed-pointer/callback census for every RAM intermediate, and it does not close the full 43-root cohort or the physical VSL feature question.
- No ROM/LST/A2L/XML/V19/tooling/manifest/Findings/closed-WO changes.

## Disposition

`0x0E9FC`: **FIRST CONSUMER FOUND; bounded internal composite/monitor path established; no rev-limiter or VSL actuator endpoint.** Keep `WO90228` IN_PROGRESS. No XML or semantic promotion is proposed.

## Evidence

- `EVIDENCE/EL19A_WO90228_0E9FC_QUERY_AND_CONSUMER_FOLLOWTHROUGH_V1.md`
- `EVIDENCE/EL19A_WO90228_0E9FC_CONSUMER_MATRIX_V1.tsv`
