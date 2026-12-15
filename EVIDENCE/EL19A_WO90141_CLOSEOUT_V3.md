# WO90141 Closeout V3 — target reader, query provenance and bounded result paths

**Date:** 2026-12-07  
**Work order:** WO90141 — CLOSED, bounded complete  
**Target:** Nissan EL19A / VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target ROM SHA-256 (project-pinned):** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Annotated LST:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**LST SHA-256 (project-pinned):** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

This closeout supersedes the V1 no-reader conclusion and completes the bounded investigation opened by Correction V2. The pinned target listing was read at the exact object, reader, producer and first-consumer ranges below. The hashes above are the project's pinned identities; this pass did not re-extract and re-hash the original ROM or LST binaries.

## 1. Object identity and lookup helper

The target bytes at `0x0E974` are:

```
00 05 18 18 18 18 20 20 20 23 26 29 2C 2E 31 34
```

The next named data object begins at `0x0E984`. The defensible object is therefore a **16-element UBYTE vector** occupying `0x0E974–0x0E983` (16 bytes). The listing's auto-label `dword_E974` does not describe the reader's element type; all three target readers invoke the byte-vector lookup helper.

All three callers pass table base in R4 and an unsigned-byte query in R5 to `sub_22E10`:

- `0x22E10–0x22E1E`: compare the UBYTE query with `0xF0`.
- For query `q >= 0xF0`, the helper returns the final table byte: the branch reaches the RTS whose delay slot reads `U8[R4+0x0F]`.
- For `q < 0xF0`, control dispatches through `0x2350C` and `sub_231C8), selecting/interpolating adjacent UBYTE samples on the 16-point fixed grid `0, 16, …, 240`.

The three callers first cap their derived query to `0xFF`. Thus `0xF0–0xFF` is an endpoint-clamped region, not an invalid/rejected query.

## 2. Exact target reader callsites

| Call PC | Caller | Parent/call context | Query source at reader | Result store | First consequential use |
|---|---|---|---|---|---|
| `0x3BB1A` | `sub_3BA88` | `0x3C460` from composite sequence at `0x3C45E` | `U16[FFFF85D6] >> 1`, capped to UBYTE | `0x3BB32` → `FFFF1F0C` | `0x3BBE4–0x3BBE6` tests result; zero path can set `FFFF8626.bit2` at `0x3BC20–0x3BC2A` |
| `0x3C042` | `sub_3BFC8` | `0x3C46C` from same composite sequence | `U16[FFFF85D6] >> 1`, capped to UBYTE | `0x3C052` → `FFFF1F0D` | `0x3C104–0x3C106` tests result; branch contributes to update of state byte `FFFF1E54`, including bit `0x20` |
| `0x4130E` | `sub_412B8` | `0x41D4E` from sequence at `0x41D4C` | `U16[FFFF85AE] >> 1`, capped to UBYTE | `0x41318` → `FFFF1F0E` | `0x41330–0x41332` tests result; zero branch clears `FFFF1E14.bit4` at `0x4133C`, then the flag is retested at `0x4135E–0x41362` |

The three base-literal references in the pinned listing are the calls above. Their parent sequences are not aliases for one another: the first two run within the composite routine at `0x3C45E`; the third runs in the separate sequence at `0x41D4C`.

### Path A — `0x3BB1A` / result `FFFF1F0C`

- `sub_3BA88` establishes GBR=`FFFF1E54` at `0x3BA98`.
- It reads `U16[FFFF85D6]` at `0x3BB0A`, shifts right once at `0x3BB0E), and caps the query at `0xFF) before loading R4=`0x0E974` at `0x3BB16) and calling `sub_22E10` at `0x3BB1A`.
- The UBYTE result is stored at `FFFF1E54+0xB8 = FFFF1F0C` in the delay slot at `0x3BB32`.
- At `0x3BBE4–0x3BBE6`, the routine tests that result. The zero branch at `0x3BC20–0x3BC2A` sets bit `0x04` in `FFFF8626`; the alternate path and surrounding threshold/state gates mean the table result is not the only condition controlling that byte.

