# sub_2C574 second call-site and State-5 poller-tail reconciliation — V5 (2027-01-02)

## Executive correction

The second direct call to `sub_2C574` at `0x2C90E` is **not a separate outer-State-6 poller ingress**. It is in `sub_2C74E`, whose only direct caller is `0x2C6CC` from `loc_2C634`; the only direct branch to `loc_2C634` is `0x2C29A` from the selector/subcommand path in `sub_2C220`. `sub_2C220` is called from `sub_2B4A4` only on the outer-State-5 arm at `0x2B6F8`.

Accordingly, both direct `sub_2C574` call sites are downstream of the outer-State-5 dispatcher:

1. Direct selector path: `outer State 5 -> sub_2C220 -> selector 0x34 -> sub_2C574` at `0x2C246`.
2. Poller-tail path: `outer State 5 -> sub_2C220 -> selector 0x80/subcommand 0x08 -> loc_2C634 -> sub_2C74E -> later selector 0x34 -> sub_2C574` at `0x2C90E`.

The actual outer-State-6 branch is separate: `sub_2B4A4` calls `sub_2C2C0` at `0x2B718`. The `0x2C90E` call is not reached through this callsite or through `sub_2C2C0`.

## 1. Direct caller and branch-in census

The pinned listing gives the following direct code-flow facts:

| Address | Instruction / target | Consequence |
|---|---|---|
| `0x2B6F6..0x2B6F8` | loads `0x2C220`, then `jsr @r2` | `sub_2C220` is entered from the outer-State-5 arm (`R6==5`) of `sub_2B4A4` |
| `0x2B716..0x2B718` | loads `0x2C2C0`, then `jsr @r2` | `sub_2C2C0` is entered separately from the outer-State-6 arm (`R6==6`) |
| `0x2C242..0x2C246` | selector `0x34` compare; branch to `sub_2C574` | first State-5 selector-0x34 copy call |
| `0x2C296..0x2C29A` | subcommand `0x08` compare; branch to `loc_2C634` | State-5 selector-0x80/subcommand-0x08 setup path |
| `0x2C6CC` | `bsr sub_2C74E` | sole direct caller of the poller/helper body |
| `0x2C90A..0x2C910` | selector `0x34` compare; `jsr @r2` with target `0x2C574` | second State-5-tail selector-0x34 copy call |

A pinned-listing text census finds exactly one direct caller of `sub_2C74E` (`0x2C6CC`), exactly one branch-in to `loc_2C634` (`0x2C29A`), and the two outer dispatcher calls shown above. This is a direct static caller/boundary result; it does not exclude unusual computed control transfers or runtime modification.

## 2. The poller-tail sequence

`sub_2C220` is the State-5 dispatcher. Its selector `0x80` path examines `FFFF8004`; subcommand `0x08` branches to `loc_2C634` at `0x2C29A`. `loc_2C634` checks `FFFF860D.bit5`:

- When bit5 is set, it takes the full setup path, including the conditional clears of `[FFFF8478, FFFFB614)` and `[FFFF1000, FFFF3B86)`, peripheral/configuration setup, and the `sub_2C74E` call at `0x2C6CC`.
- When bit5 is clear, it takes the short response path and does not enter `sub_2C74E`.

`sub_2C74E` then:

- temporarily sets SCI1 `RE/RIE` at `0x2C79A..0x2C7A2`;
- clears `RE/RIE` at `0x2C81A..0x2C81C` before its later validation/dispatch work;
- validates the segmented buffer checksum at `0x2C81A` (call to `sub_2BD18`);
- reads the current selector at `FFFF8003` around `0x2C828` and selects among the later poller-tail branches;
- if the selector is `0x34`, compares at `0x2C90A` and calls `sub_2C574` at `0x2C90E..0x2C910`.

The `0x2C90E` call is therefore a second conditional call into the generic packet-directed copy helper, but it is downstream of the `0x80/0x08` State-5 setup branch. It is not a separately rooted State-6 poller.

## 3. Keep the two outer dispatchers distinct

