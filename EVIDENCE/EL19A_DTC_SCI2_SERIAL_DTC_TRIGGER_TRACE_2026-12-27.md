# EL19A P1610–P1615 SCI2 serial diagnostic trigger trace — 2026-12-27

## Scope

This trace resolves six DTC slots in the 198-slot table: P1610–P1615, slots 31–36. It is based on the pinned VERSA f501 / FID 8CMCKRN5 target and annotated listing SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Periodic caller and routine

The periodic service sequence at `0x70946–0x7094A` calls `sub_AE4CA`. That entry branches directly to `loc_AE428`, the shared six-slot diagnostic routine.

At `0xAE42C`, GBR is set to `FFFF99F4`. The routine reads the static group/subcode SupMask byte at `0x12844 + 0x0D = 0x12851`, then evaluates six one-bit tests. Each test is followed by a second runtime qualifier from the GBR-relative state block. A writer call is made only when the static SupMask bit is SET and the corresponding runtime qualifier bit is CLEAR. If either condition blocks the path, control branches around the corresponding `sub_71F74` call.

## Per-slot proof

| Slot | P-code | SupMask bit | Read/test/branch | Runtime qualifier | Writer and delay-slot argument |
|---:|---|---|---|---|---|
| 36 | P1615 | `0x12851.bit0` | read `0xAE434`, test `0xAE436`, `bt/s 0xAE438` | `FFFF99FC.bit3` clear | `0xAE444`; `r4=0x24` at `0xAE446` |
| 35 | P1614 | `0x12851.bit1` | read `0xAE44A`, test `0xAE450`, `bt 0xAE452` | `FFFF99FC.bit2` clear | `0xAE45C`; `r4=0x23` at `0xAE45E` |
| 34 | P1613 | `0x12851.bit2` | read `0xAE462`, test `0xAE468`, `bt 0xAE46A` | `FFFF99FC.bit4` clear | `0xAE474`; `r4=0x22` at `0xAE476` |
| 33 | P1612 | `0x12851.bit3` | read `0xAE47A`, test `0xAE480`, `bt 0xAE482` | `FFFF99FC.bit6` clear | `0xAE48C`; `r4=0x21` at `0xAE48E` |
| 32 | P1611 | `0x12851.bit4` | read `0xAE492`, test `0xAE498`, `bt 0xAE49A` | `FFFF99FD.bit7` clear | `0xAE4A4`; `r4=0x20` at `0xAE4A6` |
| 31 | P1610 | `0x12851.bit5` | read `0xAE4AA`, test `0xAE4B0`, `bt 0xAE4B2` | `FFFF99FC.bit1` clear | `0xAE4BC`; `r4=0x1F` at `0xAE4BE` |

The `r4` values are decimal slot IDs 36 down to 31. The branch direction is important: `bt` goes to the next slot block when the static bit is clear; the writer is only reached when it is set. For P1615 the `bt/s` branch has a delay-slot `mov.b r0,@r15`, which saves the group byte and does not change the gating result.

## What this establishes

- Six additional **manually confirmed per-slot static SupMask trigger gates**.
- The SupMask bit is a positive enable for this routine: SET permits the slot-specific path to continue; CLEAR bypasses its writer.
- A separate runtime qualifier is ANDed with that condition. Its bit must be clear for the writer to execute.
- The six checks live in one common periodic diagnostic routine; this is a coherent SCI2/serial communication diagnostic cohort, not six unrelated monitor roots.

## What it does not establish

- The semantic names/producers of the six `FFFF99FC/FD` runtime qualifier bits.
- The exact serial protocol event or subcondition corresponding to each P161x DTC.
- Whether the six P161x slots are all strictly “NATS/immobilizer” faults. Do not infer that from the P-code family alone.
- Recovery/clear conditions, status persistence, external reporting policy, or fault-response behavior.
- That the static SupMask is a universal global monitor switch for all DTC families. This proof is local to the six slot-specific branches in `loc_AE428`.

## Source addresses

- Periodic caller: `0x70946–0x7094A`.
- Entry thunk: `sub_AE4CA` at `0xAE4CA`.
- Shared routine: `loc_AE428` through `0xAE4C8`.
- SupMask byte: `0x12851`.
- Central DTC writer: `sub_71F74`.
- GBR runtime state base: `FFFF99F4`.

No ROM bytes or calibration definitions were changed.
