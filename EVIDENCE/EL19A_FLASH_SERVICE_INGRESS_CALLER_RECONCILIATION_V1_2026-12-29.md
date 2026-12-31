# EL19A flash-service ingress and command-dispatch caller reconciliation — V1

**Date:** 2026-12-29  
**Disposition:** ADDITIVE RECORD_ONLY; caller/transport join remains OPEN.  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f64fd6a`.  
**Pinned annotated-listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

This note reconciles the 2026-12-27 flash-service/vector map with the existing SCI1 ingress, command-0x34 parser, and pinned direct-call inventory. It adds no ROM or calibration changes and does not claim a programming transaction.

## 1. Path B selects the alternate vector base, but does not by itself prove SCI1 reception is enabled

The pinned ROM's reset-state calculation selects Path B:

- `U8[0x8080]=0xEE`, `U8[0x8000]=0xFF`, so the computed reset-state byte is `(0xEE | 0xF0) & 0xFF = 0xFE`.
- The reset branch reaches `TRAPA #0x3E` at `0x26BC`; the alternate reset routine at `0x21A9C` sets `VBR=0x20004` and jumps to `INT_TRAPA62` at `0x25004`.
- The alternate vector table contains `0x20334 → 0x2B82C` (SCI1 ERI1), `0x20338 → 0x2B82C` (SCI1 RXI1), `0x2033C → 0x2BB78` (SCI1 TXI1), and `0x20340 → 0x2BBCC` (SCI1 TEI1).

**Boundary:** this proves which vector entries the CPU would consult under the Path-B VBR when those interrupts are delivered. It does not prove that the SCI1 receiver/interrupt-enable bits are set at Path-B entry, that the relevant interrupt priority is eligible, or that a valid frame is received. Do not turn the existence of the vector entries into a claim of an active programming session.

The known `sub_2C634` branch later modifies SCI1 SCR at `FFFFF00A`, but that branch is conditional on selector `0x80`, subcommand `0x08`, and `FFFF860D.bit5` being set. It is a mode-specific command path, not an unconditional action established by the Path-B reset trampoline. `sub_5CF44` in the same sequence operates SCI2 transmit/control registers; it is not a proven SCI1 receive initializer.

Sources:
- `EVIDENCE/EL19A_WO90278_RESET_STATE_BYTE_AND_PATH_B_CONFIRMATION_V12.md`
- `EVIDENCE/EL19A_WO90278_RESET_VECTOR_AND_DUAL_PATH_STARTUP_CORRECTION_V7.md`
- `EVIDENCE/EL19A_SCI2_SUB5CF44_AND_FFFF8478_BOUNDARY_V22.md`
- `EVIDENCE/EL19A_ROM_CARTOGRAPHY_Z04_THREE_MINUTE_SURVEY_V20_2026-12-27.md`

## 2. SCI1 receive-to-command-buffer path exists, conditionally

The target's `INT_SCI1_RXI1` at `0x2B82C` calls `sub_2B9A4` only through receiver/state checks. The receive routine reads SCI1 RDR1 and can stage bytes into different locations according to `U32[FFFF8218]`:

| Receive selector state | Destination |
|---|---|
| `U32[FFFF8218] == 0` | `FFFF8000 + U8[FFFF8109]` |
| Alternate selector state | `FFFF8003 + index` |
| Another selector state | `FFFF8005 + index` |

The path uses additional state/gates including `FFFF8220`, `FFFF8212`, and `FFFF82E3`; index progression is handled through `sub_2B8FC` and stored at `FFFF8109`.

This is a concrete SCI1 hardware receive path into the RAM area consumed by the command/message handlers. The exact selector-state reachability, frame progression through `FFFF8003..FFFF800A`, and accepted command-0x34 transaction remain unobserved.

Source: `EVIDENCE/EL19A_FFFF13D5_SERIAL_INGRESS_COPY_AND_ZERO_FILL_PROVENANCE_2026-12-25.md`.

## 3. Correct caller map for sub_2B4A4; retire the stale sub_2B6F0 name

The pinned static direct-call inventory `EVIDENCE/WO65120_function_call_summary.tsv` records:

- `sub_2B4A4` has direct callers `sub_2B306` and `sub_31070`.
- `sub_2B306` has callers `sub_2E97C`, `sub_2EF6C`, `sub_B57D8`, and `sub_B65C0`.
- `sub_31070` is reached from the separate `sub_30B2C` command/state path.
- `sub_2B4A4` is the routine beginning at `0x2B4A4`; address `0x2B6F0` lies inside that function and is not a separate function entry. The older shorthand `sub_2B6F0` should not be used as a caller/function identity.

The two relevant `sub_2B4A4` state branches must remain distinct:

1. **State 5 → `sub_2C220`.** `sub_2C220` dispatches command selector `FFFF8003 == 0x34` to `sub_2C574`. This is the destination-addressed copy handler.
2. **State 6 → `sub_2C2C0`.** This is a different dispatcher using its own substate/command checks. Its `0x34` handling can reach `sub_30B2C`, which conditionally calls `sub_31070`. Do not conflate this route with state-5 `sub_2C220 → sub_2C574`.

The `sub_2B306` caller population is not a single identified serial receive chain; it includes diagnostic/HCAN-associated callers. The `sub_31070` caller context is the separate state/command route. Thus the existence of the direct call graph does not establish that the state-5 destination-copy branch is reached in Path B, nor that it receives a particular R4 value.

Sources:
- `EVIDENCE/WO65120_function_call_summary.tsv`
- `CONTROL/ARCHIVE/2026-12-13/WO65242.md`
- `EVIDENCE/EL19A_FFFF8003_COMMAND_PATH_REINITIALIZATION_V24.md`
- `EVIDENCE/EL19A_ROM_CARTOGRAPHY_Z04_THREE_MINUTE_SURVEY_V20_2026-12-27.md`
- `EVIDENCE/EL19A_SUB31070_STATE_PATH_V16.md`

## 4. Command-0x34 copy semantics are real; request layout and authorization are not resolved

For the state-5 `sub_2C220` path:

- `FFFF8003` is the command selector; value `0x34` branches to `sub_2C574`.
- `sub_2BD74` assembles a big-endian U32 destination pointer from four bytes at `FFFF8005 + incoming R4`.
- `FFFF8009` supplies the byte count.
- Payload bytes begin at `FFFF800A`.
- `sub_2BDA6` performs the destination copy, and `sub_2BDEA` compares the destination bytes with the payload for readback verification.

The inspected copy helper has no destination-range guard of its own. Caller-side authorization, incoming R4, a complete valid buffer layout, receive-state progression, and actual execution are still unresolved. Therefore this is a static write capability, not proof of an unrestricted or observed arbitrary-memory write.

Source: `EVIDENCE/EL19A_COMMAND34_DESTINATION_COPY_PARSER_V23.md`.

## 5. Flash-kernel and custom-vector staging remain unproven

The flash routine at `0x4B34` uses RAM function pointers `FFFF1820` (Init) and `FFFF1810` (Erase/Program), with the workspace around `FFFF1800..FFFF1848`. The pinned listing treats this range as undefined/reserved RAM; the bounded search found no `movca.l` and no code-side copy/fill that installs the micro-ROM. No direct call into `0x4B34` was identified.

The separate guarded custom-vector path at `0x157C/0x157E` uses `VBR=FFFF8504` and therefore reads the TRAPA slot at `FFFF85FC`, but a complete, live four-byte handler pointer at the instant of TRAPA is not established. Its separate gates include the `sub_33FE()` result `0x40` and `FFFF83D3 == 2`.

**Permission-polarity correction:** at the `sub_1C5C` parser branch around `0x1CA8–0x1CAA`, the copy/CRC path is taken when `FFFF83AD.bit3` is **SET**; a clear bit takes the rejection branch. Startup initializes the containing longword to `0xFFFFFFFF`, so the bit begins set. Any "active-low permission" wording in the 2026-12-27 flash-service map is incorrect.

Sources:
- `EVIDENCE/EL19A_FLASH_SERVICE_VECTOR_VBR_DEPENDENCY_MAP_2026-12-27.md`
- `EVIDENCE/EL19A_FFFF8566_CONDITIONAL_SERVICE_LOADER_WRITE_PATH_2026-12-27.md`
- `EVIDENCE/EL19A_USER_PROGRAM_MODE_ENTRY_TRACE_V1.md`
- `EVIDENCE/EL19A_FLASH_PROTECTION_STATIC_CLOSURE_V1.md`

