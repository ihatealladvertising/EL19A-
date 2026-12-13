# EL19A WO90278 — selector-zero gate and startup-order correction (V3)

**Status:** ADDITIVE RECORD_ONLY correction; WO90278 remains **IN_PROGRESS**.
**Target:** `VERSA f501.bin` · FID `8CMCKRN5` · SH705822N
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Execution:** RECORD_ONLY. No ROM, LST, A2L, calibration XML, workbook, Findings record, or tool source changed.

## 1. Supersession of V2 selector-zero conclusion

V2 inferred that selector zero consumed row `0x0DAB6` because the callee `sub_434C4` computes a pointer from `0x0DAD6 - 0x20 + 0x20×selector`. That inference was incomplete: the only identified caller has a zero-selector guard before the call. V2's claim that DAB6 is actively consumed by the DAD6 reader is withdrawn.

## 2. Caller guard and actual DAD6 row set

The status-`0x0A` dispatch at `0x26744–0x26748` branches to `0x2692E`, which calls `sub_43B6C`. That routine tests `FFFF8CD1.bit7`; if clear, it calls `sub_436F6` at `0x43BDA`.

At the start of `sub_436F6`:

| PC | Operation | Meaning |
|---|---|---|
| `0x43710–0x43714` | load and zero-extend `U8[FFFF85C4]` | selector |
| `0x43716` | `tst r5,r2` | zero test |
| `0x43718` | `bf loc_4371E` | continue only if nonzero |
| `0x4371A` | `bra loc_43850` | zero-selector early return |

When C4 is zero, the function exits at `0x43850–0x43864`; it bypasses the call to `sub_434C4` at `0x437B8`. The zero-selector route instead calls `sub_435EC` at `0x4384C`, whose alternate calculation references a separate source around `0x8938), not the DAD6 reader.

The pinned LST contains one direct call site to `sub_434C4` (`0x437B8)); a raw-ROM scan found no absolute function-pointer occurrence for `0x000434C4`. Computed indirect calls cannot be ruled out globally, but no second caller is identified.

The callee's arithmetic remains:

`row_ptr = 0x0DAD6 - 0x20 + (U8[FFFF85C4] × 0x20)`
`        = 0x0DAB6 + (selector × 0x20)`.

Because the known caller bypasses zero, the active rows in this reader are:

| Selector | Row address | First / last UWORD |
|---:|---:|---|
| 1 | `0x0DAD6` | `FFFF / 3C00` |
| 2 | `0x0DAF6` | `FFFF / 51E6` |
| 3 | `0x0DB16` | `FFFF / 549A` |
| 4 | `0x0DB36` | `FFFF / 39E6` |

Each row is 0x20 bytes / 16 big-endian UWORDs and is passed to `sub_22E7C`. The reader has no upper-selector guard.

The producer prefixes remain:
- `0x13C1E`: `0,3,1,4,2` (used by the clamped `0x27562` path).
- `0x13C14`: `0,2,4,1,3` (used by the bounded `0x26D00` branch).
- `0x13C23`: `0,1,2,3,4` (used by the gated `0x268CA` branch).

Thus steady-state producer evidence supports values 0–4; zero is a bypass in the known DAD6 caller, and selectors 1–4 address the four active rows. This does not prove a global maximum because first-use state remains unresolved.

### DAB6 hold

The 32-byte row at `0x0DAB6` has SHA-256 `7f8fa86afee605c58c0b9f28320044314d2cd14fffe107bc2b2c338d18f64ff6`; WO70026 records exact-payload matches at EL13A `0x0DAB6`, 8W83B `0x0DA9A`, and EE310 `0x091F8`. These are payload-only matches.

No direct pointer to DAB6 was found. The known DAD6 reader bypasses selector zero before the call. Retain `HOLD_STRUCTURAL_CONFLICT_BANK0` for standalone promotion until a separate target consumer or stronger structural evidence is found. Do not count DAB6 as an active row of the known DAD6 reader.

## 3. Status counter and state gates

The ATU02 handler sets `GBR=FFFF1054`; therefore `GBR+0xDE = FFFF1132`. At `0x25E0A`, it tests bit 7 of `FFFF866D`:

- If clear: write zero to `FFFF1132` at `0x25EA6`, set `FFFF8684.bit7` at `0x25EAE), then clear `FFFF866D.bit7` at `0x25EB4`.
- If set: increment `FFFF1132` at `0x25EEE`, then clear `FFFF866D.bit7`; this branch does not set `FFFF8684.bit7`.

After `sub_5028A`, the handler reads `FFFF1132` at `0x26708` and dispatches:
- `5`: exit path.
- `7`: `0x26938), which checks `FFFF8684.bit7` before the F2 update path.
- `0x0A`: `0x2692E → sub_43B6C`; this ranking path has no `FFFF8684.bit7` test before entry.
- `0x0B`: `0x2689A); this path checks `FFFF8684.bit7` before reading F2 and writing C4 at `0x268CA`.
- `0x0E/0x0F`: separate paths.

This distinction is material: the shared `FFFF8684.bit7` latch is not a global guard for the status-10 ranking path. If DE reaches 10 and C4 is nonzero, the ranking routine can enter `sub_436F6`, subject to its other gates. The status-11 selector writer is separately gated.

The LST RAM map marks the relevant cells as `FF`/DATA or UNDEFINED placeholders; these are not proof of runtime initial values. The first-use values of `FFFF1132`, `FFFF866D`, `FFFF8684`, `FFFF1146), and `FFFF85C4` remain unresolved.

## 4. Startup order: reset fill is not first-event proof

In the inspected `Poweron_Reset → TRAPA #0x3E → INT_TRAPA62` path:

1. `INT_TRAPA62` calls `sub_24D98` at `0x2508A`.
2. That chain calls `sub_246EC`, which calls `sub_243AE` and `sub_246B4`.
3. `sub_243AE` writes `1` to ATU0 TIER at `FFFFF42E` (`0x243D6`).
4. `sub_246B4` writes `0x2F` to ATU0 TSTR at `FFFFF400` (`0x246CC`).
5. `INT_TRAPA62` clears the interrupt mask at `0x25094` before its wait loop on `FFFF863D.bit0`.

The later `sub_2AA4` initialization sequence calls `sub_275C` at `0x2AC2). That routine fills longwords from `FFFF8500` through `FFFF889C` with `0x0000264C`. If executed, it sets the first byte at `FFFF85C4` and `FFFF866D` to zero, `FFFF866F` to `0x4C`, and `FFFF8684` to zero.

But the ATU0 enable/start and interrupt unmask occur earlier than the later `sub_2AA4 → sub_275C` fill. The alternate reset entry at `0x1A9C` also jumps directly to `INT_TRAPA62`; that path does not itself establish that `sub_275C` has already run. Therefore the fill cannot be used to prove the values seen by the first ATU02 event.

The ATU12 handler tests `FFFF866F.bit6` at `0x27212`. If set, it sets `FFFF8684.bit7` at `0x27226` and later writes bounded F2/C4 values at `0x27560/0x27562`. If clear, its alternate path sets bit 7 at `FFFF866F` and `FFFF8684` but does not perform that F2/C4 seed. The later fill would set `FFFF866F=0x4C`, but its timing relative to the first ATU02 event is not established.

**First-use disposition:** early ATU0 activity can precede the later RAM fill. Initial status-counter, latch, F2 and selector values at the first event are unknown. The status-10 ranking path is not protected by the `FFFF8684.bit7` gate, and the DAD6 reader has no upper-selector check. A global maximum selector is not proven.

## 5. Current disposition and next discriminator

**Confirmed:** three exact byte+0 writers to `FFFF85C4` remain `0x268CA`, `0x26D00`, and `0x27562`; the ATU-handler staging byte remains `FFFF1146`; steady-state producer prefixes map to 0–4; the known DAD6 reader uses selectors 1–4, while zero bypasses to `sub_435EC`.

**Still open:** first-use RAM values and ATU02/ATU12 event order; writer/source of the `FFFF863D.bit0` wait flag; loader/alternate-reset initialization before first ATU02; any computed indirect caller/alias outside identified paths; upper selector bound; physical meaning and units.

**Next discriminator:** trace the `FFFF863D.bit0` handshake, loader/alternate-reset handoff, and any pre-first-interrupt initialization of `FFFF1132`, `FFFF1146`, `FFFF866D`, `FFFF8684`, and `FFFF85C4`. Do not promote a global maximum until that initial-state path is resolved.

WO90278 remains **IN_PROGRESS / RECORD_ONLY**.
