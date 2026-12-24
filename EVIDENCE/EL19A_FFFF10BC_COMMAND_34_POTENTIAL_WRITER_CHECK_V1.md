# EL19A FFFF10BC command-0x34 potential-writer check — V1

Date: 2026-12-24  
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058, 1 MiB  
Scope: bounded follow-through on the unresolved producer of UWORD RAM cell `FFFF10BC`; no WO lifecycle change.

## Result

**A runtime-conditional potential writer is identified, but no actual write to `FFFF10BC` is observed.**

The generic command-`0x34` variable-destination copy path documented in `CONTROL/WO90266.md` can write to an arbitrary assembled destination pointer. Applying that capability to this investigation: if the four-byte destination field resolves to `FFFF10BC` and the count is at least two bytes, the payload copy can overwrite the UWORD. The destination field's offset within the command buffer, incoming `R4`, upstream message producer, and any actual packet selecting `FFFF10BC` remain unresolved.

## Reconciled negative results

- The earlier 724-row indexed-store candidate pool has now been fully reconciled against effective offsets, including three cases requiring branch/delay-slot analysis. **All 724 effective offsets are resolved; none writes `FFFF10BC`.** This supersedes the earlier provisional report of 109 unresolved indexed-store candidates. That route is closed; do not repeat it.
- Reviewed fixed block-copy routes and ADC-DMA transport do not target `FFFF10BC`.
- The specific callback parser `loc_1D64 → sub_1C5C` validates destination start/end inside `FFFF8500..FFFFBD00`. `FFFF10BC` is outside that interval, so this callback parser cannot write this cell. This negative applies only to that parser, not to all receive/command paths.
- The separate command-`0x34` path is not subject to that callback parser's destination-range validation.

## Command-0x34 path and limits

Reused target evidence from `CONTROL/WO90266.md` and `EVIDENCE/EL19A_FFFF8003_COMMAND_PATH_REINITIALIZATION_V24.md`:

1. The `sub_2C220` command path and `sub_2C74E` polling/dispatch path route command `0x34` to `sub_2C574`.
2. `sub_2BD74` assembles a 32-bit destination pointer from four bytes at `FFFF8005 + R4`. The relevant `R4) value is caller-inherited and has not been resolved for the relevant entry context.
3. `sub_2C574` passes the assembled pointer in `R4`, the count byte from `FFFF8009), and source payload beginning at `FFFF800A` to `sub_2BDA6`.
4. `sub_2BDA6` checks source-index/count wraparound but has no destination-range check.
5. Therefore a message whose assembled destination is `FFFF10BC) and whose count is at least two bytes is capable of writing the UWORD. This is a conditional capability, not a runtime observation.

The callback-parser bound is not transferable to this command path. Conversely, the command-`0x34` capability does not prove that its message producer actually supplies `FFFF10BC).

## Initialization distinction

The command-`0x80` / subcommand-`0x08` reinitialization path in V24 conditionally zero-fills both:
- `[FFFF8478, FFFFB614)), and
- `[FFFF1000, FFFF3B86)).

`FFFF10BC) lies in the second interval, so this path can clear the cell during the guarded reinitialization. This is a separate bulk-initialization effect, not evidence of a command-`0x34` runtime data write or of the cell's normal operating producer.

## Current producer boundary

- Confirmed readers remain at PCs `0x37272`, `0x6891C`, `0x68D18`, and `0x76782`.
- No direct/static writer was found by the completed 724-row indexed-store pool.
- The callback parser is excluded by its accepted destination interval.
- The command-`0x34` copy is a plausible dynamic writer if its caller-inherited destination-field offset and message bytes resolve appropriately.
- No packet/runtime witness establishes that condition. The upstream producer/transport for `FFFF8005..FFFF800A), the caller context supplying `R4`, and the actual destination value remain open.
- No physical domain or semantic identity is assigned to `FFFF10BC`.

## Next bounded discriminator

Resolve the command-`0x34` caller context that supplies `R4`, then trace the corresponding writes/transport into `FFFF8005..FFFF800A). Stop short of asserting an actual writer unless the destination bytes or a runtime witness resolve to `FFFF10BC). Do not repeat the completed indexed-store pool or broaden into an unrelated generic copy audit.

## Change boundary

Evidence-only checkpoint. No ROM, LST, A2L, XML, scanner, manifest, or WO file changed. No WO was created, closed, reopened, or edited.