## 6. Consolidated status

| Claim | Status |
|---|---|
| Path B selects VBR `0x20004` | TARGET-PROVEN |
| SCI1 ERI/RXI vector slots exist in that table | TARGET-PROVEN |
| SCI1 receive routine reads RDR1 and conditionally stages bytes into command RAM | TARGET-PROVEN |
| SCI1 RX is enabled and eligible during the initial Path-B wait | NOT ESTABLISHED |
| A complete received command-0x34 frame reaches the state-5 dispatcher | NOT OBSERVED |
| State-5 `sub_2C220 → sub_2C574` destination-copy capability | TARGET-PROVEN |
| Actual R4/destination-field offset and caller authorization | UNRESOLVED |
| State-6 `sub_2C2C0` route is the same dispatcher as state 5 | FALSE — separate route |
| Complete micro-ROM installed at `FFFF1810/FFFF1820` | NOT ESTABLISHED |
| Complete handler pointer installed at `FFFF85FC` before TRAPA | NOT ESTABLISHED |
| Dynamic handler calls `0x4B34` / flash operation occurs | NOT ESTABLISHED |

No live ECU transaction, packet capture, RAM snapshot, vector installation, or flash operation was observed. No ROM, calibration, XML/XDF, LST, A2L, workbook, or tooling was changed.


## 2026-12-31 post-publication erratum — Path-B SCI1 and command-0x34 trace

The V1 report is superseded for the following specific points by `EVIDENCE/EL19A_PATH_B_SERIAL_INGRESS_AND_COMMAND34_STAGING_TRACE_V2_2026-12-31.md`:

1. The state-6 `0x80/0x08` setup at `loc_2C634` takes its full setup branch when `FFFF860D.bit5` is **clear** (`TST #0x20` / `BT loc_2C652`), not set. The short `0x80` response is the bit-set path.
2. The first explicit SCI1 `RE/RIE` enable is the SCR1 write at `0x2C7A2` (`OR 0x50`); `0x2C81C` clears both bits and `0x2C86E` clears TE. Reset-time VBR/vector installation and SR unmasking do not themselves enable SCI1 receive.
3. The RXI/ERI handler calls `sub_2B9A4` only when `FFFF8220 != 2`, `FFFF8212 != 6`, and `FFFF82E3.bit3` and `.bit0` are both clear.
4. The receiver's staged state0/1/2/3 path can populate the command buffer across one accepted serial byte stream. State1 stages the two-byte header at `FFFF8003..FFFF8004`; state2 stages the body at `FFFF8005+index`.
5. In the state-5 `0x34` route, `sub_2C220` checks `FFFF8003 == 0x34` and does not test `FFFF8004 == 0x83`. At `0x2C57E`, bytes `E4 00` mean `MOV #0,R4`; `sub_2BD74` therefore reads the big-endian destination pointer from `FFFF8005..FFFF8008`, with count at `FFFF8009` and payload at `FFFF800A`.
6. `sub_2BDA6` guards source-index wrap (maximum non-wrapping count 250) but has no local destination-region check. This is a conditional packet-directed byte-copy candidate, not proof of unrestricted memory access, valid micro-ROM staging, or a flash operation.
7. The `sub_2B4A4` call at `0x2B3F0` lies in the separate prologue/epilogue region beginning `0x2B380`; `sub_2B306` is a separate helper ending at `0x2B31C`. The other direct call is `0x31280` in `sub_31070`. Incoming R4 is not used by `sub_2B4A4` before local overwrite.

The generic copy path can conditionally target RAM locations such as `FFFF1810/FFFF1820` or `FFFF85FC` if an accepted packet supplies those destinations, but no accepted transaction, valid staged code, complete handler installation, or dynamic call to `0x4B34` is established. The V1 bounded-negative conclusion remains valid only for the **direct application invocation / flash handoff**; it must not be read as proof that no generic packet-directed RAM-copy primitive exists.