The enclosing routine sequence at `0x3C45E` calls `sub_3BA88`, then sibling routines including `sub_3BFC8), and branches to `sub_3C37C` at `0x3C474). `sub_3C37C` tests `FFFF8626.bit2` at `0x3C384–0x3C388), then tests `FFFF1D7C.bit4` at `0x3C38E–0x3C390). When both conditions select the branch, it writes `0x80` to `FFFF1C78+0x1B = FFFF1C93` at `0x3C454`; alternate branches also write this field.

Existing bounded evidence in `CONTROL/WO64828.md` follows this conditional effect through `prepare_85DF_and_19BF` (`0x59B58`) and `callback_update_85E0` (`0x59CAE`). That callback can stage a candidate through `FFFF85DF` and copy it to `FFFF85E0` only when the additional `FFFF1E68.bit2` branch selects it; `FFFF3616 & 0x0C` can force the candidate to zero. The alternate callback branch derives `FFFF85E0` from `FFFF1CCC`. The target listing confirms the `FFFF85E0` write at `0x59CA6`.

**Boundary:** this is a verified conditional path from the first lookup result to internal RAM state/staging. The bounded `FFFF85E0` consumer check in WO64828 found no later direct consumer in the available listing. It does not establish an ADC channel, sensor, actuator, or physical command. Other direct readers of the global `FFFF8626.bit2` status also exist; this work order does not claim to have traced every unrelated user of that shared status flag to hardware.

### Path B — `0x3C042` / result `FFFF1F0D`

- `sub_3BFC8` establishes GBR=`FFFF1E54` at `0x3BFD8`.
- It reads `U16[FFFF85D6]` at `0x3C032), shifts right once at `0x3C036), caps the UBYTE query, loads R4=`0x0E974` at `0x3C03E), and calls `sub_22E10` at `0x3C042`.
- The result is stored at `FFFF1E54+0xB9 = FFFF1F0D` at `0x3C052`.
- The routine reads/tests it at `0x3C104–0x3C106). The zero/nonzero branch participates in later state logic and the byte update at `0x3C138), including setting or clearing bit `0x20`; other mode/state gates and a `sub_223FE` comparison also contribute.

A bounded exact-reference review found no later direct test of this affected bit `0x20` in `FFFF1E54`. A later read of byte zero at `0x46EA2` tests bit `0x10`, not bit `0x20`; other reviewed pointer accesses address different offsets. Computed aliases or an unlisted dynamic reader are not exhaustively excluded.

**Boundary:** the lookup result's state-byte effect is confirmed, but no terminal hardware/physical consumer is established.

### Path C — `0x4130E` / result `FFFF1F0E`

- `sub_412B8` establishes GBR=`FFFF1D80` at `0x412CA`.
- It reads `U16[FFFF859C+0x12] = U16[FFFF85AE]` at `0x412FE), shifts right once at `0x41302), caps the UBYTE query, loads R4=`0x0E974` at `0x4130A), and calls `sub_22E10` at `0x4130E`.
- Result byte is stored at `FFFF1EBD+0x51 = FFFF1F0E` at `0x41318`.
- At `0x41330–0x41332), a zero result reaches `0x4133C), which ANDs `0xEF` into `FFFF1D80+0x94 = FFFF1E14`, clearing bit `0x10`. The routine reloads that byte and tests the same bit at `0x4135E–0x41362); the result therefore selects a later in-routine comparison path.

A bounded exact-reference review found later direct access to `FFFF1E14` at `0x4FF9A) and `0x4FFE6`, but those instructions inspect/update bit `0x40`, not the lookup-affected bit `0x10`. No terminal hardware effect for bit `0x10` is established by the reviewed listing.

**Boundary:** the zero-result status update and immediate re-test are confirmed; physical subsystem and terminal consumer remain unresolved.

## 3. Query provenance — common capture-derived reciprocal index

The two RAM query addresses do not represent different physical domains in this trace:

