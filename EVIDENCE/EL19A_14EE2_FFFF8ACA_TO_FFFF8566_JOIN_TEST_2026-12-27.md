# EL19A 0x14EE2 → FFFF8ACA → FFFF8566 join test — 2026-12-27

**Target:** Nissan VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N, 1 MiB, big-endian  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Disassembly:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Disassembly SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Disposition:** RECORD_ONLY. The lookup-to-child-to-`FFFF8566` join is **not established**. The direct `GBR+0x32` store census is complete and none of its six stores targets `FFFF8566`. A separate CRC-validated service/loader parser can write within a RAM window that includes `FFFF8566`, but no actual descriptor or transaction targeting that byte has been observed; no ordinary engine-runtime writer is proven.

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

## 6. Complete implicit GBR+0x32 store census

The annotated listing was searched for every literal `@(h'32,gbr)` store. Six actual stores were found; all six enclosing GBR bases resolve away from the `FFFF8534` bank:

| PC | Store | Enclosing GBR base | Effective destination |
|---|---|---|---|
| `0x00A5E` | UWORD | `FFFF8260` (`sub_91C`) | `FFFF8292` |
| `0x51730` | UWORD | `FFFF897C` (`sub_513AC`) | `FFFF89AE` |
| `0x5852C` | UWORD | `FFFF8CC8` (`sub_5837C`) | `FFFF8CFA` |
| `0x5F508` | UWORD | `FFFF1990` (`sub_5F478`) | `FFFF19C2` |
| `0x64456` | UBYTE | `FFFF8E54` (`sub_5FA70`) | `FFFF8E86` |
| `0x972EC` | UWORD | `FFFF9C10` (`sub_969C2`) | `FFFF9C42` |

### PC 0x64456 resolution

The store is inside `sub_5FA70`. Its prologue saves the incoming GBR, loads `FFFF8E54` into GBR, and no intermediate GBR replacement occurs before the store; the epilogue restores the saved GBR. Therefore `GBR+0x32 = FFFF8E86`, not `FFFF8566`.

The nearby read at PC `0x6145C` is in the same routine and also reads `FFFF8E86`; it is not an `FFFF8566` reader. The remaining literal `GBR+0x32` matches in the listing are reads, not stores.

The six-store class is closed: none of these implicit GBR-relative stores writes or overlaps `FFFF8566`. This closes only this instruction/addressing class, not all possible indirect, copy, DMA or service-loader ingress.

## 7. Consolidated disposition

### PROVEN
- `0x14EE2 → sub_22EFC → U8[FFFF8ACA]` in `sub_55518`.
- `FFFF8ACA` is not passed as an input to the adjacent `sub_55F66`; that child performs its own `0x0E9AC` lookup and updates a separate threshold/state area.
- The `FFFF8534 → FFFF84D4` 0x60-byte snapshot occurs before the 122-entry callback dispatch.
- All six literal `GBR+0x32` stores resolve to destinations other than `FFFF8566`; PC `0x64456` is `FFFF8E86`.
- A separate registered `0x74` service/loader route can copy CRC-validated payload bytes to a destination in `FFFF8500–FFFFBCFF`, a range that includes `FFFF8566`. See [the conditional service/loader write-path evidence](EL19A_FFFF8566_CONDITIONAL_SERVICE_LOADER_WRITE_PATH_2026-12-27.md).

### INFERRED / LIMITED
- `0x14EE2` remains a knock-family calibration candidate based on target placement/use plus M4R `ip_itc_knk[0]` vocabulary; it is not a target-proven knock integration-time-constant symbol.
- The service registration and `LOADER80` identifier support a service/loader subsystem classification, but do not identify a public protocol or prove an external transaction occurred.
- Callback-side source changes, if any, would affect a later snapshot; the tested callbacks do not establish such a source update.

### NOT FOUND / OPEN
- No actual service descriptor, payload or CRC transaction targeting `FFFF8566` has been observed.
- No proof that the service/loader path has written `FFFF8566` in the user's ECU.
- No ordinary combustion-control/runtime producer for `FFFF8566` has been identified; indirect/pointer/copy/peripheral ingress remains open.
- No physical meaning, knock-sensor identity, accepted-knock-event semantics, update cadence, reset/hold behavior or timing-retard role can be assigned to `FFFF8566` from the service path.
- No accepted combustion-knock event predicate or target-proven knock-severity counter has been joined to `FFFF8566`.

## 8. Next bounded step

The unresolved discriminator is no longer PC `0x64456`; its effective destination is proven not to be `FFFF8566`. The remaining concrete write capability is the conditional service/loader path. Static code proves the parser can write the byte, but only an actual `0x74` descriptor/transaction (or an execution trace showing its destination) could prove that it did so. Keep this separate from the still-unlocated ordinary engine-runtime producer and from the knock-event question. Do not reopen the completed `GBR+0x32` store class or launch a broad scanner.

## 9. Related target evidence

- [Knock-sensor / timing-correction source trace](EL19A_KNOCK_SENSOR_TIMING_CORRECTION_TRACE_2026-12-27.md)
- [Knock-count route correction](EL19A_KNOCK_COUNT_ROUTE_CORRECTION_2026-12-27.md)
- [V23 / M4R / XDF cell crosswalk](EL19A_V23_M4R_XDF_CELL_CROSSWALK_V1.md)
- [WO90217 target trace](EL19A_WO90217_TRACE_V1.md)
- [Conditional service/loader write path](EL19A_FFFF8566_CONDITIONAL_SERVICE_LOADER_WRITE_PATH_2026-12-27.md)

No ROM, calibration payload, XML/XDF definition, A2L, source binary or disassembly file was changed. This checkpoint is documentation-only; existing work-order lifecycle states are unchanged.
