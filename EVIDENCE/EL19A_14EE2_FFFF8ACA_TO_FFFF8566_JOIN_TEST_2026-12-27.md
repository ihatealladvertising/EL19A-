# EL19A 0x14EE2 → FFFF8ACA → FFFF8566 join test — 2026-12-27

**Target:** Nissan VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N, 1 MiB, big-endian  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Disassembly:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Disassembly SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Disposition:** RECORD_ONLY. The lookup-to-child-to-`FFFF8566` join is **not established**. The callback-table candidates checked here do not provide the missing writer. One separate inherited-`GBR` store remains an unresolved address-alias candidate.

## 1. Question and result

This spot-check tested whether the RPM-indexed lookup at ROM `0x14EE2`, whose result is staged at `FFFF8ACA` in `sub_55518`, feeds the neighbouring `sub_55F66` threshold branch and then a write/update of `FFFF8566`.

**Result:** the first edge is proven; the proposed continuation is not. The value staged at `FFFF8ACA` is not passed as an input to `sub_55F66`. That child performs its own `0x0E9AC` lookup using a separate query argument and updates a different state area. No write to `FFFF8566), or branch condition controlling such a write, was found in the inspected chain.

Do not describe this as a confirmed detector → accepted-knock-event → severity/counter → retard chain.

## 2. Proven lookup and storage

- ROM `0x14EE2` is an 8×1 UBYTE curve: `[20, 10, 5, 3, 3, 2, 2, 1]`.
- The lookup query is derived from `U16[FFFF85B2] >> 1`; `FFFF85B2` is an RPM-mirror input in the target's current RAM crosswalk.
- In `sub_55518`, PC `0x55546` calls `sub_22EFC`; PC `0x55550` stores the returned byte at `U8[FFFF8ACA]` (GBR `FFFF8A34` + `0x96`).
- PC `0x55784` reads `FFFF8ACA` and saves it to a stack local at `0x55788`. A second read at `0x557F6` is saved to another local at `0x557FE`, after the `sub_55F66` call.

This establishes active target use of the curve and its result byte. The M4R A2L symbol `ip_itc_knk[0]` is a useful donor-side integration-time-constant analogy, but its vector trend and breakpoints differ. That correlation does not prove the target symbol identity or make every consumer a knock consumer.

## 3. No FFFF8ACA argument into sub_55F66

The call setup for `sub_55F66` at `0x557CC` uses other live inputs:

- `r7): `U16[FFFF85B2]`, the RPM-derived query input;
- `r4): `U8[FFFF8AC9]` (GBR `FFFF8A34` + `0x95`), not `FFFF8ACA`;
- `r5): `U8[FFFF84BA]`;
- `r6): a computed pointer into the caller's working structure.

The saved `FFFF8ACA` locals are not the child-call arguments. The child's own `arg_0) is loaded from its stack argument and used as the threshold-lookup query. The observed instructions do not move either saved `FFFF8ACA` local into the child query or the child call's prepared register inputs.

Thus, same-parent proximity is not a dataflow edge: `sub_55518` uses both the `0x14EE2` result and calls `sub_55F66`, but the evidence reviewed does not show the former driving the latter.

## 4. sub_55F66 has an independent threshold route

- `sub_55F66` switches its working GBR to `FFFF8A40) and restores the prior GBR on exit.
- It receives the independent query argument described above.
- At PCs `0x55FFA–0x56006`, it performs its own lookup against ROM curve `0x0E9AC` using axis `0x0F51E` and helper `sub_22F28`.
- The returned threshold term is scaled by 100 and compared with `U16[FFFF2150+0xA68]` (address `FFFF2BB8`).
- The inspected branch updates fields in its own working/threshold-state area, including the `FFFF8A46)/`FFFF8A54` family. It does not write `FFFF8566`.

The `0x0E9AC` curve is actively consumed, but its two callers and differing routes still leave its exact semantic classification unresolved. This threshold branch cannot currently be called the missing writer or update predicate for `FFFF8566`.

## 5. Callback dispatcher order and candidates

The 122-entry callback list at `0x2187C` is relevant because it runs after the snapshot:

- `sub_20DCE` first copies `0x60` bytes from `FFFF8534` to `FFFF84D4` (copy setup at `0x20EEA–0x20EF2`).
- The callback loop then dispatches 122 entries from `0x2187C` (loop at approximately `0x2120C`).
- `FFFF8566` is `FFFF8534+0x32`; its current-pass snapshot alias is `FFFF8506` = `FFFF84D4+0x32`.

Consequently, a callback that writes the source byte could affect the **next** snapshot pass, not the snapshot already taken earlier in the current pass.

Target callback candidates examined in this pass:

- **`0x69DA4`:** checks guards including bit 7 of `U8[0x87C8]` and `U8[0x8CD3]`. Its `FFFF8534`-based access is a read at offset `0x3E` (`FFFF8572`); the reviewed stores do not target offset `0x32).
- **`0x83ADA`:** the reviewed callback/helper route did not write `FFFF8534+0x32`. The observed `FFFF8534`-based read is at offset `0x56) (`FFFF858A`); a later helper switches to a different GBR base.
- **Nearby `sub_697F4`:** this is a useful neighbouring-field false positive, not a confirmed `FFFF8566` producer. It writes UWORDs at `FFFF8562` and `FFFF8564` (ending at `FFFF8565`), gated by bit 7 of `U8[0x8CD3]` and the first-write/smoothing state at `U8[FFFF1E44+7]`. Those are conditions for updates to the adjacent words only; they must not be assigned to `FFFF8566`.
- **`0x3964C` false lead:** that entry uses GBR base `FFFF859C`; the adjacent `sub_3968C` is a separate routine. The latter's base and writes cannot be attributed to callback entry `0x3964C`.

These checks reject the tested callback candidates as the missing `FFFF8566` writer. They do not prove that all dynamically passed-pointer, inherited-descriptor or ingress routes have been exhausted.

## 6. Implicit GBR+0x32 stores and remaining writer candidate

Because SH7058 GBR-relative stores do not encode the absolute destination, the literal-address writer search is insufficient by itself. The explicit `GBR+0x32` store sites checked in the disassembly include:

| PC | Width | Resolved GBR base / disposition |
|---|---:|---|
| `0x51730` | UWORD | `sub_513AC` sets GBR to `FFFF897C`; not `FFFF8534`. |
| `0x5852C` | UWORD | `sub_5837C` sets GBR to `FFFF8CC8`; not `FFFF8534`. |
| `0x5F508` | UWORD | `sub_5F478` sets GBR to `FFFF1990`; not `FFFF8534`. |
| `0x64456` | UBYTE | **Unresolved:** the containing code inherits GBR from its caller in the inspected block. The base has not yet been established, so this store cannot be ruled in or out as `FFFF8566`. |
| `0x972EC` | UWORD | `sub_969C2` sets GBR to `FFFF9C10`; not `FFFF8534`. |

The `0x64456` byte store is the remaining exact-width implicit alias candidate to resolve. Its target is `GBR+0x32`; it is **not** presently proven to be `FFFF8566`, and no update predicate can be assigned until its inherited GBR base and call context are established.

## 7. Consolidated disposition

### PROVEN
- `0x14EE2 → sub_22EFC → U8[FFFF8ACA]` in `sub_55518`.
- `sub_55518` also calls `sub_55F66`, but it prepares the child's query and register inputs independently of the saved `FFFF8ACA` locals.
- `sub_55F66` performs a separate `0x0E9AC` lookup/comparison and updates its own threshold/state region.
- The `FFFF8534 → FFFF84D4` snapshot precedes the 122-entry callback dispatch.

### INFERRED / LIMITED
- `0x14EE2` remains a knock-family calibration candidate based on target placement/use plus M4R `ip_itc_knk[0]` vocabulary; it is not a target-proven knock integration-time-constant symbol.
- A callback may update the source bank for the next snapshot pass, but the checked callback candidates do not establish a `FFFF8566` update.

### NOT FOUND / OPEN
- No writer for `FFFF8566` has been established in this trace.
- The writer's branch guards, enable conditions, update cadence, value transform, reset/hold behavior and upstream input remain unknown.
- The `GBR+0x32` store at `0x64456` needs its caller-supplied GBR base resolved.
- No accepted combustion-knock event predicate or target-proven knock-severity counter has been joined to `FFFF8566`.

## 8. Next bounded step

Resolve the caller and inherited GBR value for the routine containing PC `0x64456`; only if it resolves to `FFFF8534), trace the byte's input and exact guards as the candidate writer. In parallel, retain the dynamic-pointer/copy ingress route as open, but do not broaden into a new scanner. Once a genuine writer is identified, trace its input and predicates back toward a knock-specific accepted event. Until then, do not assign update conditions to `FFFF8566` or promote the V23 title beyond its existing provisional status.

## 9. Related target evidence

- [Knock-sensor / timing-correction source trace](EL19A_KNOCK_SENSOR_TIMING_CORRECTION_TRACE_2026-12-27.md)
- [Knock-count route correction](EL19A_KNOCK_COUNT_ROUTE_CORRECTION_2026-12-27.md)
- [V23 / M4R / XDF cell crosswalk](EL19A_V23_M4R_XDF_CELL_CROSSWALK_V1.md)
- [WO90217 target trace](EL19A_WO90217_TRACE_V1.md)

No ROM, calibration payload, XML/XDF definition, A2L, source binary or disassembly file was changed. This checkpoint is documentation-only; existing work-order lifecycle states are unchanged.