1. **Capture sample into `FFFF14E0`.** In `INT_ATU02_ICI0A`, branch `R0=0x0B` reaches `0x2689A`. When `FFFF8684.bit7` is set, `0x268B2` reads the UDWORD ATU-II ICR0A register at `FFFFF434–FFFFF437` (base `FFFFF420` plus `0x14`); `0x268BA` stores it at `FFFF1054+0x48C = FFFF14E0`. The path calls `sub_2088C) at `0x268E0`, which invokes the shared update routines including `sub_257AC). This is the V6 correction to the earlier bounded negative that had treated the other ICR0A store as exclusive.
2. **Delta calculation.** `sub_257AC` at `0x257AC–0x257EE` uses GBR=`FFFF85C4`. It requires `FFFF1E64.bit0`; if `FFFF20C4` is nonzero it writes the invalid marker `0xFFFFFFFF` to `FFFF85E4`. Otherwise it reads current UDWORD `FFFF14E0` and previous UDWORD `FFFF8650`, performs an unsigned difference with borrow adjustment, shifts right five, stores `FFFF85E4` at `0x257E0), then refreshes `FFFF8650` from `FFFF14E0`.
3. **Reciprocal and gate.** `sub_34476` at `0x34476–0x344A2` tests `FFFF99E9.bit3`. When set, it computes the unsigned quotient `0x02DC6C00 / FFFF85E4` via `sub_21BE4`, caps the result at `0xFFFF`, and stores UWORD `FFFF8596`. When clear, it stores the fallback `0x044E` (`IVECT1`). The constant `0x02DC6C00` is an arithmetic numerator only; it does not establish a clock frequency or engineering unit.
4. **First query RAM word.** `sub_344A4` at `0x344A4–0x344B4` reads UWORD `FFFF8596`, shifts right six, and stores UWORD `FFFF85D6` in the RTS delay slot. The first two lookup callers shift it right once more, so their effective query is:
   ```
   q = min(U16[FFFF8596] >> 7, 0xFF)
   ```
5. **Snapshot query RAM word.** The `sub_20DCE` snapshot path sets destination R1=`FFFF859C` at `0x20EFA`, source R2=`FFFF85C4` at `0x20F06`, and calls the 40-byte copy dispatcher `sub_21FFC` at `0x20F08` with length `0x28` in the delay slot. This copies the `+0x12` word `FFFF85D6` to `FFFF859C+0x12 = FFFF85AE`. The third caller reads this snapshot copy and then shifts it right once. It therefore uses the same capture-derived integer index, subject to snapshot timing.

**Physical-domain boundary:** the software producer is now linked to ATU-II ICR0A, but this trace does not establish the active timer clock/prescaler, input pin route, selected capture edge, external signal, event geometry, exact interrupt cadence, or a time-to-frequency/RPM conversion. The reciprocal numerator alone proves none of these. Accordingly, the query is a **timer-capture-derived capped reciprocal integer index**, not a proven engine-speed, vehicle-speed, cam-phasing, VTC, limiter or dashpot axis.

## 4. Cohort and stop boundary

The target-listing search found the three `0x0E974` table-base literals documented above. The helper's table accesses, query operands, result stores, immediate tests and direct status updates were inspected at the PCs listed here. The first result's conditional status-to-callback branch is reused from the completed, bounded WO64828 trace rather than duplicated. The second and third paths are bounded at their confirmed state-byte effects and immediate status tests.

The remaining unknowns are explicit and are not treated as negative claims:

- hardware configuration and physical event behind the ATU-II ICR0A capture;
- physical units and any RPM/speed conversion;
- complete dynamic/indirect consumer closure for the affected shared state bits;
- downstream physical effect for the state updates and internal RAM staging.

These are beyond the evidence boundary needed to close this address-specific reader investigation. They do not justify importing donor semantics or claiming a particular subsystem.

## 5. Disposition

**WO90141: CLOSED — BOUNDED COMPLETE.** Structural identity and all three target reader callsites are confirmed; query-source arithmetic is traced to the gated ATU-II ICR0A capture path; result RAM and first consequential state consumers are documented. Physical event, units and terminal hardware function remain unresolved and are explicitly bounded.

**Definition disposition: RECORD_ONLY.** Preserve `0x0E974` as raw 16-byte UBYTE data. No physical name, axis conversion, limiter/VTC label or donor-derived semantics are authorized by this investigation. No XML, ROM, LST, A2L, workbook, script or tool changes were made.