| Outer state in `sub_2B4A4` | Caller | Dispatch family | Relation to `sub_2C574` / `sub_30D04` |
|---|---|---|---|
| State 5 | `0x2B6F8` | `sub_2C220` | Direct selector-0x34 call at `0x2C246`; also the `0x80/0x08` tail via `loc_2C634 -> sub_2C74E` can later call `sub_2C574` at `0x2C90E`. Its selector-0x36 branch goes to `loc_2CC1C`, not `sub_30D04`. |
| State 6 | `0x2B718` | `sub_2C2C0` | Separate security/service dispatcher. Its selector-0x36 arm may call `sub_30D04` only when inner `U32[FFFF8440]==3` and both `FFFF8444.bit7` and `.bit6` are set. |

`loc_2C634` is not entered by `sub_2C2C0`; its only direct branch-in is at `0x2C29A`, in the `sub_2C220` State-5 dispatcher. `sub_2C2C0` begins at `0x2C2C0`, after that branch instruction.

## 4. Effect on the current FFFF8478 / 0x36 assessment

This correction removes the apparent independent State-6 poller copy ingress at `0x2C90E`. It does **not** remove the copy helper's generic destination capability: both State-5 routes still call `sub_2C574`, which reconstructs a runtime destination pointer from `FFFF8005..FFFF8008`, reads count from `FFFF8009`, and copies payload beginning at `FFFF800A` via `sub_2BDA6` without a local destination allowlist.

However, neither State-5 call path is the outer-State-6 route into `sub_2C2C0` and thus neither is itself the direct `0x36 -> sub_30D04` route. The separate outer-State-6 transition and inner service-state/flag gates remain as documented in V4. No live packet or accepted copy is observed, and no fixed-code-only path has been established that leaves inner state 3 with both high flag bits set.

Preserve the following independent limits:

- `0x31196` is statically unreachable from the two proven `sub_31070` direct callers because the call body requires inner state 5 while the callers enter with state 3 or below 3.
- `0x2C8C6` calls the RAM address `FFFF8478` only after the full setup path has zero-filled `[FFFF8478, FFFFB614)`; the later message-buffer fill does not restore a valid code image.
- `sub_30D04` still contains the V2 destination bounds-check arithmetic defect, and `FFFF844E` remains the sequential index cursor (V3 correction).
- No valid executable RAM image, vector handoff to `0x4B34`, or flash-helper invocation is established.

## 5. Supersession and disposition

This report supersedes the prior description of `0x2C90E` in `CONTROL/WO90391.md` and `EL19A_PATH_B_POLLER_AND_FLASH_HANDOFF_RECONCILIATION_V1_2026-12-31.md` as an independent State-6 poller route. The callsite exists; its outer-state provenance was misclassified. Use the exact ancestry above.

**Disposition: RECORD_ONLY. Full flash chain remains NO-GO.** Static only: no ECU, bus, J2534, pin/RAM/SFR, boot-mode, erase, write, or programming action.

## Source anchors

- Outer dispatcher calls: `0x2B6F6..0x2B6F8` and `0x2B716..0x2B718`.
- State-5 selector dispatcher and subcommand branch: `0x2C220..0x2C29C`.
- Only `loc_2C634` branch-in and poller call: `0x2C29A`, `0x2C634..0x2C6CC`.
- Sole `sub_2C74E` direct caller: `0x2C6CC`.
- SCI1 temporary receive enable/disable: `0x2C79A..0x2C81C`.
- Poller-tail selector-0x34 check/call: `0x2C90A..0x2C910`.
- Direct state-6 `sub_2C2C0` call: `0x2B718`; decoder dispatch: `0x2C4F8..0x2C51A`.
- Prior controlling reports: `EL19A_FFFF8444_FLAG_INIT_AND_OUTER6_BLOCK_DISPATCH_RECONCILIATION_V4_2027-01-02.md`, `EL19A_FFFF8478_BLOCK_LOADER_AND_CALL_REACHABILITY_AUDIT_V2_2027-01-02.md`, and `EL19A_PATH_B_POLLER_AND_FLASH_HANDOFF_RECONCILIATION_V1_2026-12-31.md`.