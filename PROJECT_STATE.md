# EL19A Project State

## Current static checkpoint — 2027-01-02 (Path-B outer State-3 progression fan-out, V48)

Published `EVIDENCE/EL19A_PATH_B_OUTER_STATE3_PROGRESSION_FANOUT_V48_2027-01-02.md` for the consumer entered when U32[FFFF821C]=3.

- If U32[FFFF8220] is zero, the path selects state 5.
- If it is nonzero, FFFF8444+4 bits7:6 or FFFF82DC+6.bit4 set selects state 6; otherwise U32[FFFF8224]=2 selects state 8; otherwise FFFF82DC+0x0B nonzero retains 3, while zero selects 6.
- The selected state-5/6/8 consumers run in the same sub_2B4A4 invocation: state 5 calls sub_2C220 and selects 0/4; state 6 calls sub_2C2C0 and stores its return; state 8 uses progression count to select 7 or reset to 0.
- Selector-0x31 raw return 3 therefore enters a multi-gate progression, not a fixed terminal meaning. Static only; no runtime transition inferred. RECORD_ONLY; full flash chain remains NO-GO.

## Current static checkpoint — 2027-01-02 (Path-B outer State-2 admission gates, V47)

Published `EVIDENCE/EL19A_PATH_B_OUTER_STATE2_ADMISSION_AND_CHECKSUM_GATES_V47_2027-01-02.md` for the outer consumer entered when U32[FFFF821C]=2.

- FFFF82DC+5 mask 0xA0 nonzero resets outer state to 0; FFFF82DC+4.bit2 clear skips deeper admission and retains 2.
- With bit2 set, U32[FFFF8220]=0 requires sub_2BD18 nonzero plus phase 0x10/0x11/0x01, FFFF8002=0xFD and FFFF8003=0x81 to commit state 3.
- If U32[FFFF8220] is nonzero, only values 1 or 3 are accepted; sub_2BD18 and phase/header checks then either commit state 3, reset progression while retaining state 2, or reset outer state to 0 for unsupported values.
- State 3 is entered through the shared continuation in the same sub_2B4A4 invocation. The sub_2BD18 result is a predicate, not an outer-state return. Static only; no live transaction inferred. RECORD_ONLY; full flash chain remains NO-GO.

## Current static checkpoint — 2027-01-02 (Path-B outer State-4 consumer, V46)

Published `EVIDENCE/EL19A_PATH_B_OUTER_STATE4_CONSUMER_SUB_2CFB8_STATUS_GATES_V46_2027-01-02.md` for the consumer reached when U32[FFFF821C]=4.

- State-4 calls sub_2CFB8, then immediately reloads FFFF82DC status bytes; the helper's R0 is discarded by the outer caller.
- FFFF82DC+4.bit5, FFFF82DC+5.bit6, or FFFF82DC+5.bit4 set causes an explicit state-8 commit.
- If those are clear, FFFF82DC+5.bit7 set clears bit7, sets bit4 in FFFF82DC+4 and calls sub_2C0EA while retaining state 4; bit7 clear enters a deeper tree using bit0, bit6, bit2, U32[FFFF8220], FFFF8444 and sub_2BD18 checks that may retain 4 or commit 3/8.
- Selector-31 raw return 4 therefore enters a multi-gate consumer, not an automatic accepted state. Static only; no runtime transition or protocol acceptance inferred. RECORD_ONLY; full flash chain remains NO-GO.

## Current static checkpoint — 2027-01-02 (Path-B outer State-0/1 handler effects, V45)

Published `EVIDENCE/EL19A_PATH_B_OUTER_STATE0_STATE1_HANDLER_SUB_2C18A_SUB_2C164_V45_2027-01-02.md` to resolve two in-domain numeric consumer branches from V43/V44.

- Incoming value 0 enters the State-0 gate. If FFFF82DC+4.bit5 is clear, the pass exits without advancement; if set, it calls sub_2C18A and commits state 1.
- sub_2C18A masks SCI_SMR1_B+2, then selects SCI_SMR1_B+1 as 0x0F for U32[FFFF8220]=0, 0x40 for value 3, or 0x3B for other nonzero values.
- Incoming value 1 calls sub_2C164, which ORs 0x70 into SCI_SMR1_B+2 and tail-enters shared loc_2C00E. That shared body resets parser/progression/response workspace including FFFF8440, then returns; outer code explicitly commits state 2.
- These are static register/RAM write paths only. No live SCI activity, runtime transition or accepted transaction inferred. RECORD_ONLY; full flash chain remains NO-GO.

## Current static checkpoint — 2027-01-02 (Path-B outer-state 0–8 numeric return consumers, V44)

Published EVIDENCE/EL19A_PATH_B_OUTER_STATE0_TO8_RETURN_CONSUMER_MAP_V44_2027-01-02.md to connect V43's numeric-overlap child returns to the outer consumer sub_2B4A4.

- The outer function loads raw U32[FFFF821C] and consumes it as a numeric branch value.
- Value 0 enters the State-0 gate; if E0.bit5 is set, sub_2C18A runs and state 1 is committed; if clear, the routine exits without advancement.
- Value 1 calls sub_2C164 and is then replaced by state 2.
- Value 2 has dedicated parser/phase/header/checksum admission; 3 has progression gates and may select 5/6/8; 4 calls sub_2CFB8; 5 calls sub_2C220 and selects 0/4; 6 calls sub_2C2C0; 7 calls sub_31354; 8 selects 7 or resets to 0 based on progression count.
- This maps control-flow consequences but does not assign intended protocol semantics or prove live ECU activity. RECORD_ONLY; full flash chain remains NO-GO. No ROM/calibration/XML/XDF/A2L/tool/ECU/hardware change.

## Current static checkpoint — 2027-01-02 (Path-B State-6 count-below-2 return-domain reconciliation, V43)

Published `EVIDENCE/EL19A_PATH_B_STATE6_COUNT_LT2_PRIMARY_MAP_RETURN_DOMAIN_RECONCILIATION_V43_2027-01-02.md`, consolidating the V18 count-below-2 selector map with individual return-contract evidence through V42.

- All 20 direct-map primary selector entries are accounted for, including selector 0x34's secondary-0x83 route and selector 0x02/0x06 generic wrappers. Unmatched primary selectors use generic `sub_30830`.
- 16 entries have only identified returns outside outer numeric states 0–8.
- Four entries have at least one identified return that numerically overlaps 0–8: selector 0x21 (explicit 1), selector 0x27 (0/1/potentially 8), selector 0x34 (explicit 0 in its count-other/fallback path), and selector 0x31 (raw 2–12, including 2–8).
- The four overlapping selectors require caller/consumer reconciliation before assigning state semantics. Numeric entry into the compare chain is not evidence of a valid transition, accepted transaction, or runtime failure.
- Static only; no ROM/calibration/XML/XDF/A2L/tool/ECU/hardware change. RECORD_ONLY; full flash chain remains NO-GO.

## Current static checkpoint — 2027-01-02 (Path-B State-6 selectors 0x02 / 0x06, V42)

Published `EVIDENCE/EL19A_PATH_B_SELECTOR02_SELECTOR06_SUB_2DE04_SUB_2DE10_RETURN_CONTRACT_V42_2027-01-02.md` for the two count-below-2 State-6 direct-map wrappers.

- `sub_2DE04` (selector 0x02) sets R4=2 and delay-slot R5=0x11, then tail-JMPs to `sub_30830`.
- `sub_2DE10` (selector 0x06) sets R4=6 and delay-slot R5=0x11, then tail-JMPs to the same helper.
- Neither wrapper has a local stack frame, return instruction, or R0 assignment; each preserves caller PR and propagates raw `sub_30830` R0.
- By V20, both return generic message-state output outside outer states 0–8. No runtime event/failure inferred. RECORD_ONLY; full flash chain remains NO-GO. No ROM/calibration/XML/XDF/A2L/tool/ECU/hardware change.

## Current static checkpoint — 2027-01-02 (Path-B State-6 selector 0x33, V41)

Published `EVIDENCE/EL19A_PATH_B_SELECTOR33_SUB_2FB8C_RETURN_CONTRACT_V41_2027-01-02.md` for the count-below-2 State-6 child `sub_2FB8C`.

- The child has no local RTS; valid input/table paths tail-JMP to `sub_2B734`, while zero, above-10 and lookup-sentinel paths tail-BRA to `sub_30830`.
- Valid staged first-byte range is 1–10 and the lookup entry from the table rooted at 0x14614 must not be FFFF. Per-value status gates select only a response flag (0/1) appended after marker 's'; they do not produce function R0.
- Both terminal helpers propagate generic message-state R0 outside outer states 0–8. No direct numeric return or local R0 override exists. RECORD_ONLY; full flash chain remains NO-GO. No ROM/calibration/XML/XDF/A2L/tool/ECU/hardware change.

## Current static checkpoint — 2027-01-02 (Path-B State-6 selector 0x32, V40)

Published `EVIDENCE/EL19A_PATH_B_SELECTOR32_SUB_30540_RETURN_CONTRACT_V40_2027-01-02.md` for count-below-2 State-6 child `sub_30540`.

- Zero, greater-than-0x0C, or lookup-sentinel paths call `sub_30830` and propagate generic message-state R0.
- Selector-specific set status bits route through response construction, `sub_2B792(R4=0,R6=0)`, and final `sub_2B734`; that generic finalizer R0 survives, while the earlier helper result is temporary.
- When those status gates are clear, the child directly returns call-specific `sub_2B792(R4=0x32,R5=0x78,R6=3)` output: `0x0A` or `U8[FFFF82E4] | 0x80`. Both are outside outer states 0–8; its generic helper result on the zero-word sub-branch is overwritten with literal 0x0A.
- Selector 0x32 is mixed/potentially overlapping; source-byte domain and state meaning unresolved. RECORD_ONLY; full flash chain remains NO-GO. No ROM/calibration/XML/XDF/A2L/tool/ECU/hardware change.

## Current static checkpoint — 2027-01-02 (Path-B State-6 selector 0x31, V39)

Published `EVIDENCE/EL19A_PATH_B_SELECTOR31_SUB_306D0_RETURN_CONTRACT_V39_2027-01-02.md` for the count-below-2 State-6 child `sub_306D0`.

- If staged first byte `FFFF8005` is zero, the child calls `sub_2B734` and propagates generic message-state R0.
- Nonzero first bytes above 0x0C or with lookup-word sentinel 0xFFFF call `sub_30830` and propagate generic message-state R0.
- Table-resolved nonzero bytes 2–12 are reloaded from the copied byte at `FFFF2150+0x83C` after `sub_2B734`. Values 2–12 are returned directly; 2–8 numerically overlap outer state numbers.
- The table-resolved byte-1 path computes/stores a derived word and explicitly overwrites R0 with fixed 0x41C.
- Selector 0x31 is mixed and overlaps outer numeric states 2–8; meanings unresolved. RECORD_ONLY; full flash chain remains NO-GO. No ROM/calibration/XML/XDF/A2L/tool/ECU/hardware change.

## Current static checkpoint — 2027-01-02 (Path-B State-6 selector 0x30, V38)

Published `EVIDENCE/EL19A_PATH_B_SELECTOR30_SUB_2D450_RETURN_CONTRACT_V38_2027-01-02.md` for the count-below-2 State-6 child `sub_2D450`.

- The parent has one common cleanup and RTS. Cleanup scans 16 bytes `FFFF9BC0–FFFF9BCF`: any nonzero byte preserves the incoming R0; all-zero forces fixed `R0=0x24A`.
- Incoming R0 is generically finalized by `sub_2B734`/nested `sub_2DDA8` or `sub_30830` on direct error routes; V20 puts those generic classes outside 0–8.
- Three `sub_30830` error paths then call `sub_2B18E`. That helper clears the exact 16-byte region scanned by the parent, so the parent necessarily overwrites its `R0=0x27` helper return with `R0=0x24A`.
- Final child return classes are generic message-state outputs or fixed 0x24A, both outside outer states 0–8. No runtime failure inferred. RECORD_ONLY; full flash chain remains NO-GO. No ROM/calibration/XML/XDF/A2L/tool/ECU/hardware change.

## Current static checkpoint — 2027-01-02 (Path-B State-6 selector 0xA0, V37)

Published `EVIDENCE/EL19A_PATH_B_SELECTOR_A0_SUB_2D104_RETURN_CONTRACT_V37_2027-01-02.md` for the count-below-2 State-6 child `sub_2D104`.

- Failed initial status-bit3 gate propagates generic `sub_30830` message-state output.
- With status bit3 set and `FFFF34B2.bit5` clear, the child returns call-specific `sub_2B792(R4=0xA0,R6=5)` output: `0x0A` or `U8[FFFF82E4] | 0x80`. The helper's generic sub-branch value is overwritten by literal 0x0A.
- With both bits set, the extended response branch calls `sub_2B792(R4=0,R6=0)`, `sub_2B734` and conditionally `sub_BE2B8`, but later overwrites R0 with fixed `0x90` for an indexed store before the common epilogue.
- All identified completed return classes are outside outer states 0–8. No runtime failure inferred. RECORD_ONLY; full flash chain remains NO-GO. No ROM/calibration/XML/XDF/A2L/tool/ECU/hardware change.

## Current static checkpoint — 2027-01-02 (Path-B State-6 selector 0x27, V36)

Published `EVIDENCE/EL19A_PATH_B_SELECTOR27_SUB_2FC6C_RETURN_CONTRACT_V36_2027-01-02.md` for count-below-2 State-6 child `sub_2FC6C`.

- Secondary selector 1: validation failures propagate generic `sub_30830` message-state output; accepted path calls `sub_2B734` and `sub_31382`, then explicitly returns `R0=1`.
- Secondary selector 2: rejection branches call `sub_30830` but then explicitly set `R2=0`, converted to final `R0=0`; accepted response path returns `U8[FFFF82E2] | 0x08` after `sub_2B734`. That byte has bit3 set and can numerically equal 8; its producer domain remains open.
- Unsupported secondary selector propagates generic `sub_30830` output.
- Selector 0x27 is mixed and overlaps the outer state-number domain through returns 0, 1, and potentially 8. No semantics assigned; RECORD_ONLY; full flash chain remains NO-GO. No ROM/calibration/XML/XDF/A2L/tool/ECU/hardware change.

## Current static checkpoint — 2027-01-02 (Path-B State-6 selector 0x3B, V35)

Published `EVIDENCE/EL19A_PATH_B_SELECTOR_3B_SUB_308B0_RETURN_CONTRACT_V35_2027-01-02.md` for the count-below-2 State-6 child `sub_308B0`.

- The child has one common epilogue/RTS. Its three completed response routes are: zero-first-byte response through `sub_2B734`; accepted nonzero-header response through nested `sub_30AD4` and then `sub_2B734`; and invalid/default response through `sub_30830`.
- The nested `sub_30AD4` helper's delay slot increments R5 only; its epilogue preserves R0. The parent returns directly from that nested helper to its own preserving epilogue.
- By V20, both finalizer families propagate generic message-state R0, outside outer states 0–8. No fixed/state-valued return override was found. No live failure is inferred. RECORD_ONLY; full flash chain remains NO-GO. No ROM/calibration/XML/XDF/A2L/tool/ECU/hardware change.

## Current static checkpoint — 2027-01-02 (Path-B State-6 selector 0xAC, V34)

Published `EVIDENCE/EL19A_PATH_B_SELECTOR_AC_SUB_2FEFC_RETURN_CONTRACT_V34_2027-01-02.md` for the count-below-2 State-6 child `sub_2FEFC`.

- The child has one common RTS/epilogue and three traced return classes: fixed `R0=0x83C` on the early staged-byte-below-`0x81` route; generic message-state output on two `sub_30830` branches; and fixed `R0=0x372` after the response-completion `sub_2B734` call.
- The `sub_2BD74` result is used as continuing response data. The final `sub_2B734` result is overwritten by the fixed `0x83C` then `0x372` loads; the final store uses offset `FFFF2F00+0x372`.
- All identified return classes are outside outer states 0–8. Static next-pass no-match behavior is not evidence of runtime failure. RECORD_ONLY; full flash chain remains NO-GO. No ROM/calibration/XML/XDF/A2L/tool/ECU/hardware change.

## Current static checkpoint — 2027-01-02 (Path-B State-6 selector 0xA4, V33)

Published `EVIDENCE/EL19A_PATH_B_SELECTOR_A4_SUB_2F864_RETURN_CONTRACT_V33_2027-01-02.md` for the count-below-2 State-6 child `sub_2F864`.

- The child has one common RTS/epilogue. Completed exits return generic `sub_2B734/sub_30830` message-state values, direct `sub_2B792(R4=0xA4,R6=3)` values (`0x0A` or `FFFF82E4|0x80`), fixed `R0=0x674`, or fixed `R0=0x8D`.
- The direct helper branch is reached by the FFFF9BFF bit gates or a specific staged-header path. The helper's R4-nonzero/R6=3 return was traced: the generic helper result in one branch is overwritten with literal 0x0A.
- The `0x674` path uses the sub_2BD74 result to compute a store value, then returns the reloaded index 0x674. The `0x8D` path clears bit 2 of a status byte, then reloads the index 0x8D before epilogue; neither status byte is returned.
- All identified return classes are outside outer states 0–8. This is a static return-domain result, not proof of a live failure or transaction. RECORD_ONLY; full flash chain remains NO-GO. No ROM/calibration/XML/XDF/A2L/tool/ECU/hardware change.

## Current static checkpoint — 2027-01-02 (Path-B State-6 selector 0x12, V32)

Published `EVIDENCE/EL19A_PATH_B_SELECTOR12_SUB_2F6E8_RETURN_CONTRACT_V32_2027-01-02.md` for the count-below-2 State-6 child `sub_2F6E8`.

- Staged header validation requires bytes `FFFF8005..FFFF8007` to be `01 01 xx`, with unsigned `xx >= 0x81` and exact equality to the byte at `FFFF2F00+0x372`.
- Failed validation calls `sub_30830`; successful response construction calls `sub_2B734`. Each path has its own helper finalizer.
- The single epilogue preserves R0. Both helpers propagate generic message-state output outside outer states 0–8, so all traced completed exits of selector 0x12 are out-of-domain.
- The raw return is stored to `FFFF821C`; next outer-state comparison behavior is static only. No runtime fault is inferred. RECORD_ONLY; full flash chain remains NO-GO. No ROM/calibration/XML/XDF/A2L/tooling/ECU/hardware change.

## Current static checkpoint — 2027-01-02 (Path-B State-6 selector 0xA3, V31)

Published `EVIDENCE/EL19A_PATH_B_SELECTOR_A3_SUB_2F324_RETURN_CONTRACT_V31_2027-01-02.md` for the count-below-2 State-6 child `sub_2F324`.

- The complete function body has exactly two JSR sites (`sub_21BE4` at `0x2F34C`, `sub_2B734` at `0x2F444`) and one RTS at `0x2F45A`.
- The first helper result is overwritten in the JSR delay slot by `R0=3`, consumed as the loop bound at `0x2F35C`; it is not returned.
- All internal loop/branch paths converge on the final `sub_2B734` call. Its delay slot changes R5 only; the remaining epilogue preserves R0.
- Under the V20 finalizer proof, every traced completed exit propagates generic message-state R0 outside outer states 0–8. This will miss the outer explicit state comparison chain if stored and consumed as-is, but no runtime failure is inferred.
- RECORD_ONLY; full flash chain remains NO-GO. No ROM, calibration, XML/XDF, A2L, tool, ECU state or hardware change.

## Current static checkpoint — 2027-01-02 (Path-B State-6 selectors 0x21 / 0x22, V30)

Published `EVIDENCE/EL19A_PATH_B_SELECTOR21_AND_SELECTOR22_RETURN_CONTRACT_V30_2027-01-02.md` for the count-below-2 State-6 child selectors.

- Selector `0x21` / `sub_2EF6C` is a mixed return contract: raw `FFFF9BFF` exits are bounded by bit 6 set (`0x40–0x7F`, or `0xC0–0xFF` after the helper reload), an explicit `R0=1` table-validation exit, and generic message/SCI finalizer results. The raw values are outside 0–8; the explicit 1 is numerically in-domain, but its state meaning is unresolved.
- Selector `0x22` / `sub_2E97C` returns generic message-state output except for the selector-`0x11` response-marker path, which overwrites R0 with fixed `0x5AA` when marker `FFFF2150+0x80B == 0x46` and `FFFF8460` is nonzero. Both classes are outside outer states 0–8.
- Both child returns flow to the State-6 caller's `FFFF821C` store. Out-of-domain results miss the outer 0–8 compare chain on the next pass, but no runtime fault is inferred. Selector 0x21 must not be classified globally as out-of-domain because its explicit return of 1 is numerically within the outer-state range; the raw status-byte classes themselves are outside 0–8.
- Static listing only. No message reception/transmission, live ECU behavior, flash operation, ROM/calibration/XML/XDF/A2L/tooling or hardware change is claimed. RECORD_ONLY; full flash chain NO-GO.


## Current master-atlas checkpoint — 2027-01-02 (batch04 target-byte boundary and BSR decode)

The `sub_5C34` master-index extent has been corrected from the over-wide candidate `[0x5C34,0x165E8)` to `[0x5C34,0x5C7C)`, including its executed RTS delay slot. It is locally supported at 72 bytes and belongs only to R02.

Four BSR-shaped words embedded in R22/R23 data records were removed from executable call/unresolved registers and retained as typed non-code observations: `0x1659E → 0x16C7A`, `0x165B6 → 0x16F52`, `0x165CE → 0x1730A`, and `0x16C7A → 0x17566`. The superficially similar `0x20404` BSR remains unresolved because this bounded audit does not prove source code/data ownership.

Updated WO65120 counts: 6,128 resolved target edges, 226 unresolved observations, 1,873 summary rows with zero graph-summary count mismatches. Master index remains 1,882 rows; nodes now 7,891; typed relationship graph 10,385 rows with zero dangling references, duplicate IDs or blank required provenance. ROM/RAM access shards and all 23,630 access observations are unchanged.

This is a bounded local correction, not a complete function census. Remaining indirect calls, code/data/orphan ownership, selector pointers and Z17 child-to-DTC mapping remain open. WO90394 remains IN_PROGRESS. No ROM, calibration, A2L, XML/XDF, tool, ECU or vehicle hardware changed.



## Current master-atlas checkpoint — 2027-01-02 (typed graph and access reattribution)

The master function index now contains 1,882 rows, including five locally adjudicated callback/tail entries from pinned-LST boundary batches 01–02. Prior candidate boundaries for `sub_AE5C4`, `sub_AF484`, `sub_366A4` and `sub_37074` have been corrected; `loc_AF538` is a continuation block and `0x3675C` remains an unresolved code island.

A PC-bounded reattribution moved 42 access observations to their new owners; 13 remain correctly assigned within the shortened existing function bodies. ROM/RAM access denominators remain 1,053 + 22,577 = 23,630.

The master relationship graph contains 10,405 typed, directed, provenance-bearing edges and references 7,889 nodes. All relationship endpoints and all 23,630 ROM/RAM access endpoints validate against the updated node index: zero dangling references, duplicate IDs or blank core/provenance fields. WO65120 remains reconciled at 6,130 call-target edges, 228 unresolved observations, 25 dispatch entries and 1,875 summary rows with zero graph-summary mismatches.

This is bounded local atlas correction, not a complete executable-function census. Pointer selector ownership, orphan `0x3675C`, `0xAF5B0` RTS/NOP, remaining indirect observations and Z17 child-to-DTC mapping remain open. WO90394 remains IN_PROGRESS. No ROM, calibration, A2L, XML/XDF, tooling, ECU or hardware changed.


## Current static checkpoint — 2027-01-02 (ATU31 lane M1–M6)

- `EVIDENCE/EL19A_PATH_B_ATU31_STATIC_LANE_M1_M6_V1_2027-01-02.md` records the M1–M6 static lane and the M6 bench-readiness package. It confirms the single `sub_209A6` call per serviced IMI3A interrupt, Pφ/64 channel-3 tick, the first-wrap compare expectation (manual-derived), the `FFFF3DAD`/`FFFF3DA9` idx=8 seeding possibility, the ID-8 parser `0x1647C→0xB7AA6`, the `0x24F48` entry and `FFFF3E28/2A` writer order, and the `0x10F4` VBR=0 trap destination `0x264C`. Addendum V2 records the user bench go decision (blockers 2–6 closed by user statement; G1 go, user-stated only) and the Openport J2534 bus-visible run plan for blockers 7–9. No bench data is recorded in the repo. Static RECORD_ONLY; no ROM/calibration/tooling edits.

---

## 2027-01-01 — Task register entries 3–7

Recorded task register entries 3–7 in `TASK_REGISTER.md`: fuel/ignition closure (Z07–Z11 plus Z09), throttle/torque control (Z14 and Z13), monitor/qualification gaps (Z17), R14 mirror/trustful calibration bank, and R01/R02 startup/infrastructure boundaries. Entries 1–2 were not supplied. This is a recording only; no ROM, calibration, XML/XDF, A2L, tool, workbook, or work-order changes.

---

## 2027-01-01 — 7,000 rpm high-side soft-limit follow-up

Published [EVIDENCE/EL19A_7000RPM_SOFT_LIMIT_HIGH_SIDE_RECHECK_V1_2027-01-01.md](EVIDENCE/EL19A_7000RPM_SOFT_LIMIT_HIGH_SIDE_RECHECK_V1_2027-01-01.md) and added WO90228 Checkpoint V41; indexed the report in EVIDENCE/README.md.

- Rechecked the intended 7,000 rpm soft-throttle point against stock `VERSA f501.bin`. No target-proven high-side RPM condition joined through a throttle-command reduction to an effective throttle-controller endpoint was found. The stock soft limiter remains **NOT LOCATED / UNRESOLVED / POSSIBLY ABSENT**; 7,000 rpm is a design target, not a discovered stock value.
- January 1 APP-to-commanded-throttle evidence resolves `0x102E6` to torque arbitration. Its eight stock `0xFFFF` words are no-cap sentinels, so it is not the soft rev limiter.
- `0x0F3D6/0x0F3DE` remain low-range TVO upper-opening schedules (3,200 rpm axis; query saturates at 6,375 rpm); `0x0F0B2` remains a below-threshold degraded-operation candidate. Neither is the high-side limiter.
- Corrected the apparent ETC feedback interpretation: `FFFF1820` is the previous filtered MAF sample, not actual TPS. Software command words `FFFF33EC` and `FFFF33EA/FFFF33E2` are established, but their physical motor/H-bridge/external-controller endpoint is not.
- The separate stock hard injector cut remains proven at 6,550 rpm entry / 6,250 rpm recovery. Do not conflate it with the intended 7,000 rpm soft intervention.
- This is a bounded static recheck, not a global proof that no indirect or off-chip supervisor exists. WO90228 remains IN_PROGRESS. No ROM, calibration payload, XML/XDF, patcher, ECU state or hardware changed.

---
## 2027-01-01 — Adaptive LTFT writer and dual-channel A/F feedback closure

Published the target-side integration report, current finding and additive reconciliation:
- EVIDENCE/EL19A_LTFT_ADAPTIVE_WRITER_AND_DUAL_CHANNEL_FEEDBACK_V1_2027-01-01.md
- FINDINGS/records/FND-000093.md
- FINDINGS/reconciliations/REC-000098.md
- CONTROL/WO90393.md

Key correction: sub_50888(0) at 0x0508FE–0x050904 is the ordinary adaptive writer to U16[FFFF1C82]. It forms the destination from FFFF1C78+0x0A and an indexed offset of 2×channel; sub_51BF8 calls the helper with channel 0 only. The writer is reached each periodic sub_51BF8 pass at scheduler slot 0x021970. sub_51E48@0x51E84 is neutral initialization, not the only writer. sub_915A4 remains excluded as an adaptive LTFT writer.

The adaptive path is single-bank: FFFF1C82 is the active typed Bank 1 LTFT factor; FFFF1C84 is the inactive Channel-1 slot. Learned input state is the 8×8 Keep-Alive map FFFFA930–FFFFA9AF and scalar FFFFB370, with dwell, closed-loop/STFT stability, ECT, operating-state and monitor qualification; neutral 0x6400 initialization/reset, 90%–110% clamps, rich/lean monitors, Standby RAM retention and PID 0x07 exposure are recorded in FND-000093.

The second sub_55518 arbitration value is now joined from FFFF33CE to snapshot FFFF33D2 and into its Channel-1 fuel-pulse and monitor/averaging consumers. It is not a persistent Bank 2 STFT/LTFT commit. Preserve all frozen identities: FFFF1C6C = Bank 1 STFT; FFFF1C6E = alignment only; FFFF1C82 = Bank 1 LTFT; FFFF1C84 = inactive Channel-1 slot.

REC-000098 supersedes the older V4/V6 “adaptive writer unlocated” conclusion while retaining those reports unchanged as historical evidence. The exact computed effective-address store explains why the earlier literal-address/direct-base populations missed the writer.

No ROM, calibration cells, V23/V24 XML/XDF, A2L, listing, workbook, scripts, tools, scanner, ECU state or vehicle hardware were changed or tested. No live learned-value transition, physical AFR/lambda/fuel-mass/injector-time conversion or channel-to-pin mapping is claimed. Static software paths are closed; runtime behavior remains unobserved.

---

## 2027-01-01 addendum — soft-limit transient margin and consistent pedal transfer

Follow-on detail to the RPM / driver-authority clarification:

- The 7,000 rpm soft throttle intervention must use adequate anticipation / taper, control authority and hysteresis so routine pulls do not overshoot into the 7,100 rpm hard backup. The nominal 100 rpm gap is not a guarantee; actual RPM acceleration, rotating inertia, target delay and throttle-plate tracking require validation. The hard cut should be exceptional backup, not normal soft-limit control.
- Recommended initial three-mode architecture: use the same direct / broadly linear normalized pedal transfer across Normal, Sport and Ludicrous to preserve driver muscle memory. Differentiate output envelopes through the appropriate calibrated torque / ignition / fueling / airflow behavior, not by making Normal artificially sluggish or Ludicrous arbitrarily twitchy. Mode-specific pedal curves remain optional only if deliberate user testing justifies them.
- The direct / linear intent is retained; do not replace it with conventional exponential pedal softening. Exact raw pedal percentage = physical blade-angle degrees is not assumed; implement in the target-proven normalized demand domain and validate actual plate response while retaining ETC feedback and safety.
- Documentation updated in the MR18 goals, three-mode alignment review, and Stage-1 / Stage-2 workplan. No ROM or calibration payload changed.

---

## 2027-01-01 — RPM boundary and direct pedal-authority clarification

Superseding user clarification applied to the MR18 usable-powerband goal, the three-mode plan alignment review, the Sport-first RPM authority note and the Stage-1 / Stage-2 workplan.

- The intended one-time-flash RPM strategy is **7,000 rpm soft throttle-limiter ceiling / 7,100 rpm hard engine-speed backup**. These are boundaries, not shift targets or expected sustained operating speeds. The driver chooses shifts from measured power, gear crossover and conditions; approximately 6,800 rpm is a possible momentary shift point, not a requirement.
- The user prefers a high enough calibrated boundary to retain shift discretion rather than an unnecessarily conservative low ceiling. The 7,100 rpm hard backup remains the final bounded intervention; no operation above it is authorized.
- The soft throttle limiter must actually control acceleration at / around 7,000 rpm with sufficient anticipation, taper and hysteresis that the engine does not routinely overshoot into the 7,100 rpm hard cut. A nominal 100 rpm gap does not by itself prove that this will work. Validate transient overshoot and recovery.
- The Stage-1 / Stage-2 workplan now retains 7,000 / 7,100, removes the unjustified 7,200 rpm operating-axis extension, and requires target-proven RPM-axis coverage only as far as runtime queries need it.
- The user's intended pedal strategy is a direct, broadly linear / 1:1 one-time-flash pedal-to-demand relationship to maximize driver authority. Do not replace it with a conventional soft / exponential response. Implement the relationship in the correct normalized target demand domain; verify actual blade tracking because equal pedal / blade-angle percentages do not imply equal airflow or torque. Retain ETC feedback, plausibility and independent protections.
- ShiftPower remains an optional temporary workaround and A/B comparison tool, not a required final component.
- No ROM, calibration values, XML/XDF, ECU state or hardware were changed. Documentation / workplan wording only.

Updated documents:
- [MR18 usable powerband / shift / ETC goals](CONTROL/EL19A_MR18_USABLE_POWERBAND_AND_SHIFT_GOALS_2027-01-01.md)
- [Three-mode plan alignment review](CONTROL/EL19A_THREE_MODE_PLAN_ALIGNMENT_REVIEW_2027-01-01.md)
- [Sport-first RPM authority note and superseding clarification](EVIDENCE/EL19A_SPORT_FIRST_7000RPM_PLAN_CORRECTION_2026-12-31.md)
- [Stage-1 / Stage-2 live tuning workplan](EL19A_STAGE1_STAGE2_LIVE_TUNING_WORKPLAN.md)

---

## 2027-01-01 — ETC / driver-authority goals and three-mode plan alignment review

Updated [MR18 usable-powerband and shift goals](CONTROL/EL19A_MR18_USABLE_POWERBAND_AND_SHIFT_GOALS_2027-01-01.md) and published [Three-Mode Plan Alignment Review](CONTROL/EL19A_THREE_MODE_PLAN_ALIGNMENT_REVIEW_2027-01-01.md).

- Added electronic-throttle / driver-authority as a co-equal objective with engine powerband development: fine low-pedal resolution, progressive monotonic response, predictable actual-plate tracking, controllable first/second-gear feathering, repeatable neutral blips and partial-RPM holding.
- Recorded the user's current ShiftPower workaround setting (approximately 3–4% gain, Dynamic/Exponential curve). It is not a required final component; baseline EL19A calibration must not assume it remains installed. Compare with it bypassed and with the current setting only as a controlled A/B.
- Reviewed Normal / Sport / Ludicrous against the clarified objectives. The concept and fuel separation are directionally sound; Sport remains the main development mode. Powerband shape / post-shift recovery and precise ETC should be primary success measures, not peak horsepower.
- Identified stale Stage-1 / Stage-2 workplan prescriptions that must not be implemented as written: 7,100 rpm hard limit and 7,000–7,200 rpm axes (superseded by the 7,000 rpm absolute ceiling); literal 1:1 pedal-to-throttle mapping; arbitrary airflow-ceiling increases and generic AFR targets.
- Identified architecture gaps: Stage-2's 19-descriptor / 22-surface live pool includes `0x0D8D6` and `0x0CD56/0x11FC4` but does not include accelerator-demand `0x0D456/0x0D656` and mirrors `0x121C4/0x123C4`; it therefore does not yet establish mode-specific pedal-feel control. The full ETC target/filter/actual-plate dynamic path still needs evidence.
- Reaffirmed that the verified 3-page switcher infrastructure is not proof of a physical driver-operated three-state selector. Selector feasibility remains unresolved.
- Identified a document conflict: the three-mode strategy requires Normal as cold-boot / fault fallback, while the Stage-1 / Stage-2 workplan says Page 1 Sport is loaded on cold boot. Resolve page numbering and fallback before final map freeze.
- Corrected the mode-plan review to use the user's established labels for `0x0A342` / `0x0A382` ("Paired Correction Response Surface A/B"), not VTC cam-angle maps.
- No three-mode strategy, Stage-1 / Stage-2 plan, ROM, calibration cells, XML/XDF, ECU state, vehicle hardware or live descriptors were changed. Review and goal documentation only.

---

## 2027-01-01 — MR18 usable-powerband and gearing goals

Published [CONTROL/EL19A_MR18_USABLE_POWERBAND_AND_SHIFT_GOALS_2027-01-01.md](CONTROL/EL19A_MR18_USABLE_POWERBAND_AND_SHIFT_GOALS_2027-01-01.md) as the user-directed planning record for the current naturally aspirated MR18 tuning objective.

- Reframed the EM1 comparison: the target is a broad powerband matched to the Versa 6MT, with useful post-shift recovery, not a requirement to reproduce B16/VTEC behavior or make peak power at 6,800–7,000 rpm.
- Recorded the current user-confirmed hardware: M4R 2.0 intake manifold, pod intake, full catless header/exhaust, lightweight crank pulley and single-mass mid-weight flywheel. These are already installed and are not future bolt-on gains.
- Recorded the first/second-gear wheel-hop and torque-steer concerns, acceptable midrange, and premature upper-band power decline. Calibration priority is controllable low-gear torque, useful midrange retention and reduced upper-band fall-off.
- Classified the reference dynos in up/ as MR18 unless explicitly identified as MR20/M4R, per the user's clarification. They are comparison examples only, not the user's vehicle. The Tiida chart reports 147.24 engine hp / 134.51 wheel hp; the June 2025 chart has cropped / non-identical summary and cursor values; the Cube chart advertises +10.6 hp / +9.1 torque units. These support reference-region investigation, not a measured result or guaranteed output for the user's Versa.
- Reconciled the 6,800–6,900 rpm question: this is potential shift headroom, not a requirement to make peak power there. The existing 7,000 rpm absolute engine-speed ceiling remains unchanged; it is not a recommended shift point and no 7,100 rpm extension is authorized.
- Recorded the expensive MR20 crank/rod, high-compression piston and cam options as deferred pending a complete current-MR18 baseline and tune. The Wiseco 11:1 piston listing is an advertised MR20 application value, not an additive one-point compression change; actual assembled compression and fitment require measurement.
- Locked the user's valvetrain constraint: retain OEM MR18DE springs and retainers; aftermarket springs/retainers and their added wear / maintenance burden are excluded. Any future cam regrind must demonstrate compatibility with the measured OEM valvetrain and lash geometry.
- Identified the evidence needed next: repeatable dyno curve for the user's car; full curve and test conditions; VVT, airflow, fueling, ignition and temperature logs; exact gearbox / final-drive / tire data for shift-crossover analysis; and separate chassis / driveline investigation for wheel hop and torque steer.

This is a planning / objective record only. The current car's actual output has not been established by the reference charts. No ROM bytes, calibration cells, XML/XDF, ECU state, vehicle hardware, or live calibration were changed or tested.

---

## 2027-01-01 — service-selector source-byte packet-copy writer reachability

Published `EVIDENCE/EL19A_SERVICE_SELECTOR_SOURCE_BYTES_PACKET_COPY_REACHABILITY_V1_2027-01-01.md` and a controlling source-offset correction in `CONTROL/WO90391.md`.

- The four source bytes are `FFFF2FCC/CD` (read by `sub_B1D56`, key `0xAC00`) and `FFFF2FD1/D2` (read by `sub_B0C1A`, key `0x4A20`).
- The previously recorded no-writer result remains valid for its exact populations: 22,308 corrected direct-EA xref rows, all 397 resolved `FFFF2F00`-based indexed stores, all 91 direct `sub_2245C` callers, and the other reviewed explicit-destination copy helpers. It was not a global pointer-write census.
- New writer: Path-B `sub_2BDA6`, called by selector `0x34` handler `sub_2C574` and outer selector `0x80` / subcommand `0x19` handler `loc_2CE04`. It accepts a packet-derived destination without a local range whitelist.
- Latest WO90391 control-flow corrections establish a conditional phase-zero State-4 → State-3 → State-5 re-entry. The parser can stage a new selector while outer state is 4; selector `0x34` uses a one-byte phase-zero header and reaches the same copy arm; selector `0x80` has a phase-independent two-byte header and `0x19` subcommand reaches `loc_2CE04`.
- `0x80/0x19` accepts seven contiguous bytes at `FFFF2FCC..FFFF2FD2` in one operation. , lengths 1/2/4 and can populate the two selector/payload pairs with two separate length-2 writes.
- Source indexing was checked directly: both callers set `R5=5`, so helper source base `FFFF8005` plus index 5 means payload begins at `FFFF800A`. The descriptor bytes at `FFFF8005..FFFF8009` are not copied. The incorrect earlier example in WO90391 is superseded by the appended source-offset correction.
- This is static writer reachability only. No accepted SCI1 packet, dynamic call/copy, or subsequent consumption by the service-record handlers was observed. No HCAN1, ETC, QH0, or engine-control meaning is assigned.

No ROM bytes, calibration cells, V23/V24 XML, XDF, axes/scalings, patcher, live descriptors, scanner/tooling, or live ECU state were changed. No vehicle test or hardware operation was performed. RECORD_ONLY.

---

## 2027-01-01 — targeted service-selector source-window writer audit

Published the source-window writer audit as an addendum to `EVIDENCE/EL19A_HCAN1_ETC_QH0_CROSSCHECK_V1_2026-12-31.md`.

- Target bytes: selector/payload pairs at `FFFF2FCC/FFFF2FCD` (handler key `0xAC00`) and `FFFF2FD1/FFFF2FD2` (handler key `0x4A20`).
- The opcode-corrected global RAM xref has 22,308 rows; no corrected direct effective-address access span covers those four bytes. This census does not capture all runtime-computed pointer aliases.
- All 397 WO65118 indexed MOV store candidates annotated with base `FFFF2F00` were resolved against the pinned listing. Their effective spans do not intersect offsets `0x0CC–0x0D2`; 383 indices were immediate/literal-derived and the remaining 14 were resolved from local extension/shift/delay-slot context.
- Reviewed all 91 direct `sub_2245C` calls across its 10 caller functions; no destination span overlaps the four bytes. Also reused the prior audit for `memory_copy_bytes`, `sub_21FFC`, `copy_longwords_by_size`, and `sub_22008`. `message_buffer_copy` writes to its separate `FFFF810A + index` output buffer.
- Corrected false positives: `sub_A7D60` uses base `FFFF371E` for its `+0xCB` store (destination `FFFF37E9`); the `sub_B804E` `+0x3CC` read uses base `FFFF2F00` and therefore reads `FFFF32CC`, not `FFFF2FCC`. The `0xCB` passed to `sub_224EC` is a selector argument, not a copy length.
- **Result:** no writer was identified in the checked fixed-EA, 397 workspace-indexed-store, or copy-helper populations. The two handlers' source reads and downstream selector application remain proven; source-byte producers, initialization/retention, and transport remain unresolved. No CAN, SCI, ETC, QH0, or engine-control meaning is assigned.
- This is a bounded static negative, not a global proof against arbitrary pointer aliases, DMA/peripheral writes, or unrecognized copy/restore paths.

No ROM bytes, live ECU contents, calibration cells, V23/V24 XML, XDF, axes, scalings, patcher, or live descriptor manifest changed. RECORD_ONLY.

## 2026-12-31 — selector staging record-key dispatch resolved

Refined the HCAN1/ETC cross-check report with the parent dispatcher context:

- `call_sub_B0850` iterates 30 four-byte records rooted at `FFFF9A66`; each active record's two-byte handler key is formed from record offsets +2/+3.
- Key `0x4A20` dispatches to `sub_B0C1A` at `0xB0484`, which stages selector/payload from `FFFF2FD1/D2` into `sub_B0A5C`.
- Key `0xAC00` dispatches to `sub_B1D56` at `0xB036E`, which stages selector/payload from `FFFF2FCC/CD` into `sub_B0A5C`.
- Pre-dispatch helper `sub_B0850` operates on the same `FFFF2F00` workspace but its inspected body updates other workspace and `FFFF9916` state fields; it does not populate the two selector/payload pairs.
- Thus the local service-record-key → handler → selector/payload application chain is confirmed. The source writers for the four bytes and their transport origin remain unresolved. No HCAN1 join or ETC/QH0 meaning is inferred.

No ROM, live ECU, V23/V24 XML, XDF, maps, axes/scalings, patcher, or live descriptor manifest changed. RECORD_ONLY.

## 2026-12-31 — FFFF2F5C/5D selector staging one-hop trace

Addendum to `EVIDENCE/EL19A_HCAN1_ETC_QH0_CROSSCHECK_V1_2026-12-31.md): resolved the two direct callers of `sub_B0A5C` and the exact source offsets used to stage its selector/data bytes.

- `sub_B0C1A` reads selector from `FFFF2FD1` and payload from `FFFF2FD2`; stages them to `FFFF2F5C/5D` and calls `sub_B0A5C` at `0xB0E34` (payload store is the SH-2 delay slot at `0xB0E36`).
- `sub_B1D56` reads selector from `FFFF2FCC` and payload from `FFFF2FCD`; stages them to `FFFF2F5C/5D` and calls `sub_B0A5C` at `0xB1D7E` (payload store is the SH-2 delay slot at `0xB1D80`).
- Both are direct callers in the `call_sub_B0850` service-record dispatch context. This closes the immediate staging mechanics, not the source of those four `FFFF2Fxx` bytes. No direct join to HCAN1 `FFFF3Bxx/FFFF3Dxx` receive staging or to ETC/QH0 state has been established.
- Remaining exact target: find writers/ingress for `FFFF2FCC/D` and `FFFF2FD1/D2`; do not label the path CAN, SCI, or engine-control until that source boundary is proven.

No ROM, calibration, XML/XDF, axes/scalings, live descriptor manifest, or ECU contents changed. RECORD_ONLY.

## 2026-12-31 — HCAN1 ↔ ETC/QH0 interface cross-check

Published [EVIDENCE/EL19A_HCAN1_ETC_QH0_CROSSCHECK_V1_2026-12-31.md](EVIDENCE/EL19A_HCAN1_ETC_QH0_CROSSCHECK_V1_2026-12-31.md). Bounded comparison of existing HCAN1 transmit/receive evidence against the target QH0 inverse-model, F3D6/F3DE TVO-limit, and airflow-conditioning state anchors found no proven ETC command frame or CAN-originated write to those state fields.

- MB28's `sub_B5580` copies `FFFF3DD0–FFFF3DD7` to MB28 data; the audited producers construct protocol/header/local-state bytes and constants/zero-fill, with no proven QH0/TVO signal crosswalk. A separate response-shaped path follows `03 31 81 01`; do not conflate the two buffer builders.
- `sub_AFE5A` walks 30 service records and writes HCAN1 TX priority/request registers, but per-record message IDs, payloads, peer, and ETC relationship remain unresolved.
- MB27/29/30 receive/parser routes stage data in `FFFF3Bxx/FFFF3Dxx`; the decoded ID0/ID8 callback paths are event/status or watchdog/timer/exception-control routes, not established throttle-command sinks. Remaining parser consumers and computed-pointer routes are not globally closed.
- The separate `sub_B0A5C` selector/payload ingress (`FFFF2F5C/FFFF2F5D` → selected `FFFF9916` bytes) remains the best next software discriminator. Its transport origin and any ETC/QH0 consumer join are unresolved; do not infer HCAN ownership from its Z20 location.
- Scope is a bounded static evidence cross-check, not a proof that HCAN1 is globally unrelated to ETC. No physical ETC driver, command frame, pin, actuator polarity, live CAN traffic, or hardware behavior is established.

No ROM, live ECU, V23/V24 XML, XDF, axes/scalings, calibration cells, patcher, or live descriptor manifest changed. RECORD_ONLY.

## 2026-12-31 — V2 high-side ETC boundary and Sport 7,000 rpm re-grid design

- Published EVIDENCE/EL19A_7000RPM_ETC_BOUNDARY_AND_REGRID_DESIGN_V2_2026-12-31.md and companion EVIDENCE/EL19A_SPORT_7000RPM_REGRID_CANDIDATE_V1_2026-12-31.json; indexed both in EVIDENCE/README.md.
- Closed the available stock-ROM high-side ETC search at a bounded software boundary: 0x0F3D6 / 0x0F3DE are RPM-indexed target-TVO upper-opening schedules. Their demonstrated consequences are internal 0x0F712 / 0x128FE flow/QH0 lookups and a sub_810A0/sub_810BC difference event; there is no proven motor/PWM/HCAN1 command endpoint on that branch. The separate off-chip ETC command / physical throttle controller remains unresolved. This is not a proven 7,000 rpm soft-throttle rev limiter.
- Kept separate the stock hard injector cut at 6,550 / 6,250 rpm, 0x102E6 no-limit-compatible constant, 0x0F0B2 lower-side VSS/degraded-mode threshold, and 0x0F2DA TP-like upper bound. V23's reported 0x0957E scalar upper clamp is absolute TVO, not an RPM-indexed soft cut; its instruction path was not independently revalidated in this pass.
- Designed warm ignition re-grid for 0x09C2E/0x09DAE on 0x0E4BC: [8,12,16,24,32,40,52,56,64,72,80,96,104,120,128,140] (400..7000 rpm). Removed 5600 rpm row is reconstructed through target interpolation; 7000 row duplicates stock 6400 row. Both map matrices remain identical and preserve bit-7 corner-carried flags.
- Designed main fuel compensation re-grid for 0x0A552 on 0x0E291: [8,16,24,32,40,48,52,56,64,72,80,88,96,112,128,140] (400..7000 rpm). Removed 6000 rpm row is reconstructed between 5600/6400; retained 2800 rpm row; 7000 row duplicates the stock 6400 row.
- Simulated both candidate matrices against stock across 143,616 helper-equivalent query pairs each. Ignition max numeric delta 1 count, RMSE 0.10542, zero bit-7 mismatches. Fuel max numeric delta 2 counts, RMSE 0.25078; this is raw compensation-factor deviation, not an AFR error.
- Updated Stage-2 ranking and master workplan links. This is a design proposal only: no ROM, V23/V24 XML/XDF, patcher, live descriptor manifest, ECU state, or calibration cells changed. V23 remains canonical; V24 remains preview; Stage-2 manifest is still not frozen.

## 2026-12-31 — 7,000 rpm soft-limit and Sport axis coverage

- Published EVIDENCE/EL19A_7000RPM_SOFT_LIMIT_AND_SPORT_AXIS_COVERAGE_V1_2026-12-31.md and indexed it in EVIDENCE/README.md.
- Reused the stock hard-rev path: normal branch 0x095D6 / 0x095DE is 6,550 / 6,250 rpm and terminates in four-channel ATUII injector suppression. Alternate 0x095DC / 0x095E4 remains disabled at stock 0xFFFE.
- Bounded the high-side soft-throttle search: 0x102E6 is a constant maximum/no-limit-compatible lookup; 0x0F0B2 is a VSS-indexed lower-side threshold / degraded-mode candidate; 0x0F3D6 / 0x0F3DE are TVO upper-opening schedules. None is a proven 7,000 rpm high-side soft cut. The target ETC target/filter/feedback path is known, but the post-comparison output remains unresolved.
- Prioritized only two clear 7,000 rpm RPM-axis re-grids for Sport: warm ignition 0x09C2E / 0x09DAE (axis 0x0E4BC) and main fuel compensation 0x0A552 (axis 0x0E291), both currently ending at 6,400 rpm. Associated cell re-interpolation / measured calibration remains future work.
- Recorded upper-cell carry for 0x0E424, 0x0EBE8 and TVO schedules; held uncertain or functionally unresolved 0x85A4 / 0x85D1 / 0x14EDA axes, 0x0A342 / 0x0A382, 0x0A272, and other diagnostic / state surfaces from blind extension.
- Corrected candidate ranking language: 0x0FEE0 is a throttle-target conditioning lookup, not a proven MAF voltage-to-g/s curve; 0x0AB22 is a rich-operation hysteresis contour, not continuous AFR; 0x14EE2 belongs to A/F / STFT arbitration, not knock control.
- Updated the Stage-2 candidate ranking, master workplan authority and EVIDENCE index to point to this correction. Stage-2 descriptors remain unfrozen; V23 remains canonical and V24 remains preview.
- RECORD_ONLY. No ROM, calibration values, XML/XDF, patcher, ECU state, work-order lifecycle or live descriptor manifest changed. WO90228 remains IN_PROGRESS.

## 2026-12-31 — Stage 2 RAM persistence boundary established

- Audited `tools/uprev_live_sci_port.py` and `tools/uprev_live_sci_port.md` against the assembled target handler. `can_live_rw_handler` subcommand `0x02` computes `ram_data_base + offset` and writes only the RAM mirror using byte / word / longword stores; no Stage-2 `A2` Flash commit is implemented.
- Confirmed the init-hook split: a present RAM guard preserves the mirror through the warm-restart path; an absent guard clears the header, copies Flash Page 1 into the mirror for `page_size` bytes, CRC-checks it and then publishes the guard. The code does not prove key-off RAM retention on the vehicle.
- Confirmed map-switch subcommand `0x04` CRC-verifies the selected Flash page and copies that entire page over the live mirror. Any unsaved live edits are lost on map switch.
- Published `EVIDENCE/EL19A_STAGE2_RAM_RETENTION_AND_RESTORE_BOUNDARY_2026-12-31.md` and updated `tools/uprev_live_sci_port.md` to distinguish warm restart preservation from nonvolatile persistence, mark the current 19-descriptor profile as an implementation snapshot (not the approved final manifest), and require profile replay after cold init / map switching.
- Updated the one-shot Stage 1 / Stage 2 decision and master workplan: a versioned host-side profile save / restore controller must be implemented before the shop visit. It must validate ROM hash, page and descriptor layout, replay `A2 02` writes, verify with `A2 01` reads, and restore the matching profile after each map switch. Flash Page 1 remains a safe fallback if restore fails.
- Physical retention through key-off remains untested; full power loss must be treated as losing the volatile mirror. No live Flash commit or ECU nonvolatile-save path is claimed.
- Documentation / static code audit only. No patcher source, ROM, calibration values, XML/XDF definitions, final descriptor manifest, or ECU state changed.

## 2026-12-31 — One-shot Stage 1 / Stage 2 live-allocation strategy and first-pass candidate ranking

- Recorded the user's tuning-shop constraint in `EVIDENCE/EL19A_ONE_SHOT_STAGE1_STAGE2_LIVE_ALLOCATION_DECISION_2026-12-31.md`: Stage 1 is a one-shot, long-lived Flash baseline because a corrective flash is unlikely for the foreseeable future. Changes therefore require a higher evidence / robustness bar; unresolved or iteration-dependent candidates remain stock.
- Established Stage 2 as the deliberate post-flash live dial-in layer for the major Sport calibration surfaces and necessary dependencies. Its purpose is not merely optional fine adjustment and it cannot be used to excuse an unsafe Flash baseline.
- Preserved the current patcher capacity facts: `0x8C0` (2,240-byte) live payload, up to 32 descriptor indices, and a draft allocation of 19 descriptors / 22 physical surfaces / 2,144 bytes. The 19-descriptor draft is not frozen; unused bytes and indices are not a fill target.
- Published `EVIDENCE/EL19A_STAGE2_LIVE_CANDIDATE_RANKING_V1_2026-12-31.md`. First-pass ranking places the A552 / AB22 fuel paths, selected warm ignition plus active A0F2 ceiling, FEE0 / 094EE / 097F4 operating-load group, conditional 0913A and P0101 rationality controls, D8D6, and paired CD56 / 11FC4 near the core. TVO upper-limit schedules are conditional on proving that they bind.
- Explicitly keeps the four physical pedal-demand tables `0x0D456`, `0x0D656`, `0x121C4`, `0x123C4` as a coordinated Stage 1 static group in this first-pass allocation: their combined 2,048-byte footprint would consume 91.4% of the live payload. No unsupported shared alias or blanket 1:1 pedal-to-throttle curve is assumed.
- Removed the draft assumptions that `0x0A342` / `0x0A382` are proven VTC targets and that `0x0AC62` / `0x0ACA2` may share a slot merely because their stock bytes match. Warm ignition aliasing also remains conditional on Sport branch selection. Preserve CD56 / 11FC4 consistency and the DTC 0x54 relationship.
- Identified live-RAM persistence across warm restart, key-off, full power removal and map switching as an implementation gate. Do not treat RAM-only live adjustments as permanent across cold starts until retention / recovery behavior is established; no follow-up Flash is expected.
- Updated `README.md`, `EVIDENCE/README.md`, and `EL19A_STAGE1_STAGE2_LIVE_TUNING_WORKPLAN.md` to point to the new authority and ranking documents.
- Documentation / planning only. No ROM bytes, calibration values, XML/XDF definitions, patcher code, ECU state, or final live descriptor manifest were changed. The 7,000 rpm Sport ceiling and all safety boundaries in the current Sport-first correction remain controlling.

## 2026-12-30 — Three-mode calibration strategy recorded

- Published `CONTROL/EL19A_THREE_MODE_CALIBRATION_STRATEGY.md` as the user-directed programme strategy for **Normal / Sport / Ludicrous**.
- **Normal:** conservative everyday baseline on ANCAP Súper 95.
- **Sport:** practical long-term daily performance mode on Súper 95, preserving margins for fuel-batch variation, intake temperature, heat soak and ambient conditions.
- **Ludicrous:** experimental, controlled-test / selected-track mode on Premium 97 minimum; pursue best measured output rather than maximum timing as an end in itself; burble/popcorn is exclusive to this mode and thermally constrained.
- Recorded ANCAP fuel assumptions (Súper 95: 95 RON / 85 MON / index 90; Premium 97: 97 RON / 85 MON / index 91) with official product-page references in the strategy document.
- Explicitly preserved the key implementation uncertainty: the known `FFFF1D7D.bit7` warm Regular/High-Octane selection is binary, and the cold ignition path is not a third driver mode. A three-state selector, state producer, propagation and safe transition behaviour must be proven before mode assignment.
- Required a Normal fail-safe default, coherent selection across relevant engine-control groups, a shared protection layer, active-mode indication and independent validation. Knock-event-to-retard remains unclosed; do not assume it is a proven safety backstop.
- Planning/documentation only: no ROM, calibration payload, XML/XDF, selector wiring, ECU state, live-window map, RPM limit or work-order lifecycle changed. V23 remains the canonical working definition; V24 remains a noncanonical preview.

## 2026-12-29 — EL19A Complete Operating Model Master & Key-15 Guide published

- Published `EVIDENCE/EL19A_COMPLETE_OPERATING_MODEL_MASTER_2026-12-29.md` (`RECORD_ONLY`, stock `VERSA f501.bin` only, `f501_MOD.bin` excluded).
- Consolidates end-to-end static architecture, closure taxonomy (`EXACT_TARGET` / `TARGET_TIMER_DOMAIN` / `PARAMETERIZED` / `INFERRED_HARDWARE_JOIN`), editability/bit-mask/paired-table/stock-disabled-branch rules, and instruction-verified formulas, gates, and edit predictions for all **15 priority tuning surfaces**: `#1` `0x095D6`, `#2` `0x09746`, `#3` `0x0FEE0`, `#4` `0x0AB22`, `#5a` `0x0CD56`, `#5b` `0x11FC4`, `#6` `0x0D8D6`, `#7` `0x0A552`, `#8` `0x097F4`, `#9` `0x094EE`, `#10` `0x09700`, `#11` `0x09796`, `#12` `0x0F050`, `#13` `0x0EDF0`, and `#14` `0x0D856`.
- Integrates exact `sub_6B484` 7-word QH0 PI arithmetic (`0x09746`), dual/triple `0x097F4` (`30914`) load/torque links (`0x3796C` → `FFFF84A4`, `0x5C224`, `0x68ADC` → `FFFF1338`), `0x0EDF0` (`×12.5 RPM/LSB` at `0x3C770`), and `0x0D856` (`sub_6B160` Q15 `0x8000=1.0×` clamp) alongside the Gap-4 torque/ETC/Channel-7/fuel/ignition closures.

## 2026-12-29 — Gap-4 static closure: closed-loop override, torque/throttle/ETC/Channel-7 & stock gate audit

- Published `EVIDENCE/EL19A_TORQUE_THROTTLE_ETC_VTC_CLOSURE_2026-12-29.md` (stock `VERSA f501.bin` only; `f501_MOD.bin` excluded; `RECORD_ONLY`).
- **Closed-loop & MAF derivative closures:** `sub_55518`/`sub_55F20` sets `0x6400` (`1.0000` unity) into `U16[FFFF8A34+2*ch]` → `U16[FFFF33CC]`/`FFFF33CE` when `FFFF8A70.bit4 == 1` (closes Gemini audit §3.3). `sub_21FFC(dst=0xFFFF181C, src=0xFFFF180C, len=0x10)` copies `U16[FFFF1810]` (current `0x0FEE0` MAF) → `U16[FFFF1820]` (`x[n-1]`), refuting "actual TPS" in `sub_36E02`.
- **Exhaustive peripheral/MMIO census (`PC < 0x100000`):** EL19A contains zero SH7058 `MMT`/`PWM`/`MTU`/`DAC` registers or external memory-mapped ASIC addresses (`0x00100000+`); `SCI2` is clocked SPI EEPROM; `PFDR.bit12` (`0x80AB6`) is a watchdog/RAM check. `ATUII_BFR7B` (`0xFFFFF592`, `CYLR7B = U8[0x8FD7]*125 = 4125`) is the sole variable-duty PWM output; supervisory torque/TVO outputs (`FFFF1642`, `FFFF150C`, `FFFF163C`, `FFFF1D70`, `FFFF1754`) feed internal monitors and external/CAN/sub-controller boundaries rather than an on-chip H-bridge PWM.
- **Torque / Throttle / TVO Key-15 joins & stock-disabled gates:** Disambiguated `0xFFFF1054` (control) vs `0xFFFF2150` (diagnostic) structs sharing identical offsets (`0x4F8`/`0x5EE`/`0x5F8`/`0x5FE`/`0x728`/`0x72C`). Proved Key-15 `#5a` (`0x0CD56`), `#14` (`0x0D856`), active `#5b` (`0x11FC4` via `loc_695D2` → `FFFF1754` → `0x082828` `FFFF2422` DTC `0x54` & `sub_6B236`), and active `#6` (`0x0D8D6` via `loc_5C6A8` → `FFFF154C` → `sub_5C040`/`sub_5C398`). Proved `loc_6A1B0` (`sub_6A75C`/`sub_6A7B8`) is **disabled in stock** by `ROM[0x08B51]=0x40` (`bit5=0`) & `ROM[0x08CD3]=0x80` (`bit7=1`), and `loc_6CCFE` (`sub_6CBC2`/`loc_6CC8C`) is **disabled in stock** by `ROM[0x08B52]=0x00` (`bit4=0`).
- **Channel-7 & `0x0EEDE` closure:** `sub_20DCE` (`0x02122A..0x021234`) snapshots `0xFFFF1D12..0x1D7B` (`0x6A` B) into `0xFFFF1CA8..0x1D11`, directly closing `loc_AE670` (`U8[FFFF1D74]`) → `U8[FFFF1D0A]` → `sub_AF538` → `ATUII_BFR7B`. `0x0EEDE` terminates cleanly inside the `0xFFFF2150` diagnostic min-clamp block (`FFFF2878`) with no PWM/VVT join.

## 2026-12-29 — Flash-service ingress and caller reconciliation V1 / WO90391

- Published `EVIDENCE/EL19A_FLASH_SERVICE_INGRESS_CALLER_RECONCILIATION_V1_2026-12-29.md` and opened `CONTROL/WO90391.md` for the next bounded caller/eligibility trace.
- Reconciled Path B with the alternate vector table: `alt_Poweron_Reset` selects `VBR=0x20004`; SCI1 ERI1/RXI1 slots at `0x20334/0x20338` point to `0x2B82C`. This proves vector routing if the interrupt is delivered, **not** live SCI1 receiver enable, interrupt priority eligibility, or receipt of a valid frame. The known `sub_2C634` SCR1 modification is conditional in a later `0x80/0x08` path, not an unconditional Path-B reset action.
- Reused the proven conditional SCI1 ingress: `sub_2B9A4` reads SCI1 RDR1 and can place bytes into `FFFF8000`, `FFFF8003`, or `FFFF8005` according to `FFFF8218` and receive/index gates. The accepted frame progression through `FFFF8003..FFFF800A` remains unobserved.
- Corrected the caller/function map from pinned `EVIDENCE/WO65120_function_call_summary.tsv`: `sub_2B4A4` direct callers are `sub_2B306` and `sub_31070`; `sub_2B306` itself is called from `sub_2E97C`, `sub_2EF6C`, `sub_B57D8`, and `sub_B65C0`. Address `0x2B6F0` lies within `sub_2B4A4` and is not a function entry; retire the older `sub_2B6F0` label.
- Kept the two state-machine routes separate: state 5 → `sub_2C220` → selector `0x34` → `sub_2C574` destination-copy handler; state 6 → `sub_2C2C0` → its distinct substate/command dispatch, which can reach `sub_30B2C`/ `sub_31070`. This does not establish that the paths converge or that the copy handler is reached during Path B.
- Corrected the earlier assistant overstatement: Path-B VBR and vector entries do not alone establish that SCI1 RX is enabled. The command-0x34 copy helper still has no destination-range check, but caller-side R4, authorization, message framing, and actual write remain unresolved.
- Reconfirmed `FFFF83AD.bit3` polarity: the `sub_1C5C` CRC/copy path is taken when bit 3 is **SET**; the prior 2026-12-27 flash-service map's active-low wording is incorrect. No runtime descriptor or complete vector-pointer installation is proven.
- Flash-kernel bytes at `FFFF1800..FFFF1848`, a valid live handler pointer at `FFFF85FC`, a dynamic-handler call to `0x4B34`, and an actual flash operation remain unproven. No ROM, calibration, XML/XDF, A2L, workbook, scanner, or tooling changes.
- WO90391 is OPEN/P1 and focuses on SCI1 delivery eligibility, `sub_2B4A4` R4/caller provenance, distinct dispatcher paths, and possible full-byte staging. WO90382 and completed supporting work orders were reused, not reopened.

## 2026-12-29 — WO90390 opened: end-to-end calibration-table operating model

- Created OPEN work order CONTROL/WO90390.md — “Build the EL19A end-to-end calibration-table operating model and edit-effect atlas.” It covers every root in the current V23 definition and requires target reader/query/branch/result/consumer paths plus quantitative, branch-aware edit-effect predictions.
- WO90390 explicitly reuses the ordered 15-surface review in CONTROL/WO90389.md without replacing it or changing its IN_PROGRESS status. It also reuses WO90228/WO90232, WO90258/WO90265, WO90271–WO90275 and WO65064; no duplicate census or subsystem lifecycle changes are authorized.
- User-directed evidence precedence: gem 12 29.txt (blob SHA-1 1ae89e333836d49661be8ba78a785f3eb4f4d030) and gem 12 29 2.txt (blob SHA-1 c1beab0f7c7ecfc926cba94cde9e4cb981a58094) are the working factual baseline for their operating revelations. Do not reopen or refute their conclusions absent a specific, undeniable contradiction in target evidence. Older OPEN labels are historical when a newer Gemini finding has closed the software path.
- The adopted operating model includes the 64-entry 0x0FEE0 ADC4/MAF-candidate path; both 0x0A552 consumers; 0x094EE Q15 operating-model gain; 0x097F4 load normalization; 0x0AB22 129/130 rich-operation contour; 0x0F050 shared channel-0 reference weighting; sub_56B3C closed-loop O2/A/F PI; sub_55518 arbitration; sub_553B8/sub_55F20 permission/flag path; FFFF8A44 open-loop unity override; FFFF1C6C/6E STFT and FFFF1C82/84 LTFT state; sub_915A4 LTFT update; QH0/ETC maps and PI-like block; three-map ignition-to-Timer11 route; and separate misfire/rotational-roughness tables.
- The WO requires report EVIDENCE/EL19A_END_TO_END_CALIBRATION_TABLE_OPERATING_MODEL_V1.md, all-root register EVIDENCE/EL19A_END_TO_END_CALIBRATION_TABLE_REGISTER_V1.tsv, and calibration-to-runtime edge ledger EVIDENCE/EL19A_CALIBRATION_TO_RUNTIME_EDGE_LEDGER_V1.tsv. These are planned outputs, not yet published.
- RECORD_ONLY planning update. No ROM, LST, A2L, XML/XDF, calibration values, axes/scalings, tools or ECU state changed. WO90390 is OPEN and unassigned; no worker FIFO was modified.

## 2026-12-29 — Gemini operating-notes audit and trim crosswalk

- Published `EVIDENCE/EL19A_GEMINI_2026-12-29_OPERATING_NOTES_AUDIT.md`; the two linked Gemini notes are source inputs, not independent proof.
- Confirmed `0x0FEE0` is 64×1 UWORD / 128 bytes. `sub_22E98` clamps at query `0x3F00`, adds `0x7E` to the table base, and reads the final word at `0x0FF5E`; the old 32-entry PROJECT_STATE and A/F evidence-table statements were wrong.
- Closed the `loc_379B0` A552 writer → `FFFF18DC` → `sub_37424` reader/output edge. `loc_379B0` sets GBR=`FFFF1850`; the A552 result is stored at PC `0x37CDA`. `sub_37424` reads the same byte at `0x375AA` and stores `FFFF84AC` at `0x375CC`. Keep `FFFF84AC` separate from `FFFF8496/FFFF8494`.
- Target Mode 01 readers identify `FFFF1C6C/FFFF1C6E` as STFT B1/B2 and `FFFF1C82/FFFF1C84` as LTFT B1/B2. The Bank 1 words are operands in the gated `sub_478D4` channel-0 shared-reference calculation that writes `FFFF1598`; `sub_47988` reuses that reference for four channel calculations with `0x0F050`.
- The full closed-loop PI/update path is still OPEN. The claimed `FFFF8A44 != 0 → FFFF33CC=0x6400` write is not promoted without its store PC/branch context. `FFFF860D.bit3` producer remains open; PC `0x470DE` is a read of `FFFF860D`, not a write.
- `sub_58F16` target selection and the `0x102FC` sensor conversion remain separate from demonstrated STFT/LTFT update logic. The A/F target-to-integrator-to-injector join and final electrical injector endpoint remain unresolved.
- RECORD_ONLY. Evidence/index/state updates only; no ROM/LST/A2L/XML/XDF, calibration payload, axes/scalings, or tooling changed.

## 2026-12-29 — A/F permission readers and loop-boundary adjudication

- Published `EVIDENCE/EL19A_AF_PERMISSION_AND_LOOP_BOUNDARY_RECONCILIATION_2026-12-29.md` and indexed it in `EVIDENCE/README.md`.
- Confirmed target reads for `0x9154` / donor `mAFPSL`, `0x957A` / `mLMCLSLW`, and `0x957C` / `mLMCLSUP` in `sub_553B8`. Their qualification outputs feed `FFFF8A44/FFFF8A45` and later state/record aggregation; no direct join to `sub_58F16` or a proven loop-transition bit was established.
- Corrected the helper entry name: `sub_58F16` begins at `0x58F16`; `0x58F28` is its GBR-setting prologue instruction. Its observed parent `sub_58BF8` selects calibrated `0x09106` when `FFFF860B.bit3` is set, otherwise immediate `0x1CB6`. Both are raw 7350 in stock, so the source-selection branch has no numerical effect in this image.
- `0x0910C` remains a distinct, heavily guarded high-exhaust-temperature richening-target candidate (`mABFHT`); successful selection is reflected in `FFFF1D99.bit3`, which is not established as a general loop-state flag. WOT-specific selection remains unproven.
- Bounded review of `sub_B119A` and `sub_B12A6` found that neither writes `FFFF860D.bit3`; they update other bits and preserve bit 3. The mirror path `FFFF860D.bit3 → FFFF860B.bit3` remains known, but the upstream producer/meaning remains OPEN. Do not repeat the completed WO64845 direct-reference inventory.
- Integrated selected UpRev surfaces with target evidence. The ADC4/`0x0FEE0` route conditionally contributes to `FFFF183C → sub_37424 → FFFF84AC`; `0x0FEE0` is 64×1 UWORD (`0x0FEE0–0x0FF5F`), with `sub_22E98` clamping at query `0x3F00`. The physical MAF connector bridge and g/s/voltage scales remain unproven. `0x094EE` is a Q15 operating-model gain (27891/32768 = 0.85116577), not a proven conventional global fuel K. `FFFF84AC` remains distinct from the `FFFF8496/FFFF8494` normal calculated-load/per-channel path; no direct bridge between those outputs has been established.
- Preserved the V3 `0x0AB22 → FFFF1C9C → FFFF1C9A → sub_5425C` rich-operation/fuel-correction path while retaining the distinction from a continuous AFR setpoint or complete closed-loop boundary. Corrected the stale final paragraph in `EVIDENCE/EL19A_MAF_OPERATING_MODEL_FUEL_AFR_CHAIN_RECONCILIATION_2026-12-29.md` so it no longer incorrectly rejects the V3 join based on V2 byte-stage neutralization.
- The `loc_379B0` A552 writer is now confirmed: call at `0x37CC6`, GBR=`FFFF1850` set at `0x379C2–0x379C4`, and returned byte stored at `FFFF18DC` by `0x37CDA`. `sub_37424` reads that byte at `0x375AA` (GBR=`FFFF180C`) and uses it as `/128` in the `FFFF84AC` output at `0x375CC`. This closes the writer/reader address edge, but not callback same-tick order, physical scaling, or `FFFF84AC → normal injector` coupling.
- **Current loop-boundary status:** not identified. The three permission parameters survive as target-read qualification controls; `FFFF860B.bit3` is only proven as the `0x09106`-source selector; `FFFF1D99.bit3` is only proven as the `0x0910C)-selection result; `0x0AB22` is a separate rich-operation contour.
- RECORD_ONLY. Documentation/index/state updates only; no ROM/LST/A2L/XML/XDF, calibration values, axes/scalings, tools, live-ECU data or work-order lifecycle changed.

## 2026-12-29 — knock-processing / timing-correction source boundary update

- Published [EVIDENCE/EL19A_KNOCK_CORRECTION_SOURCE_PRODUCER_UPDATE_2026-12-29.md](EL19A_KNOCK_CORRECTION_SOURCE_PRODUCER_UPDATE_2026-12-29.md) and indexed it in EVIDENCE/README.md.
- Corrected FFFF1ACE's interpretation: sub_43524 increments it only on the per-cylinder comparator's non-exceedance path; an exceedance returns before the increment. Use “saturating non-exceedance tally candidate,” not knock-event counter. FFFF1AD8 set/clear polarity is likewise recorded (set = non-exceedance; clear = exceedance).
- The bounded trace found no demonstrated dataflow from FFFF1AD8 or FFFF1ACE into sub_43CA0, FFFFB4A8/FFFFB374, or the established FFFF1992 timing-state calculation. The source words entering sub_436F6 remain unresolved; FFFF895C is a calculated interpolation/result buffer with no proven join to that source bank.
- Resolved two FFFF21E1 writers: sub_5EF24 stores the high byte returned by serial selector 0x7E (sub_5D920/sub_5D2AC SCI transaction); sub_5E6DE copies FFFFB4A8[0]. The selector's external device/register meaning remains unknown, and the copy writer is not an independent sensor acquisition.
- FFFF9BD8[0] remains unresolved: sub_43CA0 consumes it as a signed [-5,0] candidate when FFFF3628[0].bit2 is set, but no direct in-ROM writer or actual service/loader transaction to the byte has been established.
- The serial-device identity, physical units/meaning of the correction inputs, and any continuous combustion-knock-sensor → accepted-event → timing-retard bridge remain unproven. The earlier 2026-12-27 “no FFFF21E1 writer found” statement is superseded only for that field; retain the older note as historical evidence.
- RECORD_ONLY. Documentation/index updates only; no ROM/LST/A2L/XML/XDF, calibration payload, axes/scalings, tooling, live-ECU data or work-order lifecycle changed.

## 2026-12-29 — V23 0x0F050 UpRev key-map tag

- Updated `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`: appended the existing `[UPREV KEY MAP]` description marker to the definition rooted at `0x0F050` (Member 1/4 of the contiguous UBYTE block `0x0F050–0x0F053`). The four-byte block remains represented by its existing four one-byte definitions; only the `0x0F050` member received the tag.
- The change is marker-only: no table values, scaling, dimensions, axes, categories, or other definition entries were changed. The XML table count is unchanged (950 total tables including nested axes; 488 root definitions / 462 child axes) and opening/closing table element counts remain balanced.
- Updated `CALIBRATIONS/README.md` with the new XML size and Git blob/commit pin. The XDF and export manifest were not regenerated; the existing V23 XML/XDF mismatch and V24 integration gate remain unchanged.
- V23 XML: 676,814 bytes; Git blob SHA-1 `c2650460b85a6553183ebe22d18209587d7ae736`; commit `f92e0c559777bc892002d3fc247369919dc62a90`.
- RECORD_ONLY definition annotation. No ROM bytes, XDF, calibration payload, scaling, axes, or tooling changed.

## 2026-12-29 — FFFF84AC / 0x094EE operating-model branch and output trace

- Published `EVIDENCE/EL19A_FFFF84AC_094EE_OPERATING_MODEL_TRACE_2026-12-29.md` and indexed it in `EVIDENCE/README.md`.
- Confirmed one direct writer to UWORD `FFFF84AC` in the annotated listing: `sub_37424` at `0x375CC` via base `FFFF8494 + 0x18`. Withdrew the earlier unsupported second-writer attribution to `sub_28C5A`; the disposition is one confirmed writer, with no global negative claim for all computed/indirect aliases.
- Corrected callback dispatch polarity: `FFFF8641.bit1` must be clear to pass the reentrancy gate, then `FFFF8641.bit5` must be set to dispatch the `off_21744` callback group; `sub_37424` is entry 3. Bits 6/7 gate earlier groups, and callback period remains unknown.
- Corrected `FFFF9984` branch polarity: nonzero selects the main accumulator branch using `0x094EE`; zero selects the ECT-indexed `0x10FEA` fallback. The earlier coefficient is not used in the ECT fallback.
- Derived `FFFF183C = max(0, U32[FFFF1814] + U16[FFFF1CD4] - 1)`; `FFFF1830` is initialized to the fixed -1 sentinel. `FFFF1814` includes filtered throttle-target minus actual-throttle-position contribution, so do not describe the accumulator as a direct MAF flow reading.
- Derived the common output stage: `FFFF84AC = min(65535, floor(r6 * U8[FFFF18DC] / 128))`. The physical meaning/units of `FFFF84AC`, `FFFF18DC`, and the `0x10FEA` curve output remain unresolved. Nearby FFFF84A8 MAF and FFFF8496 calculated-load paths remain distinct.
- Working labels: `0x094EE` Operating-Model Q15 Gain (0.85116577); `FFFF183C` Operating-Model Accumulator; `0x10FEA` ECT-Indexed Compensation Curve; `FFFF18DC` Final Output-Stage Multiplier (raw UBYTE); `FFFF84AC` Shared Calculated Operating-Model Reference (UWORD). Confidence is high for the traced arithmetic, not for physical units.
- RECORD_ONLY: no ROM/LST, XML/XDF, axes/scalings or calibration payload changed.

## 2026-12-29 — 0x0F050 reference-input and FFFF1C9A branch resolution

- Published `EVIDENCE/EL19A_0F050_REFERENCE_INPUT_AND_1C9A_SOURCE_TRACE_2026-12-29.md` and indexed it in `EVIDENCE/README.md`.
- Confirmed `sub_4E144` writes `FFFF1C9A` at PC `0x4E1F8`. The value is computed from `FFFF1C9E`, `FFFF1C9C`, and `FFFF1054+0x4F4`; the Q14 product, optional ROM-`0x83DC) multiplier, conditional ROM-`0x8D3A) cap, and `FFFF1C70==0x0F) sentinel behavior are recorded. It is not a raw sensor copy and its physical units remain unassigned.
- Traced `FFFF1C9E` to `sub_4E034` and `FFFF1C9C` to `sub_4E0E4`; `FFFF1054+0x4F4` is produced by the gated `sub_4E076` lookup path. The `ROM[0x87B3].bit1) source polarity is now corrected from the target `TST #2` / `BT` instructions.
- Corrected the `sub_478D4) equation: when `FFFF1C9A>0x4000) and `ROM[0x8A87].bit1) is clear, the `-0x6400) branch is selected; otherwise the `FFFF1C82)-inclusive `-0xC800) branch is used. The previous 0xF050 evidence note was corrected in place.
- Patched `EVIDENCE/EL19A_WO90233_FUEL_MAF_INJECTOR_DEPENDENCY_V2.md` to correct the reversed `0x87B3) polarity and include the `+0x4000) bias in the `FFFF1C9E) producer.
- `FFFF1C6C`, `FFFF1C82`, `FFFF1C8E), and `FFFF2236` are confirmed channel-0 operands; their producer paths, semantic identities and engineering units remain open. Next bounded step: locate their nearest target writers.
- The provisional `0x0F050) label remains `[P] Per-Channel Fuel-Loop Correction Weight Vector — Channel-0 Reference`. RECORD_ONLY; no ROM, XML/XDF, calibration payload, axes/scalings or tooling changed.

## 2026-12-29 — 0x0F050 shared-reference producer resolved

- Published `EVIDENCE/EL19A_0F050_CHANNEL0_REFERENCE_PRODUCER_TRACE_2026-12-29.md` and indexed it in `EVIDENCE/README.md`.
- Resolved the producer of `FFFF1598`: `sub_478D4` is called at `0x47B16`, with delay-slot `R4=0` at `0x47B18`. Its store at `0x47980` therefore writes only `U16[FFFF1598]` for channel zero in the confirmed invocation.
- The caller then iterates `sub_47988` for channels 0–3. Its adjusted path reads fixed `U16[FFFF1598]` before loading the per-channel offset, so all four weighted candidates use the same channel-0-derived reference.
- The reference depends on a branch-selected term using `U16[FFFF1C9A]`, channel-0 RAM inputs, `U16[FFFF1540]`, `U16[FFFF1D6E]`, and a further centered correction from `FFFF1C8E`. Exact arithmetic and confidence boundaries are in the new evidence note.
- New cross-item dependency: `0x09796` floors the first `FFFF1054+0x4EC` word at 172 in `sub_4765C`; `sub_478D4` then reads that first word at `FFFF1540` as a scale input when constructing `FFFF1598`. This can influence the common reference consumed by all four `0x0F050` weighted channel paths when the unfloored value falls below 172.
- Refined `0x0F050` interpretation remains `[P] Per-Channel Fuel-Loop Correction Weight Vector`, now explicitly described as weighting channel-specific differences against a channel-0-derived shared reference. Physical units and ultimate actuator remain unresolved.
- RECORD_ONLY. No ROM, XML/XDF, calibration values, axes/scalings, or tooling changed.

## 2026-12-29 — UpRev-selected tuning surface follow-through

- Published `EVIDENCE/EL19A_UPREV_SELECTED_TUNING_SURFACES_FOLLOWTHROUGH_2026-12-29.md` and indexed it in `EVIDENCE/README.md`; added the target-side interpretation addendum to `CONTROL/WO65064.md`.
- `0x09700` (UpRev `uprev_scalar_u16_mid`, stock UWORD 8192): confirmed in `sub_6D4BC` as the threshold for selecting a corrected torque-reserve/state candidate. The corrected value is selected only when it exceeds 8192; this is not an upper saturation ceiling. The separate `0x9760` lower floor (1280) remains distinct. Working label: `[P] Torque-Reserve Correction Engagement Threshold` (high confidence arithmetic; medium confidence family context; units/actuator unassigned).
- `0x09796` (UpRev `uprev_scalar_u16_c`, stock UWORD 172): recorded both observed uses — lower floor on two calculated intermediates in `sub_4765C`, and scale parameter in `sub_4D33C`'s ADC0-derived `FFFF1D04` timer-offset staging path. Working label: `[P] Fuel-Loop / ADC0 Timer-Offset Correction Parameter`. Do not infer battery voltage, milliseconds, injector dead-time law or minimum pulsewidth.
- `0x0F050` (UpRev `uprev_scalar_blk_4b`, four stock UBYTEs 128): target trace confirms the four-channel selector-dependent Q7 correction-weight vector used on the adjusted per-channel bound path. Working label: `[P] Per-Channel Fuel-Loop Correction Weight Vector`; 128 is unity for the positive-delta scaling step. The 18-way payload match/contextual placement and open downstream physical endpoint remain explicit.
- Treat these selected UpRev entries as key tuning surfaces and continue identifying their specific tuning effect item by item. The next item in the current order is EL19A `0x0EDF0` (`engine_op_curve_16x1_u8`).
- RECORD_ONLY. Documentation/evidence updates only; no ROM, XML/XDF, calibration values, axes/scalings, tooling, or live-ECU changes.

## 2026-12-28 — main application functional-zone refinement V2

- Published `EVIDENCE/EL19A_MAIN_APP_FUNCTIONAL_ZONES_V2_2026-12-28.md`, the refreshed 22-zone table, machine-readable JSON and `EVIDENCE/EL19A_MAIN_APP_SUBZONE_OVERLAY_V2_2026-12-28.tsv`.
- Preserved the original `[0x020404,0x0C2CC8)` 22-zone partition and V1 byte/code/data/function counts; V2 adds structural sub-zone overlays for Z07, Z10, Z13, Z14, Z15–Z17 and Z20–Z22.
- Refreshed confidence: Z07 MEDIUM; Z10 MEDIUM_HIGH; Z13 MEDIUM structurally / LOW physically; Z14 MEDIUM_HIGH overall; Z15 HIGH for DTC mechanics with slot-specific gates; Z16 MEDIUM_HIGH; Z17 MEDIUM_HIGH structurally; Z20 MEDIUM_HIGH; Z21 HIGH for receive/parser mechanics; Z22 MEDIUM_HIGH.
- Mapped nine Z17 districts and retained three explicit gaps. Correct third gap: `0x0AB050–0x0ABD58 = 0xD08`; total unassigned `0x1868` bytes; mapped `0x1CE08` of `0x1E670` bytes (94.98%).
- Reconciled the DTC atlas: slot identity, writer-site association and confirmed trigger gates remain separate. The `sub_ABD58` transmission-oriented writer cluster has 30 indexed calls; the 27-code proposed family mapping is not proof of 27 individually reconstructed gates. P1610–P1615 retain six confirmed static and runtime qualifier gates.
- Kept the proposed `0x41–0x49` / `0x50–0x7E` service-code mapping NOT PROMOTED. WO65026 proves bounded `0x163B0` 24-byte-stride descriptor reads and the separate `0x163A4` U32 RAM callback-base selector, not the complete service-code mapping. `0x165F0` awaits parser-index and downstream-consumer tracing.
- Callback-table note: `0x2187C` is implemented by `sub_20DCE` in Z01, with Z02 as the interrupt-side caller; callback membership shows reachability, not zone ownership.
- V23 remains the canonical working XML/XDF pair; V24 remains a noncanonical label-only preview. No new calibration labels, units or values were promoted.
- RECORD_ONLY. No ROM/LST/A2L/XML/XDF/calibration, tool, work-order lifecycle or live-ECU changes.

**State:** UNLOCKED

## 2026-12-28 — three common ignition maps joined to final timing correction

- Published [EVIDENCE/EL19A_THREE_MAP_TO_FINAL_TIMING_PATH_2026-12-28.md](EVIDENCE/EL19A_THREE_MAP_TO_FINAL_TIMING_PATH_2026-12-28.md) and indexed it in `EVIDENCE/README.md`.
- **Supersedes the earlier negative join conclusion** for the common ignition maps and the `FFFF1D13 / FFFF1D4C` normal-branch route. The important def-use edge was missed by a RAM-byte-only consumer search: `sub_4410E` retains `FFFF1324 & 0x7F` in a register and uses it directly to calculate `FFFF1D13 = max((FFFF1324 & 0x7F) - U8[FFFF85A5], 0)`. `FFFF108D` itself still has no later direct reader; that does not sever the retained-register calculation.
- Traced the normal mode path: `FFFF1D13 → sub_44E74 → FFFF14BC → sub_45114 selector → FFFF1D4C → sub_20DCE 0x6A-byte copy → FFFF1CA8+0x3A = FFFF1CE2`. The bounded correction routine at `0x46BC8` consumes this copied state in its conditional slew/bound logic and produces `FFFF1088`; the state calculation at `0x46E3E` then combines it with separate state inputs, slew/bounds and writes `FFFF1992`.
- Confirmed the separate paths must remain distinct: (1) `FFFF1324.bit7` is carried as a Knock Control status flag into `FFFF1DF3 / FFFF1E74); (2) `loc_42994` independently compares the low-seven-bit lookups from `0x09C2E` and `0x09DAE`, generating `FFFF1C79`, another conditional clamp input to `sub_46BC8). A supplied stock-table comparison reports `0x09C2E` and `0x09DAE` are byte-identical in stock, so their numeric differential is zero in that image.
- The `0x0A0F2` ceiling is a bound on the `FFFF1088` correction component, not proof of an absolute ceiling on total engine advance. Its X query is `FFFF85D1` (not `FFFF849A`); its other coordinate derives from `min(2×U8[FFFF84A4],255)`. The call requires both `ROM[0x08CD3].bit7` and `FFFF1E68.bit7`.
- **Predicate correction repeated:** `FFFF9BC0.bit2=1` enables the optional signed `FFFF9B22) term, clamped to `[-10,0]`; bit clear skips that block. The `FFFFB374[0]` addition is in a branch delay slot and occurs on both outcomes. This agrees with FND-000087 / REC-000092.
- In the ordinary `sub_470CC` branch, `FFFF85CB = 112 - S8[FFFF1992]`; PID 0E decodes `clamp(112 - FFFF85CB,-64,+63)` degrees BTDC. A +1 change in `FFFF1992` is +1 degree in the decoded command/PID coordinate when the applicable branch is used. It is not proof of the physical CKP reference tooth, cylinder phase, coil channel or exact plug event.
- **Limit:** a +1 edit to one ROM cell does not guarantee +1 output at every operating point. Map selection/blending, interpolation/rounding, the `FFFF85A5` floor, `sub_45114` state selection, `FFFF1CE2` slew/bounds, Knock Control's `FFFF1C79` clamp, `0x0A0F2`/`0x0E850` conditions, state terms and final overrides can absorb or delay the change.
- RECORD_ONLY. No ROM, A2L, XML/XDF, calibration bytes, axes/scalings, scanner/tooling or work-order lifecycle changed. WO90274 remains IN_PROGRESS; physical crank reference, dwell and coil-output closure remain open.

## 2026-12-27 — callback-79 serial refresh gate conditions

- Callback 79's entry gate is `FFFF353B.bit3` (`FFFF34C1+0x7A`): `loc_2B340` skips `sub_BE352` when set and calls it when clear.
- `sub_2B268` clears `FFFF353B.bit3` at `0x2B2E2–0x2B2EA`, after `sub_BE2B8`; known callers are the control/message path around `0x2B6CC` and `sub_B84BA` around `0xB84C6`. Complete set-side writer census remains open.
- Inside `sub_BE352`, `0xBF03A–0xBF044` tests `FFFF2171.bit6`: set skips `sub_2391A`, clear calls it. Afterward `0xBF048–0xBF052` clears bit 6. The upstream set-side producer/live cadence remains unresolved.
- The actual serial overwrite of `FFFFB4A8` additionally requires `sub_2391A` staged status/result checks to reach `sub_23AF0 → sub_23B50`.
- Therefore callback 79 replaces callback 73's `sub_43CA0` correction only when `FFFF353B.bit3=0`, `FFFF2171.bit6=0` at its internal test, and the serial result reaches `sub_23B50`; otherwise the callback-73 byte remains for the snapshot. The deterministic callback order explains the writers; no asynchronous interleave is needed to explain this.
- Updated the detailed evidence note and knock/timing source trace. RECORD_ONLY; no calibration definitions or ROM bytes changed. WO90274 remains IN_PROGRESS.

## 2026-12-27 — callback-order correction for FFFFB4A8 / FFFFB374

- Corrected the prior last-writer conclusion using the explicit 122-entry callback array at `off_2187C = 0x2187C`.
- `loc_467CE` appears at table pointer address `0x2199C`: offset `0x120`, four-byte stride → zero-based index 72 / callback 73. It calls `sub_43CA0` and writes `FFFFB4A8[0]`.
- `loc_2B31E` appears at `0x219B4`: offset `0x138`, four-byte stride → zero-based index 78 / callback 79. It conditionally calls `sub_BE352`; that path can call `sub_2391A`, then `sub_23B50`, which writes the duplicated-byte UWORD from request `0x1FAC` at `FFFFB4A8`.
- Callback 79 follows callback 73. Therefore the serial UWORD can be the last writer before the 0x5C-byte snapshot; if callback 79 is gated off or `sub_2391A` does not reach `sub_23B50`, the `sub_43CA0` correction remains. The earlier `INT_TRAPA62 → sub_24C70 → sub_238A4 → sub_2391A` population happens before the callback loop and is overwritten by callback 73 unless callback 79 refreshes it.
- The late-refresh gates are `FFFF34C1+0x7A.bit3` clear to enter `sub_BE352`, then `FFFF2150+0x21.bit6` clear to call `sub_2391A`; its internal status byte controls whether it reaches the `sub_23AF0/sub_23B50` serial sequence. Their upstream producers/cadence remain the next bounded discriminator.
- Updated the detailed resolution note and the original knock/timing source trace. This supersedes the earlier conclusion that `sub_43CA0` always wins in the recurring snapshot.
- RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration data, axes/scalings, tooling or work-order lifecycle changed. WO90274 remains IN_PROGRESS.

## 2026-12-27 — 0x0A0F2 call-site gate polarity and bypass paths

- Published `EVIDENCE/EL19A_0A0F2_CALLSITE_GATE_POLARITY_2026-12-27.md` and indexed it in `EVIDENCE/README.md`; added the exact gate truth conditions to `FND-000087`.
- Decoded the stock ROM bytes at `0x46D04–0x46D1A`: the lookup at `0x46D38` is called only when both `ROM[0x08CD3].bit7` and `FFFF1E68.bit7` are set. Stock `f501.bin` has `ROM[0x08CD3]=0x80`, so the live call/no-call discriminator is `FFFF1E68.bit7`.
- Distinguished the bypasses: ROM-option bit clear routes through `R6=0` and preserves the pre-existing R2/R7 candidate into the output path; runtime bit clear skips the lookup with `R6=0x80` as a marker to the common path. Neither path should be described generically as “map returns zero.”
- Kept the producer and physical operating meaning of `FFFF1E68.bit7` unresolved. This does not promote `FFFF85D1` to RPM or `0x0A0F2` to an ignition-degree map.
- RECORD_ONLY. No ROM/LST/A2L/XML/XDF/calibration bytes, axes/scalings, scanner tooling, or work-order lifecycle changed.

## 2026-12-27 — FFFFB4A8 / FFFFB374 and FFFF9B22 correction-input resolution

- Published [EVIDENCE/EL19A_B4A8_B374_AND_9B22_CORRECTION_INPUT_RESOLUTION_2026-12-27.md](EVIDENCE/EL19A_B4A8_B374_AND_9B22_CORRECTION_INPUT_RESOLUTION_2026-12-27.md) and indexed it in EVIDENCE/README.md.
- Corrected the FFFFB4A8 last-writer order using the actual 122-entry table at 0x2187C: `loc_467CE` / `sub_43CA0` is callback 73 (index 72, table pointer at 0x2199C), while `loc_2B31E` / `sub_BE352` is callback 79 (index 78, pointer at 0x219B4). The later callback can conditionally call `sub_2391A → sub_23B50`, which writes the duplicated-byte UWORD from serial request 0x1FAC after the `sub_43CA0` correction store. Thus the copied FFFFB374[0] is last-writer-dependent: serial UWORD when callback 79 passes its gates and reaches sub_23B50; otherwise the sub_43CA0 correction remains. The earlier INT_TRAPA62 pre-loop serial population is overwritten by callback 73 unless callback 79 refreshes it again. The precise gates and serial-result conditions remain under trace.
- FFFFB374 is a snapshot structure; byte zero is a signed timing-state correction increment added by sub_46E42 and carried toward FFFF1992 / Timer11 scheduling. No physical unit (degrees, milliseconds, etc.) or knock-sensor identity is proven.
- Resolved FFFF9B22's consumer and producer class. It is sign-extended, positive values are zeroed, and values below -10 are clamped to -10. Initialization and selector-controlled message routes write FF/zero; the mode-1 parser path for selector 3 derives pointer FFFF9BC0 from lookup entry 0x144EC=0x0004 and stores its low byte 0xC0 at FFFF9B22. The consumer sees -64 and clamps to -10. This is an internal correction/configuration code, not a directly converted physical sensor reading; no engineering unit is established.
- RECORD_ONLY. No ROM, A2L, XML/XDF, calibration values, axes/scalings, tools or work-order lifecycle changed. WO90274 remains IN_PROGRESS; the knock/event/physical-signal identity boundary remains open.

## 2026-12-27 — flash-service vector and VBR dependency map

- Published [EVIDENCE/EL19A_FLASH_SERVICE_VECTOR_VBR_DEPENDENCY_MAP_2026-12-27.md](EVIDENCE/EL19A_FLASH_SERVICE_VECTOR_VBR_DEPENDENCY_MAP_2026-12-27.md) and indexed it in EVIDENCE/README.md.
- Resolved the two VBR-dependent destinations for TRAPA #0x3E: ROM VBR 0 selects vector slot 0xF8 → 0x26F8 restart/re-entry; VBR FFFF8504 selects RAM slot FFFF85FC, whose installed handler remains unknown.
- Confirmed routine 0x4B34 saves VBR, temporarily selects the ROM vector base during flash control, then restores VBR; it uses RAM entrypoints FFFF1820/FFFF1810 and the FFFFE800 flash-control block. This is architecturally consistent with a service-mode flash route, but no handler-to-0x4B34 call is proven.
- Reconciled the dual-use overlays: FFFF85FC is also touched as ordinary byte-level runtime data, and FFFF1810/FFFF1820/FFFF1840 are read as normal UWORD data outside the flash routine.
- Corrected service-0x74 parser permission polarity: FFFF83AD.bit3 must be CLEAR for the sub_1C5C copy path; bit set rejects. The startup-initialized value is set, so the gate is not active-high permission. The bounded destination window FFFF8500–FFFFBCFF includes FFFF85FC.
- Kept command 0x34 and service 0x74 as write capabilities only. No actual packet, vector payload, value-2 write to FFFF83D3, flash programming session, or execution of the dynamic handler has been observed. SCI command dispatch remains behind message state/checksum validation.
- RECORD_ONLY. No ROM/LST/A2L/XML/XDF/calibration bytes or definitions, tools, zone boundaries, or work-order lifecycle changed. WO90358 remains IN_PROGRESS; V24 integration/release checks remain required.

## 2026-12-27 — Z13 0x0EEDE limit-curve mechanics and diagnostic refresh gate

- Published EVIDENCE/EL19A_Z13_0EEDE_LIMIT_CURVE_AND_DIAGNOSTIC_REFRESH_GATE_V20_2026-12-27.md and indexed it in EVIDENCE/README.md.
- Corrected the target query transform for curve 0x0EEDE: selected U16 state is capped at 0x7F80 and shifted right by seven before the generic eight-point UBYTE reader. The older >>5 shorthand is wrong. The UBYTE curve result is shifted into the high byte of a UWORD at FFFF28E8.
- Confirmed the curve result is live in a multi-stage minimum-selection path: the staged word at GBR+0x1AE resolves to FFFF9002 (not FFFF91AE), the selected bounds propagate through FFFF9026 and later min-clamps, and the final cap is stored at FFFF2878 and consumed again. FFFF9032 feeds the later comparison that writes FFFF902A; no direct reader of FFFF902A was found in the pinned listing.
- Corrected the P0443 composite-check caller attribution in EVIDENCE/EL19A_DTC_SENSOR_ACTUATOR_DEEP_TRACE_2026-12-25.md: the chain is in INT_ATU31_IMI3B (0x5F766–0x5FA4E), not sub_5F5A8. P0443 slot 38 / selector 0x26 is one of multiple predicates aggregated into FFFF11F9.
- Traced FFFF11F9 through sub_5FA70: when it equals one, it forces FFFF9234=1; the 0x62554 selector then retains U16[FFFF8E22] instead of accepting fresh U16[FFFF8F2E]. This establishes a diagnostic-to-state-refresh policy link, not an EVAP-specific control path.
- V6 A2L mTPDNSLIM remains the leading donor analogy for a maximum purge-rate/concentration limit curve, but target unit/axis conversion and any normal purge command, output pulse, coil-current, timer, GPIO or actuator sink remain unproven. No donor scaling or semantic label was promoted.
- The next discriminator is the producer/domain contract for FFFF8F2E / FFFF8E22 / FFFF28D4, compared cautiously with the donor purge-concentration input. Keep the distinct FFFF9072 feedback chain and 0x1061C/0x0F982 interpolator separate from the 0x0EEDE query.
- RECORD_ONLY. No ROM/LST/A2L/XML/XDF/calibration bytes or definitions, tools, zone boundaries, or work-order lifecycle changed. WO90358 remains IN_PROGRESS; V24 integration remains required before release validation.

## 2026-12-27 — Mode $01 PID $01 / PID $41 static monitor-helper mapping

- Published [EVIDENCE/EL19A_MODE01_PID01_PID41_STATIC_MONITOR_HELPERS_2026-12-27.md](EVIDENCE/EL19A_MODE01_PID01_PID41_STATIC_MONITOR_HELPERS_2026-12-27.md).
- Separated the CAN PID $01 handler at 0xB8CDA from the K-line PID $01 handler at 0x31E88; the earlier 0x31F08/0x31F3C mask spots belong only to K-line.
- Mapped sub_B878C's static SupMask predicates to slot 10 P0300 and slots 151/152 P0172/P0171, with other tested group-0x37 bits unmatched.
- Mapped sub_B87BC's 74 tested mask-bit operations across 17 SupMask bytes; 24 test operations join actual DTC records, while the helper's returned flags are composite predicates, not a direct DTC bitmap or assigned SAE readiness byte.
- Corrected the P0605 attribution: slot 3 is 0x12846.bit7; sub_B87BC tests bit6, and sub_B878C does not read that byte. Neither helper test is a P0605 slot-3 match.
- The PID index shows PID $41 (handler 0xB99C6) shares both helpers but uses different dynamic status source groups. Exact helper return insertion offsets and SAE response-bit meanings remain OPEN; next bounded step is a callsite-only comparison of PID $01 and PID $41 response construction.
- RECORD_ONLY. No ROM/LST/A2L/XML/XDF/calibration, PID index, tooling, or work-order lifecycle changes.

# EL19A Project State

## 2026-12-27 — timing-correction input producer boundary

- Published [EVIDENCE/EL19A_TIMING_CORRECTION_INPUT_PRODUCER_BOUNDARY_2026-12-27.md](EVIDENCE/EL19A_TIMING_CORRECTION_INPUT_PRODUCER_BOUNDARY_2026-12-27.md) and indexed it in EVIDENCE/README.md.
- For FFFF9BD8[0], the only direct offset-zero code access in the explicit annotated-listing references is the read by sub_43CA0 at 0x43CB6. Other FFFF9BD8 references touch offsets +1/+2, +3 onward, or the separate indexed/bitfield region beginning at +0x18. No direct writer to byte zero was identified; indirect/copy/external ingress remains open.
- For FFFF2150+0x91 = FFFF21E1, sub_43CA0 reads the byte at 0x43D26. The apparent GBR+0x91 matches are unrelated: 0x36D0C reads FFFF2F51 under GBR=FFFF2EC0; 0x556D8 writes FFFF8AC5 under sub_55518's GBR=FFFF8A34. No producer for FFFF21E1 was found.
- The conditional 0x74 service/loader window includes FFFF9BD8 but excludes FFFF21E1; this proves only possible write capability for the former, not an observed transaction. None of the inputs has an assigned combustion-knock meaning or physical unit.
- RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration payload, axes/scalings, tooling or work-order lifecycle changed.

## 2026-12-27 — FFFF8566 direct GBR-store census closure

- Resolved all six literal `GBR+0x32` stores in the annotated listing; none resolves to `FFFF8566`.
- Specifically, PC `0x64456` belongs to `sub_5FA70`, which establishes GBR=`FFFF8E54`; the store writes `FFFF8E86`. PC `0x6145C` in the same function reads that same unrelated address.
- The conditional `0x74` service/loader route documented in `EVIDENCE/EL19A_FFFF8566_CONDITIONAL_SERVICE_LOADER_WRITE_PATH_2026-12-27.md` remains a proven firmware capability to write a descriptor-selected destination in `FFFF8500–FFFFBCFF`, including `FFFF8566`, subject to service state, permission-bit, CRC, length and destination-range checks. No actual descriptor/transaction targeting `FFFF8566` is observed.
- Therefore the service/loader writer capability is established, but actual use on the user's ECU and any ordinary engine-runtime producer/update conditions remain OPEN. No knock-specific meaning is established.
- RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration bytes, axes/scalings, tools or work-order lifecycle changed.

## 2026-12-27 — FFFF8566 conditional service/loader writer route

- Published `EVIDENCE/EL19A_FFFF8566_CONDITIONAL_SERVICE_LOADER_WRITE_PATH_2026-12-27.md` and indexed it in `EVIDENCE/README.md`.
- Identified the registered `0x74` entry at ROM `0x4DE4` / handler `loc_1D64`, paired with the adjacent `0x75` read-side entry. The nearby `LOADER80` identifier supports a loader/service-subsystem classification, not a public protocol assignment.
- Confirmed `loc_1D64` selects `sub_1C5C` only when `sub_33FE` reports `FFFF8230` state `0x40`; otherwise it selects the complementary read-side path.
- Traced a conditional status callback route: status byte `0xFA` is staged in `FFFF821C`; the matching handler requires the secondary `sub_33FE` state result `0x04`, then calls `sub_3E54(0x40)` to arm the `0x40` service state.
- `sub_1C5C` loads `FFFF83AC` and tests `FFFF83AD.bit3`. Startup initialization fills the longword at `FFFF83AC` with `0xFFFFFFFF`, so this permission gate begins set. The parser then validates descriptor fields, CRC and the destination window `FFFF8500–FFFFBCFF` before copying payload bytes from descriptor+5.
- Because `FFFF8566` lies inside that accepted destination window, a valid descriptor can write it. No actual `0x74` descriptor, packet, CRC transaction or ECU execution targeting `FFFF8566` has been observed.
- Traced the service-state clear path: periodic callback poller `sub_36A6` decrements `FFFF8246`; expiry calls `sub_3E90`, which normalizes `FFFF8230` to `(word & 0x007F) | 0x0080`, clearing the `0x40` high-state flag.
- This is a **conditional service/loader capability**, not a confirmed ordinary engine-runtime producer. It does not establish knock-sensor identity, accepted-knock-event semantics or timing-retard meaning for `FFFF8566`. The direct `GBR+0x32` store census is now complete: PC `0x64456` resolves to `FFFF8E86` under `sub_5FA70`'s `FFFF8E54` GBR base, not `FFFF8566`; all six such stores resolve away from the candidate byte.
- RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration payload, axes/scalings, tooling or work-order lifecycle changed.



## 2026-12-27 — 0x14EE2 / FFFF8ACA to FFFF8566 writer join test

- Published `EVIDENCE/EL19A_14EE2_FFFF8ACA_TO_FFFF8566_JOIN_TEST_2026-12-27.md` and cross-linked it from the knock-sensor/timing-correction source trace.
- Confirmed the target `0x14EE2 → sub_22EFC → U8[FFFF8ACA]` lookup in `sub_55518`, but falsified the proposed direct continuation into `sub_55F66`: the saved `FFFF8ACA` byte is not supplied as a child argument or prepared register input. `sub_55F66` performs an independent `0x0E9AC` lookup and updates a separate threshold/state area.
- Confirmed `sub_20DCE` snapshots `FFFF8534 → FFFF84D4` for 0x60 bytes before dispatching the 122-entry callback table at `0x2187C`. A callback-side source update could affect a later snapshot, not the current one.
- Tested callback candidates `0x69DA4` and `0x83ADA`; neither reviewed route writes `FFFF8534+0x32`. The nearby `sub_697F4` updater writes only `FFFF8562` / `FFFF8564` (through `FFFF8565`), not `FFFF8566`. Removed `0x3964C` as a false lead because it uses a different GBR base from the adjacent routine.
- Completed the implicit `GBR+0x32` store census: six actual stores resolve to `FFFF8292`, `FFFF89AE`, `FFFF8CFA`, `FFFF19C2`, `FFFF8E86` and `FFFF9C42`; none writes `FFFF8566`. PC `0x64456` is `FFFF8E86` within `sub_5FA70`. The nearby read at `0x6145C` resolves to the same address. This closes the direct GBR+0x32 store class, not all possible indirect/copy/runtime ingress.
- The `0x14EE2` knock-family interpretation remains a donor-supported candidate, not a target-proven knock integration-time-constant symbol. No accepted combustion-knock event predicate has been joined to `FFFF8566`.
- RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration payload, axes/scalings, tooling or work-order lifecycle changed. Next bounded discriminator: an actual `0x74` descriptor/transaction or execution trace showing the destination. The service/loader capability is proven, but its actual use and any ordinary engine-runtime producer remain unproven.


## 2026-12-27 — A/D2 knock / misfire xref label register

- Published `EVIDENCE/EL19A_KNOCK_ADC2_XREF_LABEL_REGISTER_2026-12-27.md` and indexed it in `EVIDENCE/README.md`.
- Consolidated the target-proven SH7058 A/D2/DMAC2 chain: A/D2 CH=`001` selects AN24/AN25; ADDR24/ADDR25 feed repeated four-byte DMA bursts into two 0x80-byte ping-pong banks; `FFFF8971` selects which result lane `sub_425B0` stages; two 16-entry U32 arrays and ROM-weighted processing produce eight structurally identified UWORD outputs.
- Locked neutral software labels: AN24/ADDR24 result lane, AN25/ADDR25 result lane, capture banks A/B, selected-lane staging, eight capture-derived outputs, `FFFF1ADA` DMA-progress accumulator (not a timer), and the separate `FFFF1ADC` interrupt-side handoff/state byte.
- MR18DE service references independently identify knock sensor terminal 1 ↔ ECM terminal 37 and shield/ground terminal 2 ↔ ECM terminal 40. No board-level/net mapping connects ECM terminal 37 to AN24 or AN25; the knock-input association remains an unmapped hypothesis. Terminal 40 is not treated as a second ADC lane.
- V6 SH7058 A2L knock variables and Nissan knock patents/EcuTek/UpRev material are recorded as donor/architecture context only; they do not assign EL19A RAM aliases or physical meanings to the eight outputs.
- Reconciled the XDF/XML label boundary: donor 19BE2A XDF calls 0x0B012/0x0B112/0x0B212 misfire thresholds A/B/D, while the V23 history and current XML wording are not fully aligned and the target reader semantics remain contested. Keep the trio `CONFLICT_UNRESOLVED`; do not connect it to the A/D2 acquisition path. Keep the selector-indexed 0x0DAD6 reader separate from the DMAC2 capture path; preserve selector-0 0x0DAB6 hold.
- WO90278 remains CLOSED / BOUNDED COMPLETE; this cross-reference note does not reopen its static scope. No ROM, LST, A2L, XDF, XML, axes/scalings, calibration values, workbook, tooling, CI or tests changed. The V23 definition pair remains subject to its separate V24 release-integration gate.

## Theory-confirmation checkpoint — 2026-12-27: Z06 ADC query correction

- Published `EVIDENCE/EL19A_THEORY_CONFIRMATION_SPOTCHECK_Z06_ADC_QUERY_CORRECTION_2026-12-27.md` and indexed it in `EVIDENCE/README.md`.
- Confirmed the target `sub_2AA64(4)` path reads ADC0 `ADDR4` at `FFFFF808`; the caller's net `>>6` extracts the SH7058 10-bit ADC result and stages it through `FFFF17B6` / `FFFF848E`.
- Resolved `sub_36D80` initialization behavior: first call copies the ADC sample into `FFFF184C` and sets `FFFF35C6.bit7`; later calls subtract a state-derived correction calculated from `FFFF2EDC` and the previous `FFFF184C`. The correction is a low-byte quotient bounded to 0–255 counts. Bit 7 is an initialization latch, not an established RPM/mode selector.
- Traced the correction source to `sub_36A80`; dependencies include `FFFF2F51`, ROM thresholds around `0x82EA`, `FFFF35C6+1/+2` and `FFFF371E+0x164`. Their semantics/upstream producers remain open; no explicit RPM read/comparison appears in the inspected arithmetic.
- The `0x0FEE0` lookup remains a 64-entry UWORD BE curve with 16-count effective query spacing, but the query is dynamically corrected after initialization. A nominal-5-V interpretation gives 78.125 mV per 16 counts and resembles donor `mQTBL` 0.08-V geometry; actual reference, physical input, voltage axis and ordinate units are not established. Do not import donor voltage or g/s scaling.
- ADC4's shared sample participates in P0102/P0103 software diagnostics, supporting a conditional MAF-circuit relationship; physical F11-45-to-AN4 continuity is not proven. No direct normal-fueling edge to `FFFF8494` or `FFFF1024` was established.
- RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration values/scalings, tools, zone boundaries or work-order lifecycle changed.


## 2026-12-27 — 0x0F0B2 APS/TPS limp-home crosswalk and Nissan patent context

- Published `EVIDENCE/EL19A_0F0B2_APS_TPS_LIMP_HOME_CROSSWALK_AND_PATENT_CONTEXT_2026-12-27.md` and added the cross-source context to `FND-000085` and WO90228 Checkpoint V40.
- The V6 A2L places `mTSENNRPM` in `KF7-450.50[10]` (“Software limp home”), alongside `mETCLHM`, `mfAPSSLH` and `mfTPSSLH`. The APS/TPS single-trouble masks `0x80/0x40` crosswalk from Juke/X12C donor byte `0x851D` to target `ROM[0x85F7]=0xC0`, where target P2138/P2135-associated state paths test those bits.
- V6 `mTPSLMT` at `0x9600` maps by exact U16 big-endian payload to target `0x9828`; target `sub_816FE` reads it as a TPS-related deviation threshold while requiring target option bit `ROM[0x85F7].bit6` clear.
- Nissan patents US6209518B1 and US6276331B1 add relevant architecture context for redundant APS/TPS diagnosis, single-channel failure versus mismatch and qualified/limited limp-home. They are hypothesis generators only, not proof of this ECU implementation.
- **Revised leading hypothesis:** target `0x0F0B2 / mTSENNRPM` is associated with Nissan software-limp-home/degraded APS-TPS strategy. Exact target feature purpose remains open; retain target-proven below-threshold cut-request polarity and the provisional donor-symbol label. Do not call it an ordinary high-side VSL or proven single-sensor rev limiter.
- Remaining discriminators: trace physical/functional meaning of `FFFF34E1` / `FFFF34E7` bit pairs, prerequisites `FFFF362D.bit2`, `FFFF362E.bit1`, `FFFF99F0.bit7`, and callback timing relative to `sub_49558`.
- V23 XML/XDF and calibration bytes, ROM, LST, A2L, tools, axes/scalings and vehicle state were not changed. WO90228 remains IN_PROGRESS; no lifecycle or assignment changes.

---

## 2026-12-27 — 0x0F0B2 provisional Nissan symbol correlation

- Added `EVIDENCE/EL19A_0F0B2_NISSAN_MTSENNRPM_SYMBOL_CORRELATION_V1.md`: the Juke/X12C SH7058 `mTSENNRPM` 8-byte UBYTE donor curve is an exact unique payload match to EL19A `0x0F0B2`, with paired BIN/S19 equality, 25 RPM/count donor conversion and fixed vehicle-speed axis; the V6 A2L inventory independently reuses the symbol name at a different address.
- Treat `mTSENNRPM` as a provisional Nissan donor-symbol alias only, not an EL19A-native identifier or proof of identical runtime strategy. Target-side lower-threshold return polarity and gated injector-cut aggregate remain controlling; no Neutral/Park or no-load-only identity is inferred.
- The live V23 XML and matching XDF already display `mTSENNRPM` in the provisional title. XML/XDF and calibration data were not changed; preserve the existing V24 release-integration gate before any regeneration.



## Current definition register — 2026-12-27

- **Canonical checked-in working pair:** `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml` and matching `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xdf`. This supersedes the older 2026-12-22 “Live Calibration & Staging” note below wherever that note describes the active definition pointer.
- **V23 XML:** 657,222 bytes; SHA-256 `b4651b7787f11d70450c632a15416846feb16ac56e4659befa4a55c847dce3cf`; 472 unique roots (330 2D, 66 3D, 76 1D) and 462 nested axes.
- **V23 XDF:** 737,290 bytes; SHA-256 `77e9729db09d977450d87169a27d6d6449897e870c12e9a96d4804b952256f6a`; 472 items / 462 axes. Its current machine-readable source/output pin and export counts are in `EVIDENCE/EL19A_8CMCKRN5_curated_v23_xdf_export_manifest.json`.
- **Frozen predecessor:** `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml`, 374 roots / 384 axes, SHA-256 `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553`; retain as V22 comparison baseline, not current working definition.
- **Lifecycle / integrity:** WO90358 remains `IN_PROGRESS`; WO90381 is CLOSED / RECORD_ONLY and explicitly prohibits V23 XML/XDF or builder/workflow/test changes. Current V23 and the older builder/CI/test pins are incompatible. A distinct V24/release-integration work order must reconcile pins, implement the authorized definition changes, regenerate the XDF and run release gates. Until then, do not regenerate or claim final release validation.
- This register is documentation-only. No XML, XDF, calibration values, ROM, tooling, workflow or test files changed.


## Engine-control qualification checkpoint — 2026-12-27: FFFF3551.bit5 source

- Published `EVIDENCE/EL19A_FFFF3551_BIT5_PRODUCER_AND_9854_SNAPSHOT_TRACE_V1.md`.
- Target producer `sub_74C20` computes `FFFF3551.bit5` from UWORD `FFFF9854`, with a +25 adjustment when `FFFF3552.bit5` is clear, against unsigned threshold `0x0222` (546).
- Linked the flag to the existing `sub_49558` local-return seed. It is separate from the `0x0F0B2)-specific lower-side setter; its physical meaning and normal-driving value remain unresolved.
- Confirmed `FFFF9854` is copied from `FFFF9858`. Preserve the existing proof that `sub_6502C@0x6512C` directly writes `FFFF9858`; the upstream physical source remains unassigned. No Neutral/P-or-N label is promoted from the donor A2L.
- The service-manual 2,400-RPM entry, delay, and 1,500-RPM recovery are not established by this checkpoint. No calibration or definition changes.



## Cartography checkpoint — 2026-12-27: V21 Z03 three-minute reconnaissance

- Published `EVIDENCE/EL19A_ROM_CARTOGRAPHY_Z03_THREE_MINUTE_SURVEY_V21_2026-12-27.md` and indexed it in `EVIDENCE/README.md`.
- Performed a short read-only scan of Z03 (`0x025D36–0x02A000`) against the pinned target listing. Characterized `sub_25D36` as a divide-by-ten quotient/remainder helper for the bounded nonnegative input domain seen at its callers.
- Resolved `sub_28794` as a shared four-channel scheduler writing the ATU-II `DCNT8A–D` registers, with global/per-channel gating. Confirmed callsites in Z03, Z09 (`sub_4A876`) and Z10 (`sub_4CF88`).
- Distinguished the separate Timer11 compare path in `sub_27720`, including its Z08 caller `sub_471D4`. Retained the already documented `0x13C0F → FFFF3370+0x12` phase-selector store without reopening its semantics.
- Physical injector/coil/pin mapping, timer timebase, event units and exact per-caller scheduling semantics remain OPEN. No zone-boundary changes.
- RECORD_ONLY. No ROM, LST, calibration definitions, XML/XDF, A2L, axes/scalings, tooling or work-order lifecycle changed.


## Cartography checkpoint — 2026-12-27: V20 Z04 three-minute reconnaissance

- Published `EVIDENCE/EL19A_ROM_CARTOGRAPHY_Z04_THREE_MINUTE_SURVEY_V20_2026-12-27.md` and indexed it in `EVIDENCE/README.md`.
- Performed a short read-only scan of Z04 (`0x02A000–0x031DAA`) against the pinned target listing. Confirmed the shared ADC acquisition helper `sub_2AA64` and its cross-zone callsites in Z02, Z06, Z10 and Z11; SCI1 RX/TX/TEI interrupt handlers; the separate `sub_2C220 → sub_2C574` and gated `sub_2C2C0 → sub_30B2C` dispatch routes; and `sub_31B88 → sub_31DAA` crossing the Z04/Z05 boundary.
- Noted `INT_ATU31_IMI3D` at `0x2A064` as a small timer/event-service island inside the mixed Z04 envelope. This does not justify a zone-boundary change.
- Physical ADC channel/sensor identities, SCI1 peer/protocol, request-code semantics, and timer-event physical units remain OPEN. No new calibration or actuator semantics promoted.
- RECORD_ONLY. No ROM, LST, calibration definitions, XML/XDF, A2L, axes/scalings, tooling, zone boundaries or work-order lifecycle changed.

## Key-on ignition versus NATS authorization — 2026-12-26

- Clarified that "ignition" in this branch of the investigation means ignition-switch ON/key-on state, not spark timing or ignition-coil drive.
- Added the 2008 Versa factory distinction between `IGN ON SW`, `KEY ON SW` and `ACC ON SW`; for conventional mechanical-key models, key insertion is a distinct BCM input from rotating the switch to ON.
- Factory documentation confirms the NATS architecture comprises the transponder antenna amplifier, BCM, ECM and security indicator, with BCM↔ECM communication over CAN and key IDs registered in both BCM and ECM. This corroborates the target's CAN1 NATS communications cluster but does not identify the target key-on input reader or final authorization consumer.
- Recorded the supported recovery boundary: factory automatic ECM re-communication is only for a brand-new ECM never energized onboard; otherwise use the exact vehicle's CONSULT-III NATS initialization / all-key registration procedure. Preserve all keys before initialization.
- The direct target key-on state reader remains OPEN. M4R/donor A2L switch labels/addresses are not imported into f501 without target-side proof.
- RECORD_ONLY; no ROM, LST, A2L, XML/XDF, calibration or tooling changes.


## NATS / IMMU CAN1 path checkpoint — 2026-12-26

- Added `EVIDENCE/EL19A_NATS_IMMU_CAN1_PATH_AND_IGNITION_LINK_STATUS_2026-12-26.md`.
- Identified the target-side CAN1 receive path (`INT_HCAN1_RM1`), frame staging/parser (`sub_B5392`), receive-buffer helper (`sub_B49BE`), table-driven dispatcher (`sub_B49D0`), outbound setup (`sub_B5356`) and initialization entry (`sub_B4B86`) around the `FFFF3DA4–FFFF3DBB` state/buffer region.
- A2L immobilizer labels corroborate the candidate RAM block, but authentication success/failure semantics and the exact callback representing authorization remain unassigned.
- Corrected the earlier lead: `0x3D38A–0x3D534` / `0x8D9C` is withdrawn as NATS evidence. Proposed A2L flags at `FFFF432D` are not promoted as target status flags.
- No direct target edge from the NATS communication subsystem into final spark/coil scheduling has been proven. The ignition link remains OPEN; this checkpoint is diagnostic/cartographic only and does not describe an anti-theft bypass or patch.
- RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration, tooling, or work-order lifecycle changed.


## Cartography checkpoint — 2026-12-27: V19 Z13 FFFF2408 first consumer and DTC fanout

- Published `EVIDENCE/EL19A_Z13_FFFF2408_FIRST_CONSUMER_AND_DIAGNOSTIC_FANOUT_TRACE_V19_2026-12-27.md` and indexed it in `EVIDENCE/README.md`.
- Found the first direct `FFFF2408` read at `0x6411A` in `sub_5FA70`: the byte is zero-extended, multiplied by 128 and stored as `U16[FFFF8E72]`. The high byte is a halved magnitude; the low byte is `0x00/0x80` according to the original byte's least-significant bit.
- Traced the low byte `FFFF8E73` into `FFFF3712` and the `sub_95D62` qualification path. When its checks pass, this sets `FFFFB5F2.bit6`; the common completion block tests that bit and calls `sub_71F74` with slot selector `0x8F` only when the bit is clear, then clears the bit for the next evaluation.
- `sub_71F74` uses the selector as a three-byte-per-slot DTC state index. Selector `0x8F` is slot 143; its third-byte address is `FFFFA223`. This is a newly established indirect DTC-state route, not a direct FFFF2408 write or an unconditional confirmed-DTC assertion.
- Separately traced the high byte `U8[FFFF8E72]` into record buffer `FFFF1E7C+0x34`. Physical meaning, units, external record purpose, and exact active/pending/confirmed DTC outcome remain OPEN.
- No direct actuator, timer, injector or ignition output join was established. RECORD_ONLY; no ROM, LST, calibration, XML/XDF, A2L, scaling, tooling, zone-boundary or work-order lifecycle changes.

## Cartography checkpoint — 2026-12-27: V18 Z13 sub_22F80 interpolation contract

- Published `EVIDENCE/EL19A_Z13_SUB_22F80_INTERPOLATOR_AND_PRIOR_STATE_SOURCE_TRACE_V18_2026-12-27.md` and indexed it in `EVIDENCE/README.md`.
- Resolved `sub_22F80` as a generic one-dimensional UWORD-axis/UWORD-value-vector interpolator, using `sub_2340C` for backward UWORD breakpoint selection/fraction formation, `sub_23700` for unsigned division, and `sub_231C8` for endpoint interpolation.
- At the V17 callsite `0x623AA`, the axis is `0x0F982`, the value vector is `0x1061C`, and the interpolated UWORD is stored at `FFFF9072`. The query is prepared from `FFFF8E10` plus a GBR-relative input and conditionally normalized through `sub_21BE4` using `FFFF9076`; a zero `FFFF9076` selects the `0xFFFF` sentinel path.
- Added the same-pass consumer: `FFFF9072` participates in another scaling path staging `FFFF90B4`, `FFFF2C4E` and `FFFF2408`, apart from its previously established doubled handoff to `FFFF8E28` and the V17 next-pass refresh loop.
- The ROM table identities, axis domain, physical meaning, units and final endpoint remain OPEN. No new direct DTC-slot or peripheral actuator-register join was established.
- RECORD_ONLY. No ROM, LST, calibration, XML/XDF, A2L, scalings, tooling, zone boundaries or work-order lifecycle changed.

## Cartography checkpoint — 2026-12-26: V17 Z13 0x784 feedback source and refresh loop

- Published `EVIDENCE/EL19A_Z13_0784_FEEDBACK_SOURCE_AND_STATE_REFRESH_TRACE_V17_2026-12-26.md` and indexed it in `EVIDENCE/README.md`.
- Resolved `FFFF28D4 = FFFF2150+0x784` as a conditional UWORD state refresh/hold field in `sub_5FA70`: fresh `U16[FFFF8F2E]` is selected only when `FFFF8E8C != 0` and `U32[FFFF9234] == 0`; otherwise the routine retains `U16[FFFF8E22]`.
- Traced the prior-pass handoff `sub_22F80 -> U16[FFFF9072] -> U16[FFFF8E28]` (doubled at commit), and the next-pass arithmetic/helper path `FFFF8E28 -> FFFF8F2E`. The selected word is copied back into `FFFF8E22` at the end of the routine; `FFFF8E8C` is also updated for the next selector evaluation.
- Bounded Z13 consumers include internal arithmetic/qualification paths and the raw lookup `0x0F8BE/0x0F9C2`; its result store is `FFFF1054+0x11C = FFFF1170`. Corrected V16's stale arithmetic description from `FFFF1168` to `FFFF1170`.
- No new exact join from this state loop or the V16 Z17 flags to the 198-slot DTC status array or a peripheral actuator register was proven. Physical source, unit and function remain OPEN.
- RECORD_ONLY. No ROM, LST, calibration, XML/XDF, A2L, scalings, tooling, zone boundaries or work-order lifecycle changed.

## Cartography checkpoint — 2026-12-26: V16 Z17 RAM contracts and corrected Z13/Z14 source trace

- Published `EVIDENCE/EL19A_Z17_CHILD_RAM_CONTRACTS_AND_Z13_R3_0784_RETRACE_V16_2026-12-26.md` and indexed it in `EVIDENCE/README.md`.
- Extracted separate direct RAM contracts for `sub_A05A4` (one-bit qualification latch), `sub_A0946` (0x09660/0x09662 paired-threshold monitor), `sub_A0CBA` (separate 0x931A/0x9334/0x93E8 threshold/state path), and `sub_A1090` (0x09662 plus separate 0x931C/0x9336 qualification path).
- Corrected the earlier `sub_A0CBA` threshold attribution: it does not read 0x09660/0x09662. The actual readers are `sub_A0946` and `sub_A1090`, consistent with FND-000079 / REC-000081.
- Corrected V15's function-boundary error: the `FFFF8E22` transfer at 0x6442A–0x64434 is in the preceding routine, not `sub_644B2`. The actual `sub_644B2` begins at 0x644B2 and uses caller-supplied `r7` record storage.
- Resolved the preceding routine's `r3+0x784` source to `U16[FFFF28D4]`; tied it to the Z13 `FFFF8E22` stage and the raw lookup at table 0x0F8BE / axis 0x0F9C2, returning to `FFFF1168`. Physical source identity/units remain open.
- Convergence remains bounded: no direct edge from these new fields to the 198-slot DTC status array or a peripheral actuator register was proven. FFFF84xx/85xx neighboring RAM values were not relabelled by adjacency.
- RECORD_ONLY. No ROM, LST, calibration, XML/XDF, A2L, axes/scalings, tooling, zone boundaries or work-order lifecycle changed.

## Cartography checkpoint — 2026-12-26: V15 Z17 orchestration and Z13 input producer

- Published `EVIDENCE/EL19A_ROM_CARTOGRAPHY_V15_Z17_TASK_AND_Z13_PRODUCER_TRACE_2026-12-26.md` and its TSV pathway register.
- Decomposed `sub_A6B30` as a state-gated, ordered monitor/state orchestration pass. Confirmed its static inhibit gate, runtime qualification fields, child-call order, and concrete RAM effects for `sub_A5090`, `sub_9FE60`, and `sub_A04FE`; remaining children retain separate identities pending their own read/write contracts.
- Resolved the immediate `FFFF8E22` staging transfer and Z13 `sub_5FA70` readback; V16 corrects the writer attribution (the store is in the routine preceding `sub_644B2`) and resolves `[r3+0x784]` as `U16[FFFF28D4]`. Physical signal and units remain open.
- RECORD_ONLY. No ROM, LST, calibration, XML/XDF, axes, scalings, tooling or work-order lifecycle changed.


## Technical checkpoint — 2026-12-26: V23 Other donor-context register

Published `EVIDENCE/EL19A_V23_OTHER_DONOR_CONTEXT_REGISTER_2026-12-26.md` and its companion TSV. The register covers all 184 root objects currently categorized under `Other//` in the V23 XML. It records address-specific A2L/VQ40 XDF/M4R comparisons, donor-only hypotheses, target-side conflicts, rejected shape matches, confidence in donor correspondence and next discriminators. The seven evidence-gated VQ40 XDF bridge anchors remain outside Other; contextual non-anchor references at `0x10498`, `0x106EC` and `0x10A34` are separately qualified. No ROM, XML, XDF, table values, axes, scalings or category memberships changed.


## Cartography checkpoint — 2026-12-26: refined whole-ROM / application-zone taxonomy

- Added `EVIDENCE/EL19A_ROM_CARTOGRAPHY_V2_2026-12-26.md`, with machine-readable companion files `EL19A_ROM_CARTOGRAPHY_V2_REGIONS.tsv`, `EL19A_ROM_CARTOGRAPHY_V2_ZONES.tsv`, and `EL19A_ROM_CARTOGRAPHY_V2_2026-12-26.json`.
- Refined the existing 31 whole-image structural regions (R01–R31) and 22 main-application functional zones (Z01–Z22). The exact ranges, lengths and partition coverage are preserved; the V2 adds more specific subsystem roles, evidence anchors, confidence and boundary caveats.
- Main functional refinements distinguish scheduler/snapshot infrastructure; timer/capture and event scheduling; ADC/serial/diagnostic request services; DTC response; MAF/ETC feedback; ignition calculation; injector calculation/enrichment; per-channel fuel delta shaping; ETC/pedal/torque/QH0/TVO; DTC/P0101 monitoring; misfire event attribution; HCAN1 TX/RX; and OBD Mode 01/Mode $06 reporting.
- Data-region refinements distinguish the primary calibration bank (R12), secondary/mirror bank (R14), DTC descriptor pool/record array/index (R13/R15–R17), ECU identity/pointer directory (R18), Consult Mode $22 descriptors (R19), protocol/service data (R20–R22), Mode $06 descriptors (R23), and initialization/copy source block (R24).
- Confidence remains deliberately low for mixed Z13/Z17 and small/unclassified R04/R09/R20/R22/R31. The map explicitly keeps Mode $06 results separate from diagnostic service $06, monitor-side P0101 separate from normal MAF conversion, and Channel-7 BFR7B separate from any unproven IVT/VVT actuator claim.
- This is documentation-only / RECORD_ONLY: no ROM, LST, calibration values, XML/XDF, tools, workbook, Findings or work-order lifecycle changes. The original V1 partitions remain preserved as the exact structural source.

## Technical checkpoint — 2026-12-25: V23 provisional A2L family labels

- Applied five provisional KF7-312.3A[27] family labels in the curated V23 RomRaider XML and synchronized TunerPro XDF: `0x0DE5E → mTMKTW`, `0x0ED44 → mTMKN`, `0x0EBC8 → mTKUBAS`, `0x0EBD8 → mTKUBIC2`, and `0x0EBE8 → mTKUBN2`.
- The target-side reader/query and fuel-enrichment relationships support the family assignments; exact donor-symbol identity remains **[P] provisional**. Raw Z scaling is retained on all five tables.
- `0x0DE5E) now uses the target-backed AN27 ECT axis: raw query breakpoints 0,16,…,240 rendered as −40…+110°C in 10°C steps. Its data remains signed raw SBYTE.
- `0x0ED44) retains a raw sample-index axis; no donor RPM breakpoints/conversion were transferred. `0x0EBE8) also retains its raw query axis because `FFFF85A9)'s physical unit conversion is not imported.
- Explicit exclusions: `0x0ED4C) remains unnamed beyond its generic provisional curve label (do not assign `mTMKTP)); `0x10FEA) was already labelled `mTTPINT) and is unchanged; `0x0A552) and `0x0AF72) are unchanged.
- Evidence: `EVIDENCE/EL19A_V23_KF7_312_3A27_PROVISIONAL_LABEL_APPLICATION_2026-12-25.md`. Definition files updated: `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml` and matching `.xdf`. No ROM/LST/A2L or calibration payload changes; no WO lifecycle changes.

## Technical reconciliation — 2026-12-25: FFFF85CE callback-set review

- Reviewed all nine fixed callback entries dispatched by `sub_2088C` for direct `FFFF85C4` structure access and a writer to offset `+0x0A = FFFF85CE`. No new writer was found in those bounded callback-entry / directly-followed paths.
- This negative callback result does **not** mean the producer is unknown. Existing closed `CONTROL/WO65181.md` already resolves the direct writer: `loc_3470C` stores `U16[FFFF8596] >> 3` to `U16[FFFF85CE]` at PC `0x3472C`. The prior conversational statement that the producer remained unidentified is superseded.
- Reused target chain: `sub_257AC` derives `FFFF85E4` from the current/previous capture samples; `sub_34476` and `sub_21BE4` produce `FFFF8596` with the documented gate/sentinel behavior; `sub_346E0` turns `FFFF85CE` into capped UBYTE `FFFF85D1`, subsequently mirrored as the F3D6/F3DE query `FFFF85A9`.
- The hardware timer frequency, capture channel/pin and physical meaning of the 48 MHz constant remain unresolved in WO65181. This callback review does not reopen or revise the current V23 axis/display decisions, F3D6/F3DE table semantics, or endpoint boundary.
- Evidence note: `EVIDENCE/EL19A_FFFF85CE_CALLBACK_REVIEW_2026-12-25.md`. **Record-only:** no ROM/LST/A2L/XML/XDF/calibration/workbook/tool changes and no work-order lifecycle change.

## Technical checkpoint — 2026-12-25: OBD Mode $06 descriptor crosswalk

- Completed a broad decode of the target's Mode $06 descriptor family at `0x16750`: **43 records**, `0x20` stride, last row `0x16C90`. The earlier `0x16678` note remains intact; this checkpoint supersedes its then-open semantic inventory only for the `0x16750` subregion.
- Highest-confidence individual mapping: MIDs A2–A5 are per-cylinder misfire counters. TID `0B` is the EWMA over the last ten driving cycles; TID `0C` is the current-cycle count. The four RAM-source pairs are recorded in the new evidence note.
- Family-level crosswalks now group MID 01/02 (upstream A/F and downstream O2), 21 (catalyst), 39/3B/3C/3D (EVAP), 41/42 (sensor heaters), 81 (fuel system), and A1–A5 (misfire). Individual manufacturer-specific TIDs remain provisional where no exact Nissan target proof exists.
- MID 02 TIDs 07/08 are strong generic minimum/maximum sensor-voltage test matches. MID 81 TID 80 is traced to a percent result using UASID 2F; TID 81 remains an unresolved count-based companion.
- `0x0E9AC` is an active target threshold-curve lookup, but its misfire/knock role is not established; do not transfer the weak M4R `id_knks_thd_add` name to the target. CF48D misfire maps remain cross-architecture references only.
- Evidence: `EVIDENCE/EL19A_OBD_MODE06_CROSSWALK_AND_RESULT_SOURCE_MAP_2026-12-25.md`. **Record-only:** no ROM, disassembly, XML/XDF, scanner/tool, or work-order lifecycle changes.
- Next work, only if needed: producer-side sampling of the descriptor-indirected RAM fields and targeted resolution of the residual manufacturer-specific TIDs; do not repeat the inventory or launch a new scanner.


## Technical checkpoint — 2026-12-24: FFFF10BC producer boundary

- The 724-row indexed-store candidate pool is fully reconciled against effective offsets; all 724 resolve and none writes `FFFF10BC`. This supersedes the earlier provisional 109-unresolved figure.
- Fixed block-copy routes and reviewed ADC-DMA transport do not target the cell. The bounded callback parser `loc_1D64 → sub_1C5C` cannot target it because its accepted destination interval is `FFFF8500..FFFFBD00`; do not generalize that bound to other receive paths.
- A separate command-`0x34` path (`sub_2C574 → sub_2BD74 → sub_2BDA6`, documented in `CONTROL/WO90266.md`) assembles a caller-dependent 32-bit destination pointer and copies payload without a destination-range check. It is a **verified potential writer** to `FFFF10BC) if the message pointer resolves there and count is at least two bytes; no actual message/runtime write is established.
- The `0x80/0x08` conditional reinitialization path also zero-fills `[FFFF1000, FFFF3B86)`, which includes `FFFF10BC). This is a conditional bulk-clear effect, not proof of a normal runtime producer.
- Next bounded step: resolve the caller context supplying incoming `R4) for command `0x34`, then the source/transport of `FFFF8005..FFFF800A). Keep `FFFF10BC)'s physical domain and semantic identity unresolved.
- Evidence note: `EVIDENCE/EL19A_FFFF10BC_COMMAND_34_POTENTIAL_WRITER_CHECK_V1.md`. No WO lifecycle or calibration-definition changes.


## Current-state synchronization — 2026-12-22
- **Live Calibration & Staging:** Immutable baseline `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` (`374` roots / `384` axes, SHA-256 `82a279ca...`) and regenerated V23 staging `out/v23_staging/wo90358_v2/EL19A_SH7058_tunable_v23.preview.xml` (`378` roots / `385` axes, `281` refinement updates, `0` errors, SHA-256 `ee8aae9d...`). Unified NCFC index `out/ncfc/ncfc_unified_index_v1.json.gz` (`cdf2df760f9e3d5c`, SHA-256 `c742d642...`).
- **Live Work Pool (`646` root `CONTROL/WO*.md`):** `289` `CLOSED`, `24` `IN_PROGRESS` (`WO90351`, `WO90358`, etc.), `15` `OPEN` (`WO90373`–`WO90376`, etc.), `4` `BLOCKED` (`WO90247`, `WO90326`, `WO90327`, `WO90359`), `1` `CLAIMED` (`WO70130`), `313` legacy `NO_META`.
- **Toolkit & Workbench:** Web UI (`server.ts` + `src/`) updated to read `WO_META`, dynamic WO counts, V22+V23 definitions, and corrected ignition axis bindings (`Y = 0xE4BC`, `X = 0xE4AC`). Python suite: **705 tests (`OK`, `skipped=6`)**; `wo_registry.py validate` PASS. See `CONTROL/INTEGRATION_STATUS.md` and `CONTROL/PROJECT_KNOWLEDGE_PROCESS_REVIEW.md` for full recovery audit details.

## Additive investigation update — 2026-12-24

- Added [runtime data-block investigation: `0x16678`](EVIDENCE/EL19A_RUNTIME_DATA_BLOCK_16678_INVESTIGATION_2026-12-24.md). Current evidence establishes that the `0x16678` region is operational runtime data with multiple executable references, and documents separate indexed access patterns involving `0x16728`.
- The parser reconstruction is **not complete**: record stride, field widths/meanings, ID-to-record mapping, and the precise mapping of fields to the pointer-copy and RAM-bit-mask consumer paths remain unresolved. No semantic labels or XML entries were promoted.
- The separate `0x16D94–0x16DD4` 17-entry RAM-pointer array and mixed sequences at `0x16DD8` / `0x16F8C` are recorded independently; adjacency is not treated as proof of common structure.
- Record-only update: no ROM/XML changes, no work order created or lifecycle state changed, and no scanner/tool development.

**Historical snapshot:** 2026-11-16 (V55; superseded by V58 on 2026-11-21). See the current-state synchronization block below.  
**Repository:** private `ihatealladvertising/EL19A-`  
**Operational control:** current live assignment and lifecycle authority is each structured root-level `CONTROL/WO<ID>.md` record, interpreted under `CONTROL/WORKER_PROTOCOL.md`. The protected `CONTROL/active_work_orders.md` is a legacy FIFO snapshot, not a live authority. This project-state file contains historical snapshots; refresh `main` and the individual WOs before making current status claims. Former OneDrive Control Notebook is a historical archive and remains unchanged.
**Migration:** V55 XLSX is present on GitHub `main` at `WORKBOOK/EL19A_Master_Reverse_Engineering_Workbook_V55_WO64830_BFamilyClosure_2026-11-15.xlsx`; Git blob SHA `83a065db94c0945d352aac86f2d55353c547cebd`, upload commit `b9793eee8d09f25c8315175a1ce4af1bc01900f6` (2026-11-16T02:19:47Z). V54 is its predecessor; V53 remains retained with an `OLD_` prefix.

## Current programme directive — 2026-11-29

This strategic directive supersedes the 2026-11-26 tool-first/byproduct hierarchy while leaving the historical technical snapshots below intact.

- **Co-equal deliverables:** (1) a usable, progressively more tuneable EL19A / MR18DE MT RomRaider definition and (2) the reusable, deterministic, read-only SH705x ROM engineering toolkit.
- **Definition is reachable now:** it must advance from existing validated ROM evidence, Findings/Reconciliations, catalogues, XML baselines, scanner/workbench capabilities, donor indexes and bounded manual analysis. It must not wait for the generic toolkit to be fully implemented.
- **Structural inclusion vs semantic proof:** target-backed address, storage, byte order, exact extent and geometry can justify an honestly labelled raw/provisional entry. Unknown physical axes/conversions use raw scaling and explicit sample-index/raw-query axes; no invented RPM/load/temperature labels or donor semantics.
- **Practical tuneability:** requires defensible operating-region/cell selection and a measurable relationship to an observable response, established by target-side query evidence or repeatable empirical correlation. Complete knowledge of the entire ECU strategy or MBT calculation is not a universal prerequisite.
- **Selective investigation:** prioritize axis/scalar/reader/consumer tracing when it unlocks a high-value object, resolves a release blocker or establishes a practical tuning relationship. Full physical-axis completion for every object is not a prerequisite for a useful definition.
- **Scope discipline:** preserve current WO ownership and lifecycle; do not use historical FIFO snapshots as assignments. Keep explicitly deferred future-version families (including 1D tables, DTC/CID and immobilizer isolation) outside the current release unless the user changes scope. The tool and definition tracks support each other but neither blocks the other.

### 2026-12-05 Finite-Space & SH7058-Consensus Override (`CONTROL/DEFINITION_PROGRESS_POLICY.md` §9 & §9.5)

- **End the `Raw_*`-only / `target_verified_count=0` stalemate:** Preserve `EL19A_release1_conservative_v10..v17.xml` and `EL19A_best_guess_provisional_full_definition.xml` as immutable historical baselines, and promote **same-architecture SH7058 consensus** (`23710-EE310`, `23710-8W83B`, `23710-EL13A`, `CF48D`, V6/Juke A2Ls, `STAGE3_EL19A_UNIFIED_LEADS`) under `[SH7058-CONSENSUS]` / `[P]` rather than stripping tunable names, `COMPU_METHOD` scalings, and axes back to raw bytes.
- **2026-12-06/09 Two-Tier `dec5-shift` Execution (`v7.xml` → `v19.xml`):** Keep **Tier A** (`WO90146`–`WO90219`, local-agent per-surface `RECORD_ONLY` traces across the `86` dynamic raw surfaces) running continuously, while **Tier B** (`WO90220`–`WO90234`, `v8`–`v19`) maintains the working `dec5-shift` RomRaider definition (`CALIBRATIONS/EL19A_SH7058_tunable_v19.xml` + `v19_reader_source.json`: `356` tables, `365` axes [`275` raw including `117` `[CONST]`, `90` physical], `xml-audit` `errors=0, swapped=0, unresolved=0, duplicate_axis_name=0, valid=True`) separately from strict target-proof `EL19A_release1_conservative_v17.xml`.
- **2026-12-07/09 Closeout, Action A–C & V16–V19 Axis Completion (`V13`–`V19`, `WO90094`, `WO90228`, `WO90232`–`WO90234`):** Normalized `WO90199` (`COMPLETE` → `CLOSED`) and synced `WO90146`/`WO90148`/`WO90149` to `CLOSED`; closed `WO90094` by resolving `GBR = 0xFFFF33DC`; `WO90228` Checkpoint V14 closed the **Hard Rev Limiter** (`0x095D6`/`0x095DE` → `sub_28794 DCNT8A..D`); V15 reconciled all 12 swapped 3D maps and promoted 33 axes; V16 promoted `0x0F0B2` (`25 RPM/LSB`, V22 lower-side polarity); V17 refined `0x0A452` Y (`NTC_Temperature_C_RawMinus50`); V18 (`EVIDENCE/EL19A_V18_ACTION_A_TO_C_AND_AXIS_CONSOLIDATION_V1.md`) closed Action C `sub_3470C` RPM lineage (`U8[FFFF85A8]=12.5 RPM/LSB`, `U8[FFFF85A9]=25 RPM/LSB`, `U8[FFFF85A4]=50 RPM/LSB` at `0x34798`), Action A PID `0x10`/`0x04` MAF/load formulas, Action B spark/timer sink paths, and `+22` physical axes; and V19 (`EVIDENCE/EL19A_V19_RPM_AXIS_BATCH_V1.md`) adds `+12` target-verified RPM axes (`0x0A652`/`0x0AC12`/`0x0AB62`/`0x0AB72`/`0x0F4C2` `x50`, `0x0F3D6`/`0x0F3DE` `x25` reconciling `WO65181`, and static RPM grids on `0x0E840`/`0x0E4CC`/`0x0E974`/`0x0F082`/`0x108B4`), leaving `158` active (non-`[CONST]`) raw axes remaining.
- **Propagate `sub_20DCE` snapshot bank mirrors:** Model `0x021F3C` (`FFFF8534->84D4`, 96B) and `0x021FFC` (`FFFF85C4->859C`, 40B; `FFFF84A4->849A`) plus reader shift multipliers (`×1`, `×4`, `×16`) in tooling and XMLs to unlock RPM, Load, and Temp axes in batch.
- **Ban cross-arch M4R shape collisions, eliminate non-tunable noise & halt off-goal protocol deep dives:** Prohibit M4R Pearson shape-only transfers (`id_knks_thd_add`), quarantine `[CONST/FLAT]` tables (`109` in `v7`), diff `EL19A` (MT) vs `8W83B` (AT) / `EL13A` (CVT), prioritize sink-first Fuel/Ignition/VTC/ETC closeouts ahead of internal 1-bit flags or documented dead ends (`EVIDENCE/outside_investigation_blocker_hints.md`), and forbid starting `WO90092`-style cold-start reset/ATU-interrupt/SCI-protocol deep dives unless a tuning map's axis is directly blocked by them.

## EL19A Axis Completion — current dedicated workstream (2026-11-29)

The user has directed a dedicated Axis Completion workstream, independent of generic SH705x tool development. The governing plan is `CONTROL/EL19A_AXIS_COMPLETION_PLAN.md`. Coordinator-owned WOs are registered outside Worker 1/2/3 lanes:
- WO70078 READY — all target map X/Y axes, exact target-ROM payloads, orientations and sharing.
- WO70079 WAITING ON WO70078 — unresolved map reader/query domains and target-supported physical conversions.
- WO70080 WAITING ON WO70079 — exact deferred 185 one-axis curve roster and structural/axis reconciliation.
- WO70081 WAITING ON WO70080 — reader/query and supported physical-domain completion for those 185 curves.

Two Library copies of `VERSA f501.bin` were read and compared on 2026-11-29. Both are 1,048,576 bytes, byte-identical, MD5 `46991697c502052752a2cabcb84c9e27`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`. This enables fresh axis-payload verification. The four WOs are independent of SH705x implementation and leave every worker FIFO unchanged. Donor Nissan definitions are targeted cross-checks only; unresolved physical axes remain raw rather than guessed.

## Historical synchronization snapshot — 2026-11-22 (not live lifecycle authority)

This section supersedes the older V55 operational-status statements below. The historical V55 checkpoint is retained; it is not the current workbook or lifecycle state.

- **Authority at that historical snapshot:** `CONTROL/active_work_orders.md` was then treated as the operational register; that model has since been superseded by the flat-pool protocol and per-WO lifecycle metadata.
- **Current Master Workbook:** `WORKBOOK/EL19A_Master_Reverse_Engineering_Workbook_V58_WO65114_ThinReferenceCloseout_2026-11-21.xlsx`; 1,355,957 bytes; 149 sheets; Git blob SHA `58f0599c45fc7ee032d55110d186d7a846a02234`.
- **Lifecycle snapshot at that time:** WO65151 was ACTIVE — CLAIMED; 27 work orders were reserved/unclaimed; no open pull requests were reported. These counts and statuses are historical only; consult current per-WO metadata, not this snapshot.
- **Latest technical integration:** WO65180, WO65181 and WO65182 are CLOSED — BOUNDED COMPLETE, merged through PRs #40, #41 and #42 respectively.
  - WO65180: both `0x0B756/0x0B7D6` query producers and first accumulator consumers are resolved; physical units remain unresolved.
  - WO65181: F3D6/F3DE shared query lineage resolves to `min(UWORD[FFFF8596] >> 7, 255)`; first downstream 32-point UWORD calculation paths are identified; timer timebase/physical units and actuator endpoint remain unresolved.
  - WO65182: ADC2 channel arguments `0x1B/0x1F` resolve to MCU inputs AN27/AN31; actual board AVref and physical coolant/IAT channel assignments remain unresolved. The nominal-5-V scale comparison is corrected: 19.53125 mV per staged `>>2` count and 156.25 mV per 8-count step; exact 160 mV requires AVref 5.12 V, not established on the ECU.
- **New reservations:** WO65183–WO65185 cover the QDSPT threshold/mode gate, the 0x0A342/0x0A382 query-selector/output path, and the separate 52.34% screenshot scalar feasibility frontier. WO65186–WO65188 cover the F3D6 dynamic clamp bounds, the shared F3D6/F3DE table-path gate FFFF99E7.bit3, and the selected difference-event 0x4E handler continuation. All six were RESERVED — NOT STARTED and unclaimed at that historical snapshot. The other reservations listed at that time are preserved in the archived register history. No technical results are claimed for those specifications.

- **Artifact boundary:** these integrations changed only the assigned CONTROL reports and coordinator evidence notes. No new workbook, XML/A2L, ROM/LST, calibration catalogue, indexes, scripts or tools were edited.
- The old OneDrive Control Notebook remains historical only. Do not use this document's legacy snapshots to infer live WO lifecycle; reread the live register.

## Target identity
- 2008 Nissan Versa / Sentra C11X, manual transmission
- ROM: `VERSA f501.bin`, 1 MiB
- MD5: `46991697c502052752a2cabcb84c9e27`
- SHA256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
- CPU: Renesas SH7058 / SH705822N, SH-2 big-endian
- FID: `8CMCKRN5`
- IDA ROM base: `0x00000000`

## Engineering archive
**Historical workbook snapshot:** V55 — [`EL19A_Master_Reverse_Engineering_Workbook_V55_WO64830_BFamilyClosure_2026-11-15.xlsx`](WORKBOOK/EL19A_Master_Reverse_Engineering_Workbook_V55_WO64830_BFamilyClosure_2026-11-15.xlsx). Git blob SHA `83a065db94c0945d352aac86f2d55353c547cebd`; upload commit `b9793eee8d09f25c8315175a1ce4af1bc01900f6`. V54 is predecessor.

**V55 identity:** 1,357,719 bytes; local MD5 `960e88a4cb4bd3372e038db507b1ab61`; local SHA-256 `8fba20dfde97ce0f1daa71905e9ca8333c847b79a3d1f67706f25310f7d69887`. GitHub binary presence/commit is confirmed; raw XLSX byte read-back/hash recomputation was not available in the connector.
- Previous OneDrive source item: `F6DEFBD470240AE6!s67636be33e09417eabca44b75955d417` (raw V54 source previously read-back verified).
- GitHub blob SHA: `20a304effc7656596e1bd19c65b623140ec511d2` (matches the previously verified V54 bytes exactly).
- Size: 1350922 bytes; 144 sheets
- MD5: `49491a933e31f11bce0b859d8b4c376e`
- SHA-256: `b566fe7f19066caa16928788da83442d1d217e296454dbc6d59808f97897c244`
- Exact raw read-back was materialized and compared byte-for-byte with the final local export: MATCH.
- Additive successor from V53; V53 predecessor remains unchanged.
- V54 adds five sheets: WO64827 E974 Gate Trace; WO64828 E974 Input Audit; WO64829 E974 Feedback Trace; E974 Integrated Checkpoint; V54 Checkpoint. It also updates Session Control, WO Continuity Ledger, Batch Checkpoint Manifest and Project Index.
- V54 integrates WO64827–WO64829 technical closeouts; WO64825 remains PARTIAL. No XML edits, calibration promotions, or donor scale transfers.
- V54 XLSX remains in GitHub as the predecessor. V55 is the current master; V53 is retained as `WORKBOOK/OLD_EL19A_Master_Reverse_Engineering_Workbook_V53_WO64817CP16_PAIR01_2026-11-15.xlsx`.
- V55 additive checkpoint adds WO64830 closure and Timer-11 pin-mux supplement; it is committed and is the current GitHub master. Summary: `WORKBOOK/V55_WO64830_INTEGRATION_SUMMARY_2026-11-15.md`.

## Operational state — GitHub control authority
1. V53 checkpoint and its exact Control Notebook reciprocal save remain a historical snapshot: WO64817 PARTIAL/PAUSED at CP16; WO64819 ACTIVE (PAIR-01); WO64820/WO64821 QUEUED; WO64816/WO64818 PARTIAL/PAUSED; WO64795 proposed/not issued.
2. Later Library Notebook paste (2026-11-15 17:55) recorded WO64822 ACTIVE and WO64819 paused at CP18; this was a separate snapshot and must not be silently merged.
3. GitHub control records now record WO64827, WO64828, WO64829 and WO64830 as TECHNICAL SCOPE COMPLETE. V54 incorporates WO64827–WO64829; local V55 adds WO64830. WO64825 remains PARTIAL.
4. Historical control decision (2026-11-15): the user designated GitHub `CONTROL/active_work_orders.md` as the operational authority at that time, and the file was updated/read back. That FIFO model was later superseded by the flat-pool protocol and per-WO metadata; the retained file is now legacy compatibility material. The former OneDrive Control Notebook remains historical only.
5. WO64829's remaining callback conversion/gating work is a concrete next lead only, **not issued as a new WO**.

The GitHub register now records WO64832–WO64838 as technical scopes complete; no active work order remains. WO64835/64836 confirmed F062/E0CE's exact mTRPAMB/mLPAMB fingerprint but rejected live pressure semantics because HCAN1 MB12 is initialized inactive (MBC=111) and the query resolves to zero. WO64837 confirmed the exact F39E/E124 mTTVBHOS/mLVBHOS fingerprint, with target squared-difference query and internal correction output; physical meaning/units remain provisional. WO64838 confirmed exact F426/mTTXNEL raw payload, but FFFF84B8 source/temperature axis remains unproven and both known consumers are internal status/qualification paths. WO64839 confirmed E424 exact 16/16 mTA5N raw fingerprint; target uses the value in a four-UBYTE normalized product feeding FFFF12B0/FFFF1D1A, but no RPM mapping is proven. WO64840 confirmed F2B2 exact 16/16 mTTNKAS raw fingerprint; historical WO64840 stated its query byte FFFF85A8 shared `>>7` with FFFF85A9, which is superseded by Action C (`EVIDENCE/EL19A_V18_ACTION_A_TO_C_AND_AXIS_CONSOLIDATION_V1.md`): `sub_34680@0x346CA` computes `U8[FFFF85D0] -> U8[FFFF85A8] = min(U16[FFFF8596]>>6, 255) = 12.5 RPM/LSB` whereas `sub_346E0@0x346F8` computes `U8[FFFF85D1] -> U8[FFFF85A9] = min(U16[FFFF8596]>>7, 255) = 25 RPM/LSB`; target `/64` product contributes to accumulated internal UWORD FFFF12F0. RPM/post-start semantics remain unproven. WO64825 remains PARTIAL; deferred legacy entries WO64275/64276/64435 are not silently resumed. Older V53 and Library snapshots remain preserved as historical records, not current lifecycle state.

## Technical authority and evidence
- V55 workbook is the current authoritative engineering archive; V54 and V53 are retained as historical predecessors. No active work order. The user-authorized three-WO batch WO64847–WO64849 is complete. A0E2 contributes to FFFF1D3B and downstream internal correction paths; physical ignition endpoint and screenshot 52.34% scalar remain unproven. WO64842 is closed with HOS semantics/units unresolved.
- Candidate inventory: V7 / 122 unique `storageaddress` placements; screenshot-scope broader inventory is 175 (122 + 53). The full 175 membership is not freshly audited.
- See V55 sheets (plus unchanged V54 predecessor sheets): `Session Control`, `WO Continuity Ledger`, `Batch Checkpoint Manifest`, `V54 Checkpoint`, `Theory Handoff 2026-11-15`, `Project2 1D Crosswalk`, `EL19A 1D Lookup Candidates`, `P2 Candidate Register`, `P2 Handoff Log`, `Candidate Evidence Ledger`.
- All semantic candidate names remain provisional unless target reader, lookup mechanics and downstream use establish them. Do not transfer donor scaling/units.

## Operating constraints
- Minimum chat, tool calls and analysis overhead.
- Prefer local PowerShell/Python for bulk extraction; assistant interprets/adjudicates.
- Preserve original ROMs, LSTs, XMLs, scripts, workbooks and predecessor versions unchanged.
- No XML or workbook edits unless specifically requested.
- Do not upload, overwrite, move, delete, or regenerate project files without explicit authorization.
- Historical lifecycle note: lifecycle states remain distinct; never claim ledger/workbook/read-back integration without actual evidence. The former `active_work_orders.md` authority statement in this snapshot is superseded; use current individual WO metadata and `CONTROL/WORKER_PROTOCOL.md`.
- Do not resume cancelled WO64819 CP18 unless explicitly requested; the latest chat-level WO64824 context is separate.

## Migration boundary
Historical V55 checkpoint: GitHub contains the V55 Master Workbook binary and text control records / CSV supplement. V54 and V53 are retained as historical predecessors. V55 presence and Git blob/commit identity were verified; its local content hashes are recorded in the integration summary. The former OneDrive Control Notebook is superseded and intentionally unchanged. The old `active_work_orders.md` authority statement in this checkpoint is historical and no longer governs live work.


## 2026-12-23 throttle / fuel-cut / VVT investigation sync

- Added `EVIDENCE/EL19A_THROTTLE_FUELCUT_VVT_INVESTIGATION_2026-12-23.md` as an additive RECORD_ONLY synthesis of the current bounded candidate-pool work. It distinguishes verified target mechanics from semantic hypotheses and donor-only names/conversions.
- Curated V23's existing fuel-cut scalar pair at `0x868D/0x868E` now uses the exact selected titles `mEXNFC` / `mEXNRC`; 50 RPM/count remains provisional.
- `0x0F3D6/0x0F3DE` remain RPM-indexed throttle-opening upper-limit schedules, not actuator motor-rate limits. `0x0EE08/0x0EE28` remain raw; D/N idle/basic-air-quantity references are leading hypotheses, with L/min scaling unpromoted. QH0/TVO vector families remain structurally corroborated with target scaling caveats. `0x0EEDE` remains a VVT-context lead, not a confirmed cam table.
- No new WO was created, no scanner/tool development was started, and no other V23 semantic promotions were made.


## 2026-12-23 MAF transfer / K multiplier priority sync

- Added `EVIDENCE/EL19A_MAF_AND_K_MULTIPLIER_RECONNAISSANCE_2026-12-23.md` as a RECORD_ONLY research checkpoint. No V23 XML promotion and no existing WO lifecycle changes.
- Donor `19BE2A.xdf` provides distinct SH7058 examples: a 64×1 UWORD MAF voltage-to-g/s curve at donor `0xFD42), a global airflow-to-load K scalar at donor `0x9382` plus a secondary factor at `0x8A73`, and a separate 16×16 main fuel-compensation map at donor `0xA2D1`. These are donor patterns only, not transferred to EL19A.
- EL19A `0x0FEE0` remains excluded from the MAF-transfer slot because current target ETC evidence places it in the throttle target/feedback path. The target PID 0x10 reported-MAF software path exists, but the physical input identity and sensor-to-g/s transfer are not closed; the `FFFF17B6` acquisition artifacts also need reconciliation.
- EL19A `0x0A552` is retained as the strongest main fuel-compensation-map candidate (16×16 UBYTE, neutral raw 128, result contributes to FFFF8496/FFFF8494 and the fuel calculation). It is not yet the global airflow-to-load K scalar. `FFFF134E` remains a distinct injector-timer coefficient candidate with unresolved units/role; `0x883A/mKAPPA` is rejected as a fuel-K interpretation.
- Priority is to resolve FFFF17B6 acquisition/pin identity, trace airflow into normal load calculation, and locate K by target arithmetic role; no broad scanner-development task is introduced.


## 2026-12-23 TP initial-value / fuel-correction reconciliation

- Added `EVIDENCE/EL19A_TP_INITIAL_VALUE_FUEL_CORRECTION_RECONCILIATION_2026-12-23.md` as an additive RECORD_ONLY checkpoint under WO90273. The target formula is now resolved from the pinned LST: `0x10FEA` ECT-indexed UWORD result multiplied by the UBYTE result of `0x0A552`, then fixed-point extracted into `FFFF84AC) and four-times/clamped into `FFFF8496`. A552 raw 128 is neutral.
- M4R A2L provides a strong `mTTPINT` comparison: “TP initial value table”, eight ECT knots -40..+100°C, function described as “Pulse width equivalent to cylinder air quantity / TP”, COMP_0052 = 1/2048 ms. The target curve/reader/use strongly supports a TP / pulse-width-equivalent cylinder-air interpretation; exact EL19A timer-time scale remains provisional pending target timer clock/prescaler closure.
- `FFFF8496→FFFF8494` feeds `sub_5425C`; that routine combines the TP-like word with distinct `FFFF1C9A` and dynamic `FFFF1471) operands, writes the channel base to `FFFF1D66+2*ch`, then writes a signed reference delta to `FFFF119C+2*ch`. The latter is consumed by the timer builder, not itself the base TP or final pulsewidth.
- Do not call `FFFF1C9A` proven “PID 0x44 lambda”; its physical identity/scale remain unresolved. `0x0A552` is now target-confirmed as a multiplicative TP correction surface, not BFS/global K. MAF transfer and global airflow-to-load K remain NOT LOCATED. No XML, A2L, ROM, LST, V22/V23 or lifecycle status changed.


## 2026-12-23 technical checkpoint — channel-8 timer and TP-state query

See EVIDENCE/EL19A_ATUII_CHANNEL8_CLOCK_AND_TP_STATE_INPUT_RECONCILIATION_2026-12-23.md. Target startup writes PSCR1=0x01 and TCR8=0x55, making the channel-8A–H clock Pφ/64 = EXTAL/32. sub_28794 scales its accepted FFFF1276 input by 0x0320 and >>8, adding floor(value×25/8) counts to the DCNT bank; conditional time contribution is 100/EXTAL seconds per input unit. Actual board EXTAL and final physical injector-on-time remain unverified. FFFF857A is generated from FFFF1860, FFFF855A, FFFF10BC, and 0x10AA4/0x10A84; selector-4 ADC0 sample is separately stored at FFFF17B6, with no target-proven edge into the TP-state inputs. MAF-to-TP remains OPEN / NOT PROVEN. WO90273 remains IN_PROGRESS; no calibration XML or lifecycle change.


## 2026-12-23 follow-up — TP query feedback-state source

The new section 7 in EVIDENCE/EL19A_ATUII_CHANNEL8_CLOCK_AND_TP_STATE_INPUT_RECONCILIATION_2026-12-23.md reconciles `FFFF993E`: `loc_372CA` computes it from `FFFF99AE×4) through the `0x0F712/0x10F8A` transfer, subtracts `FFFFB48C), clamps nonnegative and writes `FFFF993C/FFFF993E`. `sub_3720E` can subsequently select this derived state into `FFFF1860` instead of ROM `0x9362`. `FFFF855A` remains RPM-seeded and normalized; `FFFF10BC) and the source/domain of `FFFF99AE) remain unresolved. This strengthens the interpretation of `FFFF857A` as a shaped internal transfer/feedback state, not a raw MAF coordinate. The selector-4 ADC path remains separate unless a future upstream edge is proven. MAF-to-TP remains OPEN / NOT PROVEN; WO90273 remains IN_PROGRESS.


## 2026-12-23 follow-up — unresolved TP-state input writer audit

See section 8 of EVIDENCE/EL19A_ATUII_CHANNEL8_CLOCK_AND_TP_STATE_INPUT_RECONCILIATION_2026-12-23.md. In the pinned target LST, FFFF99AE has one effective executable use (word read at 0x37378) and no direct store to FFFF9916+0x98 was identified. FFFF10BC has three direct code references (0x6891C, 0x68D18, 0x76782), all reads at GBR=FFFF1054. Other same-displacement and +0x98 writes resolve to different effective bases. The sub_2245C call involving FFFF9916 copies out to FFFF9860, not into FFFF99AE; identified block-copy and ADC DMAC2 routes do not target either word. No selector-4 ADC sample FFFF17B6 edge to either input is demonstrated. Keep physical domains and MAF-to-TP relationship OPEN / NOT PROVEN; this is bounded static/copy evidence, not a global exclusion of indirect writers. WO90273 remains IN_PROGRESS; no calibration XML or lifecycle change.


## 2026-12-23 follow-up — TP-state input xref correction (report V2)

The V2 update to `EVIDENCE/EL19A_ATUII_CHANNEL8_CLOCK_AND_TP_STATE_INPUT_RECONCILIATION_2026-12-23.md` supersedes the preceding bounded-writer-audit summary; the earlier one-reader / three-reader counts were incomplete.

- `FFFF99AE` has two confirmed target-side UWORD readers: `0x37378` in the `0x0F712/0x10F8A` TP transfer query, and `0xBE1E6` in `sub_BE1B8`. The second path computes `abs(0x37 - FFFF99AE)` and compares it with `0x0A` before selecting a separate state-update path. This adds a numeric condition, not a physical-unit identity.
- All 35 indexed STORE forms catalogued with base `FFFF9916` in the WO65118 unresolved index were checked against the pinned LST; none writes offset `+0x98` / `FFFF99AE`. No resolved/static store to that cell is identified in this bounded census.
- `FFFF10BC` has four confirmed UWORD reads: `0x37272`, `0x6891C`, `0x68D18`, and `0x76782`. PC `0x37272` is in `sub_3723C`, which uses the word in the normal `FFFF857A) TP-state path.
- No writer to `FFFF1054+0x68` is identified. The unresolved index still contains 724 indexed STORE forms with base `FFFF1054` and unproven indices; therefore the producer gap remains open rather than globally excluded.
- MAF-to-TP remains OPEN / NOT PROVEN. No V23/XML promotion, new WO, or WO lifecycle transition. `WO90273` remains IN_PROGRESS; integration gate remains UNLOCKED.


## 2026-12-23 follow-up — TP-state indexed-store narrowing (report V3)

V3 of EVIDENCE/EL19A_ATUII_CHANNEL8_CLOCK_AND_TP_STATE_INPUT_RECONCILIATION_2026-12-23.md adds a bounded straight-line effective-index pass over the FFFF1054-based indexed stores.

- Of 724 indexed STORE forms with base FFFF1054 in the WO65118 unresolved index, 615 now have locally resolved effective r0 offsets; none resolves to +0x68. These span 403 distinct offsets.
- Five apparent #0x68 stores (0x4A8E4, 0x4B2A4, 0x4B2E6, 0x4D1BA, 0x4D2E4) shift the offset left twice first, so each writes at +0x1A0, not +0x68.
- 109 indexed stores remain with unresolved effective indices. No absence-of-writer claim is made for FFFF10BC; its producer remains open.
- FFFF99AE retains two confirmed readers and no resolved writer from the 35 FFFF9916-based indexed-store forms. FFFF10BC retains four confirmed word readers, including 0x37272 in the TP-state builder.
- No MAF-to-TP edge is proven. No XML promotion, new WO, or WO lifecycle transition. WO90273 remains IN_PROGRESS; integration gate remains UNLOCKED.


## 2026-12-23 follow-up — corrected FFFF1054 indexed-store census (report V4)

V4 of EVIDENCE/EL19A_ATUII_CHANNEL8_CLOCK_AND_TP_STATE_INPUT_RECONCILIATION_2026-12-23.md supersedes the incorrect 615/724 and 109-remaining figures in V3. The correct denominator reconciliation is 527 of the 615 whole-listing straight-line hits overlapping the exact WO65118 724-row unresolved-index candidate pool, leaving 197 residual rows. All 197 have now been resolved: 194 by straight-line r0 provenance and three by branch/delay-slot reconstruction. Across all 724 candidates, no effective offset is +0x68 and none writes FFFF10BC.

- PC 0x4A47E: offset 0x22A -> FFFF127E.
- PC 0x5713C: offset 0x3EF -> FFFF1443.
- PC 0x665B2: offset 0x317 -> FFFF136B.
- PC 0x9EEE8: offset 0x5D4 -> FFFF1628.

The result closes the precise indexed STORE pool using base FFFF1054; it does not exclude generic pointer-copy/parser ingress or external/runtime writes. FFFF10BC has four confirmed UWORD readers (0x37272, 0x6891C, 0x68D18, 0x76782). FFFF99AE has two (0x37378, 0xBE1E6); no static writer is identified in the bounded candidate audit. No selector-4 FFFF17B6 edge into either field is proven; MAF-to-TP remains OPEN / NOT PROVEN. No XML promotion, new WO, or lifecycle transition. WO90273 remains IN_PROGRESS; integration gate remains UNLOCKED.


## 2026-12-23 follow-up — APC PULS selector and Timer11 sequence

Added `EVIDENCE/EL19A_APC_PULS_SELECTOR_TIMER11_SEQUENCE_TRACE_2026-12-23.md` as a bounded RECORD_ONLY reconciliation. It separates the bounded `FFFF1146` selector index, the multiply-written `FFFF1154` Timer11 source byte, the conditional `FFFF133A` mirror, and the `FFFF1151` one-hot PULS mask. The trace records the two `INT_ATU11_IMI11A` remapping modes selected by `FFFF8684.bit7`, the direct/mirror source gate `FFFF8680.bit7`, Timer11B's `1→4→8→2→1` transition check and mismatch flag, and the `FFFF8695.bit7` Timer5 A/B pending-mask split. Qualified Timer5 handlers schedule Timer11 GR11A/GR11B at the observed `TCNT11+2` offset and update APC output-control state after PDDR pin-state qualification.

This is an additive evidence note only: no new work order was created, WO65106/WO90278/WO90320 were not rewritten or reopened, and no XML, ROM, LST, A2L, workbook, or tool changed. Chronological first-writer order, runtime predicates for the `FFFF8684.bit7` latch, cylinder-to-PULS assignment, external wiring, physical time units, and exact APC byte/edge attribution remain unresolved.


## 2026-12-23 MAF diagnostic / 0x0FEE0 query and PID-10 reconciliation

The ADC4 acquisition and diagnostic path are now tied together on the pinned EL19A target:

- `loc_252A0` calls `sub_2AA64(4)`, selecting ADC0 ADDR4 at `FFFFF808`; three SHLR2 operations normalize the sample by >>6 and store U16 `FFFF17B6` at `0x252B4).
- `loc_37E18` stages the word at `FFFF848E). The 10-byte `sub_20DCE` copy runs from `FFFF848A` to `FFFF8480`, mapping `FFFF848E` to `FFFF8484`.
- P0102 monitor arms `sub_76448` and `sub_7652C), and P0103 monitor `sub_7631A`, all test U16 `FFFF8484` on opposing low/high sides using ROM UWORD thresholds `0x914E`, `0x9150), `0x9146). Numeric thresholds remain unclaimed; additional enable/status/debounce gates remain part of the monitors. P0101's `sub_76736` path is separate.
- `sub_22E98(0x0FEE0)` receives q=`U16[FFFF184C]<<4`, uses element index `floor(FFFF184C/16)`, and saturates at q>=`0x3F00`; effective input knots are `0,16,…,1008`. Extent is 64×1 UWORD_BE, `0x0FEE0–0x0FF5F`.
- The active PID-10 writer has A=`FFFF1840), D=`FFFF1CD4), X=`FFFF1822); for target `ROM[0x8B60]=1), it computes `floor((A+D+X)/2)`, conditionally increments by one on the equality/greater-than case, UWORD-saturates and subtracts the zero floor at `0x96A0). The result is written to `FFFF84A8); the serializer multiplies by the byte read at `0x8438` (0x5C). Units of D, X and the internal ordinate remain unresolved.

This strengthens the software identity of ADC4 as the MAF-circuit diagnostic input. The physical connector/board bridge ECM F11-45 → PCB net → MCU AN4 remains unverified; the 2007 MR18DE service manual's F11-45 MAF label is supporting platform documentation, not target board continuity proof. The ETC comparison against FFFF1820 remains a software consumer only; FFFF1820 physical identity is not established. Do not promote a voltage axis or direct g/s scale for 0x0FEE0 and do not infer a join to FFFF8494/FFFF1024 normal fueling.

Findings: FND-000086 / REC-000091 updated additively; endpoint path TSV corrected. No XML, ROM, LST, A2L, V22/V23, calibration inventory or work-order lifecycle change. WO90273 remains IN_PROGRESS; integration gate remains UNLOCKED.

## 2026-12-23 EL19A MAF donor-curve comparison update

- `0x0FEE0` now has a strong donor-side MAF comparison: V6 and Juke A2Ls both declare `mQTBL` as a 64-point UWORD intake-air-quantity conversion curve with a fixed 0.00–5.04 V axis at 0.08 V spacing. Juke A2L↔S19 mapping is verified; V6 A2L↔HEX pairing remains unverified.
- The Juke 1TV1B cross-index records Pearson `r=0.999932` for Juke `mQTBL` versus EL19A `0x0FEE0`; this is a documented shape correlation, not exact payload identity, and its raw pair calculation is not present in that artifact.
- Combined with the target ADC4/P0102/P0103 trace and 64-entry lookup, `0x0FEE0` is the strongest current MAF-related conversion/conditioning candidate. The target voltage axis/AVref, direct g/s units, F11-45→AN4 board bridge, complete source precedence and normal-fuel join remain unresolved. No V23 XML promotion or donor scale transfer.



## 2026-12-24 — DTC navigation layer / MAF consumer census

Added `EVIDENCE/EL19A_DTC_NAVIGATION_LAYER_MAF_CONSUMER_CENSUS_2026-12-24.md` and indexed it in `EVIDENCE/README.md`. This is a RECORD_ONLY synthesis; no new work order was created, no existing WO lifecycle changed, and no ROM/LST/A2L/XML/calibration/tool was modified.

- Reframed DTC work as a navigation layer: distinguish diagnostic signal use, normal operational use, and fault-response effects rather than treating a monitor reference as proof of control authority.
- Reconciled ADC4 selector 4 → ADC0 ADDR4 / `FFFFF808` → >>6 → `FFFF17B6` → `FFFF848E` → snapshot `FFFF8484`; P0102 slots 133 and P0103 slot 134 consume that copied sample through their low/high diagnostic monitor paths.
- Preserved the physical-source boundary: ADC4 is strongly supported as the ECU's MAF-circuit diagnostic input, but the target ECU connector F11-45 → PCB net → MCU AN4 bridge is unverified. The 0x0FEE0 64-point table remains a conditional MAF-source control-conversion candidate, not a proven voltage-to-g/s transfer.
- Distinguished the 0x0FEE0 operational ETC path (`FFFF1840` → filtered `FFFF1810` compared with `FFFF1820`) and PID 0x10 reporting (`FFFF84A8`, serializer factor `0x5C`) from the separate P0101 monitor.
- P0101 slot 132 / `sub_76736` uses `FFFF9888`, `FFFF84FA`, `FFFF10BC`, and `0x10A84/0x10AA4` plus the `0x0F712/0x10F8A` branch; it does not directly read ADC4, `FFFF84A8`, or `0x0FEE0`.
- Identified a shared normal-control counterpart `sub_3723C`: same helper, `0x10A84/0x10AA4` pair and `FFFF10BC`, but different query construction and outputs `FFFF857A` / `FFFF8548`. This is a strong next navigation lead, not proof of MAF physical semantics or a fuel/ignition join.
- No proven ADC4/`0x0FEE0` edge into normal-fuel inputs `FFFF8494` / `FFFF1024`; global airflow-to-load K remains NOT LOCATED. `0x0A552` retains its TP-like multiplicative correction interpretation.

Next bounded work: trace ETC feedback/command consumers around `FFFF1820`, `FFFF1838`, `FFFF8548`, `FFFF857A`; then ETC/pedal plausibility and fault-dependent throttle authority. Keep physical sensor identities, units, fallback behavior and actuator endpoints open until target code or hardware evidence establishes them. WO90273 remains IN_PROGRESS.


## 2026-12-24 follow-up — OBD Mode $06 result records

The `0x16750` record family inside the larger `0x16678` region is now identified with high confidence as the OBD Mode $06 monitor/test-result definition table: dispatch selector `0x46` reaches `loc_BAE96`, which walks 32-byte records and generates scaled response values from three memory-source descriptors per row. Corrected the row-zero base from the earlier tentative `0x1674E` to `0x16750`. `0x16748` is an alternate helper base shifted eight bytes before row zero, not the record start. The first two row bytes are consistent with MID/TID identifiers, but individual monitor/test names, the three output-field ordering, units, scaling meaning, trailing control fields and full table extent remain unresolved. Keep `0x16728` and `0x166F4/0x166F8` consumer paths separate unless a direct join is established.

Detailed instruction-level trace and remaining bounded work are recorded in `EVIDENCE/EL19A_RUNTIME_DATA_BLOCK_16678_INVESTIGATION_2026-12-24.md`. Record-only evidence update: no ROM/XML/scanner changes and no work order created or transitioned.


## 2026-12-25 VVT and conditional air-quantity candidate classification

- Curated V23 now labels `0x0EE08/0x0EE28` as conditional air-quantity correction candidates A/B with `mTNQD1/mTNQN1` retained only as D-range/N-range donor analogues. The target selection is `FFFF85FF.bit6` clear/set; the bit's physical meaning is not known, so D/N, Neutral, and direct NSET0 semantics are not target-confirmed. Raw UBYTE cells/grid retained; donor L/min and ×4 conversions not applied.
- `0x0EEDE` remains an unclassified live lookup with possible VTC context only. No EL19A VVT map has met the target-side identity threshold; stock-flat candidates remain constant, and stronger airflow/flow or computed-state matches are not promoted to VVT.
- `0x1109A` is no longer presented as an M4R torque-ratio identity; `0x10266/0x10D42` are explicitly not VVT candidates on present query evidence.
- Evidence note: `EVIDENCE/EL19A_VVT_DN_AIR_QUANTITY_CLASSIFICATION_2026-12-25.md`. No ROM, A2L, LST or tool changes; no work order lifecycle change. WO90375 remains OPEN and WO90358 remains IN_PROGRESS.


## 2026-12-25 350Z intake-cam schedule pattern comparison

- New evidence: EVIDENCE/EL19A_350Z_INTAKE_CAM_MAP_CORRELATION_2026-12-25.md. The 350Z screenshot's 2D RPM × BFS-load Intake Cam Timing map prompted a recheck of EL19A 0x0ADF2/0x0AF72.
- 0x0AF72 is now the strongest 2D intake-cam schedule pattern candidate: 8×8 UBYTE, raw values 128–188, with shared Y-axis vector 0x0F4AE and its own X-axis 0x0F50A. 0x0ADF2 is all 0x80 and is the neutral companion in the same paired lookup/interpolation path.
- Target calls use Y query U8[FFFF85A4] (= U8[FFFF859C+8]) and X query U16[FFFF8494] >> 8; neither physical domain is proven. The paired result flows through FFFF1707/FFFF1708, temperature-indexed interpolation, FFFF1CA5, and further internal correction state, but no cam-solenoid or TCNT7A endpoint is joined.
- The visual/range resemblance to the 350Z screenshot is a useful candidate nomination, not value identity. (raw-128)×0.5 would yield 0–30, but no such target Z conversion exists in the traced path; keep raw values and axes.
- This supersedes the earlier statement that the only VVT-related shortlist item was 0x0EEDE: 0x0EEDE remains a separate scalar VTC-context lead, while 0x0ADF2/0x0AF72 form a stronger 2D schedule-pattern candidate pair. No confirmed EL19A VVT table is declared.
- WO90375 remains OPEN; WO90358 remains IN_PROGRESS. No XML, calibration, ROM, LST, A2L, tool or scanner changes; no work-order lifecycle change.


## 2026-12-25 VVT candidate downgrade and Channel 7 BFR7B trace

- Corrected the 350Z screenshot comparison: 0x0ADF2/0x0AF72 remain paired 8×8 state-dependent lookups, but the known FFFF85A4 producer path yields RPM/400; the shared Y breakpoints 24–104 imply 9,600–41,600 RPM on that path. The X query is A552-derived FFFF8496/FFFF8494 working state, not proven engine load. These objects are not identified as a VVT map, fuel map or RPM×load schedule.
- FFFF1D74 is an indexed state slot written by sub_AF17A during callback sub_AE670 (83rd entry in the 122-entry sub_20DCE sweep). After the callback loop, sub_20DCE copies FFFF1D12 to FFFF1CA8, making FFFF1D0A the previous-sweep snapshot of FFFF1D74.
- Corrected the timer endpoint: sub_AF538 writes UWORD FFFFF592, alias ATUII_BFR7B_W (Channel 7 B buffer register), not TCNT7A/FFFFF580. The value is selected from FFFF1D0A or ROM[0x8F2C] on one path, with an alternate 0x0339/zero path. Renesas documents Channel 7 TIO7A–D PWM output pins, but TIO7B mux, board route and IVT function remain unproven.
- No operand-level dataflow joins the 0xADF2/0xAF72 or 0x0EEDE lookup results to BFR7B. The VVT question therefore remains open.
- Evidence: EVIDENCE/EL19A_CHANNEL7_BFR7B_STATE_PATH_TRACE_2026-12-25.md and amended EVIDENCE/EL19A_350Z_INTAKE_CAM_MAP_CORRELATION_2026-12-25.md. WO90375 remains OPEN; WO90358 remains IN_PROGRESS. No XML/calibration, ROM, LST or tool changed.


## 2026-12-25 follow-up — FFFF13D5 writer-path provenance

Added `EVIDENCE/EL19A_FFFF13D5_SERIAL_INGRESS_COPY_AND_ZERO_FILL_PROVENANCE_2026-12-25.md` as an additive RECORD_ONLY checkpoint under the existing WO90258 / PA-SINK-0001 dependency trail.

- Retained the consumer contract: `sub_4A912` tests `U8[FFFF13D5]` as a per-channel veto bit against R7; a matching bit suppresses the corresponding bit in the `FFFF100E` fire mask. Physical cause and meaning remain unresolved.
- Narrowed the ordinary-writer search: none of the 724 resolved `FFFF1054`-based indexed STORE candidates covers offset `+0x381`; nearby `+0x380` stores write `FFFF13D4` only. The corrected fixed-address byte/bit xref has no direct writer to `FFFF13D5`.
- Identified a destination-controlled command `0x34` copy path: dispatch reaches `sub_2C574`, destination bytes `FFFF8005..FFFF8008` are assembled big-endian by `sub_2BD74`, length comes from `FFFF8009`, and `sub_2BDA6` copies payload from `FFFF800A` without a destination-range check. Header destination `FF FF 13 D5` with nonzero length would make the first payload byte write `FFFF13D5`.
- Traced conditional serial ingress: SCI1 RXI1 at `0x2B82C` reaches `sub_2B9A4` under receive/state gates; the receive routine writes into the `FFFF8000` command buffer and advances `FFFF8109` via `sub_2B8FC`. Exact accepted framing through bytes `8005..8009` and a real command-0x34 packet remain unobserved.
- Identified a second mutator: command `0x80/0x08` reaches `loc_2C634`; only when `FFFF860D.bit5` is set does the broad zero-fill loop run across the `FFFF1000` region containing `FFFF13D5`. With bit 5 clear, the alternate `sub_2C6DA` path does not perform that broad clear.
- The separate callback parser's accepted destination window (`FFFF8500–FFFFBD00`) and startup `FFFF1000 -> FFFF102A` snapshot copy do not target this byte.

The updated WO90258 consumer-input matrix now records both static mutator paths and the runtime-observation boundary. These findings do not establish a normal control/fueling producer, a physical meaning, or an actual runtime write. Keep `FFFF13D5` as raw runtime/protocol veto state; do not call it a proven injector-cut cause.

WO90258 remains IN_PROGRESS. Sink roots, Population A/B denominators and lifecycle are unchanged. No ROM, LST, A2L, XDF, calibration XML, ROM values, scanner or tool source changed.


## 2026-12-25 per-cylinder misfire attribution follow-up — WO90377 IN_PROGRESS

- Shifted the misfire investigation from the shared B-family qualification/history state to a candidate per-cylinder attribution path.
- The current target trace identifies a candidate selector byte at FFFF3382 (writer path around sub_25D5A / PC 0x262E4), selector-indexed UWORD series under GBR=FFFF2D2C (bases FFFF2CEE, FFFF2CF8, FFFF2CD0, FFFF2CDA and FFFF2CE4), and a separate interval consumer in sub_7B5B8 that branches on selector values 1, 3, 4 and 2 while consuming FFFF17D0-associated interval state.
- These are intermediate state candidates, not yet proven Mode $06 counter sources. The A2–A5 diagnostic endpoints remain TID 0C current-cycle at FFFFB464/466/468/46A and TID 0B ten-cycle EWMA at FFFFB46E/470/472/474.
- 2026-12-26 correction: the first five bytes at ROM 0x13C0F are 00 04 03 02 01; the old 00 00 00 3D statement was a base64 offset-decoding error. One local chain now connects U8[FFFF85C4] through an indexed RAM read at 0x262DA and ROM[0x13C0F+query] at 0x262DE to the FFFF3382 store at 0x262E4. Incoming R0/query provenance, complete alternate-writer set, and physical first-cylinder sync remain open.
- Separate P0300–P0304 DTC status slots, the four-bit O2 monitor mask, timer service code and donor M4R phase-capture RAM are not treated as the per-cylinder Mode $06 result producer.
- Evidence: EVIDENCE/EL19A_PER_CYLINDER_MISFIRE_ATTRIBUTION_TRACE_2026-12-25.md. WO90377 is IN_PROGRESS. No ROM, LST, A2L, XDF, XML, calibration, workbook, scanner or tool changes.

## 2026-12-26 — V23 Other-to-Main promotion batch

- Promoted 11 target-backed functional objects and 3 provisional A2L/query-family matches from Other to Main; per-address basis and exclusions are recorded in `EVIDENCE/EL19A_V23_OTHER_TO_MAIN_PROMOTION_REVIEW_2026-12-26.md`.
- Main/Other root disposition is now **235 / 231** (466 total). Promoted addresses: `0x10EAA`, `0x10ECA`, `0x12B5E`, `0x10246`, `0x12A8E`, `0x10AC4`, `0x10AE4`, `0x0D856`, `0x0C2D6`, `0x10D7A`, `0x10954`, `0x0ED44`, `0x0E46C`, and `0x0E47C`. Existing Main mirror `0x12B3E` was not counted as a move.
- Synchronized XDF title, description and category membership for all 466 XML root items and refreshed source XML SHA-256 provenance. Axis definitions, data addresses, dimensions, storage widths, raw cell payloads and scaling expressions were retained.
- Refreshed the XDF export manifest: 466 items, 393 2D/3D tables, 73 1D constants, 458 axes and 56 categories. All 682 root/address-backed-axis extents fit within the 1 MiB ROM address range.
- No ROM bytes, LST, A2L, table axes, raw calibration cells or scaling expressions changed. The 3 provisional entries remain explicitly caveated; unresolved candidates stay in Other.

## 2026-12-26 — WO90377 phase / selector / Mode $06 follow-up

- Selected Path-B startup explicitly zero-fills `FFFF85C4`, `FFFF866D`, `FFFF866F`, `FFFF8684`, `FFFF1101`, `FFFF1132`, and `FFFF1146`. First ATU02 and ATU12 branch outcomes are statically constrained by this initial state; neither first branch sets the shared latch `FFFF8684.bit7`. This is an initial software phase state, not the physical cylinder-1 anchor.
- The target selector path is locally joined: `U8[FFFF85C4]` participates in indexed RAM read PC `0x262DA`; its result indexes ROM bytes at `0x13C0F` (PC `0x262DE`); the returned byte is written to `FFFF3382` at `0x262E4`. Destination is verified as `FFFF3370+0x12`. Correct ROM bytes `0x13C0F–0x13C13 = 00 04 03 02 01`; old `00 00 00 3D` text withdrawn as a base64 line-break decoding error.
- The 1→3→4→2 selector consumer sequence still matches MR18DE firing order, retaining MEDIUM confidence for values 1–4 as physical cylinder numbers. Query index R0 provenance/domain, alternate selector writers, and first-cylinder phase anchoring remain open.
- The 22,333-row corrected fixed-EA RAM xref has zero resolved rows at exact Mode $06 endpoints `FFFFB464/466/468/46A` and `FFFFB46E/470/472/474`. This is bounded only; dynamic descriptor/index/copy paths remain possible. Mode $06 descriptor parser/formatter routines are not the producer. Current-to-EWMA update and cycle boundary remain open.
- New evidence: `EVIDENCE/EL19A_WO90377_PHASE_SYNC_SELECTOR_MODE06_FOLLOWUP_2026-12-26.md`. WO90377 remains IN_PROGRESS / RECORD_ONLY. No ROM/calibration/XML/XDF/workbook/scanner/tool changes.



## 2026-12-26 — V3 physical/logical ROM cartography refinement

- Added `EVIDENCE/EL19A_ROM_CARTOGRAPHY_V3_2026-12-26.md` and `EVIDENCE/EL19A_ROM_CARTOGRAPHY_V3_LOGICAL_OVERLAYS.tsv`.
- Preserved the 31-row R01–R31 physical partition and the 22 Z01–Z22 functional envelopes; corrected the nesting description: Z01 is R28, Z02–Z22 subdivide R29, so all zones cover R28+R29.
- Added logical overlays for the primary calibration bank, secondary/Trustful mirror envelope crossing R13/R14, DTC option-word target window, 198×12 DTC record array, 198-entry descriptor index, runtime status slots, Mode $22/CID structures, Mode $06 descriptor table, and R24 initialization source / 17-pointer subarray.
- Corrected R15/R16 interpretation: R15 is DTC slot 0; R16 contains slots 1–197. The full logical record array is [0x12E38,0x13780), 198×12 bytes.
- Deepened three structures: (1) Main/Trustful calibration relationships with 27/27 tested payload pairs equal, without claiming an exhaustive bank census; (2) DTC record/option/status separation and partial descriptor-bit consumers, while keeping a separate EL19A SupMask NOT IDENTIFIED; (3) the 43×32-byte Mode $06 table and distinct R24 274-longword copy source, including the nested 17-entry RAM-pointer array.
- This is RECORD_ONLY. No ROM, LST, A2L, XDF, XML, calibration payload/scaling, scanner or tool source changed; no work-order lifecycle changed.


## 2026-12-26 — V4 R20/R21/R22 cartography refinement

- Added `EVIDENCE/EL19A_ROM_CARTOGRAPHY_V4_R20_R22_2026-12-26.md`, `EVIDENCE/EL19A_ROM_CARTOGRAPHY_V4_LOGICAL_OVERLAYS.tsv` and `EVIDENCE/EL19A_ROM_CARTOGRAPHY_V4_REGIONS.tsv`.
- Preserved the R20 [0x144B0,0x150A0), R21 [0x150A0,0x154E0) and R22 [0x154E0,0x16678) physical address boundaries.
- R20 is now described as mixed CID-like records, a separate 9-byte copied buffer and target-read lookup curves. The 144×4 CID-like bank remains separate from the R19 Consult Mode $22 directory and is not treated as a DTC SupMask.
- R20 target-read lookups refined: 0x14EE2 with its explicit axis and FFFF8ACA output; separate 0x14FDC/0x14FFC power-of-two curves and result bytes; 0x1501C as a TVO-indexed offset contribution, rejecting the donor injector-efficiency label.
- R21 is refined into the three-base 16-entry RAM inspection group [0x150A0,0x15160), residual [0x15160,0x154D0), and separate tail curves 0x154D0 / 0x154D8. No knock-control semantics transferred.
- R22 broad class corrected from VECTOR to MIXED_STRUCTURED_DATA / DATA; no interrupt vector table is established there. The report records the state-gated lookup bases 0x154E0/0x15529 with unknown extents, CAN1 receive pointer 0x163A8→FFFF3DBC, and response selector 0x46 in the 0x16578 neighborhood routing to loc_BAE96.
- Cross-zone relationships are recorded without inferring peer identity, security meaning, physical sensor/actuator meaning, or engineering units.
- RECORD_ONLY. No ROM, LST, A2L, XDF, XML, calibration scaling, scanner/tool source or existing work-order lifecycle changed.


## 2026-12-26 — V5 R22 SCI2 sequence lookup trace

- Added EVIDENCE/EL19A_ROM_CARTOGRAPHY_V5_R22_SCI2_SEQUENCE_TRACE_2026-12-26.md. The 0x154E0/0x15529 reader bases now resolve as two byte-indexed phases selected by FFFF3514.bit6 and FFFF2900: phase A accepts indices 0x00–0x48, resets the counter and sets bit6 after exhaustion; phase B accepts 0x00–0x62.
- Entered sub_5CD8C: the selected lookup byte is saved as a helper argument and contributes to an SCI2 transmit transaction. The helper configures the SCI2 context, calls the routine that writes 0x06 to FFFFF013, performs the SCI2 data/status sequence and calls the 0x04 cleanup helper. External protocol, peer and attached-device semantics remain unknown.
- Refined logical overlays L26/L27 to record the 73-byte and 99-byte guarded reader windows. A second caller around 0x99AF4/0x99B00 uses a dynamic index ceiling sourced from FFFF9F16; its producer and reachable range remain unresolved, so the windows are not claimed as complete global table extents and 0x1558C–0x155C4 is not separated as a new object.
- Updated EVIDENCE/README.md. Physical R20–R22 boundaries and R22 MIXED_STRUCTURED_DATA classification are unchanged. RECORD_ONLY; no ROM, LST, A2L, XML/XDF, calibration scaling, scanner/tool source or work-order lifecycle changed.


## 2026-12-26 — WO90381 Gemini-path residual ROM and curated V23 gap adjudication

- Added `EVIDENCE/EL19A_GEMINI_PATH_RESIDUAL_AND_V23_GAP_ADJUDICATION_2026-12-26.md` and its machine-readable address table `EVIDENCE/EL19A_GEMINI_PATH_ROM_OBJECT_ADJUDICATION_2026-12-26.tsv`.
- Added `FND-000091` for the target-read 8×8 UBYTE lookup at `0x09ADE–0x09B1D`: threshold vectors `0x0DEC8` and `0x0DED0`, row/column binning, all 64 cells `0x64`, conditional result staging at `FFFF118E). Physical monitor/VVT identity remains unresolved; it is not a varying tuneable calibration.
- Added `FND-000092` for the branch-selected 4×4 UBYTE lookup family `0x0AFC2/0x0AFD2/0x0AFE2`, selected by three target pointer literals and passed to `sub_22B44`. All three stock payloads are zero-filled. V23 already contains `0x0AFC2`; the two siblings are absent. `0x0AFF2` is a separate reader/object and is not merged into this family.
- Added `REC-000097` correcting the V23 `0x0DAD6` “4 Cyl × 16 RPM / Knock Slice” wording: `FFFF85C4` is a selector for this row lookup, `FFFF85DA` query units remain unresolved, and the known caller bypasses selector zero. `0x0DAB6–0x0DAD5` is physically nested in the final 32 bytes of the `0x0D8D6` 16×16 UWORD_BE extent and is not a separate XML root. The normal Path-A first four rows at `0x0DAD6/0x0DAF6/0x0DB16/0x0DB36` are represented as a 4×16 window; the broader 256-slot bank is only an addressability/structure result, not 256 proven calibration maps.
- Reused `FND-000037` and the dated DTC trace for the 84-byte static group/subcode SupMask at `0x12844–0x12897`; the separate runtime/request DTC status mask remains unresolved. This supersedes the older V3 cartography sentence that said no EL19A SupMask had been identified. `0x0DFBC` Mode $01 PID-support structures are not the DTC SupMask.
- Reused `FND-000081/REC-000083` for `0x0F426`; the current V23 mTTXNEL/fuel-cut title is known stale and should be corrected in V24, but no duplicate Finding was created. Kept `0x0E1D2` at eight points; the batch’s 16-point annotation was rejected.
- Large residuals `0x0CF56`, `0x0C456`, `0x0BD56`, and `0x11DC4` remain unpromoted because no EL19A target reader/axis proof was established. Same-address donor observations are not target proof.
- Current V23 XML was independently read as **472 unique roots / 462 nested axes** (330 2D, 66 3D, 76 1D), SHA-256 `b4651b7787f11d70450c632a15416846feb16ac56e4659befa4a55c847dce3cf`. It and the existing XDF remain unchanged. The builder pin (`c2f19196...`), workflow pin (`496ec307...`) and bridge test counts remain tied to older, incompatible V23 snapshots; a separate V24/release-integration work order is required to reconcile source XML, manifest, XDF, builder, workflow and tests before regeneration.
- This package is RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration cells, scanner/tool source, build scripts, CI workflow or tests were changed. WO90381 remains IN_PROGRESS pending final path readback and lifecycle closeout.


## 2026-12-26 — V6 R22 phase-limit state trace

- Added EVIDENCE/EL19A_ROM_CARTOGRAPHY_V6_R22_PHASE_LIMIT_STATE_TRACE_2026-12-26.md. The shared-table reader's FFFF9F16 ceiling is explicitly set by target code: phase A stores max 0x48 with FFFF9F17 selector 0; phase B stores max 0x62 with selector 1. FFFF9F15 is initialized as the current/base index byte.
- The 0x99A9C reader computes an indexed offset, compares it against FFFF9F16 and selects 0x154E0 or 0x15529 from FFFF9F17. This closes the phase-limit producer for that guarded reader and supports the same 73/99 windows recorded in V5.
- The separate 0x99D50 path uses FFFF3514.bit6 and FFFF2900. It shares the limits and table bases but remains a separate RAM state representation; no alias or atomic linkage is inferred.
- Direct indexed accesses in the 0x999CA–0x999FC branch do not show the same local FFFF9F16 compare; their upstream index range remains open. The 73/99 phase windows are not promoted to a complete all-reader global extent, and [0x1558C,0x155C4) remains residual.
- Updated logical overlays L26/L27 and EVIDENCE/README.md. RECORD_ONLY; physical regions and functional zones unchanged. No ROM, LST, A2L, XML/XDF, calibration scaling, scanner/tool source or work-order lifecycle changed.


## 2026-12-26 — V7 R22 direct-index limit trace

- Added EVIDENCE/EL19A_ROM_CARTOGRAPHY_V7_R22_DIRECT_INDEX_LIMIT_TRACE_2026-12-26.md. The 0x999CA–0x999FC direct reader is inside sub_9908A, where r12 is explicitly based at FFFF34C1; its 0x390 progress byte is FFFF3851, not FFFF2150+0x390.
- The direct index formulas are FFFF9F15 + ((C-2)>>1) when FFFF34C1+0xB18 equals 2, otherwise FFFF9F15 + ((C-4)>>1), with FFFF9F17 selecting 0x154E0 or 0x15529. Its result goes to sub_5D2AC, distinct from the sub_5CD8C lookup helper.
- With a valid base-zero/counter-zero phase state and no external writes, the +2 counter progression reaches the phase maximum (0x48 or 0x62), then transitions/resets. However, the direct fetch precedes the maximum comparison at 0x99B62; the separate 0x99AB0 comparison protects the later sub_5CD8C lookup, not this initial direct fetch.
- sub_9908A does not clear FFFF3851 at entry. A stale C=0xFF and base zero can index 0x155A6/0x155A7 in the residual interval beyond the 99-byte phase-B window. This is static reachability under invalid/stale state, not evidence of normal runtime occurrence. Existing command-0x34 arbitrary-destination copy is a possible external mutator; the conditional broad zero-fill includes FFFF3851 but is not proven to run before every entry.
- L26/L27 remain normal phase windows of 73/99 bytes. [0x1558C,0x155C4) remains residual; complete global extents and initial counter validity are unresolved. R22 physical classification and boundaries unchanged. RECORD_ONLY; no ROM, LST, A2L, XML/XDF, calibration, scanner/tool or work-order lifecycle changed.


## 2026-12-26 — V8 R22 second SCI2 helper trace

- Added EVIDENCE/EL19A_ROM_CARTOGRAPHY_V8_R22_SECOND_SCI2_HELPER_TRACE_2026-12-26.md. The direct-index path at 0x99A00 calls sub_5D2AC with the selected lookup byte in r4. This helper is distinct from guarded-path sub_5CD8C.
- sub_5D2AC doubles the table byte, performs two passes using consecutive values 2x and 2x+1, transmits each through SCI2 register FFFFF013, receives one byte per pass via FFFFF015, combines the response bytes into a word and writes it through the r5 pointer argument.
- sub_5D2AC uses sub_5D79E for SCI2 setup and sub_5D828 for cleanup. Exact external protocol, peer, response meaning and the concrete R22 callsite destination pointer remain unresolved.
- Updated V4 logical overlays L26/L27 to record both SCI2 helper routes. V7 counter/phase window and stale-entry/residual-tail caveats remain unchanged. RECORD_ONLY; no physical boundaries, calibration objects or work-order lifecycle changes.


## 2026-12-26 — V9 R21 RAM-extrema pointer-array trace

- Added EVIDENCE/EL19A_ROM_CARTOGRAPHY_V9_R21_RAM_EXTREMA_ARRAY_TRACE_2026-12-26.md after decoding the complete loc_815B0 reader at 0x815B0–0x816B8.
- Resolved 0x150A0 as 16 active UBYTE pointers feeding a minimum accumulator at FFFFA69A–FFFFA6A9; 0x150E0 as 16 active UWORD pointers feeding a maximum accumulator at FFFFA6DA–FFFFA6F9; and 0x15120 as 9 active UWORD pointers plus a zero terminator feeding a minimum accumulator at FFFFA6BA–FFFFA6CB.
- Found a companion list at 0x15060 in R20: three active UBYTE pointers plus a zero terminator, feeding a maximum accumulator at FFFFA6AA–FFFFA6AC. All four lists use a 16-slot loop and validate pointer targets against FFFF0000–FFFFBFFF; word-pointer paths clear bit 0 before dereference.
- Updated L22 to the full [0x15060,0x15160) cross-region logical object spanning R20/R21. Updated R20/R21 region summaries and README index. The [0x15160,0x154D0) residual and R21 tail curves are unchanged.
- loc_815B0 updates RAM min/max extrema but does not initialize the accumulator vectors itself. Their reset cadence, physical signal meanings and complete downstream consumers remain unresolved. HIGH confidence for mechanics, LOW for physical semantics. RECORD_ONLY; no ROM, LST, A2L, XML/XDF, calibration or tool source changed.


## 2026-12-26 — V10 ROM cartography orientation atlas

- Published EVIDENCE/EL19A_ROM_CARTOGRAPHY_V10_ORIENTATION_ATLAS_2026-12-26.md as a broad RECORD_ONLY synthesis of the existing physical, functional and logical maps.
- Organizes the 31 physical regions into broad neighborhoods, the 22 functional zones into six illustrative operating districts, and summarizes the main arterial pathways: scheduler/callbacks, acquisition/snapshots, APS→pedal/torque/ETC, fuel→timer, spark→timer, monitor/DTC/reporting, CAN1, SCI2 and R24 initialization.
- Makes cross-region logical structures visible, including Main/Mirror, the DTC slot graph, Mode $06 reporting definitions, CAN receive staging, SCI2 lookup sequences and the R20/R21 RAM-extrema sampler.
- Explicitly preserves uncertain districts, especially Z17, Z13, the R20/R21/R22 residual data, and untraced external CAN/SCI2 semantics. No new scan or boundary changes; no ROM, listing, calibration, tooling or work-order lifecycle modifications.


## 2026-12-26 — V11 endpoint-inward progression map

- Published EVIDENCE/EL19A_ROM_CARTOGRAPHY_V11_ENDPOINT_INWARD_PROGRESSION_2026-12-26.md and companion endpoint hop register TSV.
- Sets the next-stage method: start at known actuator, diagnostic, reporting and serial/CAN endpoints; move one proven edge upstream per hop; merge branches only where callsites/effective addresses/register transfers establish a real shared node.
- Records seed routes for injector Timer8 output, ignition Timer5/11 output, DTC status and descriptor graph, FFFF9916→FFFF9860 snapshots, Mode 01/06 reporting, CAN1 receive, SCI1 and SCI2.
- Elevates sub_71F74, sub_20DCE, Z02 callback dispatch, FFFF1054/FFFF2150 state neighborhoods, sub_28794, sub_27720 and sub_B89FE as distinct hub candidates with explicit limits.
- Notes the supersession of older FFFF119C unresolved-producer text: sub_5425C's later FFFF119C store is documented by WO90366_OPEN_EDGE_RESOLUTION_V1 and the fuel-enrichment/injector trace.
- First recommended progression: trace source-side FFFF9916 offsets used by P212x/P2135 and the independent APS pedal-demand path; then join shared source producers to acquisition and scheduler callbacks. RECORD_ONLY; no ROM, listing, calibration, tooling, region/zone boundaries or work-order lifecycle changed.


## 2026-12-26 — V12 FFFF9916 source-block progression

- Published EVIDENCE/EL19A_ROM_CARTOGRAPHY_V12_FFFF9916_SOURCE_BLOCK_TRACE_2026-12-26.md and companion field register TSV after the bounded first upstream hop from P212x/P2135/APS snapshot consumers.
- Established that FFFF9916 is a mixed runtime state/handoff block: selected offsets receive selector-addressed byte writes from sub_B0A5C; offsets +0x12..+0x22 are assembled/derived by five adjacent entries (indices 24–28) in the 62-entry callback group at ROM 0x21760 dispatched by sub_209A6.
- Corrected the scheduling architecture: sub_209A6 is called from INT_ATU31_IMI3A and owns the 62-entry/grouped dispatch; sub_20DCE is separately called from INT_TRAPA62, performs the 0xB7-byte FFFF9916→FFFF9860 snapshot copy and its own 122-entry callback list at 0x2187C. Do not conflate the two.
- Traced INT_TRAPA62 ADC selectors 7 and 0x16 through sub_2AA64 to ADC0 ADDR7 (FFFFF80E) / ADC1-group ADDR14 (FFFFF824), shifted right six and staged at FFFF2CAC / FFFF2CAE; downstream callback functions derive FFFF9932/34 and FFFF9936/38. Channel/register identity is target-proven; physical sensor/pin/unit meaning is not.
- Connected FFFF992E→snapshot FFFF9878 to the existing pedal-progression/blend consumer and internal demand FFFF1000. Confirmed FFFF9928, FFFF992A and FFFF9930 are derived/selected words/bytes, not direct raw inputs.
- Kept FFFF991C (+0x06, P2122/P2123 source) unresolved. Static/dynamic xref review was bounded and is not proof of no possible computed or bulk-copy writer.
- No ROM, listing, calibration, XML/XDF, A2L, scanner/tool source, physical/functional boundary or work-order lifecycle changes. RECORD_ONLY.


## 2026-12-26 — V13 zone-by-zone functional pathway review

- Added `EVIDENCE/EL19A_ROM_CARTOGRAPHY_V13_ZONE_BY_ZONE_PATHWAY_REVIEW_2026-12-26.md` and companion `EVIDENCE/EL19A_ROM_CARTOGRAPHY_V13_ZONE_PATHWAY_REGISTER_2026-12-26.tsv`.
- Walked all 22 existing functional zones (Z01–Z22), recording the strongest features and cross-zone pathways while retaining low-confidence mixed envelopes as mixed. No zone or physical-region boundary changed.
- Deepened Z13: `sub_5FA70` uses a conditional source word (FFFF8E22 or GBR+0xDA) staged at FFFF2150+0x784, followed by indirect transforms and a 0x7F80 bound; it queries an 8-point UBYTE curve at ROM `0x0EEDE` against axis `0x0E04A` through `sub_22EFC`, with the result stored at FFFF2150+0x798. This proves lookup geometry and dataflow, not a physical sensor or VVT/VTC function.
- Subdivided Z17 into distinct pathways: (1) `sub_9908A` direct-index SCI2 caller to R22/Z12; (2) Z15 caller at `0x70856` to `sub_ABD58`, which combines static mask `0x12844` and FFFF9860 snapshot predicates before invoking Z15 `sub_71F74` for explicit DTC slot IDs; (3) `sub_A6B30` ordered, state-gated internal task fanout reached from the `sub_9Dxxx` path; and (4) individual threshold/predicate examples `sub_A4664` and `sub_A58AE`.
- Clarifies that repeated use of FFFF2150, FFFF34C1, FFFF34B3, FFFF84D4, FFFF3628, FFFFA378 and shared helpers indicates state convergence, not one owner or one physical signal. The 62-entry Z01 ATU31 task list remains separate from Z02's 122-entry TRAPA62 callback list.
- Highest-value next hops are Z13 source/query-transform provenance; Z17 `sub_A6B30` task partitioning and `sub_ABD58` mask-to-slot polarity; and continued endpoint-inward source resolution for open snapshot fields. No broad scanner was run.
- RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration cells/scalings, scanner/tool source, CI scripts, zone/region boundaries or work-order lifecycle changed.


## 2026-12-26 — V14 detailed inspection of all 22 functional zones

- Added `EVIDENCE/EL19A_ROM_CARTOGRAPHY_V14_DETAILED_ZONE_INSPECTION_2026-12-26.md` and companion `EVIDENCE/EL19A_ROM_CARTOGRAPHY_V14_DETAILED_ZONE_REGISTER_2026-12-26.tsv`.
- Conducted a second-pass review across Z01–Z22, identifying key routine/interrupt entries, RAM/ROM/peripheral dependencies, cross-zone edges and unresolved physical semantics. Kept all existing zone and physical-region boundaries unchanged.
- Corrected V13's Z01/Z02 attribution: `INT_TRAPA62` is in Z02 but calls `sub_20DCE` in Z01; the FFFF9916→FFFF9860 snapshot copy and 122-entry callback list at `0x2187C` are implemented in Z01. Z01's separate ATU31 `sub_209A6` 62-entry group remains distinct.
- Corrected V13's `0x0FEE0` lookup attribution: the lookup caller is the Z05 tail at `0x369D0–0x36A04`, which reads FFFF182C+0x20 and calls Z02 interpolation helper `sub_22E98`; Z06 performs subsequent staging/conditioning/feedback.
- Corrected the Z08 ignition label/callgraph claim: the pinned LST contains `sub_471D4`, `sub_470CC` and descriptive correction entries, but no named `sub_472DC` or `sub_46E42` function entry. Existing target ignition map/trim evidence is not withdrawn; only unsupported entry-name/call-edge wording is.
- Deepened each zone including Z13's `0x0EEDE/0x0E04A` 8-point UBYTE 1D query, Z17's SCI2/DTC/task-fanout/threshold-monitor clusters, Z15's shared 3-byte DTC slot writer, Z16's status/extrema monitor paths, and the Z20/Z21 HCAN1 transmit/receive branches.
- Reaffirmed that DTC record rows, descriptor pointer index, option words, static group/subcode mask, runtime slot state and Mode $06 report formatting are separate objects/roles. No universal global DTC-disable switch is inferred.
- RECORD_ONLY. No ROM/LST, A2L, XML/XDF, calibration cells/scalings, scanner/tool source, CI scripts, zone/region boundaries or work-order lifecycle changed.


## 2026-12-27 — qualification-helper RAM groups: corrected offsets and reset path

- Updated `EVIDENCE/EL19A_QUALIFICATION_HELPER_RAM_SEQUENCE_TRACE_2026-12-27.md` in place with the corrected RAM spans and writer/consumer boundary.
- `sub_79688`: reference `U16[FFFF2D2C+0xA4]`; four tested words are `+0xA6,+0xA8,+0xAA,+0xAC`. The complete five-word block is `+0xA4..+0xAC`.
- `sub_796F8`: reference `FFFF2DDA` (`FFFF2D2C+0xAE`); paired-sum operands are `+0xB0,+0xB2,+0xB4,+0xB6`. The complete block is `+0xAE..+0xB6`, not `+0xDA..+0xE2`.
- `sub_79612` is a generic five-UWORD reducer. Its observed source-pointer callsites are `+0xC2` at `0x78550`, `+0xCC` at `0x78800`, and `+0xA4` at `0x78E68`; it does consume the `+A4..+AC` block, while also serving two separate five-word groups.
- Confirmed the conditional zeroing loop in `sub_77608` at `0x77756–0x77786`: five iterations clear four distinct groups beginning at `+0xA4`, `+0xAE`, `+0xC2`, and `+0xCC`. Entry is state-gated; this is not an unconditional per-pass reset.
- Corrected the conversational shorthand about a later `0x77B20` block: it is not a second reset of the `+A4..+B6` groups.
- No non-zero producer/repopulating copy for these groups has been established. Indirect/computed-pointer and bulk-copy routes remain open. Physical signal, units, sample cadence, and diagnostic association remain unresolved; no knock, injector, ignition, sensor, or specific DTC identity is assigned.
- RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration values/scalings, tooling, zone boundaries or work-order lifecycle changed.

## Theory-led cartography checkpoint — 2026-12-27: Z17 bit-4 and Z16 spot-check

- Published `EVIDENCE/EL19A_THEORY_CONFIRMATION_SPOTCHECK_Z17_Z16_2026-12-27.md` and indexed it in `EVIDENCE/README.md`.
- Recorded the bounded `FFFF3565` direct-xref inventory: seven references, no explicit bit-4 mask test, and one whole-byte read/write pair in `sub_A1A88`. Because `sub_A1A88` precedes `sub_A4664` in the ordered `sub_A6B30` pass, a previous-pass bit-4 latch is plausible but unconfirmed.
- Tested the V23/M4R misfire hypothesis against Z16. The M4R `mCRCAT` symbol is semantic vocabulary only (five-point curve vs target 16×16 surfaces). Target capture/threshold/history evidence supports the B-family misfire/roughness working classification, but its main `sub_7A4D8` threshold and rolling-history core is in Z15.
- Z16 spot-check confirms a mixed scheduled event/history/status-support role: `sub_7FFCC` task fanout, `sub_8B8A4` threshold-to-event selector `0x58`, and the separate R20/R21 RAM-extrema sampler. Event `0x58` uses the `sub_722FE` metadata/record path; no P030x identity, direct B-family bridge or physical endpoint was promoted.
- Next theory-led candidate: Z18, testing whether its paired `0x0ADF2/0x0AF72` lookups and independent Channel-7 `BFR7B` update form a VVT path or separate callback components. Existing query and operand evidence currently argues against assuming a cam-control connection.
- RECORD_ONLY. No ROM, LST, XML/XDF, A2L, table values, axes/scalings, tooling, zone boundaries or work-order lifecycle changed.

## Theory-led cartography checkpoint — 2026-12-27: Z18 callback / VVT theory spot-check

- Published `EVIDENCE/EL19A_THEORY_CONFIRMATION_SPOTCHECK_Z18_2026-12-27.md` and indexed it in `EVIDENCE/README.md`.
- Tested the 350Z/A2L-inspired paired-map hypothesis against target query and consumer evidence. `0x0ADF2/0x0AF72` are separate 8×8 UBYTE lookups with Y=`U8[FFFF85A4]` (RPM/400 on the known producer path) and X=`U16[FFFF8494]>>8` (A552-derived internal state, not proven load). Their outputs are temperature-interpolated into `FFFF1CA5`, then centered into `FFFF1012` and used in generic `0x0A452`/multi-curve arithmetic; no cam-phase or actuator consumer is established.
- Corrected the donor lead boundary: `0x0A452` target arithmetic uses an unsigned divide-by-100 composition, contradicting the candidate `mTAMADRET` raw−128 degree conversion. The remaining `mMKPVTCL` symbol is donor vocabulary only; target physical function remains generic/unassigned.
- Independently reconfirmed `sub_AF17A` indexed state at `FFFF1D74/FFFF1D75`, the end-of-sweep mirror `FFFF1D12→FFFF1CA8` (`FFFF1D74→FFFF1D0A`), and the separate `sub_AF538` UWORD write to `FFFFF592 = ATUII_BFR7B_W`. No operand-level edge from the paired lookup outputs or Z13 `0x0EEDE` result into BFR7B is established.
- Existing `sub_243AE` setup shows Channel-7 TCR/status/TIER and counter/buffer register configuration, but active start/buffer-transfer conditions, target TIO7B PFC route, package pin and board-level actuator are not proven. The current `INDEX/sh7058_mmio_census.tsv` omits the traced runtime `sub_AF538@0xAF592` BFR7B store and is incomplete for this register.
- Result: Z18 is best described as a periodic callback bucket containing independent correction/state and Channel-7 buffer-update paths. The 350Z-style RPM×load intake-cam interpretation of the paired maps is not supported; no VVT actuator assignment is made. `CONTROL/WO90375.md` remains OPEN and was not edited.
- RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration values, axes/scalings, tools, zone boundaries or work-order lifecycle changed.


## 2026-12-27 knock-sensor / timing-correction source checkpoint

- Published [EVIDENCE/EL19A_KNOCK_SENSOR_TIMING_CORRECTION_TRACE_2026-12-27.md](EVIDENCE/EL19A_KNOCK_SENSOR_TIMING_CORRECTION_TRACE_2026-12-27.md) and indexed it in EVIDENCE/README.md.
- Traced sub_43CA0 as the direct writer of FFFF B4A8[0] (PCs 0x43D1E / 0x43D38). Its source is selected by FFFF3628 state bits: bit6 set writes zero; with bit6 clear, bit2 set selects signed FFFF9BD8[0]; bit2 clear selects FFFF2150+0x91 when bit3 is clear, or the FFFF8506 piecewise conversion when bit3 is set. ROM bytes 0x821C/0x821D are 0x00/0xFB (0/−5).
- Confirmed loc_467CE calls sub_43CA0 at 0x467D4–0x467D8 before its other correction routines. sub_20DCE then copies 0x5C bytes from FFFF B4A8 to FFFF B374 at 0x2124E–0x21254; B374 is therefore refreshed from B4A8[0] and the following 91 bytes. This corrects the older 0x134-byte wording in FND-000087 / REC-000092.
- sub_46E42 adds FFFF B374 to its 0x0A0F2-derived input in the 0x46E82 delay slot on both FFFF9BC0.bit2 outcomes, then writes FFFF1992; downstream Timer11 scheduling is proven, but physical degrees/MBT/knock-retard meaning is not.
- The AN26 path remains bounded to the FFFF99D6 → FFFF99D0 P0327/P0328 circuit-diagnostic checks. No reviewed dataflow joins it to FFFF8506, FFFF9BD8[0] or FFFF B4A8[0]. B-family rolling histories remain the separate rotational-roughness/misfire path.
- Exact FFFF8566 and FFFF9BD8[0] producers, FFFF2150+0x91 semantics, and any accepted combustion-knock event predicate remain open. No XML/XDF, ROM, A2L, LST or calibration changes; WO90274 lifecycle remains IN_PROGRESS.


## Theory-confirmation checkpoint — 2026-12-27: Z14 pedal blend and FFFF84EA cross-path

- Published `EVIDENCE/EL19A_THEORY_CONFIRMATION_SPOTCHECK_Z14_FFFF84EA_PEDAL_BLEND_2026-12-27.md` and indexed it in `EVIDENCE/README.md`.
- Reconciled the `0x0C3D6` target reader with its stock row-step payload and first consumer: it generates a Q15 weight used to blend the APS-progressivity curves. Its second query is numerically inert with the pinned stock cells. The current V23 “TTEPTD Torque Compensation Map” title is therefore a definition-reconciliation candidate; no XML change was made.
- Joined the `FFFF84EA` query to its periodic mirror source `FFFF854A`, populated by three guarded dispatch-key handlers. The same source enters a filtered path that contributes to Mode 01 PID 0x21 and PID 0x31 distance accumulators. This supports a vehicle-movement / distance-related input hypothesis, but not a proven VSS identity, physical unit or cadence.
- Kept `FFFF1E13.bit3` selector polarity unresolved because WO65305 and archived WO65193 disagree. Also recorded the WO90275 report/atlas correction of the third source pair to `FFFF30BB/FFFF30BC`; its older path-ledger row still has `FFFF30BF/FFFF30C0`.
- RECORD_ONLY. No ROM, LST, XML/XDF, A2L, calibration value, scanner, tool or work-order lifecycle was changed.


## Theory-confirmation checkpoint — 2026-12-27: Z08 thermal blend / timing-path separation

- Published `EVIDENCE/EL19A_THEORY_CONFIRMATION_SPOTCHECK_Z08_THERMAL_BLEND_TIMING_PATH_SEPARATION_2026-12-27.md` and indexed it in `EVIDENCE/README.md`.
- Revalidated the `sub_4410E` staging read against the pinned LST: `r5=FFFF1054` is explicitly loaded at `0x44114`; offsets `0x2D0/0x2D1` are read at `0x4411A/0x44124`. This contradicts REC-000035's “written and never read” statement. The routine masks both values with `0x7F`.
- Corrected the `0x8CD3.bit1` branch interpretation: set forces `FFFF108E=0`; clear computes `max(0,v2-v1)`. Stock `0x8CD3=0x80`, so bit 1 is clear. `FFFF1D13=max(0,v1-U8[FFFF85A5])`.
- Reconciled `FFFF1D13` → `FFFF14BC/14BD` → selected `FFFF1D4C`, and `FFFF108E` → `FFFF1554/154E`, as separate internal correction routes.
- Compared with `0x0A0F2` → `FFFF1088` → `sub_46E42` → `FFFF1992` → `sub_470CC` → ATU-II Timer11 scheduling. No direct def-use join from `FFFF108D/108E/108F/1D13` into `sub_46E42` was observed. Thermal lookup units, MBT identity and final spark degrees remain unproven; ECT-versus-IAT sensor wiring remains unresolved.
- RECORD_ONLY. No ROM/LST, A2L, XML/XDF, calibration values/scalings, tools, zone boundaries or work-order lifecycle changed.



## Theory-confirmation checkpoint — 2026-12-27: TRAPA62 snapshot freshness / IAT-retard input

- Published EVIDENCE/EL19A_TRAPA62_SNAPSHOT_FRESHNESS_AND_IAT_RETARD_V1.md and indexed it in EVIDENCE/README.md.
- Resolved the ADC2 channel 0x1D → FFFF17B0 → sub_38BD4 alternating seed / (3 × old + new) / 4 filter → 0x0F406 NTC conversion → FFFF99A5 chain. Kept the direct PID 0F byte FFFF99A4 separate from filtered retard-path FFFF99A5.
- Established that INT_TRAPA62 is entered by software TRAPA #0x3E and uses FFFF8641.bit0 as a startup/readiness latch, set after the INT_ATU31_IMI3A event counter reaches 10. The subsequent foreground loop has no proven fixed-period wait.
- Confirmed sub_20DCE masks maskable interrupts, copies 0xB6 bytes from FFFF9916 to FFFF9860, then dispatches callback 73 (loc_467CE → sub_463E4). Thus FFFF98EF is copied from FFFF99A5 and consumed in the same protected update pass; exact ADC-to-consumer age in milliseconds remains unknown.
- sub_463E4 is strongly supported as a thresholded IAT-dependent internal correction using A2L-aligned parameters 0x8CF3/0x8CF9/0x88BF/0x88C0, but raw output FFFF1D39 has no established degree scale or direct join to FFFF85CB / ATU-II Timer11.
- RECORD_ONLY. No calibration or definition changes; no work-order lifecycle change.

## 2026-12-27 — FFFF B4A8 alternate serial/UWORD producer boundary

- Appended the alternate-producer checkpoint to [EVIDENCE/EL19A_KNOCK_SENSOR_TIMING_CORRECTION_TRACE_2026-12-27.md](EVIDENCE/EL19A_KNOCK_SENSOR_TIMING_CORRECTION_TRACE_2026-12-27.md).
- Found a second writer to FFFF B4A8: sub_23B50 reads 22 serial response bytes for request IDs 0x1FA4–0x1FB9, then creates five duplicated-byte UWORDs at FFFF B4A0–FFFF B4A8. FFFF B4A8 is built from request 0x1FAC as 0xVVVV.
- This overlaps the previously documented sub_43CA0 byte stores to FFFF B4A8[0]. Both paths remain valid; ordering and last-writer priority before the 0x5C-byte copy FFFF B4A8 → FFFF B374 are unresolved. Do not label the timing input exclusively as the 0x1FAC response or exclusively as the sub_43CA0-selected correction.
- sub_2A382 sends a related 22-byte block from FFFF B4A0 onward with request 0x1FA4. The request/response block is structurally serial-exchanged; physical field identities remain unassigned.
- FFFF B60E.bit4 is updated inversely from bit 0 of response 0x1FB9. Its downstream semantics remain open. Donor A2L's vBREFIN label at address 0x1FAC is a hypothesis clue only.
- The timing consumer still reads signed FFFF B374[0], clamps it to [-10,0], and adds it independently of the optional FFFF9B22 block gate.
- RECORD_ONLY. No ROM/LST/A2L/XML/XDF/calibration bytes, axes/scalings, tooling or work-order lifecycle changed. WO90274 remains IN_PROGRESS. Next discriminator: compare sub_23B50/sub_43CA0 caller order with the 0x21254 copy and callback dispatch; then identify the FFFF B60E.bit4 consumer.
 


## 2026-12-27 knock-processing input / DMA2 boundary checkpoint

- Published [EVIDENCE/EL19A_KNOCK_PROCESSING_INPUT_DMA2_BOUNDARY_2026-12-27.md](EVIDENCE/EL19A_KNOCK_PROCESSING_INPUT_DMA2_BOUNDARY_2026-12-27.md) and indexed it in EVIDENCE/README.md.
- Confirmed the current consumer-side sequence: sub_436F6 builds the eight-difference vector; sub_4329A filters/orders/aggregates it into FFFF1BD8 + 4*cylinder; sub_433B4 generates the paired low/high strength representations; the next comparator checks the high representation against the cylinder-specific threshold.
- Examined the FFFF895C candidate. sub_4270A/helper sub_4269C and sub_42838 calculate eight interpolated UWORD values into FFFF895C. The interrupt-side path around 0x43A94–0x43B02 invokes sub_42838 and consumes those values into other working buffers. This confirms a calculated eight-element interpolation/result buffer, but does not establish a knock-sensor acquisition source or a data-flow join into the current input block used by sub_436F6.
- Corrected the working description: calling FFFF895C a “DMA2 result” or likely knock input is not yet justified by the reviewed operand-level evidence. The physical acquisition source, units, and exact producer of the current eight-word source block remain unresolved.
- RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration values, axes/scalings, scanner/tooling, or work-order lifecycle changed.


## 2026-12-27 — FFFF1E68.bit7 producer boundary

- Published [EVIDENCE/EL19A_FFFF1E68_BIT7_PRODUCER_BOUNDARY_2026-12-27.md](EVIDENCE/EL19A_FFFF1E68_BIT7_PRODUCER_BOUNDARY_2026-12-27.md) and indexed it in `EVIDENCE/README.md`.
- Confirmed the selected Path-B startup zero-fill `[FFFF1000, FFFF2118)` includes FFFF1E68; initial bit 7 is clear on that reset route.
- Mapped independent read consumers of bits 0, 1, 2, 3, 4 and 7. The byte is a multi-bit runtime state/control field in usage, but flag names/physical meanings remain unassigned.
- The `GBR=FFFF1E54` routine reads `GBR+0x14` at 0x3C160/18C/196/1D8/2C6 and does not write it in the reviewed path. Known-base fixed-offset stores and apparent `FFFF1E63+5` candidates do not identify a bit-7 setter; false register aliases were excluded.
- Setter remains OPEN. Caller-inherited GBR contexts, dynamic/indexed stores and generic block-copy routes have not been exhaustively closed. No calibration label/scaling, XML/XDF, ROM byte or work-order lifecycle changed; RECORD_ONLY.

## 2026-12-28 — FFFF1992 initialization-latch re-entry boundary

- Published [EVIDENCE/EL19A_FFFF1992_LATCH_REENTRY_BOUNDARY_2026-12-28.md](EVIDENCE/EL19A_FFFF1992_LATCH_REENTRY_BOUNDARY_2026-12-28.md) and indexed it in `EVIDENCE/README.md`.
- Corrected the latch identity: the `FFFF1992` zero-seed selector is `FFFF1E55.bit7` (`FFFF1E54+1)), distinct from `FFFF1E68.bit7`, which gates the `0x0A0F2` lookup.
- Confirmed the updater at `calculate_state_dependent_correction_1992 @ 0x46E3E` loads `ROM[0x82D4]=0x00` and writes zero to `FFFF1992` when `FFFF1E55.bit7` is clear; otherwise it writes the bounded calculated result.
- Found a conditional writer/clearer in `INT_ATU02_ICI0A`: `0x26B08–0x26B0E` sets `FFFF1E55.bit7`; after the `FFFF1990+0x25` counter reaches at least four, the paths rejoin at `0x26BAA` and `0x26BAC–0x26BAE` clears it. The set predicate uses bit 3 of ROM-derived `0x1285C`; a separate gate reads bit 7 of `FFFF8684+6`.
- `sub_2088C` is called at `0x268DE–0x268E2` before the later set/clear logic in that ISR. Therefore the writer does not prove initialization before a callback in the same invocation; the mutation can affect later timing updates. The latch is mutable runtime state, not monotonic one-time initialization. The zero seed can be re-entered after a clear.
- Normal `Poweron_Reset` still does not establish the initial value of this RAM area; the separate conditional service zero-fill path is not proven to execute on every start. First-update state remains unresolved.
- No target-proven MBT reference or physical cylinder-TDC phase anchor was found. The `0x0A0F2` physical X-axis domain and strategy reference remain unresolved; no calibration labels/scalings were promoted.
- RECORD_ONLY. `CONTROL/WO90274.md` remains IN_PROGRESS. No ROM, A2L, XML/XDF, tooling or work-order lifecycle changed.


## 2026-12-28 — FFFF1E68.bit7 literal/indexed writer follow-up

- Expanded `EVIDENCE/EL19A_FFFF1E68_BIT7_PRODUCER_BOUNDARY_2026-12-27.md` with the full 33-site literal `GBR+0x14` store ledger and targeted indexed-alias exclusions.
- All literal stores at `GBR+0x14` resolve to non-`FFFF1E54` bases. `sub_470CC` stores via `FFFF1990+0x204`; `sub_B3064` stores via `FFFF2F00` plus `0x16B` and its field offsets; `sub_25D36` uses a reloaded `FFFF34C1` pointer with index `0x7E`.
- Excluded additional apparent `FFFF1E63` pointer stores after register reassignment in `sub_4CF88`, `sub_50106`, `sub_396CC`, `sub_65376`, `sub_83B2C`, `sub_B29C8` and `sub_C1C24`. `sub_3B2B0` writes a UWORD at `FFFF1E77–FFFF1E78`, not `FFFF1E68`.
- No bit-7 setter identified. Producer remains OPEN; bounded store-form/candidate checks do not prove absence of all computed aliases, opaque helper writes, DMA/peripheral writes or unjoined bulk copies. RECORD_ONLY; no ROM or calibration/definition changes.

## 2026-12-28 — Mode $06 / upstream A/F / DTC reconciliation

- Added [EVIDENCE/EL19A_MODE06_UPSTREAM_AF_DTC_RECONCILIATION_2026-12-28.md](EVIDENCE/EL19A_MODE06_UPSTREAM_AF_DTC_RECONCILIATION_2026-12-28.md) as an additive RECORD_ONLY checkpoint.
- Corrected the snapshot boundary: `0x2124E–0x21254` copies `0x5C` **bytes**, source `FFFFB4A8–FFFFB503` to destination `FFFFB374–FFFFB3CF`. It does not cover `FFFFB3F4–FFFFB41E` or the A2–A5 Mode $06 result words `FFFFB464–FFFFB474`; do not use it as their producer bridge.
- Kept the A2–A5 descriptor mappings: TID 0C current-cycle `FFFFB464/466/468/46A`; TID 0B ten-cycle EWMA `FFFFB46E/470/472/474`. The four TID 0B rows share completion gate `FFFFB60E.bit4`; `sub_23B50` conditionally updates this flag from response request `0x1FB9`, but no EWMA value writer/formula or cycle boundary is proven. TID 0B is therefore result-producer unresolved, not globally dormant.
- Reconciled the upstream heater path: `sub_86900` reads the selected snapshot fields, uses ROM limits `0x913C=78` / `0x913A=956`, and trips P0031/P0032 slots 186/187 through `sub_71F74`; `FFFFB536` / `FFFFB612.bit4` are monitor state, not proven heater output controls.
- Recorded the new `sub_896EE` P0131/P0132 slots 113/114 and `sub_89EA8` P0130 slot 196 calls as candidate writer-site corrections pending exact argument/branch-dominance evidence. Existing `sub_88AB4` P0133 slots 188/189 remain confirmed; slots 184/185 are separate group-0x3D records.
- Withdrew the earlier P0133 attribution at `sub_86D9C@0x87CDA`: its argument is slot 71 / P0120 (`r4=0x47`) when `r13 != 0`, otherwise `-1` (no-fault path).
- WO90377 and WO90274 remain IN_PROGRESS. No ROM/LST, calibration, XML/XDF, A2L, scanner/tool or work-order lifecycle changes.

## 2026-12-28 — BFS / ITAC / target-AFR architecture reconciliation

- Published [EVIDENCE/EL19A_BFS_ITAC_TARGET_AFR_ARCHITECTURE_RECONCILIATION_2026-12-28.md](EVIDENCE/EL19A_BFS_ITAC_TARGET_AFR_ARCHITECTURE_RECONCILIATION_2026-12-28.md) and indexed it in `EVIDENCE/README.md`.
- Consolidated the target-confirmed `0x10FEA` ECT-indexed TP-like initial value with `0x0A552` multiplicative correction: `N=floor(W×M/512)`, `FFFF84AC=N`, `FFFF8496=min(4N,0xFFFF)`; A552 raw 128 is neutral. `FFFF8496→FFFF8494` is the periodic working snapshot. Donor `mTTPINT` / pulse-width-equivalent cylinder-air wording remains comparative evidence; its 1/2048-ms scale is not promoted to target XML.
- Reconciled the gated `0x09B1E/0x0EA90` weighted ECT branch and `0x0A652/0x0EBC8/0x0EBD8/0x0EBE8` warm/cold correction branches through `FFFF1C8C→FFFF1C9E→FFFF1C9A`. FFFF1C9A remains a runtime factor with unresolved physical normalization, not proven lambda.
- Confirmed the `sub_5425C` channel normalization uses the shared `sub_223FC` seven-SHAR helper (ASR7, including the RTS delay slot), followed by the selected TP-like UWORD multiply and >>15. Preserved the separate `FFFF1D66` channel base, conditionally latched `FFFF15C8` baseline and signed `FFFF119C` difference.
- Joined the enrichment/delta path through `sub_4A784→FFFF126E→sub_543CC→FFFF1276→sub_28794→ATUII DCNT8A..D`. The timer clock is EXTAL/32 and accepted-value conversion is floor(25v/8) counts; fitted EXTAL and electrical injector-on time remain unresolved.
- Corrected the `0x8578/0x8E64` additive correction interpretation to `D=max(0,0x4B+ASR7((0xAF−U8[FFFF852A])×0x5C))`. FFFF852A is ADC0 ADDR0-derived; it is not proven battery voltage. FFFF1D6E is not assigned milliseconds/dead-time units.
- Donor Nissan BFS/ITAC/mTP100 nomenclature is not transferred. The `0x0FEE0` MAF-related candidate remains conditionally MAF-sourced and ETC-consumed, with no proven edge into `FFFF8494/FFFF1024`. Global airflow-to-load K and injector-flow constant remain NOT LOCATED.
- Target AFR/lambda conversion, STFT/LTFT limits and cylinder trims remain NOT LOCATED as physical-unit definitions. New V3 tracing establishes that `0x0AB22` survives the stock `0x8CC8=0x81` writer-selection branch, feeds `FFFF1C9C`, and through `sub_4E144` / `FFFF1C9A` reaches the per-cylinder fuel-correction calculation. Its reader applies a 130/129 hysteresis and forces the staged byte to 128 on the rich side, so treat it as a target-AFR-derived rich-operation / fuel-mode boundary rather than a proven continuous AFR setpoint. The donor `1881.6/raw` AFR conversion remains unverified on EL19A. See `EVIDENCE/EL19A_0AB22_FUEL_PATH_RECONCILIATION_V3_2026-12-29.md`. `0x102FC` remains a raw curve with donor `mTCALABF` only a low-confidence lead.
- **Lifecycle / change boundary:** RECORD_ONLY. `WO90233` remains CLOSED and `WO90273` remains IN_PROGRESS. No ROM/LST, A2L, XML/XDF, calibration bytes, axes/scalings, Findings records, tools or work-order lifecycle status changed.

## 2026-12-28 — CONSULT ignition-adjustment path checkpoint

- Published [EVIDENCE/EL19A_CONSULT_IGNITION_ADJUSTMENT_TRACE_2026-12-28.md](EVIDENCE/EL19A_CONSULT_IGNITION_ADJUSTMENT_TRACE_2026-12-28.md) and indexed it in `EVIDENCE/README.md`.
- Confirmed five sparse Consult Mode $22 descriptors (`0x1107–0x110A`, `0x113C`) all resolve to the same runtime timing byte `FFFF85CB`, the already-traced `sub_470CC` output immediately upstream of the `sub_27720` ATU-II timing path. These are diagnostic views, not independent adjustment values.
- Inspected the SCI1 request dispatcher `sub_2C2C0`: service `0x31` branches to `sub_306D0`. The handler reads selector `FFFF8005`; selectors 1–8 map to one-hot masks `0x01–0x80` which it ORs into `FFFF9BD4`, while selectors 9–12 are rejected. It stages request bytes `FFFF8006/FFFF8007` at `FFFF326D/FFFF326E` and, when `FFFF298C==1`, combines them into UWORD `FFFF331C`. It returns a positive `0x71` response.
- The SCI-side service-0x31 handler is a real diagnostic-control candidate, but no selector meaning, unit, degree conversion, ±2° clamp, or def-use edge from `FFFF331C` into `FFFF1992`/`FFFF85CB`/ATU-II timing is established. The CAN1 receive/callback path remains separate; no handler identity for Work Support `TARGET IGN TIM ADJ` has been proven.
- Downgraded the apparent `0x8268 = 2` / donor `mADVADH` alignment to an unproven donor coincidence: the scalar-alignment audit contains no target scanner candidate or direct-width reader evidence there. Donor `vADVADJ` RAM symbols/addresses remain non-transferable.
- Factory service information's `TARGET IGN TIM ADJ` Work Support item remains corroborating service context only; the old `0A 82 xx` Active Command sequence is protocol-distinct and not established as f501's transaction.
- The requested ±2° adjustment function, raw count-to-degree conversion, point of application, and persistence behavior remain OPEN. No calibration XML/XDF, ROM, A2L, listing, tool, or live-ECU changes; RECORD_ONLY.


## 2026-12-28 — ignition floor-input producer and installed-map range refinement

- Corrected WO65062's `sub_471D4` access direction: `0x471DA` reads `FFFF1CCF`, `0x471DC` writes it to `FFFF85CD`, and RTS delay slot `0x47224` reads the byte back. This is a snapshot copy, not a slew-step calculation; the earlier `0x84C3` arithmetic attribution is withdrawn.
- Established the structural floor-input source chain: filtered ADC2/NTC path `FFFF99A5 → FFFF98EF → callback 73 / sub_463E4 → FFFF1D39 → FFFF1CCF → FFFF85CD → FFFF85A5`, with the two intervening structure-copy operations and offsets documented in WO65062 and the timing-path report.
- The source correction is IAT-dependent, not AN27 coolant. Its known pre-cap output is below 20 raw counts; no complete alternate-writer census or exact snapshot age is claimed. The earlier `FFFF85C4 → FFFF859C` mirror precedes the callback sweep's final `FFFF1D12 → FFFF1CA8` snapshot.
- Compared stock and installed `f501_MOD.bin`: each of the three surfaces `0x09B2E/0x09C2E/0x09DAE` has low-seven-bit range 46–70 stock and 46–98 installed. The known floor input is below the minimum map payload, so the first floor does not clip the traced producer path to zero. Under same-snapshot/no-alternate-writer conditions, first-floor delta is one-for-one with map delta.
- This is a conditional first-floor result, not a degree scale or final spark prediction. Later mode selection, slew/bounds, knock clamp, state composition and output overrides remain in the chain. Physical crank phase, dwell and coil-output mapping remain open.
- RECORD_ONLY. No ROM, calibration, A2L, XML/XDF, axes/scalings or tool changes; WO90274 remains IN_PROGRESS; integration gate remains UNLOCKED.


## 2026-12-29 — FFFF1D46 producer and qualification-state follow-through

- Published [EVIDENCE/EL19A_FFFF1D46_PRODUCER_DOMAIN_TRACE_V1.md](EVIDENCE/EL19A_FFFF1D46_PRODUCER_DOMAIN_TRACE_V1.md) and linked it from `CONTROL/WO65064.md` Checkpoint 9. FFFF1D46 is initialized from ROM[0x095A6]=4007; the corrected direct xref has callback stores at 0x6AD3A/0x6AE6A/0x6AE86/0x6AE8E. The 0x6AD3A sub_6ABAA path is disabled on pinned f501 by ROM[0x87C8].bit7=0.
- On the pinned target, loc_6AD44 follows loc_6AD76. Its fallback/exception path derives and bounds FFFF1D46 using snapshot inputs FFFF84FE/FFFF8504/FFFF8512/FFFF851C plus FFFF128A and ROM gates 0x8BFD/0x8BFE. The fallback result is bounded by ROM[0x095B4]=789 (lower floor) and ROM[0x095A6]=4007 (upper cap); the callback's normal interpolation path writes other state and does not itself update FFFF1D46.
- Reconciled the qualification consumers: sub_6758C compares FFFF1D46 with ROM[0x96CA]=2813 to set internal FFFF1DC1.bit1 / FFFF1DE1.bit5 state under its gates; sub_40790 uses ROM[0x974C]=0 for a conditional zero-state check. Neither path establishes a physical actuator or engineering unit. The physical domains of the snapshot inputs and FFFF128A remain unresolved.
- Added an explicit endpoint-polarity erratum to `EVIDENCE/EL19A_WO90224_TRACE_V1.md` and corrected its TSV companion: 0x095B4 is the 789 lower floor, and 0x095A6 is the 4007 upper cap. Indexed both reports in `EVIDENCE/README.md`.
- No ROM, XML/XDF, axes/scalings or calibration payload was modified.

## 2026-12-29 — snapshot-filter and P1715 lower-threshold source-domain reconciliation

- Published [EVIDENCE/EL19A_FFFF8564_8572_857C_128A_DOMAIN_TRACE_V1.md](EVIDENCE/EL19A_FFFF8564_8572_857C_128A_DOMAIN_TRACE_V1.md) and indexed it in `EVIDENCE/README.md`; cross-linked it from `CONTROL/WO65064.md` Checkpoint 10.
- Resolved FFFF8564 and FFFF8572 as first-copy / ROM-0x8E22 weighted-filter state words fed by FFFF8562 and FFFF8570 respectively. Their candidate source recomputation paths are skipped on pinned f501 by ROM[0x8CD3].bit7=1.
- Resolved FFFF857C as a filtered fixed-point output derived from signed D32[FFFF34A8] by sub_36012; physical source and units remain unknown. The related FFFF856C/FFFF850C state is associated with the existing QH0/operating-torque query path, without a unit assignment.
- Resolved callback-local FFFF128A construction: it selects between max(0,(FFFF8510×FFFF1584>>10)-600) and max(0,(FFFF13D8×25>>3)-600). The callback updates FFFF1584/1586 by rate-limiting sub_21AC0(0x19,FFFF1914) with ROM steps 0x9298/0x929A, and locally sets FFFF1FBA=0x64 on the identified bit-state mismatch. Physical units and the FFFF1FBA reset/clear lifecycle remain open.
- Corrected the prior P1715 event-source interpretation in `EVIDENCE/EL19A_WO90232_P1715_QUERY_SOURCE_LINEAGE_V1.md`: raw opcode E2 00 is immediate zero, so target-compatible event 0x4A80 / sub_B38B2 clears FFFF8562/FFFF8570 to zero; the 0x4A60 / sub_B3864 route is blocked by ROM[0x87C8].bit7=0 on pinned f501. No 0x8000 seed is established.
- No ROM, XML/XDF definitions, axes/scalings or calibration payload changed.

## 2026-12-29 — FFFF1914, FFFF1FBA and FFFF34A8 source/lifecycle follow-through

- Published [EVIDENCE/EL19A_FFFF1914_1FBA_34A8_SOURCE_RECONCILIATION_V1.md](EVIDENCE/EL19A_FFFF1914_1FBA_34A8_SOURCE_RECONCILIATION_V1.md) and indexed it in `EVIDENCE/README.md`; linked it from `CONTROL/WO65064.md` Checkpoint 11.
- Resolved `FFFF1914` as event-record payload data. In the first phase of `callback_process_records_dispatch_30`, event 0x4A80 / `sub_B0F3E` sources it from `FFFF2F00+0x19D`; event 0x2EC0 / `sub_B199A` sources it from `FFFF2EE4+0x1C7`. The second phase has conditional 0xFFFF sentinel writers for events 0x4A80 / `sub_B38B2`, 0x2E80 / `sub_B3A0E`, and 0x2EC0 / `sub_B3A74`. Upstream creation of the event-buffer bytes remains unresolved.
- Resolved the `FFFF1FBA` clear/expiry mechanism: callback slot 12 sets `FFFF1F9A+0x20` to 0x64 on a bit-state mismatch; `INT_ATU31_IMI3A` decrements every nonzero byte in `FFFF1F9A..FFFF20A3` during its maintenance sweep. The `FFFFB61C` counter's repeat/re-arm timing remains unassigned, but decay-to-zero is established.
- Resolved `FFFF34A8`'s direct writer and arithmetic: `sub_BF13C` forms a signed Q16 blend with `q=ROM[0x9208]=0xD405`, retaining 82.8201% of the previous state and contributing 17.1799% of `FFFF2150+0xAC8`, with signed saturation and anti-stall correction. The alternate `FFFF84EA -> AC8` target-generation formula is skipped on f501 because `ROM[0x8399]=0x3B` has bit3 set; active AC8 source/initialization remains unresolved.
- Corrected all prior second-phase event-ID references: `0x4A80 -> sub_B38B2` (target-compatible subject to FFFF361C.bit2=0), while `0x4A60 -> sub_B3864` (blocked by 87C8 bit7=0). First-phase payload handlers are distinct: `0x4A80 -> sub_B0F3E`, `0x2EC0 -> sub_B199A`.
- No ROM bytes, XML/XDF definitions, table axes/scalings or calibration payloads changed.

## 2026-12-29 — FFFF85AC effective-address and snapshot-copy reconciliation

- Reconciled the SH7058 GBR-relative `mov.w` encoding: `C1 1E` with GBR=FFFF8534 targets FFFF8570 (+0x3C effective bytes), and `C1 17` targets FFFF8562 (+0x2E). `sub_69B24:0x69B6E` and the second-phase event handlers' zero stores affect FFFF8570/FFFF8562, not FFFF85AC. The event-ID mapping remains `0x4A80 -> sub_B38B2` and `0x4A60 -> sub_B3864` (blocked on pinned f501).
- Confirmed the distinct FFFF85AC snapshot source: `sub_20DCE` at 0x20F08 calls `sub_21FFC` with source FFFF85C4, destination FFFF859C, and length 0x28. Source FFFF85D4 at offset +0x10 therefore mirrors to FFFF85AC at offset +0x10.
- Re-read `sub_3470C`: U16[FFFF8596] is shifted right four into R13, then shifted right once more at 0x34758 before writing FFFF85D4 at 0x3475C. The stored value is `U16[FFFF8596] >> 5`, not `>> 4`. Timer/counter ancestry remains established, but physical timebase and RPM conversion remain unresolved.
- Corrected the current query-RAM V1/V2/V3 records, current V7 helper-axis crosswalk, CD56 axis/query reconciliation, snapshot/query domain map, ETC batch note, WO90090, WO90091, WO90043, WO90228, and WO90228 residual-endpoint V7. Earlier four-writer FFFF85AC attribution is withdrawn; no global alternate-writer negative is claimed.
- No ROM, XML/XDF, axes/scalings, or calibration payload changed.

## 2026-12-29 — bounded FFFF1914 event-buffer and AC8 source follow-through

- Expanded `EVIDENCE/EL19A_FFFF1914_1FBA_34A8_SOURCE_RECONCILIATION_V1.md` with section 7. Exact FFFF1914 payload consumption is confirmed from FFFF2F00+0x19D/+0x19E (event 0x4A80) and FFFF2EE4+0x1C7/+0x1C8 (event 0x2EC0); the bounded target-side writer search did not locate the population of those exact bytes. Nearby handlers and same-displacement writes were excluded with their actual bases/offsets.
- Clarified FFFF2150+0xAC8: its candidate formula/store at 0xBF16E is disabled on f501 by ROM[0x8399].bit3, but the subsequent AC8 read in sub_BF13C remains active and feeds the signed Q16 FFFF34A8 filter. Active f501 producer/initialization for AC8 remains unresolved.
- Cross-linked the bounded result from `CONTROL/WO65064.md` Checkpoint 12 and indexed it in `EVIDENCE/README.md`. No ROM, XML/XDF, axes/scalings or calibration payload changed.

## 2026-12-29 — final event-bank pointer boundary

- Extended `EVIDENCE/EL19A_FFFF1914_1FBA_34A8_SOURCE_RECONCILIATION_V1.md` with the final source-bank pass: `sub_6DC30` does not write the FFFF1914 event payload field; `sub_20C54` supplies `FFFF2EE4` to a 62-entry callback table and visibly updates `+0x354/+0x358`, while an indirect callback write to `+0x1C7/+0x1C8` remains possible but unproven.
- Retained the event payload source as unresolved and specified the next bounded step: audit only the `off_21760` callbacks that actually consume the inherited `R8=FFFF2EE4` pointer for an exact store to `+0x1C7/+0x1C8`. Avoid broad whole-ROM rescanning.
- `FFFF2150+0xAC8` is an active read into the FFFF34A8 Q16 filter; its obvious target-generation store is gated off on f501, so active f501 provenance remains unresolved.
- No ROM, XML/XDF definitions, axes/scalings or calibration payloads changed.

## 2026-12-29 — inherited-R8 event-bank callback audit

- Completed the bounded review of all 62 callbacks in `off_21760` invoked by `sub_20C54` with `R8=FFFF2EE4`. Only five callback bodies contain reachable direct R8 operations, and each saves then replaces the inherited value before reading R8; the other 57 have no reachable direct R8 operand.
- Resolved all three indirect call sites in the callback at `0x6C550` while inherited R8 remained live: `0x6C6C4/0x6C702 -> sub_21AC0` and `0x6C9B4 -> sub_22F80` (the latter recovered from a local stack slot written with pointer `0x22F80` at `0x6C780`). Relevant direct callees, including `sub_231C8`, do not read inherited R8 before replacing it.
- The recognized direct-call helper walk covers 361 unique routines and found no inherited-R8 read. Residual boundary: 55 opaque/computed indirect calls elsewhere in the helper graph were not all resolved; no global alias or bulk-copy writer exclusion is claimed.
- No producer for the event-payload source bytes `FFFF2F00+0x19D/+0x19E` or `FFFF2EE4+0x1C7/+0x1C8` was found. Keep that upstream source OPEN and retain the existing no-units disposition.
- Detailed report: `EVIDENCE/EL19A_FFFF1914_1FBA_34A8_SOURCE_RECONCILIATION_V1.md` section 10; `CONTROL/WO65064.md` Checkpoint 14. RECORD_ONLY: no ROM/LST, calibration, XML/XDF, axes/scalings or payload changed.


## 2026-12-29 — fixed-offset event payload producer follow-through

- Extended `EVIDENCE/EL19A_FFFF1914_1FBA_34A8_SOURCE_RECONCILIATION_V1.md` with section 11 and `CONTROL/WO65064.md` Checkpoint 15.
- Mapped the two event words to effective RAM addresses `FFFF309D/FFFF309E` and `FFFF30AB/FFFF30AC`. No direct absolute-address code xrefs were present. The fixed `0x19D` accesses are reads in `sub_B0F3E` and `sub_B1726`; `sub_B1726` derives data to separate destinations. `sub_B199A` reads the `0x1C7/+0x1C8` word through a `+0x1C3` base displacement.
- Audited the visible `sub_21FFC` callsites and the named `copy_longwords_by_size` / `sub_22008` paths; their source/destination ranges do not overlap either event-payload address. Two table-driven packers in the `0xB6Axx/0xB6Bxx` region accept caller-supplied `R13` destinations, but no caller was joined to either payload location.
- **Disposition:** event-buffer population remains OPEN. This is a bounded fixed-offset/named-copy result, not a global negative for computed aliases, other copy helpers, DMA or external writers. No physical units or sensor identity assigned. RECORD_ONLY; no ROM/LST, XML/XDF, axes/scalings or calibration payload changed.


## 2026-12-29 — UpRev-selected 0x9746–0x9752 target-role label correction

- Reconciled the seven UpRev aliases against the target traces in `CONTROL/WO65064.md` Checkpoints 8–12 and the +0x606 caller follow-through. The block is target-supported as a QH0 / operating-torque correction-state parameter set, not as a demonstrated vehicle-speed-limiter block.
- In `sub_6B484`, ROM[0x9746]=10 scales the accumulator update term and ROM[0x9748]=50 scales the proportional/output term; ROM[0x974E]=14500 seeds/reseeds +0x606; ROM[0x9750]=2000 and ROM[0x9752]=50 form the reference and one-sided reseed boundary. Separate `sub_40790` consumers use 0x974A=0xFFFE and 0x974C=0 as guarded comparison constants.
- Updated the seven 1D labels/descriptions in `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`. UpRev symbols remain as explicitly identified aliases, while target titles describe the traced EL19A roles. Read-back verified all seven entries; 1D/raw-UWORD/big-endian structural fields were preserved.
- Commit: `b83349659d72c548167d06c1796f4830b8e41870`. No ROM bytes, calibration values, axes or scalings changed. The physical domain of FFFF850C/FFFF8510/FFFF1D46 and the final actuator endpoint remain unresolved; no engineering speed/torque units are assigned.

## 2026-12-29 — QH0 reference-domain and +0x604 downstream integration

- Integrated the source/query relationship for the corrected seven-scalar block into `CONTROL/WO65064.md` Checkpoint 17. `U16[FFFF850C]` is the 96-byte snapshot mirror of `U16[FFFF856C]` (`sub_20DCE`, `FFFF8534 -> FFFF84D4`, +0x38); `sub_36012` derives `FFFF856C` from signed `D32[FFFF34A8]` using fixed-point arithmetic and ROM coefficient `U16[0x9534]=0x4937`. This is a QH0-associated derived state, not a proven vehicle-speed channel.
- Preserved the distinct `FFFF857C -> FFFF851C` filter/snapshot path. `FFFF34A8` is a Q16-filtered persistent internal state; the alternate target writer for `FFFF2150+0xAC8` is gated off on pinned f501, while the active filter read remains. Its live source/initializer is unresolved.
- Added the `sub_C27A6` consumer (`0xC27C2`): signed `D32[FFFF34A8]` compared with `U32[0x9980]`, conditionally setting `U8[FFFF3502].bit7`. This is internal qualification/status, not a physical actuator endpoint.
- Reconciled the downstream `+0x604` branch against closed WO90235: `+0x5EE` feeds internal numeric correction and status/qualification states; `+0x5F0` remains a bounded direct-reader negative. No physical command/MMIO sink has been established.
- No XML, ROM bytes, calibration values, axes or scalings changed. Next discriminator is a bounded target-side producer/alias audit of `U32[FFFF2150+0xAC8]`; dynamic/indexed/callback destinations remain the unresolved boundary.
- Derived the absolute EA for the unresolved filter target `U32[FFFF2150+0xAC8]`: `FFFF2C18` (four-byte span `FFFF2C18–FFFF2C1B`). This is a search anchor only, not a new writer/reader proof; the active f501 producer remains unresolved.


## 2026-12-29 — QH0 correction scalars refined to PI-like target roles

- Refined the seven V23 definitions at 0x09746–0x09752. Target arithmetic now appears explicitly in the labels/descriptions: 0x09746 is the integral-term accumulator-update coefficient; 0x09748 is the proportional-term output coefficient; 0x0974E is the integrator seed/reseed; 0x09750 is the raw correction reference operand; and 0x09752 is the one-sided integrator reseed boundary. 0x0974A and 0x0974C remain guarded signed-domain / zero-state qualification constants.
- Used “PI-like” rather than asserting a fully characterized PI controller. The arithmetic establishes I-like accumulation and a P-like correction term, but physical input domain, coefficient normalization, complete anti-windup behavior and physical output remain unresolved.
- Cross-referenced the donor A2L integral/proportional parameter family as architectural corroboration only. The donor descriptions aligned to 0x09746/0x09748 conflict with the EL19A target reader roles; the UpRev symbols remain aliases, not adopted target semantics.
- Distinguished Nissan patent US6276333B1's QH0 first-order weighted-lag form from the separate PI-like scalar arithmetic. The FFFF34A8 Q16 blend resembles the patent's broad first-order filter structure and supports the QH0 family context; it does not prove identical variables or physical units for the 0x09746/0x09748 pair.
- Updated only title/description text for the seven existing XML entries. Read-back verified their addresses, 1D type, uint16/UWORD storage, big-endian order, 1×1 dimensions, Raw_UWORD identity scaling, and retained UpRev alias strings. XML commit: 37ef8a7d6bc8670992f63dc71a4a7817b8a41a0c.
- Recorded the terminology refinement and the superseded earlier field-role uncertainty in CONTROL/WO65064.md Checkpoint 18. Work-order commit: 00f50f166030d695501cd053634e30aa0ae5ddc7.
- No ROM bytes, calibration values, axes/scalings, or tuned-image payloads changed; no physical torque/speed units or final actuator endpoint assigned.


## 2026-12-29 — donor PI-family reconciliation and EL19A conditional integration

- Compared the donor LV/RV PI families (integral/proportional gains and integral min/max) against the EL19A scalar-alignment candidates. The candidate offsets remain unresolved or byte-mismatched: mINTEGLV/mINTEGRV -> 0x094AC/0x094AE (raw 19/17); mPROPGLV/mPROPGRV -> 0x09657/0x09659 (raw 393/299); mINTMAXLV/mINTMAXRV -> 0x0906C/0x0906E (raw 1298/58163); mINTMINLV/mINTMINRV -> 0x09070/0x09074 (raw 65454/14828). These are not promoted as target PI bounds or gains.
- The bounded V22 absolute-literal inventory has one record for 0x0906C and none for 0x09070/0x0906E/0x09074 or the 0x094AC/0x094AE/0x09657/0x09659 candidates; 0x0973E has one literal-load record. This is not a global negative for indexed/computed/copy aliases.
- Target arithmetic remains proven at 0x09746=10 and 0x09748=50. In sub_6B484, U16[FFFF1054+0x606] is conditionally held when the existing S16[FFFF1054+0x604] exceeds S16[FFFF1D72], reseeded to 14500 when d=2000-U16[FFFF850C] exceeds 50, or updated by +10*d with U16 saturation. The common output is trunc0(I/10)+50*d with signed-16 saturation. FFFF864A.bit7 separately bypasses the integrator update.
- FFFF1D72 is map-derived (0x0CD56 result minus 0x8000, bounded by FFFF164C), not a donor static integral-max scalar. FFFF164C is produced by the separately gated QH0 map/blend path in sub_6B160; the optional limiter in sub_6AF84 is bypassed on f501 by ROM[0x8CBE]=0, so that helper is identity on this build. Do not misstate FFFF164C as an immutable ROM constant.
- Disposition: EL19A shows a one-sided conditional-integration / anti-windup-like hold and arithmetic storage saturation, but no donor-equivalent symmetric calibrated integral min/max pair or back-calculation feedback has been demonstrated. Physical units and actuator endpoint remain unresolved.
- Detailed comparison: CONTROL/WO65064.md Checkpoint 19. No XML or ROM/calibration bytes changed.


## 2026-12-29 — MAF / operating-model / fuel / A/F chain reconciliation

- Published `EVIDENCE/EL19A_MAF_OPERATING_MODEL_FUEL_AFR_CHAIN_RECONCILIATION_2026-12-29.md` and indexed it in `EVIDENCE/README.md); added the corresponding additive checkpoint to `CONTROL/WO90273.md`. The note reconciles the user-supplied `gem 12 29.txt` against the committed target traces and marks the remaining evidence boundary without repeating prior scans.
- The new `sub_37424` trace supersedes the broad earlier negative that ADC4 / `0x0FEE0` has no connection to a normal running calculation: `0x0FEE0) → filtered `FFFF1810) → target/actual comparison contribution `FFFF1814) → `FFFF183C) → gated main branch of `sub_37424) using `0x094EE). `FFFF183C = max(0, FFFF1814 + FFFF1CD4 - 1)`. The physical sensor bridge, signal units, and meaning of `FFFF1820) / `FFFF1CD4) remain unresolved.
- `sub_37424) is callback entry 3 after `sub_369D0). `FFFF9984 != 0) selects the main operating-accumulator branch; zero selects the `0x10FEA) ECT fallback. The raw selector semantics are unresolved; do not name this an open-loop/closed-loop switch.
- The confirmed common output is `FFFF84AC = min(65535, floor(r6 × U8[FFFF18DC] / 128))`, with one established direct writer at `sub_37424@0x375CC). Withdraw the earlier `sub_28C5A) second-writer attribution. Keep `FFFF84AC), `FFFF8496) calculated load/PID 0x04, and `FFFF84A8) PID 0x10 reporting distinct.
- `0x094EE=27891) has Q15 value 0.85116577 and is now best described as an **Operating-Model Q15 Gain**. The physical units and a conventional global airflow-to-load K / injector-flow interpretation are not established. The V23 `KCONST — Base MAF-to-TP Fuel Constant` title is stale and requires a later authorized XML correction; no XML change was made here.
- Integrated the later `EVIDENCE/EL19A_0AB22_FUEL_PATH_RECONCILIATION_V3_2026-12-29.md`: it supersedes V2's broad no-varying-fuel-path conclusion. `sub_4E24C@0x4F6C4) writes a map-derived UWORD to `FFFF1C9C); stock `ROM[0x8CC8]=0x81) skips the alternate `sub_4E0E4) writer, so the map-derived coefficient survives into `sub_4E144) → `FFFF1C9A) → `sub_5425C). The map is a rich-operation / fuel-correction threshold surface, not a proven continuous AFR setpoint; `1881.6/raw` remains donor-only.
- `FFFF1C9A) is a bounded/sentinel-capable derived control word, not a proven lambda value. Its `>0x4000) branch also influences the `0x0F050) shared channel-0 reference path; `0x09796) can influence the `FFFF1540) scale used to calculate `FFFF1598), which is reused by four weighted channel candidates.
- The closed-loop A/F target scheduler (`0x09106) / `mABFCMPV`, `0x0F692), `0x0F6B2), `0x0F6D2), `0x0F7F2)) remains distinct from the fuel-correction path until an exact target-side join to `FFFF1C9A) / `sub_5425C) is established. The `0x102FC) sensor-conversion candidate retains its physical query/output boundary.
- The proposed `loc_379B0) → `FFFF18DC) producer relationship for `0x0A552) remains a named bounded discriminator: the current `FFFF84AC) trace still calls the active `FFFF18DC) producer/meaning unresolved. Do not claim the exact `0x0A552) → `FFFF18DC) → `FFFF84AC) edge closed until that writer/gate/query contract is recorded.
- Next work should reuse the new reports and target callsites; no broad scanner, selector-4, `0x0FEE0) grid, `FFFF183C), `sub_37424) writer, `FFFF1C9A), or `FFFF1598) reference scan should be repeated. WO90273 remains **IN_PROGRESS**.
- RECORD_ONLY: no ROM, LST, A2L, XML/XDF, calibration values, axes/scalings, or work-order lifecycle changes.


## 2026-12-29 — closed-loop A/F PI calibration-input map

- Published and indexed EVIDENCE/EL19A_AF_PI_CALIBRATION_INPUT_MAP_AND_CONTROLLER_RECONCILIATION_2026-12-29.md (blob SHA-1 0099e4143426b7b27057e5ee8e442822ffccd428).
- Adopted the Gemini operating identification of sub_56B3C as the EL19A closed-loop O2/A/F PI controller and mapped its direct calibration-call structure using the pinned WO90201 target trace.
- 0x10A54 / 0x10A64 are separate eight-UWORD_BE integral-rate schedule roots, with identical stock payloads [10,10,17,25,27,25,24,22], shared axis base 0x0FB22, separate calls at 0x56D34 / 0x56D48, and result staging at FFFF8BDC / FFFF8BDA.
- Integrated the distinct two-channel correction-output path to FFFF2118 / FFFF211A: 0x6400 unity reference, channel bound pairs at 0x14EF4/0x14EF8 and 0x14EF6/0x14EFA, 75%/125% clamp words 0x09180/0x0917E, prior-state snapshot at FFFF2134/FFFF2136 and status outputs FFFF8C14/FFFF8C15.
- Adopted 0x14EE2 → FFFF8ACA as an A/F/STFT arbitration input per the newer Gemini operating interpretation. Kept it distinct from the direct integral-rate maps and did not reassign it to ignition/knock.
- Recorded the adjacent 0x0E860 / 0x0E878 / 0x0E880 / 0x0E888 / 0x0E898 factor group as a separate FFFF124C/per-channel fuel-timer support branch, not as a proven direct P-gain map.
- Working distinction remains: A/F PI (sub_56B3C), A/F/STFT arbitration (sub_55518 / sub_553B8 / sub_55F20), QH0 PI-like control (sub_6B484 / 0x09746 block), and the seven provisional donor Nissan servo PI candidates are separate families.
- Remaining focused target trace: extract the P-term error operand and ROM coefficient, follow the integral-rate map results through their in-function application, and join the banked PI outputs into STFT and the Gemini-identified LTFT update path at sub_915A4. Physical units remain Raw where unproven.
- WO90390 updated with this checkpoint (blob SHA-1 c08a47ec9c5a05ea8d452084ede8bbcf512465c3; commit 2cd5d31f8676dc5adff9bf22f0b39738b45bbb63). Evidence README update blob SHA-1 6cf42dba5a45e4c98a06d479f742429629ad8213 (commit 81972f60c393d1a8ca17d340125944a2feb0a84a).
- RECORD_ONLY. No ROM/LST/A2L, XML/XDF, axes/scalings, calibration values or tooling changed.


## 2026-12-29 — A/F PI P-term, conditional integrator and STFT Bank 1 handoff

- Published EVIDENCE/EL19A_AF_PI_P_TERM_INTEGRATOR_AND_STFT_HANDOFF_TRACE_2026-12-29.md (blob SHA-1 005022b0cc71b363e11ddd7bac40c5b7530721ba).
- Traced the P-side block inside sub_56B3C: signed error words at FFFF1054+0x420/+0x422, ROM[0x8C8A]=10 combined with immediate 50 to form the 500 shaping term, and ROM[0x89E2/0x89E3]=120 gain bytes followed by division by 100. The exact target register flow uses D422=abs(e422)+500 as the R0 divisor for both normal P divisions; the first P branch's zero guard tests D420. This asymmetry is intentional to preserve in the evidence until upstream channel/error construction explains it; do not replace it with two independent denominators.
- Traced the integral increment terms from U8[FFFF1054+0x38F/+0x390] (the 0x10A54/0x10A64 map outputs), ROM[0x8D5F/0x8D60]=36 and U16[FFFF1054+0x62E/+0x630], with signed division by 125. The two snapshot-aware hold/admit states compare FFFF2134/FFFF2136 against 75%/125% endpoints and are stored at FFFF8C14/FFFF8C15.
- Confirmed longword accumulators at FFFF1688/FFFF168C (+0x634/+0x638), combined P outputs at FFFF1692/FFFF1694 (+0x63E/+0x640), and P plus accumulator/200 results at FFFF1696/FFFF1698 (+0x642/+0x644). Corrected the register-flow interpretation: R1 at the first combine helper call is the first accumulator sum, not a prior divide remainder.
- The final bounded PI output words FFFF2118/FFFF211A are written by the existing clamp stage. The target Bank 1 STFT handoff is now closed: loc_55264 calls sub_55518 and the selected/calculated factor is written to FFFF1C6C, with the alternate FFFF33CC override path preserved.
- FFFF1C6E Bank 2 STFT writer and the exact LTFT commit into FFFF1C82/FFFF1C84 remain open. Keep Gemini's sub_915A4 LTFT-updater designation as the working model; this record only says the specific persistent commit pointer/store has not yet been joined in the examined direct body/caller path.
- Updated CONTROL/WO90390.md with this checkpoint (blob SHA-1 13646228ccfc60d82d6db35f38cfc41c6fb2e3f4; commit 96a3eed13faa5a1370487b775a4b66fbe3f2d471) and indexed the new report in EVIDENCE/README.md (blob SHA-1 b11f20fcf37fb635d55431703d615f836c2bce0b; commit f8041d5d7091caf802d080390698dbf4ccc5a149).
- RECORD_ONLY. No ROM/LST/A2L, XML/XDF, axes/scalings, calibration values or tooling changed.


## 2026-12-30 — Integrated ROM cartography V1

- Imported all 93 entries from root `rom cartography.zip` (blob SHA `03b91a4a9bebaea11ea0f722412a8bd485ad25ea`, 122,937 bytes) into `EVIDENCE/ROM_CARTOGRAPHY_2026-12-29/`; the original archive remains unchanged.
- Published `EVIDENCE/EL19A_ROM_CARTOGRAPHY_INTEGRATED_ATLAS_V1_2026-12-30.md` and `EVIDENCE/EL19A_ROM_CARTOGRAPHY_INTEGRATED_REGION_REGISTER_V1_2026-12-30.tsv`.
- Consolidated physical regions R01–R31, the 22 unchanged main-app zones, calibration-linked pathways, Z17 monitor districts, Mode $06 descriptors and Z20/Z21 HCAN1 transport.
- Reconciled package conflicts against later main evidence: `0x0FEE0` is 64 UWORD entries / 128 bytes, not 32; the later target row-0 Mode $06 trace supersedes the earlier no-row-dump status for row 0 only.
- Documentation/evidence indexing only. No ROM, calibration XML/XDF, axes/scalings, ECU state, tools or work-order lifecycle changed.


## 2026-12-30 — V23 → V24 root-definition integration ledger

- Published `EVIDENCE/EL19A_V23_TO_V24_ROOT_INTEGRATION_LEDGER_V1_2026-12-30.md` and its 572-address TSV companion. Both files were read back from main.
- Compared current V23 blob `0b1d71772b3afe63f6e91035ee4206c828225538` (499 roots / 462 axes; 330 2D, 66 3D, 103 1D) with V24 preview blob `82c2cbc94e63d36c581bd2e9d872c773144096b7` (545 roots / 504 axes; 362 2D, 71 3D, 112 1D).
- The union contains 572 root addresses: 472 shared, 27 present only in current V23 (restore rather than silently drop), and 73 V24-only additions. Among shared roots, 43 have a description/attribute/scaling/axis difference. Integration dispositions: 529 KEEP, 35 MERGE, 8 CORRECT, 0 HOLD.
- Preserved the completed target-side/end-to-end working conclusions as the controlling interpretation baseline (WO90390/Gemini notes). The ledger is an XML integration reconciliation, not a new blanket function-analysis pass. Important corrections include 0x0AB22 raw rich-operation contour (not target AFR scaling), 0x0D8D6 latest mTENGMAP working identity with its V23 raw query grids restored, 0x0DAD6 selector-row bank, 0x0F426 internal-qualification curve, and 0x12844 exact 84-byte SupMask vector.
- V24 remains a noncanonical preview. This was RECORD_ONLY: no XML/XDF, ROM, calibration values, axes/scalings in the source definitions, tooling, workflow, or work-order lifecycle changed. XDF regeneration, application validation, regression and release approval remain open.


## 2026-12-30 — WO90392 V24 reconciled definition integration started

- Created and claimed `CONTROL/WO90392.md` (IN_PROGRESS/P1) as the distinct broader integration work order. It consumes the 572-address reconciliation ledger and WO90390's completed software operating paths; it does not repeat blanket end-to-end function analysis.
- Current source counts: V23 499 roots / 462 axes; V24 preview 545 roots / 504 axes; union 572 roots (472 shared, 27 V23-only, 73 V24-only).
- Preflight defect: the V24 preview XML `xmlid` and companion XDF `fileversion`/`deftitle` still say V23. The generated XDF source comment points to the V24 preview XML and records source SHA-256 `0ce35dadb9206ad364b5873cd5b30dd9196d018f142b7f5f52ce2099125154e0`; it contains 433 XDFTABLE +112 XDFCONSTANT roots, so it is still only the 545-root preview.
- The legacy `xdf-el19a-v23-bridge.yml` and `test_xdf_el19a_bridge.py` assert historic 378/385 V23 staging counts and old source hashes. WO90392 will use a separately versioned V24 validation path and the direct workbench XML-to-XDF converter, preserving the old V23 fixture contract.
- The integration gate was read as UNLOCKED before publication. This is a preflight/documentation checkpoint only: no XML/XDF, ROM, calibration values, build scripts, tests or workflow changed; V23 remains canonical.


## 2026-12-30 — Reconciled V24 definition candidate built and first automated validation passed

- Under `CONTROL/WO90392.md`, built `CALIBRATIONS/EL19A_8CMCKRN5_curated_v24.reconciled.preview.xml` from exact current V23 plus the 572-address integration ledger. Final root inventory is 572 unique addresses: 139 1D, 362 2D, 71 3D; 504 nested axes (238 address-backed, 266 static). All 27 V23-only roots were restored and all 73 V24-only additions retained.
- Applied address-ledger corrections including 0x0AB22 Raw_UBYTE rich-operation/fuel-correction contour (not continuous target AFR), 0x0D8D6 mTENGMAP plus original raw 0..61440/4096 query grids, 0x0DAD6 selector-row bank, 0x0F316/0x0F31A split curves, 0x0F426 internal qualification Raw_UBYTE, 0x12844 exact 84-byte static SupMask, 0x094EE Operating-Model Q15 Gain, and raw/sample-index presentation for 0x0FEE0 pending physical MAF bridge. All root titles have Nissan prefix.
- Generated `CALIBRATIONS/EL19A_8CMCKRN5_curated_v24.reconciled.preview.xdf` directly from the candidate XML with `tools/nissan_sh705x_workbench.py xml-to-xdf`; committed the generated source/output manifest `CALIBRATIONS/EL19A_8CMCKRN5_curated_v24.reconciled.preview_manifest.json`.
- Exact output hashes: XML SHA-256 `fe8c65338979b9ef9b9c6ad379a31e366ee5815972febced3831bdc7b8aeb2ce`; XDF SHA-256 `306a6cb62b85b70dcb73fc451d1493a9453a9fe861d633f7c53d4f592ca6472c`. XML validator: 0 errors / 0 warnings; root overlaps 0; 810 ROM extents within the pinned 1 MiB f501 ROM; XDF parser sees 572 items / 504 axes. Two XDF conversions were byte-identical.
- Dedicated V24 Actions run [52692786485](https://github.com/ihatealladvertising/EL19A-/actions/runs/52692786485) passed. Follow-on Actions run [52693135572](https://github.com/ihatealladvertising/EL19A-/actions/runs/52693135572) passed with the focused XML/XDF converter and exporter regression suite: **16/16 tests passed**.
- Published integration report `EVIDENCE/EL19A_V24_RECONCILED_CANDIDATE_INTEGRATION_V1_2026-12-30.md` and indexed it in `EVIDENCE/README.md` and `CALIBRATIONS/README.md`.
- This remains a noncanonical V24 preview. GUI RomRaider/TunerPro application loads are `NOT_RUN`; V23 remains canonical. No ROM bytes, calibration cell values, tuned payload, ECU state or V23 XML/XDF were modified.


## 2026-12-30 — User-confirmed V24 RomRaider load

- User reports that the reconciled V24 preview loads successfully in RomRaider on their system. Record as `PASS_USER_CONFIRMED` (application version/build not supplied).
- V24 manifest updated; TunerPro GUI load remains `NOT_RUN`.
- This adds the user's desktop-validation result to the automated XML/XDF checks; it does not change the noncanonical V24 status or the canonical V23 pointer.


## 2026-12-30 — WO90390 A/F PI signed-input producer and state-commit checkpoint

- Extended EVIDENCE/EL19A_AF_PI_P_TERM_INTEGRATOR_AND_STFT_HANDOFF_TRACE_2026-12-29.md with the target structural producer edge for signed inputs FFFF1054+0x420/+0x422. sub_56B3C stores the FFFF1054 working-structure base in its local frame at PC 0x57190/0x571A2 and creates the two signed words through separate model/interpolation branches (normal writes at 0x57688 and 0x5774E, guarded I-VECT1 fallbacks at 0x57692 and 0x57758). Physical units and exact external sensor conversion remain unknown.
- Shared D422 P-side division divisor and first-path D420 zero check remain an observed asymmetry with functional explanation still open; do not simplify the equation.
- Bank 1 STFT update remains closed to the hard-bound loc_55264 destination FFFF1C6C. The separate FFFF2118/FFFF211A controller output pair does not prove a Bank 2 STFT write; FFFF1C6E writer remains OPEN.
- sub_915A4 remains Gemini's LTFT update routine in the working model. Its caller sub_90EA4 supplies output pointers, and the inspected destinations resolve to FFFF97xx working/qualification state rather than a proven persistent FFFF1C82/FFFF1C84 commit. Exact persistent commit remains OPEN; sub_706B6 is a consumer.
- Updated CONTROL/WO90390.md and EVIDENCE/README.md. Work remains RECORD_ONLY: no ROM, calibration values, XML/XDF, axes/scalings, A2L/LST, tools, ECU data or physical tests changed. WO90390 remains OPEN.



## 2026-12-30 — WO90390 LTFT indirect copyout candidate and inherited R8 boundary

- Added follow-on section 12 to EVIDENCE/EL19A_AF_PI_P_TERM_INTEGRATOR_AND_STFT_HANDOFF_TRACE_2026-12-29.md. sub_90EA4 reads from the fixed FFFF1C78 structure but its post-sub_915A4 word copyout at PC 0x910EE is through @(0x0A,R8). This resolves to FFFF1C82 only if R8=FFFF1C78 (or FFFF1C84 if R8=FFFF1C7A).
- Traced loc_70C4C to callback-table entry 5 (ROM 0x2186C), dispatched from the interrupt callback loop. The wrapper sets GBR=FFFF9A16 but does not initialize R8; INT_ATU31_IMI3A/sub_209A6 preserve inherited R8 on the relevant dispatch path. Therefore PC 0x910EE is a credible LTFT persistent-copyout candidate, not a confirmed write to FFFF1C82/FFFF1C84. Inherited R8 remains the missing discriminator.
- Bank 2 STFT writer to FFFF1C6E remains OPEN; no target-supported base-plus-two alias or second handoff was joined. Bank 1 remains hard-bound to FFFF1C6C.
- Gemini's sub_915A4 updater interpretation retained. The observed shared D422 divisor asymmetry remains unchanged.
- Work remains RECORD_ONLY. No ROM, calibration values, XML/XDF, axes/scalings, A2L/LST, tools, ECU data or physical tests changed. WO90390 remains OPEN.



## 2026-12-30 — WO90390 correction: PC 0x910EE writes FFFF337A, not LTFT

- Superseded the prior inherited-R8 candidate theory after tracing register lifetime inside sub_90EA4. The callback enters with inherited foreground R8, but PC 0x90F6C explicitly loads R8 from off_911A8 = FFFF3370 before PC 0x910EE.
- The PC 0x910EE word store is therefore to FFFF3370+0x0A = FFFF337A. The intervening sub_915A4 call at PC 0x910CA does not alter R8; its inspected body contains no R8 reference. The separate FFFF1C78 reference at PC 0x90F1E is used through R2 for a read at +0x22 (FFFF1C9A); it is not the store base. The LST leaves FFFF337A/B untyped.
- PC 0x910EE is rejected as an LTFT persistent-commit candidate. Retain sub_915A4 as Gemini's working LTFT-updater identity; the true persistent write to FFFF1C82/FFFF1C84 remains OPEN.
- Incoming R8 at loc_70C4C is still the interrupted foreground register: off_21858's preceding callback chain does not clobber it, and the selected sub_209A6 path avoids its alternative R8 assignments. sub_90EA4 saves and later restores that incoming R8.
- Bank 2 STFT writer FFFF1C6E remains OPEN. No mirror of the Bank 1 path is assumed.
- RECORD_ONLY. No ROM, calibration values, XML/XDF, axes/scalings, A2L/LST, tools, ECU data or physical tests changed. WO90390 remains OPEN.


## 2026-12-30 — Master xref metrology register and RAT_FUNC direction audit

- Added `REFERENCE_POOL/target_metrology_register_v1.tsv` and `REFERENCE_POOL/rat_func_direction_audit_v1.tsv`, with pinned V6, Juke and 4Y713 A2L source blob identities; published explanatory report `EVIDENCE/EL19A_METROLOGY_AND_RAT_FUNC_DIRECTION_AUDIT_V1_2026-12-30.md`.
- Confirmed target axis corroboration: `0x0EBC8` AN27 ECT knots map to `-40..+100°C) in 20°C increments; `0x0EBD8` target load axis maps `0..112) raw counts to `0..87.5%` at `0.78125%/count`. Donor A2Ls independently support those physical grids/scales.
- Recorded donor curve Z factor hypotheses: `mTKUBAS=1/128), `mTKUBIC2/mTKUBN2=1/64). Target Z presentation remains raw; target arithmetic compatibility is not treated as proof of donor scaling identity.
- Explicitly rejected donor `mTKUBN2` `25rpm/count` axis transfer to EL19A `0x0EBE8`; the target query is U8[FFFF85A9], a derived timer/capture state, not target-proven RPM.
- Scalar unit candidates retained without promotion: `0x094AC` `mINTEGLV` (1/s²), `0x09657` `mPROPGLV` (1/s²), `0x09828` `mTPSLMT` (candidate ~4 ms; target comparator domain not proven). Injector correction terms `0x08578/0x08E64` remain duration-domain; physical time and voltage conversions are unresolved.
- Critical tool finding: ASAM MCD-2 MC defines `RAT_FUNC` as `INT=f(PHYS)`; the current `tools/romraider_ref_index.py` fields `linear_formula/linear_scale/linear_offset` use `b/f,c/f` but describe them as raw/internal-to-physical. The standards-based affine inverse is `PHYS=(f*INT-c)/b`. `WO70118` and V2 formula-check conclusions need a separately scoped correction; the existing 109-record dispositions are not reclassified here.
- Updated `REFERENCE_POOL/README.md` with the v1 conversion-direction caveat. Parser, generated v1 pool outputs, V23/V24 XML/XDF, ROM, LST and work-order lifecycle were not changed.
- This is an additive evidence-only checkpoint. Do not use the pool's derived `RAT_FUNC` conversion fields for calibration display/scaling until the parser is corrected, regression-tested in both directions and affected indexes rebuilt.


## 2026-12-30 — RAT_FUNC parser v1.3.0 correction and bidirectional verification PASS

- Corrected the ASAP2 RAT_FUNC direction: the declared method is PHYS→INT, INT=f(PHYS); the invertible affine raw/internal→physical inverse is PHYS=(f*INT-c)/b. The previous WO70118/V2 interpretation incorrectly labelled b/f,c/f as raw→physical. Dated errata appended to WO70118 and the 2026-12-02 CI regression reconciliation; V2 artifacts remain immutable historical records.
- Updated tools/romraider_ref_index.py to parser/index schema 1.3.0. Retained all source coefficients and raw declaration; legacy linear_formula/scale/offset now explicitly mean internal/raw→physical; new rat_func_physical_to_internal_* fields expose the A2L-declared direction. Non-affine / zero-slope inverse cases are not forced into a linear inverse; an identically zero denominator is explicitly invalid in the verifier.
- Added dual-direction parser/verifier regressions and a dedicated workflow. [Workflow run 52822973359](https://github.com/ihatealladvertising/EL19A-/actions/runs/52822973359) passed compilation and 37 focused tests; the 109-record V3 verifier generation and assertions also passed.
- V3 outcome: 71 affine RAT_FUNC checks, all 71 declared-direction checks and all 71 inverse checks agree; 0 formula disagreements. Original 109 disposition counts unchanged: 0 MATCH_TARGET_ARITHMETIC, 2 PARTIAL_MATCH_MISSING_FACTOR, 0 CONTRADICTED, 1 DONOR_ONLY, 106 UNAVAILABLE. Parser conversion agreement is not target physical-unit proof.
- Committed compact V3 verifier provenance at EVIDENCE/COMPU_METHOD_TARGET_VERIFICATION_V3/verification_summary.json and README.md. Full V3 JSONL/TSV/summary were uploaded as Actions artifact 18270324352; ZIP SHA-256 15414337267737d5d481ee4321e623d96a30f5f62ab8c70b20feeb336a53dd9a.
- Rebuilt the master xref pool using parser v1.3.0. The pool now indexes 5,633 source-pinned COMPU_METHODs in generated/a2l_compu_methods.jsonl.gz and records a2l_parser_version=1.3.0, alongside 134,410 A2L declarations. The build passed (run 52822786870; artifact 18269867837; ZIP SHA-256 b2462f3dcd42f8609ae87105865ddb27486b3397998ec0851b3ab5c8ed52c775). The build workflow now triggers on canonical parser changes.
- Added REFERENCE_POOL/rat_func_direction_audit_v2.tsv; the V1 audit and initial report remain as historical as-of-run evidence, with completion notes appended. Updated WO70118 and CI errata; published EVIDENCE/EL19A_RAT_FUNC_DIRECTION_CORRECTION_V2_2026-12-30.md.
- No ROM bytes, V23/V24 XML/XDF, calibration cells, axes/scalings, labels or target unit promotions were changed. Historical V2 verifier outputs were not overwritten.


## 2026-12-30 — target metrology reassessment V2 and 0x0EBE8 delay-slot correction

- Corrected the query source for 0x0EBE8/axis 0x0E09A: 0x4DB16 loads U8[FFFF85A9] into R0; 0x4DB1A calls sub_22EFC; 0x4DB1C is the JSR delay slot and zero-extends R0 into R6 before the helper executes. The helper consumes R6 at 0x22F02. 0x4DB1E is post-return result staging. Thus 0x0EBD8 at 0x4DB0C queries FFFF849A, while 0x0EBE8 at 0x4DB1A queries FFFF85A9. Earlier WO90031/WO90029/WO90030/WO90032 and dependent 0x0E09A query-provenance statements that assigned FFFF849A to both lookups are superseded by appended 2026-12-30 errata; historic text/commits remain preserved.
- FFFF85A9 is produced as min(U16[FFFF8596]>>7,255); U16[FFFF8596] comes from a gated 48,000,000 / FFFF85E4 reciprocal, where FFFF85E4 derives from input-capture interval state. The donor mLKUBN axis conversion x*25 rpm is therefore a plausible numeric analogue, not an unconditional target RPM scale. Capture timer clock/channel and event-to-RPM relationship remain unproven. The exact m4r TCO/Celsius breakpoint vector is still a structural false friend.
- Reconciled the target cold-branch arithmetic from FND-000088: ColdTerm = ((((C×L)>>6)×R)>>6)×U8[FFFF84ED], where C/L/R are 0x0EBC8/0x0EBD8/0x0EBE8 outputs. There are two target-proven Q6 reductions. Donor 1/64 Z factors for L and R are a coherent, medium-confidence factorization; C's donor 1/128 factor is not shown as a separate target >>7 stage. FFFF84ED and absolute product normalization remain unresolved. All three target Z arrays remain Raw_UBYTE.
- Reassessed scalar unit candidates from parser v1.3 pool: mINTEGLV/mINTEGRV V6 + 4Y A2L conversions ~0.0298023 1/s²/count; mPROPGLV/mPROPGRV ~0.00190735 1/s²/count; mTPSLMT ~0.000488281 ms/count (~4 ms at raw 8192). 0x094AC/AE target read path is a threshold-comparison path, not a closed gain-use equation; 0x09657/59 still lack a bounded reader. 0x09828 has exact U16 payload match and a TPS-related target threshold reader, but target comparator timebase is not proven. 0x0906C/E/70/74 donor limit labels remain candidate only with overlapping packed/measurement staging. 0x08578/08E64 remain duration-domain, physical time/sensor scale unresolved.
- Added REFERENCE_POOL/target_metrology_register_v2.tsv, REFERENCE_POOL/cold_enrichment_fixed_point_audit_v1.tsv and EVIDENCE/EL19A_TARGET_METROLOGY_REASSESSMENT_V2_2026-12-30.md. Revised REFERENCE_POOL/rat_func_direction_audit_v2.tsv to downgrade the former blanket rejection of donor x25 RPM for 0x0EBE8 to a provisional numeric analogue. Updated REFERENCE_POOL/README.md, EVIDENCE/README.md and the V1 metrology report with V2 references.
- No V23/V24 XML/XDF tables, cells, scalings, axis vectors, ROM bytes or calibration values were changed. No donor unit or fixed-point conversion was promoted into an XML scaling.

## 2026-12-30 follow-up — PID 0x42 input-voltage scale and ASR7 correction boundary

The initial §6 text above contains a stale ASR6 calculation and should not be used. The existing 2026-12-24 follow-up later in this report already corrected it to ASR7 by counting six SHAR operations in sub_223FC plus the SHAR in the RTS delay slot at 0x2240A. The exact expression is:

    D = max(0, 75 + ASR7((175 - U8[FFFF852A]) * 92))

The 2026-12-24 follow-up also traced U8[FFFF852A] to AN0/ADDR0 through FFFF17BA and FFFF858A and the FFFF8534→FFFF84D4 snapshot. The voltage domain is now resolved by the OBD Mode 01 PID 0x42 serializer: the same byte is represented at 0.08 V/count. Therefore 175 counts = 14.00 V.

The corrected conclusion is not that FFFF1D6E is measured in volts or milliseconds. Its **input** is a control-module-voltage representation; 0x08578 is a voltage-dependent slope coefficient and 0x08E64 is the base correction at the 14 V pivot. FFFF1D6E remains an internal additive timer/duration correction. Its downstream DCNT clock is EXTAL/32, but board EXTAL frequency and pin-level injector-on time are not established. Keep both constants Raw_UBYTE and do not apply ms/us scaling.

See EVIDENCE/NISSAN_SH7058_SYNTHESIZED_XML_EXTRACTION_METHOD_V1.md (PID 0x42 / ASR7 reconciliation), EVIDENCE/EL19A_TARGET_METROLOGY_REASSESSMENT_V2_2026-12-30.md, and REFERENCE_POOL/target_metrology_register_v2.tsv.

## 2026-12-30 — 0x0EBE8 target RPM axis closed and V24 preview updated

- Corrected the physical-domain disposition for 0x0EBE8/axis 0x0E09A. WO90232 Action C / EVIDENCE/EL19A_V18_ACTION_A_TO_C_AND_AXIS_CONSOLIDATION_V1.md directly calibrates the same U16[FFFF8596] source through OBD PID 0x0C: U16[FFFF85DA]=U16[FFFF8596]>>6 = 12.5 RPM/LSB, hence U16[FFFF8596]=0.1953125 RPM/LSB and U8[FFFF85A9]=min(U16[FFFF8596]>>7,255)=25 RPM/count. This is the target proof missing from WO65181's more limited reciprocal-producer trace. The 48,000,000 reciprocal alone does not prove RPM; the same-source PID-0C correlation does.
- The 0x0E09A raw points [0,32,64,96,128,160,192,224] therefore represent [0,800,1600,2400,3200,4000,4800,5600] RPM. Query saturation at 255 is 6375 RPM. Donor V6/Juke/4Y mLKUBN x25 RPM methods now corroborate the target-proven scale.
- Updated REFERENCE_POOL/target_metrology_register_v2.tsv and rat_func_direction_audit_v2.tsv; added the clarification to cold_enrichment_fixed_point_audit_v1.tsv and the metrology reassessment. Added errata to WO65181, WO90031/WO90029/WO90030/WO90032 and the 0x0E09A writer/query provenance records.
- Updated noncanonical V24 reconciled preview XML table 0x0EBE8: only the 0x0E09A query axis changes from Raw_UBYTE to existing Axis_RPM_x25 (RPM, x*25); Z stays Raw_UBYTE and all ROM cell bytes remain unchanged. The V24 workflow regenerates the matching XDF and manifest and verifies the 572-root candidate. This edited V24 preview has not yet received a new user GUI load confirmation; the prior GUI confirmation applies to its earlier revision.


## 2026-12-30 — V24 0x0EBE8 RPM-axis integration and validation rerun

- WO90232 Action C / V18 Action A–C source proves the physical RPM scale for the exact U8[FFFF85A9] input: OBD PID0C calibrates the same U16[FFFF8596] source at 0.1953125 RPM/LSB; U8[FFFF85A9]=min(U16[FFFF8596]>>7,255)=25 RPM/count. Therefore 0x0E09A raw knots [0,32,...,224] map to [0,800,...,5600] RPM. WO65181's warning about the 48,000,000 constant alone remains valid; PID0C closes the physical scale independently.
- Integrated the target-proven Axis_RPM_x25 scaling into the noncanonical V24 reconciled preview on the 0x0EBE8 query axis only. Z remains Raw_UBYTE; no cell values changed. Donor mLKUBN x25 provides independent corroboration.
- The V24 workflow also caught two pre-existing inline-scaling-name mismatches on mTENBRTH candidate axes 0x0F932/0x1297E. Because target query physical scale remains unresolved, those axes are kept Raw_UWORD; their stale nested donor scaling declarations were aligned to Raw_UWORD and descriptions retain the donor 0.1 km/h/count hypothesis. No validator rule was relaxed.
- V24 validation rerun: [workflow 52835817077](https://github.com/ihatealladvertising/EL19A-/actions/runs/52835817077), rerun attempt 2 **PASS**. The XML/ledger/ROM-bounds and RomRaider checks passed (0 errors, 0 warnings, 0 root overlaps, 810 extents in bounds); XDF was regenerated deterministically, parsed as 572 items / 504 axes, and focused XML/XDF regressions passed 16/16. Workflow committed regenerated XDF and manifest. Current XML SHA-256 `05ff6f50709a8ac49a00646888554b527268b8fd4cf73ea3c6a6694258d55d08`; XDF SHA-256 `51a83b6889fb065befa8d40e61fdc5dde5288a0444147c7a52592fcc7f143be6`. Prior user-confirmed RomRaider GUI loading applies to the earlier V24 revision only; the newly updated preview remains GUI `NOT_RUN` in RomRaider and TunerPro.


## 2026-12-31 — A/F PI, STFT and LTFT commit-boundary V2

- Published `EVIDENCE/EL19A_AF_PI_STFT_LTFT_COMMIT_BOUNDARY_V2_2026-12-31.md`, superseding V1's unsupported two-bank labels.
- Corrected the stock f501 RAM layout: `FFFF1C6C` is the typed STFT correction word; `FFFF1C6E` is alignment. `FFFF1C82` is the typed LTFT correction word; `FFFF1C84–FFFF1C8B` remain undefined.
- `sub_51E48` initializes both correction factors to `0x6400`; `sub_706B6` reads both and combines them around that neutral reference in a downstream fuel correction calculation.
- `sub_56B3C`/ `sub_55518` two-word controller arbitration and persistent STFT1 store remain established; the second temporary arbitration word's final destination is not mapped.
- Gemini `sub_915A4` adaptive LTFT routine identity remains retained. Runtime copyout to `FFFF1C82` is still unjoined; PC `0x910EE` is a working-record store to `FFFF337A`.
- A/F commit boundary remains RECORD_ONLY and software-only; physical AFR scales and external hardware semantics stay parameterized. WO90390 remains IN_PROGRESS.


## 2026-12-31 — transient per-channel fuel merge joined to ATUII compare bank

- Published `EVIDENCE/EL19A_TRANSIENT_PER_CHANNEL_FUEL_MERGE_V1_2026-12-31.md`.
- Confirmed shared `FFFF124C) writer: `sub_4A4C8@0x4A566` (called before the four-channel loop).
- Confirmed transient per-channel `FFFF1247) writer: `sub_4A9C8` at loop call `0x4AD1E`, with final store in the RTS delay slot at `0x4AA32`.
- Reused the corrected `sub_5425C) `FFFF119C+2×ch` signed-delta store at `0x5436A` from WO90366.
- Traced `sub_4A784) merge → `FFFF126E+2×ch` → `sub_543CC) → `FFFF1276+2×ch` → `sub_4A876) → `sub_28794) → `FFFFF640+2×ch` ATUII DCNT8A–D compare words.
- Kept the four 8×8 `0x0AC62/0x0ACA2/0x0ACE2/0x0AD22` tables in their separate monitor staging; kept the `0x0F050/FFFF1598/FFFF1D24` weighted branch and unresolved `FFFF1106+2×ch` source separate.
- Software merge-to-compare-register endpoint is established. Timer prescaler/timebase, engineering units, injector on-time, physical output/pin and channel-to-cylinder mapping remain parameterized. No ROM or calibration changes; WO90390 and WO90273 remain IN_PROGRESS.


## 2026-12-31 — ETC/QH0 selector and software-output boundary

- Published `EVIDENCE/EL19A_ETC_QH0_SELECTOR_AND_OUTPUT_BOUNDARY_V1_2026-12-31.md`.
- Reconciled two distinct branches: QH0 inverse-map path using `FFFF1640/FFFF164C/FFFF1D72/FFFF1614/FFFF161A`; and scheduler/output-monitor path `loc_67388` → `FFFF1642/FFFF1644` → `loc_660CC` → `FFFF14FA/FFFF150C/FFFF1D70/FFFF163C`.
- Stock guards: `ROM[0x8405]=0x0C` makes the `FFFF1640) writer at `0x6E20C) the selected branch; `ROM[0x8CBE]=0x00` leaves `FFFF164C) as an identity pass-through; `ROM[0x87C8]=0x00` skips one row-wise `FFFF1614) lookup branch while the separate interpolation branch remains in the code.
- `sub_68C28) consumers and branch-specific `UNM_084) status effect are recorded; indirect invocation and runtime cadence remain open.
- Downstream `FFFF14FA/FFFF150C), `FFFF1D70/FFFF163C` consumers are monitor/qualification state, not proven motor commands. The earlier merged-selector shorthand is withdrawn.
- Reused the corrected MAF interpretation: `FFFF1820) is previous filtered `FFFF1810), and `sub_36E02) calculates MAF lead-lag/derivative compensation, not TPS feedback.
- No ETC motor/H-bridge/PWM output is established. `ATUII_BFR7B) is not proven to drive ETC; HCAN1/external supervisor/sub-controller are possible interface boundaries only. All physical quantities, actuator semantics and wiring remain parameterized.
- Software selector/output trace is reconciled; ETC hardware endpoint remains open. WO90390 remains IN_PROGRESS.


## 2026-12-31 — A/F second-word and LTFT updater adjudication V3

- Published `EVIDENCE/EL19A_AF_SECOND_WORD_AND_LTFT_UPDATER_ADJUDICATION_V3_2026-12-31.md`.
- `FFFF33CE` is confirmed as the second `sub_55518` arbitration/result word and is copied to snapshot `FFFF33D2`; its final persistent destination remains unjoined. Its read as a dynamic copy-length field in a separate `sub_20DCE` path is context reuse, not proof of the PI output's destination.
- Corrected the active LTFT model: `sub_915A4`'s inspected target path is a `0x10984/0x0FBC8` lookup plus threshold/qualification helper operating through `FFFF97xx`; `FFFF9728` is copied to `FFFF976C) and self-echoed. It is not accepted as the adaptive LTFT writer.
- `FFFF1C82` remains typed, initialized to `0x6400` and consumed by `sub_706B6`; its live adaptive writer remains unlocated. No `FFFF1C84` typed LTFT word is promoted.
- A/F stage remains open on two software edges. RECORD_ONLY; no calibration or binary assets changed. WO90390 remains IN_PROGRESS.


## 2026-12-31 — A/F snapshot consumers and LTFT writer boundary V4

- Published `EVIDENCE/EL19A_AF_SNAPSHOT_CONSUMERS_AND_LTFT_WRITER_BOUNDARY_V4_2026-12-31.md`.
- Corrected V3: at `0x20F62–0x20F6E`, `sub_20DCE` copies the two `sub_55518` outputs `FFFF33CC/FFFF33CE` to `FFFF33D0/FFFF33D2`; the separate `sub_21FFC` copy length is fixed `0x28). `FFFF33CE` is not a dynamic length field.
- The corrected xref identifies two resolved readers of snapshot word `FFFF33D2`: `sub_56AAA@0x56F00` (paired lookup/qualification with raw `FFFF1C84`) and `sub_8B98C@0x8BDEC` (monitor/counter path). This does not establish a second persistent STFT field.
- The corrected RAM xref has one resolved writer to typed `FFFF1C82`, neutral initialization at `sub_51E48@0x51E84`; the unresolved xref has no unresolved store to that address. Adaptive LTFT writer remains unlocated.
- `FFFF1C84` is read in `sub_56AAA` but remains undefined/untyped in the RAM declaration. No second LTFT field promoted.
- RECORD_ONLY; no calibration assets changed. WO90390 remains IN_PROGRESS.


## 2026-12-31 — LTFT writer search and sub_915A4 caller adjudication V5

- Published `EVIDENCE/EL19A_LTFT_WRITER_SEARCH_AND_SUB915A4_CALLER_ADJUDICATION_V5_2026-12-31.md`.
- `FFFF1C82`'s only resolved writer is the `0x6400` setup/reset seed at `sub_51E48@0x51E84`, called from `loc_28C5A@0x290BA` via `sub_24F42`. The separate short `sub_28C36` is not the caller.
- `sub_915A4` has one direct caller (`sub_90EA4`); that routine is called from `loc_70C4C` with GBR=`FFFF9A16`. The caller consumes a status byte and updates bit 0 from `FFFF3616+5`; `sub_915A4` outputs are `FFFF97xx` work/qualification values and the caller record store at `FFFF337A`, not the typed LTFT field.
- Withdraw `sub_915A4` as an established adaptive LTFT writer. Adaptive writer remains unlocated; no conclusion that adaptation is absent.
- Corrected/unresolved xref plus identified generic block-copy sites show no resolved or unresolved store/copy to `FFFF1C82`. Restrict next search to computed-pointer stores and callback writer paths targeting `FFFF1C78+0x0A`.
- RECORD_ONLY; WO90390 remains IN_PROGRESS.


## 2026-12-31 — FFFF85DF producer and timing-bound reconciliation V1

- Published EVIDENCE/EL19A_FFFF85DF_PRODUCER_TO_TIMING_BOUND_RECONCILIATION_V1_2026-12-31.md as an additive record; existing B-family and Gap-4 evidence/work orders were not rewritten.
- Consolidated the FFFF85DF producer: maximum of UWORD inputs FFFF1CAE and FFFF1CCC; capped high-byte baseline; signed FFFF19D1-adjusted candidate with upper cap 0x7F; selection by FFFF1E68.bit2.
- Recorded the FFFF3616 mask (0x0C) as a higher-priority override to a zero payload at PC 0x59BF2. Clarified that 0x1B denotes the FFFF85C4 structure offset, not the stored byte; older WO64847 wording remains historical.
- Joined FFFF85DF to the conditional FFFF1CE2 minus FFFF85DF timing-correction bound and the FFFF1992 → FFFF85CB → Timer11 path. Physical units, producers of FFFF1CAE/FFFF1CCC, and the FFFF85E0 physical endpoint remain unresolved.
- RECORD_ONLY. No ROM/calibration/XML/XDF/tooling/ECU state or work-order lifecycle changed.


## 2026-12-31 — Selected UpRev item 9 / 0x097F4 load-normalizer reconciliation

- Published `EVIDENCE/EL19A_097F4_LOAD_NORMALIZER_RECONCILIATION_V1_2026-12-31.md`; updated `CONTROL/WO90389.md` item 9 to REVIEWED.
- Corrected the reader accounting: five code-level UWORD reads use four literal-pool entries because the `0x5C4B4` pool is consumed by both `0x5C226` and `0x5C478`.
- Target role: ROM UWORD `0x097F4 = 30914` normalizes `FFFF8496` to the 8-bit load coordinate `FFFF84A4`; separately normalizes the `FFFF8494` query for `0x0D8D6`; and participates in distinct `sub_5C470`, `sub_68AF4`, and `sub_68C08` paths. It is not a direct TP scaler or conventional global MAF K.
- Mixed-direction effect retained: increasing the denominator reduces the two normalized coordinates but increases the direct-copy/multiply model branches. Physical units and final endpoints remain unresolved.
- Next selected UpRev sequence items are `0x0EDF0` (14) and `0x0D856` (15); `0x0F050` remains skipped at the user's direction.
- RECORD_ONLY. No ROM, calibration values, XML/XDF, axes/scalings, tooling, ECU state, or hardware changed.


## 2026-12-31 — Selected UpRev item 14 / 0x0EDF0 idle target reconciliation

- Published `EVIDENCE/EL19A_0EDF0_IDLE_TARGET_CURVE_RECONCILIATION_V1_2026-12-31.md`; updated `CONTROL/WO90389.md` item 14 to REVIEWED.
- Reconciled the 16×1 UBYTE curve and implicit `0,16,…,240` query grid. The query is `U8[FFFF84B8]`, a rescaled AN27 ECT snapshot with `°C = x*0.625−40`, not the raw NTC byte or the direct PID 0x05 source cell.
- The curve writes `U8[FFFF138C]`, an internal target at 12.5 RPM/count; `U8[FFFF1387]` separately scales it through `sub_223FC` to `U8[FFFF1386]`. Four target-base readers are recorded: `0x3CAD0`, `0x3DBD8`, `0x3F420`, and `0x4C214`.
- Corrected the older 8-point grouping: `0x0EDF0` is 16 points spanning -40°C to +110°C. Physical idle actuator, full controller law and dynamic response remain unresolved.
- Next selected UpRev item is `0x0D856` (item 15); `0x0F050` remains skipped at the user's direction.
- RECORD_ONLY. No ROM, calibration values, XML/XDF, axes/scalings, tools, ECU state or hardware changed.


## 2026-12-31 — Selected UpRev item 15 / 0x0D856 and WO90389 closeout

- Published `EVIDENCE/EL19A_0D856_QH0_BLEND_CORRECTION_RECONCILIATION_V1_2026-12-31.md`; item 15 is REVIEWED and `CONTROL/WO90389.md` is CLOSED / BOUNDED COMPLETE.
- Target function: 8×8 UWORD_BE QH0 delta-gain/blend correction, all stock cells `0x8000` (Q15 unity). X axis `0x104AC` queried by `FFFF13D8`; Y axis `0x104BC` queried by `FFFF143A`; both query physical domains remain unresolved.
- `sub_6B160` evaluates the map only when `FFFF8B52.bit5` is set. Corrected the older CD56 V2 markdown/TSV polarity: `TST #0x20` / `BT loc_6B21C` bypasses the lookup when bit 5 is clear. The map coefficient is capped at `0xA000` (1.25×) and scales a signed-centered `0x0CD56` correction delta into `FFFF164C`; `FFFF164C` then participates in the internal `FFFF1D72` comparison/hold path. No physical torque unit or actuator is established.
- The donor `mTEHOSMAP` identity remains a geometry-only hypothesis. The stock map is unity and therefore makes no table-dependent correction while its lookup path runs.
- WO90389 selected-item disposition: items 1–9 and 14–15 reviewed; items 10–12 carried forward on existing evidence; item 13 skipped at the user's direction. All 15 rows have explicit dispositions.
- RECORD_ONLY. No ROM, calibration values, XML/XDF, axes/scalings, tooling, ECU state or hardware changed.


## 2026-12-31 — WO90391 Path-B SCI1 ingress / command-0x34 staging progress

- Published `EVIDENCE/EL19A_PATH_B_SERIAL_INGRESS_AND_COMMAND34_STAGING_TRACE_V2_2026-12-31.md`, `EVIDENCE/EL19A_FLASH_SERVICE_CALLER_ARGUMENT_LEDGER_V2_2026-12-31.tsv`, and `EVIDENCE/EL19A_PATH_B_SCI1_INGRESS_GATE_LEDGER_V2_2026-12-31.tsv`; updated `CONTROL/WO90391.md` (remains OPEN).
- Path-B reset selects `VBR=0x20004`; SCI1 ERI1/RXI1 vector entries both point to `INT_SCI1_RXI1`. `INT_TRAPA62` masks interrupts during startup and unmasks after its first wait loop, but does not itself set SCI1 RE/RIE.
- First explicit SCI1 RE/RIE enable found at `0x2C7A2` (`SCR1 |= 0x50`) in the state-6 selector `0x80` / second-byte `0x08` service path, only when `FFFF860D.bit5` is clear. `0x2C81C` clears RE/RIE; `0x2C86E` clears TE. IPR words are written, but exact vector subfield mapping remains unresolved.
- RXI/ERI parser call gates after `sub_2B88A`: `FFFF8220 != 2`, `FFFF8212 != 6`, and `FFFF82E3.bit3 == 1`, `bit0 == 1`. `sub_2B9A4` stages state0 to `FFFF8000+index`, state1 to `FFFF8003+index`, state2 to `FFFF8005+index`, state3 to `FFFF8104`.
- State-5 `sub_2C220` routes when `U8[FFFF8003] == 0x34`; this handler does not compare `FFFF8004 == 0x83`. At `0x2C57E`, `E4 00` is `MOV #0,R4`; `sub_2BD74` reads the big-endian destination pointer from `FFFF8005..FFFF8008`, count from `FFFF8009`, payload from `FFFF800A`.
- `sub_2BDA6` copies byte-by-byte, guards source-index wrap (maximum non-wrapping count 250), but has no local destination-region check. This is a conditional packet-directed RAM-copy/staging candidate; it does not prove unrestricted memory access, a valid micro-ROM, a handler install, or flash execution.
- `sub_2B4A4` direct callsites are `0x2B3F0` in the prologue/epilogue region beginning `0x2B380` and `0x31280` in `sub_31070`; `sub_2B306` is a separate helper. Incoming R4 is not consumed by `sub_2B4A4` before local overwrite.
- The direct `0x4B34` handoff remains unproven. No valid `FFFF85FC` handler pointer, accepted target-specific packet, or dynamic flash operation is established. WO90391 remains OPEN; no live ECU transaction or hardware operation.


## 2026-12-31 — WO90382/WO90387 scope refinement after Path-B copy discovery

- Added `EVIDENCE/EL19A_WO90382_PATH_B_GENERIC_COPY_ADDENDUM_V1_2026-12-31.md` and appended post-close notes to `CONTROL/WO90382.md`, `EVIDENCE/EL19A_USER_PROGRAM_MODE_ENTRY_TRACE_V1.md`, and `EVIDENCE/EL19A_FLASH_PROTECTION_STATIC_CLOSURE_V1.md`.
- WO90382's original bounded negative remains valid for the low-address direct application invocation / `0x4B34` call search. It is no longer to be read as a global claim that no generic Path-B copy code exists.
- WO90391 V2 establishes a conditional SCI1 command-`0x34` packet-directed byte-copy helper with packet pointer at `FFFF8005..FFFF8008`, count at `FFFF8009`, payload at `FFFF800A`, maximum non-wrapping count 250, and no local destination-region check. This is a generic RAM-staging candidate; global authorization, accepted packet, valid code payload, handler install and flash handoff remain unproven.
- WO90387's flash-protection conclusion is now bounded: no flash bypass/programming path is proven; the generic Path-B RAM-copy capability is not itself proof of a flash-protection bypass.
- No live ECU transaction or hardware operation. No ROM, calibration, XML/XDF, LST, or tooling changes.


## 2026-12-31 — LTFT computed-pointer writer audit V6

- Published EVIDENCE/EL19A_LTFT_COMPUTED_POINTER_WRITER_AUDIT_V6_2026-12-31.md.
- Audited 94 direct literal pointer loads of FFFF1C78 and associated stores. PC 0x5086A writes FFFF1C78+0x0E+2×U8(r4), excluding FFFF1C82.
- PC 0x447CE writes FFFF1C7E (+6), and 0x44BB8 reads it; neither is an LTFT-word write.
- No additional direct-base/computed-offset write to FFFF1C82 identified. Arbitrary-pointer and callback/descriptor paths remain open; adaptive LTFT writer remains unlocated.
- RECORD_ONLY; WO90390 remains IN_PROGRESS.


## 2026-12-31 — WO90390 A/F / LTFT and Path-B command-0x34 boundary reconciliation

- Published `EVIDENCE/EL19A_AF_EXTERNAL_COPY_WRITE_BOUNDARIES_V1_2026-12-31.md` and `EVIDENCE/EL19A_COMMAND34_STATE5_DISPATCH_AND_CHECKSUM_BOUNDARY_V1_2026-12-31.md`; both are indexed in `EVIDENCE/README.md`.
- LTFT remains one typed factor at `FFFF1C82`, neutral initialized to `0x6400) and consumed downstream. The only established ordinary-code write is the setup seed. `sub_915A4) is not an established adaptive writer; the misleading `0x910EE) post-call store writes `FFFF337A). The adaptive commit is still unlocated.
- The separate Path-B command-`0x34` route is a conditional packet-directed RAM-copy capability: destination `FFFF8005..FFFF8008), count `FFFF8009), payload `FFFF800A); local copy helper `sub_2BDA6) has no destination-region check. This makes `FFFF1C82) and `FFFF860D) potential destinations only; no accepted packet or actual writes to those addresses are observed.
- Corrected state-machine boundary: `FFFF821C) is the dispatch state; `FFFF8220) is a separate protocol/parser field. In the main `loc_2B380) caller, state 3 plus zero `FFFF8220) selects state 5, then `sub_2C220) dispatches `U8[FFFF8003]==0x34) to `sub_2C574). The handler does not check `FFFF8004==0x83). `sub_31070)'s `0x34/0x83) comparison merely selects an initialization/fill branch that rejoins; it is not an authorization gate.
- `sub_2BD18) performs a segmented additive checksum over three buffer segments using lengths at `FFFF8105..FFFF8107) and check byte `FFFF8104). It proves framing/integrity work, not keyed/session authentication.
- Further correction: `FFFF82E5) is a RAM byte within the `sub_275C) zero-fill interval `[FFFF8260, FFFF83CD)); it does **not** start at ROM literal `0x05). With GBR=`FFFF8220), `dword_82E4+1) is an offset expression resolving to `FFFF82E5), while ROM bytes at `0x82E4) are only the displacement anchor. `sub_2BEAC) clears `FFFF82E5) at `0x2BEFA) and conditionally increments it at `0x2BFF6) when its internal `R1==2) and `(U16[PCIOR_W+4]&2)==0). It compares counter bands `2..3`, `4..6`, `7..8`, and `0x30..0x34) to select protocol/setup branches. Cadence and exact meaning remain unassigned.
- Correction to the same helper's branch input: PC `0x2BF24) loads ROM pointer `0x8405); `0x2BF26) reads ROM byte `0x0C) from `dword_8404+1). This is not a RAM read of `FFFF8405).
- `FFFF860D.bit3) remains initially clear and preserved by identified ordinary status writers; the packet-copy route is a potential external writer only. No semantic label as closed-loop flag or coolant threshold is promoted.
- WO90390 and WO90391 remain IN_PROGRESS / RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration, live ECU, hardware or tooling changes.


## 2026-12-31 — Path-B state-polarity and SCI1 receive-gate correction

This entry supersedes earlier notes that stated (a) state 3 plus zero `FFFF8220` selects state 5, or (b) the SCI1 parser call requires `FFFF82E3.bit3/bit0` clear.

- **Correct state polarity:** In `sub_2B4A4`, current `U32[FFFF821C]==3` selects local state 5 when `U32[FFFF8220]==0`. At `0x2B680–0x2B688`, a zero test falls through the branch/delay slot that loads R6=5; the value is committed at `0x2B6B6–0x2B6B8`. Nonzero enters further qualification. The state-2-to-state-3 validation route likewise runs when `FFFF8220==0`; on checksum/header success it writes state 3 at `0x2B504`.
- **Correct RXI parser polarity:** `INT_SCI1_RXI1` at `0x2B82C` diverts to `sub_33D30` when `U32[FFFF8220]==2`. Otherwise it calls `sub_2B9A4` only if `U8[FFFF8212]!=6`, `FFFF82E3.bit3==1`, and `FFFF82E3.bit0==1` (PCs `0x2B854–0x2B86E`).
- **Known E3 mutators:** `sub_2B792` clears E3 bit3 at `0x2B7AE–0x2B7B0` for R4=0; with nonzero R4 it only ORs bit3 when it was already set. `sub_2B88A` clears E3 bit0 at `0x2B8B0–0x2B8B4` (GBR=`FFFF82E0`, byte offset 3, mask `0xFE`) under its SCI-status and port-I/O conditions. The other identified byte+3 RMW ORs bit6 only. Startup zero-fill `[FFFF8260, FFFF83CD)` includes E3, so both gate bits start zero. No ordinary software 0-to-1 producer has been identified in the audited explicit-reference paths; indirect writes/copies and other contexts are not excluded.
- `FFFF8212` is a byte gate read by RXI1, but has multiple writers in independent service paths (including small status assignments and parsed-byte storage on the selector-`0x22` handler). Do not promote one global semantic label. `FFFF821C` is the U32 Path-B dispatch state in `sub_2B4A4`; other routines also address bytes in this RAM area in different dispatch contexts.

Consequently, the target proves a conditional SCI1 receive-parser path and a state-5 command dispatcher, but not that a normal SCI1 packet from startup satisfies the E3 gates and reaches the command-`0x34` copy sink. The accepted-packet / actual-copy boundary remains OPEN. RECORD_ONLY; no ROM/calibration/XML/XDF/tooling/live-ECU/hardware change.


## 2026-12-31 — E3 clear-bit SCI reconfiguration path

`message_update_state@0x2C10C` reads `FFFF82E3.bit3`; when clear and its descriptor tests permit, it calls `sub_2C204@0x2C204`. That helper only masks `SCI_SMR1_B+2` with `0xAF`. The caller then updates `FFFF82E0.bit0` and SCI registers (PCs `0x2C12E–0x2C15A`), not `FFFF82E3`. Therefore this is a serial-hardware reconfiguration path responsive to E3.bit3 being clear, not an ordinary setter for E3.bit3 or bit0. The gate-bit producer gap remains OPEN; indirect writes and other contexts are not excluded. RECORD_ONLY.


## 2026-12-31 — E3 indirect/bulk-write boundary refinement

- Ordinary helper audit: `memory_copy_bytes` direct callers target stack frames or HCAN1 buffers; `sub_528` fill callers target hash stack buffers, `FFFF8248` work buffer, or its tail ending at `FFFF8250`; `message_buffer_copy` writes to `FFFF810A+`. No audited caller aims at `FFFF82E3`.
- Additional explicit E3 reset: `loc_2C00E` uses GBR=`FFFF82D4` and applies masks `0x7F/0xBF/0xDF/0xEF/0xF7` to byte offset `0x0F`, target `FFFF82E3`. This clears bits 7..3; it does not set bit3 or bit0.
- Actual dynamic writer `sub_2BDA6` has two callsites in the state-5 `sub_2C220` dispatcher: selector `0x34` → `sub_2C574` (destination from `FFFF8005..8008`, length `FFFF8009`, payload `FFFF800A+`, up to 250 bytes), and outer selector `0x80` / subcommand `0x19` → `loc_2CE04` (destination from `FFFF8006..8009`, length byte `FFFF8005` restricted to 1/2/4, payload `FFFF800A+`). There is no local destination-region whitelist; either could write E3 in principle, but neither actual write is observed.
- Both dynamic writers require the state-5 dispatcher fed by the message path. The ordinary RXI1 parser call already requires `FFFF82E3.bit3==1` and `bit0==1`, plus `FFFF8212!=6` and `FFFF8220!=2`. Therefore the packet-directed copies are not a demonstrated way to bootstrap those flags from their startup-zero state over that same SCI1 path.
- Selector `0xA0` enters `loc_2C97C`, which decodes pointers and stores them in `FFFF8234`; the inspected branch does not invoke `sub_2BDA6` or dereference those pointers. Do not promote it to an actual write path.

Remaining question is whether an alternate ingress mode or indirect writer can activate the E3 gates before SCI1 parsing is available. No accepted packet, actual E3 copy, or ordinary software 0-to-1 setter is established. RECORD_ONLY; no ROM/calibration/XML/XDF/tooling/live-ECU/hardware change.


## 2026-12-31 — Alternate serial ingress and state-6 E3 bootstrap boundary

- Alternate vector table active serial RX entries: SCI0 at `0x20324/0x20328`, SCI1 at `0x20334/0x20338`, SCI2 at `0x20344/0x20348`. SCI3/SCI4 RX/error entries point to `alt_Poweron_Reset`.
- SCI0 ISR `INT_SCI0_RXI0@0xAD094` uses GBR=`FFFF34C1`, writes to `FFFF2150+0x13F` and `FFFF9F4C`; SCI2 ISR `INT_SCI2_RXI2@0xAE338` uses GBR=`FFFF9F50`, appends to `FFFF2F00+0x322`, tracks index at `FFFF9831`. Neither writes the Path-B `FFFF8000+` message buffer or calls `sub_2B9A4`.
- `sub_2B9A4` has one direct callsite at `INT_SCI1_RXI1@0x2B86C`, gated by `U8[FFFF8212]!=6` and E3.bit3/bit0 both set (plus the `FFFF8220!=2` path).
- State-6 command `0x34/0x83` routes to `sub_30B2C`; its `sub_2B792` calls pass R4=0 or 0x34, which clear or preserve/reassert E3.bit3 but do not set it from zero.
- The direct `0x08` case in `sub_2C2C0` enters `loc_2C634`. That routine tests `FFFF860D.bit5`; its optional large clear/reinitialization ranges start at `FFFF8478` and `FFFF1000`, it updates `FFFF82E0` / SCI1 control registers, then calls `sub_2C6DA` and `sub_2C74E`. These paths build status output/configure SCI1 but do not write `FFFF82E3`. The `sub_2B8EC` tail of RXI1 only masks SCI status.
- Therefore another active SCI vector and this state-6 setup path do not bootstrap the two E3 parser gates. Parser activation remains open only to non-serial ingress, indirect stores/copies, alternate VBR/runtime contexts, or an unlocated producer. RECORD_ONLY; no ROM/calibration/XML/XDF/tooling/live-ECU/hardware changes.


## 2026-12-31 — Alternate HCAN1 ingress boundary and controlling E3 correction

The alternate vector table sends HCAN1_RM1 to INT_HCAN1_RM1@0xB56F0; HCAN0 receive/error entries and HCAN1 ERS1 point to alt_Poweron_Reset in this table. The HCAN1 ISR copies selected MB30/MB29/MB27 payloads into a local stack frame, then calls sub_B437E or sub_B5392. sub_B437E reassembles CAN fragments in the FFFF3B88+0x1C area with progress fields FFFF3B8A/FFFF3B8C and stages completed data through FFFF3DD0 / FFFF3DA8 state. sub_B5392 copies seven bytes to FFFF3DBC..FFFF3DC2; its other caller sub_BC578 builds a local frame from FFFF2CAC+0x2E. The direct receive/reassembly path stays in the FFFF3Bxx / FFFF3Dxx work areas; no direct write to Path-B FFFF8000+ or FFFF82E3 was found.

Caveat: loc_B4C44 has indexed ROM callback dispatch (mov.l @(r0,r13),r6 then jsr @r6). The callback table / all indirect targets and alternate VBR/runtime contexts are not globally closed. Treat the result as a bounded negative for the direct HCAN1 receive chain only. No CAN-to-Path-B ingress, E3 mutation, accepted external frame, or live execution is demonstrated.

Controlling E3 correction: the newest WO90391 addendum and EVIDENCE/EL19A_FFFF8566_WRITER_REACHABILITY_AND_SCI1_INGRESS_GATES_V1_2026-12-31.md supersede the older inverted-gate summary. The SCI1 parser call is reached when E3.bit3 and bit0 are clear; bit3 is an ISR skip/inhibit bit with identified set/clear producers, and the startup zero-fill leaves both bits permissive. The State-6 0x80/0x08 reset when FFFF860D.bit5 is clear zero-fills E3. Do not retain the previous claim that both bits must be set or that bit3 has no software setter. RECORD_ONLY.


## 2026-12-31 — HCAN1 callback dispatch table resolution

Resolved loc_B4C44 as a 24-byte-stride callback-pointer table at ROM base 0x163C0. Only IDs 0 and 8 have nonzero callback pointers (0xB54B8 and sub_B86C0); the other 22 slots are zero. sub_B49D0 maps the source-buffer first byte from FFFF3BA4 / FFFF3DBC through 0x165F0 and stores the selected ID at FFFF3DA9 / FFFF3DAD. Low-range input 0x10 selects ID0; 0x27 selects ID8. The accepted high-bit input 0xA0 maps to ID0x17, whose slot is null. No other active source byte selects a non-null callback.

Entry 0xB54B8 recognizes FFFF3DA4 event codes 0x81/0xC0/0x85/0xFA/0xFB, updates FFFF3DB8 via sub_B5486 and FFFF3DCE, then clears FFFF3DA4. sub_B86C0 uses WDT_RSTCSR, timer/interrupt state, VBR and TRAPA #0x3E; classify as watchdog/timer/exception-control reinitialization, not a specific CAN reset label. It also has independent direct callers at 0xB7944 and 0xB7A1C.

sub_B49D0's separate optional function-pointer slot is null for all 24 IDs. The +4 neighboring record field is not read by loc_B4C44. A separate list at off_216EC contains loc_B4C44 as entry 6 and off_20B24 points to it, but the outer list consumer/cadence remains unresolved. This closes the callback table's static contents only; accepted traffic and live execution remain unproven. RECORD_ONLY. See EVIDENCE/EL19A_HCAN1_CALLBACK_TABLE_INDEX_AND_HANDLER_TRACE_V1_2026-12-31.md.


## 2026-12-31 — HCAN callback outer-list consumer and interrupt context

The old caveat that off_216EC's consumer was unknown is superseded. off_20B24 is actively used by sub_209A6 at PC 0x20A12, whose loop 0x20A16–0x20A22 calls all eight function pointers sequentially. The worker's only direct caller found is INT_ATU31_IMI3A at 0x20854; vector entry 0x201E4 points to INT_ATU31_IMI3A@0x2040C.

The ISR sets FFFF8641.bit7 at 0x2045A before the worker call. sub_209A6 enters only if FFFF8641.bit1 is clear, sets bit1 at 0x209F0, and loops while bit1 remains set. The callback-group polarity is: bit7 set selects off_216EC; bit7 clear selects other groups. This follows from TST #0x80 / BT/S at 0x209FE–0x20A00 (TST sets T when the bit is zero). After the eight callbacks, the worker clears bit7 at 0x20A44 and continues timer-delta bookkeeping / loop-state testing.

off_216EC entries in order: loc_25220, loc_2525C, message_timer_tick, loc_AF47A, loc_534A8, loc_BC59A, loc_B4C44, loc_B85C2. Therefore loc_B4C44 is callback index 6 in the ATU31_IMI3A context, not a dedicated CAN RX interrupt. The actual ATU interrupt period, bit1's semantic identity and total pass count remain unresolved; packet acceptance and live handler execution are not proven. RECORD_ONLY. Full trace: EVIDENCE/EL19A_HCAN1_CALLBACK_TABLE_INDEX_AND_HANDLER_TRACE_V1_2026-12-31.md.


## 2026-12-31 — HCAN1 receive-byte provenance and selector-gate reconciliation

- Mailbox 30/27 path: sub_B5392 rejects a first payload byte outside 1..7, skips that byte, and copies the next seven bytes unchanged to FFFF3DBC..FFFF3DC2. Therefore FFFF3DBC[0] is original mailbox data byte 1 and is not constrained by the first-byte check. sub_BC578 is a separate internal source of a frame-shaped buffer.
- Mailbox 29 path: sub_B437E simple frames copy mailbox data bytes 1..7 unchanged into FFFF3BA4..FFFF3BAA. Segmented start frames use byte 0 as 0x10-class transport control, byte 1 for length/control, and begin application-payload copying from byte 2; continuation/final fragments append into the same assembly area. The selector source is the first assembled application byte, not the segmented control byte.
- sub_B49D0 maps first source byte 0x10 -> ID 0 and 0x27 -> ID 8. Three different 24-byte-stride arrays: optional pointer 0x163B8+24*ID (all null); per-ID parser 0x163BC+24*ID (ID0 -> 0xB5428, ID8 -> 0xB7AA6); final callback 0x163C0+24*ID (ID0 -> 0xB54B8, ID8 -> sub_B86C0).
- Correct status distinction: bit 6 set permits selector parsing and is cleared on consumption; at loc_B4C44's initial TST #4 / BT callback loop, bit 2 set enables final callback dispatch and is cleared before the final table lookup; bit 2 clear skips. This loop precedes the separate bit-6 buffer-parse pass. This corrects the earlier bit-2 polarity in the detailed callback trace.
- This closes static frame-to-selector/table reachability, not live bus traffic, accepted frame, callback execution, or CAN-to-Path-B / FFFF82E3 mutation. RECORD_ONLY; no ROM/calibration/XML/XDF or live ECU changes. Primary trace: EVIDENCE/EL19A_HCAN1_CALLBACK_TABLE_INDEX_AND_HANDLER_TRACE_V1_2026-12-31.md §11.


Producer-side qualification: sub_B5392 sets FFFF3DAC.bit6 directly after its successful mailbox-30/27 copy (0xB53FA–0xB53FE). The mailbox-29 simple path calls sub_B5356, which sets FFFF3DA8.bit6 (0xB5374–0xB5378). The mailbox-29 0x10-class segmented-start path only stages its first payload fragment and fragment state in the inspected branch; it does not take the simple-path sub_B5356 call at that point. The exact completion-to-parse-pending handoff for segmented packets remains open. Do not assume a start fragment alone raises bit6.


## 2026-12-31 — HCAN1 callback-pending producer chain

- Positive per-channel bit2 writer is sub_B52CE. It ORs bit2 into FFFF3DA8+4*channel only when FFFF3DB4+channel == 0 and R5 == 0.
- Parser/status route: sub_B512A's bit1-clear branch takes loc_B52BA and explicitly forces R5=0 before sub_B52CE. Initial sub_B4B86 state has channel0 bit1 set / bit2 clear, channel1 bit1 clear / bit2 clear.
- Channel0 preparation: raw selector 0x3E -> parser ID0x0E -> sub_B5524. One-byte payload 0x02 calls sub_B4982 to clear bit1, then sub_B512A. If DB4 remains zero, bit2 can be set. ID0x0E's final callback pointer is null, so it is a state-preparation path only. A subsequent valid ID0 payload can stage FFFF3DA4 and set bit2 for final handler 0xB54B8.
- ID8 parser sub_B7AA6 -> sub_B7890: qualified normal payload 0x81 can directly invoke sub_B86C0 at 0xB7944 before sub_B512A; selected special FA/FB paths can also invoke it directly. Error paths write nonzero DBx status, blocking the bit2 write. ID8 has a separate final callback pointer to sub_B86C0.
- Independent SLE1 route: sub_B4E30 can call sub_B52CE directly for channel0 if FFFF3DB9.bit2 is clear, DB4 is zero, and its caller argument is R4=0. Only the sub_B48AC path from INT_HCAN1_SLE1 with FFFF3B9D in {0x30,0x50} supplies that zero argument. The ISR itself requires the HCAN1 TX-acknowledgement condition. Other four direct sub_B4E30 callsites pass 3,3,2,5 and cannot set bit2.
- loc_B4C44 consumes bit2 before its bit6 parser pass. These are static possibilities, not accepted live frames, actual SLE1 events, callback execution, or CAN-to-Path-B / FFFF82E3 writes. Full evidence: EVIDENCE/EL19A_HCAN1_CALLBACK_TABLE_INDEX_AND_HANDLER_TRACE_V1_2026-12-31.md §12. RECORD_ONLY; no ROM/calibration/XML/XDF/live changes.


## 2027-01-01 — HCAN1 SLE1 global inhibit and FFFF3B9D state lifecycle

- Global FFFF3DB9.bit2 is a one-shot suppression bit in sub_B4E30. Under SH-2 TST polarity, bit2 clear takes the branch to sub_B52CE (R4=0); bit2 set falls through to AND #0xFB, clears itself, and returns without setting the per-channel callback-pending bit. Do not confuse global FFFF3DB9.bit2 with per-channel FFFF3DA8/FFFF3DAC.bit2.
- No ordinary positive setter for FFFF3DB9.bit2 was found in the audited HCAN1 transport/SLE1 code. sub_B4E30 only consumes it; sub_B4E4E and sub_B4F4E modify other DB9 bits; sub_B4B86's whole-word update changes DB8.bit7 and preserves DB9. Its power-on seed remains unlocated. The Path-B state-5 sub_2BDA6 packet-directed copy is a separate conditional arbitrary-destination capability that could theoretically target FFFF3DB9, but no accepted write is proven.
- FFFF3B9D is reset to zero by sub_B4226. Its 0x50 state has three static producers: the callback-worker sub_B4278 queue path; sub_B434A's worker follow-on path; and the HCAN1_RM1 / sub_B437E receive path for a qualified large 0x10-class segmented transfer. Its only located 0x30 producer is sub_B46D2's timer/transport-ready branch, gated by FFFF3B88&0x30==0x30, sub_B560E returning 1, and the zero word-at-GBR+8 branch.
- INT_HCAN1_SLE1 calls sub_B48AC on the primary TXACK1 bit-0x1000 path. States 0x30 and 0x50 take the same sub_B4E30 route and are then cleared to zero. Thus these are ordinary internal transport states consumed by the SLE1 acknowledgement path, not an isolated diagnostic state machine; the actual SLE1 interrupt remains unobserved.
- Coincidence with parser-generated selector state is statically possible. SLE1's zero-argument sub_B4E30 path can set FFFF3DA8.bit2 (if global FFFF3DB9.bit2 is clear and FFFF3DB4 is zero), allowing the next loc_B4C44/ATU31 pass to consume that channel-0 pending bit and dispatch the selector already staged at FFFF3DA9. It does not overwrite selector bytes and does not set channel-1 FFFF3DAC.bit2 / FFFF3DAD. If global FFFF3DB9.bit2 is set, that SLE1 attempt is suppressed once and the global bit self-clears.
- Full evidence: EVIDENCE/EL19A_HCAN1_CALLBACK_TABLE_INDEX_AND_HANDLER_TRACE_V1_2026-12-31.md §13. RECORD_ONLY. No ROM, calibration, XML/XDF, scanner/tooling, live ECU, or hardware changes.


## 2027-01-01 addendum — FFFF3DB9 word-wide writer byte-lane correction

The Section 13 HCAN1 callback report's earlier description of `sub_B4B86` as changing DB8.bit7 while preserving the entire DB9 byte was incorrect and is superseded by report Section 14. SH-2 word layout is big-endian in the listing: `word_B5126` is shown as bytes `FF 0F` and value `h'FF0F`. Both `sub_B4B86` (PCs `0xB4B9A–0xB4BA2`) and `sub_B5408` (store in delay slot `0xB5416`) compute `(old_word & 0x007F) | 0x0080`. This zeros FFFF3DB8, sets FFFF3DB9.bit7, and preserves FFFF3DB9.bits0–6 including bit2.

The additional fixed DB9 byte writer `loc_B4AE6` applies `AND #0xFD`, clearing bit1 but preserving bit2. The other audited DB9 mutators either consume/clear bit2 in `sub_B4E30`, or alter bits1/3/4/5/7 without setting bit2. No ordinary positive local setter for FFFF3DB9.bit2 was found. The conditional packet-derived `sub_2BDA6` Path-B write possibility remains unobserved; startup value remains unresolved. The one-shot SLE1 suppression interpretation is unchanged. See [HCAN1 callback report §14](EVIDENCE/EL19A_HCAN1_CALLBACK_TABLE_INDEX_AND_HANDLER_TRACE_V1_2026-12-31.md#14-ffff3db9-word-wide-writer-correction--2027-01-01). RECORD_ONLY.


## 2027-01-01 addendum — HCAN1 states 0x30 / 0x50 and mailbox-28 TXACK1 route

The traced 0x30 and 0x50 protocol states are distinct producer states but share the same outbound hardware path: `sub_B41FE` -> `sub_B560E` -> `sub_B5580`, selector 0, HCAN1 mailbox-28 block at 0xDC80, eight-byte payload sourced from FFFF3DD0, and TXPR1 bit 0x1000 at 0xD820. INT_HCAN1_SLE1 consumes TXACK1 bit 0x1000 at 0xD830, writes IRR 0x0100, clears FFFF3DE3, and calls `sub_B48AC`; that state consumer sends both 0x30 and 0x50 through the same `sub_B4E30(R4=0)` path before clearing FFFF3B9D.

The 0x50 producers remain three distinct contexts (`sub_B4278` segmented-buffer transmit, `sub_B434A` supplied command byte, and `sub_B437E` receive-driven 0x32 response). The sole identified 0x30 producer is the timer/countdown/zero-remaining-data branch in `sub_B46D2`, which pads the frame and uses the same submit helper. **Branch correction:** `sub_B434A` requires FFFF3B9D==0 and FFFF3B88.bits4–5 clear; its `TST #0x30; BF` sends nonzero masked values to the error path. An earlier note saying those bits had to be set is superseded. Exact state names, live TX/ACK behavior and higher-level payload semantics remain unproven. See [HCAN1 callback report §15](EVIDENCE/EL19A_HCAN1_CALLBACK_TABLE_INDEX_AND_HANDLER_TRACE_V1_2026-12-31.md#15-states-0x30--0x50-share-the-hcan1-mailbox-28-transmitack-route--2027-01-01). RECORD_ONLY.


## 2027-01-01 addendum — FFFF3DE2 / FFFF3DE3 scheduler lifecycle correction

Corrects the Section 15 shorthand: **FFFF3DE2.bit0 is an enable latch, not a busy flag.** In both `sub_B560E` (TST #1 / BT/S at 0xB5616–0xB5618) and `sub_B5580` (TST #1 / BT at 0xB55C0–0xB55C2), SH-2 polarity routes a clear bit to the skip/failure path; a set bit permits slot reservation and TXPR1 request.

`sub_B5600` is the only fixed-address positive writer found for DE2.bit0. It writes FFFF3DE3=0xFF (free sentinel), writes FFFF3DE2=1, then enters `loc_B4908`: state zero returns immediately; a nonzero FFFF3B9D state retries `sub_B560E` with selector 0 until submission returns 1. Its only direct caller is `sub_AFA9E` at PC 0xAFB06; `sub_AFA9E` itself has direct callers at 0x297EC and 0xB01C8 (the latter inside `callback_process_records_dispatch_30`).

The fixed FFFF3DE3 owner-byte transitions are: initializer writes 0xFF; `sub_B560E` claims it with caller token 0 at 0xB5658 only when the sentinel is free; `sub_B5580` releases it to 0xFF on failed owner/enable check; SLE1 TXACK1 path releases it to 0xFF at 0xB56A8. The direct call graph's three `sub_B560E` call forms all pass selector 0. No ordinary fixed-address clear writer for DE2.bit0 was found. RAM reservation does not establish pre-init value; Path-B generic copy remains only a conditional out-of-band candidate, with no actual write or live event established. See [HCAN1 callback report §16](EVIDENCE/EL19A_HCAN1_CALLBACK_TABLE_INDEX_AND_HANDLER_TRACE_V1_2026-12-31.md#16-ffff3de2-enable-latch-and-ffff3de3-single-slot-ownership-lifecycle--2027-01-01). RECORD_ONLY.


## 2027-01-01 — WO90375 Channel-7B software-gap closure

Published `EVIDENCE/EL19A_WO90375_CHANNEL7B_REMAINING_SOFTWARE_GAPS_CLOSURE_V1_2027-01-01.md` and appended the controlling checkpoint to `CONTROL/WO90375.md` §27.

- `FFFF3620.bit3` is a snapshot of live `FFFF3632.bit3`; `sub_BE2B8` clears it and the RAM/ROM/DMAC integrity monitor `sub_BE352` sets it for fail-safe fallback.
- `FFFF1E6C.bit5` is a snapshot of live `FFFF1E77.bit5`; `sub_AF374/sub_AF410` generate the qualified one-sweep event, followed by the existing seven-sweep `sub_AF484` latch.
- The ADF2 X query on its normal data arm is `FFFF8494>>8`, sourced from the periodic snapshot of A552-corrected `FFFF8496`; `FFFF8496` is derived from the `0x10FEA` ECT-indexed result and `0x0A552` multiplier. Keep the upstream TP-like engineering unit uncalibrated and preserve the separate literal-`0xFF` bypass arm.
- Corrected `FFFF85A4` to 50 diagnostic RPM/count and `0x0F4AE` to 1,200–5,200 diagnostic RPM; withdraw the earlier ×400 interpretation. `FFFF85A9` is a distinct ×25 query.
- Slot-1 `FFFF16E4/FFFF1D75/FFFF1D0B` is a bounded negative: no active direct R4=1 caller, producer or consequential consumer established; BFR7B uses the slot-0 snapshot `FFFF1D0A`.
- No remaining issue from this bounded pass blocks software-side Channel-7B feed-forward PWM isolation. Separate physical and other WO90375 branches remain open. WO90375 lifecycle remains OPEN. RECORD_ONLY; no ROM, calibration, XML/XDF, or hardware changes.


## 2027-01-01 — Path-B progression-5 return and HCAN1 FFFF8224 overlay qualification

The Stage-16 Path-B / SCI1 review now resolves the local progression and qualifies its interaction with an independent HCAN1 status overlay.

- RXI1 ordinary parser entry requires U32[FFFF8220] != 2, U8[FFFF8212] != 6, and FFFF82E3.bit3/bit0 both clear. The FER-qualified sub_2B88A entry helper runs before these gates; under SSR1.FER=1 and PCDR_W.bit1=0, it clears E3.bit0 and sets FFFF82E0.bit6. When E3.bit3 is clear (or FFFF8212 was 6), it also resets FFFF8212 to zero. It does not clear E3.bit3.
- FFFF82E3.bit0 has two identified transitions: sub_2B88A@0x2B8B4 clears it; sub_2BEAC@0x2BF48 sets it under progression2, PCDR_W.bit1 high, E5=2..3 and `ROM[0x8405].bit2` set. The latter branch commits U32[FFFF8224]=5.
- The local state-5 branch changes the progression longword to 1 at 0x2BFDE on a subsequent sub_2BEAC invocation only if the entire U32[FFFF8224] still equals exactly 5. State1 waits for E0.bit6; the FER helper is its qualified producer; a later sub_2BEAC call consumes the latch, resets E5 and commits state2.
- Independent HCAN1 ISR sub_3DDE can set FFFF8224.bit5, then bit4 and bit6 after accepting a message/frame. This overlays the high byte of the same longword, preventing exact equality tests while status bits remain set.
- Cleanup is partially resolved: periodic sub_36A6 (direct call at 0x0E76) clears FFFF8224.bit6 at 0x37D2–0x37D6, then calls sub_3458(R4=1); sub_3458 has conditional paths clearing bit5 at 0x3528–0x352E / 0x3552–0x3556. A separate routine beginning at 0x360E clears bit4 (and other status bits) at 0x366E–0x3672, but its caller/activation was not resolved. Consequently do not claim complete automatic clearing of the CAN overlay or a proven live 5→1 transition after a CAN receive.
- PC1 remains the best-supported interpretation of PCDR_W.bit1 under SH7058 POR defaults; its actual board signal and voltage remain unobserved.

Controlling trace: EVIDENCE/EL19A_BFR7B_SELECTOR_AND_UPSTREAM_DATAFLOW_2026-12-31.md §§21–23 and its final corrective addendum. Supporting traces and corrections are appended to CONTROL/WO90391.md, CONTROL/WO90375.md, EVIDENCE/EL19A_PATH_B_POLLER_AND_FLASH_HANDOFF_RECONCILIATION_V1_2026-12-31.md, and EVIDENCE/EL19A_FFFF8566_WRITER_REACHABILITY_AND_SCI1_INGRESS_GATES_V2_2026-12-31.md. Static only; no accepted CAN/SCI frame, live progression, physical pin measurement, or hardware activity is established. No ROM, calibration, XML/XDF, A2L, LST or tooling changes.


## 2027-01-01 — WO90394 Master Xref Pool / metrology / RAT_FUNC integration extension

Published an additive source-preserving calibration/metrology graph layer for WO90394:

- `EVIDENCE/EL19A_MASTER_FUNCTION_XREF_METROLOGY_NODES_V1_2027-01-01.tsv`
- `EVIDENCE/EL19A_MASTER_FUNCTION_XREF_METROLOGY_RELATIONSHIPS_V1_2027-01-01.tsv`
- `EVIDENCE/EL19A_MASTER_FUNCTION_XREF_METROLOGY_INTEGRATION_V1_2027-01-01.md`

The integration uses Master Xref Pool v1.3.0 artifact 18269867837 (ZIP SHA-256 `b2462f3dcd42f8609ae87105865ddb27486b3397998ec0851b3ab5c8ed52c775`), current target metrology register V2 (blob `a65c6eb040c1f472b09ddd54bef71f89080058b4`), corrected RAT_FUNC direction audit V2 (blob `e2286acddabe7f17b20831d38e07ecbc95681796`), and the WO90390 runtime-edge ledger (blob `50fb02e640bd6f42e1393567ea36db9f1648550d`).

Graph validation: 305 typed nodes, 344 unique directed relationships, 45 WO90390 runtime-path rows, 55 code-label references, 129 RAM-field references and 22 RAT_FUNC audit records; zero dangling references and zero duplicate semantic edges. A2L sources/methods remain keyed by source hash plus source-local identifier. RAT_FUNC declared PHYS→INT and analytic inverse INT→PHYS are separate. Target axes and donor Z factors remain separate; no donor unit is promoted without target arithmetic proof.

This is an additive enrichment only. WO90394 remains OPEN: the whole-image function index, structural relationship graph, Nissan multi-layer chain correlation outputs and original acceptance criteria are not claimed complete. No ROM, calibration XML/XDF, axes/scalings, calibration values, tools, ECU state or hardware changed.


## 2027-01-01 — Master Function Atlas and Nissan chain/calculation/patent overlay V1

Published the first integrated master-function atlas package under WO90394.

- Pinned EL19A f501 ROM and exact annotated listing hash; connected the existing whole-image R01–R31 regions and Z01–Z22 functional zones to the function/GBR, call/dispatch/ISR, ROM-reference and RAM-access indexes.
- Structural populations: 1,877 function/GBR entry candidates; 1,862 call-summary records; 6,118 resolved static calls; 233 unresolved indirect/unhandled call observations; 342 ISR/vector edges; 17 dispatch target rows; 7,879 nodes; 10,374 base graph relationships; 1,053 ROM access relationships and 22,577 RAM access relationships. WO65116 extents remain candidate-grade and R/Z membership is candidate-interval overlap, not final boundary adjudication.
- Integrated a 15-row target-object ledger across chain fingerprint, target calculation, Nissan A2L symbol/function/signal relations, patent equation/stage comparison and ROM/RAM/R/Z overlay. Supporting registers include 15 symbol rows and 3 chain pattern comparisons.
- Strong VTC correlations: 0x0A452 with V6 mMKPVTC/mMKPVTCL P-gain function group; 0x0F48E with mTVTBASE/mTVTBASEL neutral-position duty group and close target/donor compare quantization. Exact symbol identity and physical solenoid endpoint remain unproved.
- APS/TPS degraded-mode: 0x0F0B2/mTSENNRPM and 0x09828/mTPSLMT correlate with V6 KF7-450.50[10] Software limp home declaration cluster. The target 0x0F0B2 path remains a below-threshold contribution, not a proven conventional high-side speed limiter; physical channel identities remain unresolved.
- ETC/QH0/TVO: reciprocal target table families correlate with V6/Juke symbol/axis and V6 native FUNCTION_LIST clusters. The target sub_36A26 formula (new×26 + old×230)>>8 is a direct calculation-pattern match to US6276333B1 Eq.3; the patent's gate/direction sequence differs and physical tQH0 units/identity remain unknown. The 0x0FEE0→mTATVO candidate is explicitly rejected.
- US6209518B1 / US6276331B1 provide staged APS/TPS fail-safe comparison points; US6637391B2 / US6729280B2 provide VTC feedback/feed-forward/reference-learning comparison points. They are pattern comparators, not target implementation proof.
- Manifest and detailed evidence report are indexed in EVIDENCE/README.md. WO90394 remains IN_PROGRESS pending further function boundary adjudication and extension of the same integrated correlation method to the high-value fuel/ignition and monitor/qualification chains. No ROM, LST, A2L, XML/XDF, calibration values, tools, workbook, live ECU or hardware changed. RECORD_ONLY.


## 2027-01-01 — ignition and fuel/A-F integration extension to Master Function Atlas

The atlas's existing chain × calculation × A2L/function × patent model has been extended using already-published target traces.

- Added seven ignition symbol-family rows: mTA5N/TP/TW three-map retard family; mTADVC1/2 coolant correction pair; mTCRADV cranking-retard candidate; mTKADVA/R two-stage initial-retard pair; mTTRADV1/2/22/3/4 five-window family; mTKMRTRQH/QR high/regular torque-down pair; and the lower-confidence mTFNCRADV cold-start candidate.
- Added ignition chain overlays for the coolant-retard families, the cranking/initial-retard sequence and high/regular torque-down selector. Exact per-symbol native V6 FUNCTION_LIST edges are not all independently surfaced by the v1.2 anchor export, so those are explicitly source-report-derived; no false “membership verified” claim is made.
- Nissan US20020026925A1 is a partial strategy comparator for cranking/start retard (ignition-count/elapsed-crank and coolant/restart qualification). It is not asserted as exact target implementation; target inputs are not equated with patent counter/temperature variables. Five-window mTTRADV suffix-to-address mapping remains unresolved.
- Added fuel/A-F target-only rows: 0x0A552 Main Fuel Trim writer/reader relation; separate unresolved 0x0AB22 candidate; and A/F PI/STFT/LTFT control chain. Target evidence reuses the established sub_56B3C controller input path, loc_55264→FFFF1C6C Bank-1 STFT write and sub_50888(0)→FFFF1C82 LTFT write. No donor symbol or patent equivalent is claimed where unavailable.
- The MAF/model path remains distinct: loc_379B0→FFFF18DC and sub_37424 consumer. FFFF84AC is not promoted to injector duration; 0x0FEE0 remains ETC-conditioning, not an accepted physical MAF transfer curve. FFFF1C6E is alignment only, FFFF1C84 inactive, and no Bank-2 STFT write is inferred.
- Updated the symbol crosswalk, chain comparison register, 25-row integrated ROM correlation ledger, detail report, atlas navigation report, manifest and EVIDENCE/README.md. Donor values/scales/axes are not transferred to the target.

**Current integrated scope:** seven chain comparisons; 22 Nissan symbol crosswalk rows; 25 target-object/control-chain correlation rows. The structural counts remain 1,877 candidate function entries, 10,374 base graph edges, 1,053 ROM access relations and 22,577 RAM access relations.

**Next:** extend to monitor/qualification only where a source-pinned A2L/patent pattern and target code chain provide real leverage; continue bounded function boundary/summary reconciliation. WO90394 remains IN_PROGRESS. No ROM/LST/A2L/XML/XDF/calibration/tool/workbook/vehicle changes. RECORD_ONLY.


## 2027-01-02 — Master Function Atlas diagnostic extension and ledger reconciliation

Completed a bounded read-only extension of WO90394 using already-published ignition, fuel/A-F, misfire and Z17 monitor evidence. The three machine-readable correlation registers and manifest were read back from main.

- Final overlay counts: **23 Nissan-symbol correlation rows, 9 chain-pattern comparisons and 27 integrated ROM-object/control-chain rows**. The previous 15/3/15 manifest population has been superseded; the manifest now carries the verified ledger blob hashes and current row counts.
- Corrected the five initial-retard windows at `0x0F312/0x0F316/0x0F31A/0x0F31E/0x0F322`: their branch selection is in `sub_45AB6` / `FN_045AB6`, not `sub_46744` / `FN_046744`. Source report §15 offers a provisional ordinal `mTTRADV` suffix map; retain it as provisional.
- Promoted the target-side `0x0AB22` chain from open candidate to a traced rich-operation/fuel-correction path: `sub_4E24C` reads the 8×8 surface using RPM and load-like axes, applies 129/130 hysteresis and stock writer arbitration, and routes the derived state through `FFFF1C9C/FFFF1C9A` into `sub_5425C` per-channel fuel calculation. This is not a continuous AFR command; physical units and injector-on time remain unresolved. `0x0A552` Main Fuel Trim remains separate.
- Retained the A/F P/I and learned trim chain as target-only: signed internal inputs in `sub_56B3C`, Bank-1 STFT at `FFFF1C6C`, and computed-pointer Bank-1 LTFT write `sub_50888(0)` → `FFFF1C82`. No direct Nissan A2L function or patent match is accepted.
- Added Z17 monitor architecture as target-only: `sub_A6B30` ordered state-gated child orchestration, `sub_ABD58` separate mask/snapshot/runtime qualification and `sub_71F74` shared DTC-record persistence. The direct child-to-slot map remains incomplete; no generic A2L or patent match is attached.
- Added a misfire negative control: `sub_795AE` aggregates four UWORD comparisons with a two-or-more threshold. The older target `0x894D/E` → donor `mMFNID/mMFPID` assignment is withdrawn; those symbols align to `0x894A/B`, whereas `0x894D/E` align to `mMFSPC/mMFSPE`, whose descriptions do not establish the target threshold semantics. No exact donor-role or patent-algorithm match is accepted.
- Updated detail report, atlas navigation, manifest and EVIDENCE/README. Donor values, conversions, axis units and source FUNCTION_LIST membership semantics remain separate from target facts. No ROM, LST, A2L, XML/XDF, calibration payload, scanner/tool, script, test, workbook, ECU state or hardware changed.

**WO90394 remains IN_PROGRESS.** Remaining acceptance work is bounded pinned-LST instruction-level function-entry/extent adjudication, review of 24 no-summary candidate entries and unresolved indirect/tail/dispatch paths, plus final graph-shard/source-denominator reconciliation. The 1,877 function extents and R/Z interval edges remain candidate-grade, not a completed instruction-level census.

**Repository state:** RECORD_ONLY; integration gate remains UNLOCKED.

### 2027-01-02 — final integrated-ledger schema correction

- Normalized all 27 rows in `EL19A_MASTER_FUNCTION_CHAIN_CALC_FUNCTION_ROM_CORRELATION_V1_2027-01-01.tsv` to a 24-column schema, separating A2L function/signal comparison, patent comparison, donor evidence and the donor-evidence-is-target-proof flag. The legacy `CORR-ETC-009` row's V6 `mTATVO` false-friend evidence, target weighted-lag equation and US6276333B1 patent equation are now mapped to separate fields.
- Re-read every row: 27/27 have exactly 24 columns. Final data counts remain 23 symbol rows and 9 chain-pattern rows; the manifest is repinned to the normalized integrated TSV blob and records 27 rows / 24 columns.

## 2027-01-02 — sequential callback-table and function-boundary integration (WO90394)

- Pinned-LST review proves `off_2187C` is 122 unique big-endian callback pointers in `[0x2187C,0x21A64)`, executed sequentially by `sub_20DCE` through `jsr @r2` at `0x21212`; the pointer increments in its delay slot. All 122 target slots now appear in the dispatch register and typed master graph.
- Corrected the function boundary: `sub_20DCE=[0x20DCE,0x212C0)`, RTS `0x212BC` plus R8 delay slot `0x212BE`; `sub_20FEA` is an interior label/basic block; `loc_2131C=[0x2131C,0x21406)`, RTS `0x21402` plus R9 delay slot `0x21404`. The intervening `[0x212C0,0x2131C)` range is data/literal storage.
- Reassigned nine direct calls to `loc_2131C`, removed the resolved JSR `0x21212` from unresolved observations, and retained the other seven register-indirect JSRs in `sub_20DCE` as unresolved pending separate target evidence.
- Reattributed 65 memory-access rows by source PC (61 to `FN_020DCE`, four to `FN_02131C`); all 23,630 ROM/RAM access rows and six RAM shard denominators are preserved. No access remains assigned to `FN_020FEA`.
- Verified integrated products: 1,882 function-index rows; 7,946 nodes; 10,636 typed relationships; 6,250 resolved call-target edges; 225 unresolved observations; 1,993 call-summary rows; 147 dispatch rows. Summary mismatch count is zero; relationship IDs are unique and endpoints resolve; no required provenance fields are blank.
- Evidence report: `EVIDENCE/EL19A_SEQUENTIAL_CALLBACK_TABLE_AND_FUNCTION_BOUNDARY_ADJUDICATION_BATCH_05_2027-01-02.md`; navigation report section 18; WO90394 remains IN_PROGRESS. Full function census, 340 remaining pointer-map rows, other indirect targets and physical endpoint semantics remain open. No ROM/calibration/A2L/XML/XDF/tool/ECU/hardware changes. RECORD_ONLY.


## 2027-01-02 — Correct State-5 poller-tail / State-6 dispatcher ancestry

The earlier PROJECT_STATE sentence stating that the direct `0x08` case in `sub_2C2C0` enters `loc_2C634` is incorrect and superseded by `EVIDENCE/EL19A_SUB2C574_SECOND_CALLSITE_STATE5_TAIL_RECONCILIATION_V5_2027-01-02.md`.

- The `0x80/0x08 -> loc_2C634` branch is at `0x2C29A` inside `sub_2C220`, called from the outer-State-5 arm at `0x2B6F8`.
- `loc_2C634` has one direct branch-in (`0x2C29A`) and calls `sub_2C74E` at `0x2C6CC`; `sub_2C74E` has one direct caller.
- The selector-`0x34` call to `sub_2C574` at `0x2C90E` is in that State-5 setup/poller tail. It is not a State-6 poller.
- Outer State 6 separately calls `sub_2C2C0` at `0x2B718`. Keep it distinct from State-5 `sub_2C220` and the `0x2C90E` copy call.

### 2027-01-02 — index-only function candidates and ATU31 callback table (WO90394 batch 06)

- Reviewed the 20 remaining index-only function labels. Thirteen are retained as reset/interrupt roots; false function boundaries removed include `glb_21F98` (embedded pointer table), `def_42112` (switch-default block) and `callback_update_9A66_entries` (interior branch block). Added real callback entry `loc_B0060` and restored full extent for `callback_process_records_dispatch_30`, absorbing its interior `call_sub_B0850` and `cleanup_finalize_sub_B3FB8` labels.
- Reconciled target-backed extents for `copy_longwords_by_size`, `sub_41F60`, `sub_ABADA`, SCI0 RXI0, HCAN1 OVR1, `loc_B0060` and the record-processing callback. Interrupt handlers use their RTE plus executed delay-slot boundaries; subroutines use RTS plus executed delay slots.
- Proved and integrated the 62-entry `off_21760` ATU31 callback sweep owned by `sub_209A6`; the 62 unique targets are now in call graph, dispatch register and typed master relationships. This table is distinct from the 122-entry `off_2187C` TRAPA62 sweep.
- Reclassified the 61 broad pointer-scan rows covering ATU31 callback entry words from false CPU-vector edges to callback-table entry/target relationships; no CPU vector-table boundary is claimed.
- Resolved the fixed literal JSR at `0x20F5A → sub_22008` and the fixed BSRF at `0xABACE → sub_ABADA`. Removed both from unresolved graph/register products. Existing ten fixed-helper resolutions in `sub_20DCE` remain intact.
- Current master counts: index 1,878; nodes 7,937; typed relationships 10,696; resolved call-target edges 6,324; unresolved observations 213; call summary 2,053; dispatch rows 209; ROM/RAM access rows 23,630. Summary mismatches, index-summary count mismatches, dangling relationship endpoints and duplicate edge IDs are all zero.
- 17 source-PC memory-access records were reassigned while preserving all 23,630 access rows and six RAM shard denominators. Full function census, 279 remaining broad pointer-map candidates, other unresolved indirect calls, Z17 child-to-DTC/slot mapping, orphan code islands and unproven physical semantics remain open. No ROM/calibration/A2L/XML/XDF/tool/ECU/hardware changes. RECORD_ONLY.


## 2027-01-02 — Path-B outer-State-5 bootstrap barrier

The static caller/state audit in `EVIDENCE/EL19A_PATHB_OUTER_STATE5_BOOTSTRAP_GATE_AND_PACKET_COPY_CYCLE_V6_2027-01-02.md` finds that selected f501 boot zeroes outer state and `FFFF82E0.bit2`. The ordinary outer-State-2 transition to State 3 is gated by E0.bit2 set; if clear, state 2 is retained. The alternative State-4 recovery is downstream of prior State-4 entry and requires either E0.bit2 or a nonzero `FFFF8444 & 0xC0` mask. The two explicit `sub_2BDA6` copy call sites are both behind outer State 5, so they cannot explain the first State-5 admission in the known fixed-ROM path. No ordinary fixed 0-to-1 setter for E0.bit2 is identified. Unlocated indirect/external/alternate boot sources remain possible; global unreachability is not claimed. RECORD_ONLY; flash chain NO-GO.

## 2027-01-02 — FFFF82E0.bit2 indexed-RMW audit

`EVIDENCE/EL19A_FFFF82E0_BIT2_INDEXED_RMW_AND_FIRST_SEED_AUDIT_V7_2027-01-02.md` resolves the effective destinations for unresolved-xref GBR=`FFFF82E0` byte-RMW rows. None sets E0.bit2; `sub_2C0EA@0x2C0F2` only clears bits2/3, `sub_2B88A` sets bit6, `INT_SCI1_TEI1` sets bit1/clears bit0, and the other rows target E1/E3/E0+4 or E0.bit0. This closes that indexed-RMW population only; first post-boot bit2 seed remains open in computed/indirect/external/alternate contexts. RECORD_ONLY; flash chain NO-GO.

## 2027-01-02 — V8: SCI1 parser first-setter for FFFF82E0.bit2

`EVIDENCE/EL19A_FFFF82E0_BIT2_SCI1_PARSER_FIRST_SEED_AND_STATE5_BOOTSTRAP_RECONCILIATION_V8_2027-01-02.md` supersedes V6's claim of a fixed-ROM bootstrap barrier. `sub_2B9A4` sets E0.bit2 at `0x2BB20` when its internal `U32[FFFF8218]` parser state is 3. The parser itself enters state3 when `U8[FFFF8107]==0` at `0x2BADA..0x2BB0C`; next parser invocation sets E0.bit2 and advances state to4. Selected boot zeroes the parser state but later outer-state1 setup enables SCI1 RIE/RE and clears the E3 gates for the RXI1 parser. The outer State-2 gate can then progress subject to checksum/header conditions. Static only; no accepted receive stream or runtime transition observed. Full flash chain remains NO-GO.

## 2027-01-02 — V9: E0.bit2 parser setter retained; SCI1 RIE bootstrap open

`EVIDENCE/EL19A_SCI1_RIE_AND_E0_BIT5_BOOTSTRAP_DEPENDENCY_RECONCILIATION_V9_2027-01-02.md` qualifies V8. `sub_2B9A4@0x2BB20` remains a confirmed direct setter of FFFF82E0.bit2, but its clean-boot reachability is not proven. `sub_2B4A4` outer-State0 requires E0.bit5 set to enter State1; the known E0.bit5 setter in `sub_2BEAC` requires progression2, which needs E0.bit6. E0.bit6 is set in SCI1 ERI/RXI ISR. The only reviewed direct SCR1 RIE-bit6 setter is `sub_2C164`; its State1 caller already requires E0.bit5, while its other caller is phase2-dependent and phase2 source remains unknown. Other SCR1 writes do not set RIE. No global deadlock claim: SCR1 reset value/alternate or indirect sources remain open. Static only; flash chain NO-GO.

## 2027-01-02 — V10: SH7058 SCR1 power-on reset confirms RIE=0

`EVIDENCE/EL19A_SH7058_SCR1_POWERON_RESET_AND_PATHB_BOOTSTRAP_RECONCILIATION_V10_2027-01-02.md` uses Renesas SH7058 Rev.3 Hardware Manual §15.2.6: SCR initial value H'00; initialized by power-on reset and hardware standby; not initialized by manual reset or software standby. Bit6 RIE disables both RXI/ERI at zero and enables them at one; SCR1 is FFFFF00A. Thus clean POR begins with RIE disabled, strengthening V9's fixed-code activation dependency into a POR-specific bootstrap loop. Manual reset/software standby may retain RIE. `sub_2B9A4@0x2BB20` is still a valid E0.bit2 setter, but its clean-POR invocation remains unproven. No global deadlock claim; full flash chain NO-GO.

## 2027-01-02 — V11: progression-0 SCI1 RIE bootstrap

`EVIDENCE/EL19A_SCI1_RIE_EARLY_BOOTSTRAP_VIA_SUB2BEAC_PROGRESS0_V11_2027-01-02.md` supersedes V9/V10 SCR mask interpretation and clean-POR loop conclusion. SH7058 SCR bit6=RIE; `OR #0x50` sets RIE+RE, not TE+RE. `sub_2BEAC` progression0 executes it at `0x2BECE` (store `0x2BED2`) when `U32[FFFF8224]==0` and PCDR_W.bit1 is set. `loc_2B380` calls it at `0x2B39E` before outer-state dispatch; this is ATU31 62-entry table slot41, first statically eligible at tenth actual `INT_ATU31_IMI3A` entry. This supplies a fixed-ROM RIE setter before outer State1. PCDR/timer gates and actual runtime event remain unobserved; progression1/2 still require the known E0.bit6 and E0.bit5 conditions. POR SCR=0/manual-reset retention fact remains valid; no global deadlock claim; flash chain NO-GO.


## 2027-01-02 — V12: PC1/RxD1 input identity and progression-1 E0.bit6 sequence

`EVIDENCE/EL19A_PCDR_PC1_RXD1_FER_QUALIFIER_AND_PROGRESSION1_E0_BIT6_V12_2027-01-02.md` closes the static PCDR hardware discriminator. Selected startup sets `PCIOR_W=0x0015` and `PCCR_W=0x0055`, leaving PC1 input and selecting RxD1. `PCDR_W.bit1` (`FFFFF73E`, PC1DR) is therefore a PC1/RxD1 pin sample. The startup `PCDR_W=0x0015` latch write does not force the sample to zero.

The ordered conditions are: progression 0 requires PC1/RxD1 sample=1 to set SCR1 RIE+RE and progression=1; `sub_2B88A` then requires SSR1.FER=1 plus a separate PC1/RxD1 sample=0 to clear E3.bit0 and set E0.bit6; progression 1 later consumes E0.bit6 and advances to 2 without another PCDR read. Renesas describes RxD sampling after FER for break detection, so this target predicate is consistent with a break/low-qualified receive check, but neither a live break nor a line transition is established. No actual ISR, pin value, latch transition, accepted frame, or progression event was observed. Full flash chain remains NO-GO; RECORD_ONLY.


## 2027-01-02 — V13: progression-0 pre-emption and FER-latch cleanup

`EVIDENCE/EL19A_SCI1_FER_LATCH_CLEAR_AND_PROGRESSION0_PREEMPTION_WINDOW_V13_2027-01-02.md` corrects the apparent ordering between the progression-zero RIE setter and the SCI1 FER latch producer. Selected startup installs SCI1 IPRK priority 9; `loc_2B380` uses IMASK 7. In `sub_2BEAC`, the progression-zero PC1 sample=1 selects the RIE+RE store at `0x2BED2`, but the progression=1 commit at `0x2BFDE` is later. A pending eligible SCI1 interrupt can therefore pre-empt between those writes and set E0.bit6 under FER=1 / PC1 sample=0 while the progression word is still zero. On return, the suspended progression-zero branch can commit 1. Alternatively, the ISR can run after progression 1 has already been committed. Neither event ordering is observed.

The FER helper's SSR1 `0xC7` write clears ORER/FER/PER; the ISR tail's `0xBF` write clears RDRF. Neither clears E0.bit6, which remains a one-bit latch until progression 1 consumes it. Repeated qualifying events before consumption coalesce. A later helper pass requires a fresh FER assertion after status cleanup. V12's PC1/RxD1 identity and opposite sample conditions remain valid; only its implied unique sample/order sequence is qualified. Full flash chain remains NO-GO; RECORD_ONLY.

## 2027-01-02 — V14 companion status-helper boundary

`sub_2B414` executes after `sub_2BEAC` in `loc_2B380`, but its GBR-relative ORs are not E0 writes. GBR is `FFFF82E0`; each OR loads `R0=1`, so `0x2B434`, `0x2B442`, and `0x2B46C` set E1.bit7, E1.bit6, and E1.bit5. The helper reads E0 and branches on its state, but it does not add another E0.bit5 setter. Keep the V14 E0.bit5 branch map scoped to `sub_2BEAC` writers at `0x2BF30`, `0x2BF5A`, `0x2BF70`, and `0x2BF8C`.

## 2027-01-02 — V14 same-callback outer-state transition boundary

The V14 progression-2 report now overlays sub_2BEAC with the rest of loc_2B380: after 0x2B39E calls sub_2BEAC, the wrapper calls sub_2B414, performs sub_2B054 status work, and tests the phase dword at 0x2B3E0. Phase 0, 1 or 3 continues to sub_2B4A4; only phase 2 diverts to sub_3188C.

sub_2B414 indexed ORs at 0x2B434/0x2B442/0x2B46C target E1 bits because R0=1, not E0. The bounded direct sub_2B054 helper chain has no identified E0.bit5 or phase-dword write; it updates other structures and FFFF82EE. Consequently E5=4..6's E0.bit5 SET / phase0 result can reach the outer State-0 gate in sub_2B4A4 within the same callback. If the outer state is 0 and the bit remains set, that gate enters sub_2C18A / State1. This remains conditional static reachability; no callback or transition is observed.


## 2027-01-02 — V15: Path-B State-0 → State-1 → State-2 setup chain

`EVIDENCE/EL19A_PATH_B_STATE0_HANDOFF_SUB2C18A_AND_STATE1_SCI1_SETUP_V15_2027-01-02.md` closes the bounded caller/helper handoff:

- Outer State 0 (`U32[FFFF821C]==0`) reaches `0x2B6E2/0x2B6E4`; E0.bit5 SET calls `sub_2C18A`, then its caller stores State 1 at `0x2B70E`.
- `sub_2C18A` selects SMR1/BRR1 from `U32[FFFF8220]` and applies SCR1 mask `0xCC`: TE/RE/CKE[1:0] clear, RIE preserved but not set.
- On a later State-1 dispatch, `sub_2C164` ORs `0x70` into SCR1 (RIE+TE+RE), then `loc_2C00E` initializes associated state: E0.bit5 cleared, E0.bit4 set, E0.bit2/3 cleared. The caller stores State 2.
- The bounded helper chain reads but does not write phase `FFFF8220`; no progression `FFFF8224` write is identified. Phase/progression survive this setup for later dispatch.
- The separate phase-nonzero `INT_SCI1_TEI1 → sub_2C1E8` path also sets RIE+RE and E0.bit4. E0.bit4's consumer is not yet identified; E0.bit2 remains the known parser-state-3 setter in `sub_2B9A4`.

No actual interrupt, receive/parser event, or state transition is observed. RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 — V16: E0.bit4 restart request and State-2 message-ready gate

`EVIDENCE/EL19A_PATH_B_E0_BIT4_PARSER_RESTART_LATCH_AND_STATE2_DISPATCH_V16_2027-01-02.md` closes the bounded E0.bit4 reader/consumer question:

- `sub_2B9A4@0x2B9D0` is the direct E0.bit4 reader. When E0.bit7 is clear and E0.bit4 is set, it clears E0.bit4, resets the parser cursor byte `FFFF8109` to zero, and sets `U32[FFFF8218]` to zero. When E0.bit7 is set, the parser takes its internal state-4 route.
- E0.bit4 has four identified direct setters: outer-State-4 recovery at `0x2B5A0`, outer-State-4 checksum-failure recovery at `0x2B64C`, State-1 setup at `0x2C036`, and phase-nonzero SCI1 TEI re-arm at `0x2C1FE–0x2C202`. Behaviorally it is a one-shot parser-reinitialization request, not a parser ingress-enable gate.
- The apparent neighboring bit-4 tests at `0x2BA3E` and `0x2C152` read E2, not E0; `0x2BFCA` is an indexed E1.bit4 write.
- Parser internal state 3 sets E0.bit2 at `0x2BB1C/0x2BB20`. Outer State 2 requires outer-state word 2, E1 mask `0xA0` clear, E0.bit2 set, phase 0/1/3, a matching segmented checksum from `sub_2BD18`, and phase-specific header/selector conditions. E0.bit4 is not tested in this State-2 gate.
- `sub_2C0EA` clears E0.bit2/bit3 but leaves E0.bit4 intact.

No live receive, parser reset, checksum result, TEI event, or outer-state transition is observed. RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 — V17: State-3 immediate child dispatch and phase split

`EVIDENCE/EL19A_PATH_B_STATE3_IMMEDIATE_CHILD_DISPATCH_PHASE_SPLIT_V17_2027-01-02.md` corrects an important timing point: both State-3 stores fall through to `loc_2B678` within the same `sub_2B4A4` invocation; no later ATU31 callback is required.

- Phase 0 immediately advances to State 5 and calls `sub_2C220`, a staged-selector dispatcher reading `FFFF8003` (and `FFFF8004` for the `0x80` family). Its explicit one-byte routes include `0x81`, `0x1A`, `0x34`, `0x35`, `0x36`, `0x3E`, `0xA0`, and `0xA1`. Selector `0x34` reaches `sub_2C574` → `sub_2BDA6` staging copy → `sub_2BDEA` check → response/status helper. This remains distinct from a proven flash primitive. The parent tests the post-handler `FFFF8003) value: `0xA1` selects State 0, otherwise State 4.
- Phases 1/3 are separate: `FFFF8444 & 0xC0) nonzero or E2.bit4 set selects State 6 and calls `sub_2C2C0); progression 2 plus `FFFF8440) equal to 3/4 selects State 7 and a terminal `sub_31354` IMASK-15 spin; progression 2 otherwise calls the RAM/status reset helper `sub_2B268` and stores State 0. For progression not 2, nonzero `FFFF82E7` retains State 3, while zero selects State 6.
- The State-6 child `sub_2C2C0` reads the same staged selector byte `FFFF8003` under the `FFFF8440`/E4 control context and returns R0 to the outer-state word.

No live command, accepted buffer, state transition, or flash operation is observed. RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 — V18: State-6 dispatcher and raw return contract

`EVIDENCE/EL19A_PATH_B_STATE6_SUB_2C2C0_DISPATCH_AND_RETURN_CONTRACT_V18_2027-01-02.md` traces the State-6 call into `sub_2C2C0@0x2C2C0` and closes its selector/count dispatch tree.

- The caller seeds `R0=4`, calls `sub_2C2C0`, then stores the returned `R0` into `U32[FFFF821C]` at `0x2B71A`. The child common epilogue restores `GBR/PR` without normalizing `R0`.
- Input fields are distinct: primary staged selector `FFFF8003`; early `0xFE) mode at `FFFF8001`; command secondary at `FFFF8004`; count/progression `U32[FFFF8440]`; and separate bit-gate byte `FFFF8444). Corrected distinction: count is at `FFFF8440`, not `FFFF8444`.
- The dedicated `0x81/0x82/0x3E` routes require both `FFFF8444.bit7/bit6` clear. Below count 2, the direct selector map includes `A3,12,14,21,22,A4,AC,3B,27,34/83,11,1A,30,02,06,09,31,32,33,A0`; otherwise it uses `sub_30830`. Count >=2 narrows to count-4 `BF/37), count-3 `36/37/27), `34) / gate fallback, and generic routes.
- Generic `sub_30830 → sub_2B734 → message_update_state` propagates a raw SCI1/control-state value in `R0` (phase-nonzero + E2.bit4 returns E2 byte; otherwise SCR1|0x84). This is not normalized to an outer-state code.
- Explicit state-like branches include selector `BF` at count 4 with secondary `FFFF8004=1`, returning 5 and writing `FFFF8440=5`; selector `27` has distinct validated secondary `1` / `2` paths returning 1 / 2 and updating `FFFF8440); dedicated selector `82` can return the updated E3 byte after setting bit6.
- The rest of the larger child handlers still require per-exit auditing. No actual command/event, accepted message, outer-state transition, or flash erase/program operation is observed. RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 — V19: State-6 return-domain versus outer-state admission

`EVIDENCE/EL19A_PATH_B_STATE6_RETURN_VALUES_VERSUS_OUTER_STATE_ADMISSION_V19_2027-01-02.md` traces the next invocation of `sub_2B4A4` after a State-6 return.

- The outer routine has explicit handling for state values 0 through 8: 0/1/2/3/4/5/6/7/8 each has a dedicated branch or gate in `0x2B4A4–0x2B728`. State 6 calls `sub_2C2C0` and stores the child's raw R0; the current invocation then exits.
- State-6 child returns 1, 2, and 5 identified in V18 correspond to defined next outer paths (State 1, State 2, and State 5 respectively).
- A nonzero return outside 0–8 is not mapped to any handler: it passes the comparisons for 3, 8, 5, 6, and 7 and exits at `0x2B72A`. Generic message-builder returns and the selector-82 E3 return are register-derived and not yet proven to be constrained to 0–8.
- This proves a static return-domain compatibility risk, not an observed no-op, lockup, or live state transition. Remaining child exits require per-route auditing. RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 — V20: generic response and selector-82 returns proven out-of-domain

`EVIDENCE/EL19A_PATH_B_SELECTOR82_AND_GENERIC_RESPONSE_OUT_OF_DOMAIN_RETURN_V20_2027-01-02.md` closes the two leading raw-return classes from V18/V19.

- Generic `sub_30830 → sub_2B734 → message_update_state` returns `R0` untouched. `message_update_state` returns either E2 when E2.bit4 is set (unsigned byte necessarily `0x10–0xFF)), or SCI1 SCR1 OR `0x84` (byte necessarily `0x84–0xFF)). Both are outside outer states 0–8.
- Dedicated selector `0x82` / `sub_30688` is out-of-domain on both branches: E2.bit3 set returns E3 after setting E3.bit6 (`0x40–0xFF)); E2.bit3 clear calls the generic helper and receives its out-of-domain R0.
- The outer next-pass switch has no match for these values and exits at `0x2B72A`; no normalization to state 0–8 is present in this path. This may be a deliberate idle/sentinel convention; do not call it a runtime fault or lockup.
- No selector receipt/execution or live state transition is observed. RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 — V21: selector-0x36 / count-3 child return contract

`EVIDENCE/EL19A_PATH_B_SELECTOR36_COUNT3_SUB_30D04_RETURN_CONTRACT_V21_2027-01-02.md` traces the State-6 selector-`0x36` route when `U32[FFFF8440]==3) and the two `FFFF8444` gate bits are clear.

- `sub_30D04` compares the staged two-byte value at `FFFF8005/6` with the current `FFFF8454` value, then applies a record/range/table-bound path.
- Success/match route sets temporary `R2=1`, appends response byte `0x76` ('v'), and calls `sub_2B734`; the final `R0` is the generic `message_update_state` result, necessarily outside outer states 0–8 (V20).
- Comparison/range/bounds failure builds a generic error response, then sets `R2=0`; the subsequent `mov R2,R0` returns explicit zero. This is outer State 0.
- The temporary `R2=1` is not the final return; this child is not Boolean 0/1. No live request or response is observed. RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 — V22: selector-0x37 sub_30DAC return contract

`EVIDENCE/EL19A_PATH_B_SELECTOR37_SUB_30DAC_RETURN_CONTRACT_V22_2027-01-02.md` traces the count-dependent primary-selector-`0x37` child and decodes both SH `TST/BT` gate polarities.

- `sub_30DAC` uses `GBR=FFFF8440`; byte +4 is `FFFF8444), byte +5 is `FFFF8445). BT/S at `0x30DBA` and `0x30DC2` branch when the tested bit1 is clear.
- When the E4/8444 bit1 is clear, or when E4 bit1 is set and E5/8445 bit1 is clear with E5.bit0 clear, it calls `sub_2B792(R4=0x37,R6=0)`. That helper returns either literal 10 or the `FFFF82E4) byte with bit7 set; both are definitely outside outer states 0–8.
- The remaining branches call a response/status helper chain and finally return `FFFF8445 & 0xFD`. That is a raw control byte with bit1 cleared; remaining bits are not proven to fit 0–8. It remains open pending writer/producer analysis of FFFF8445.
- No live selector or return is observed; an outer no-match exit may be an intentional sentinel/idle convention. RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 — V23: FFFF8445 writer inventory and unresolved upper-bit provenance

`EVIDENCE/EL19A_PATH_B_FFFF8445_RUNTIME_WRITER_AND_RETURN_BOUND_V23_2027-01-02.md` traces the direct runtime producer of the byte returned by selector-`0x37`.

- `sub_312BC` is called after the bounded `sub_2BEAC → sub_2B414 → sub_2B4A4` chain in its caller. It requires `FFFF8444.bit1` set and `FFFF8445.bit1/bit0` clear; it compares a calculated byte sum with `FFFF8454), then sets E5.bit1 on equality or E5.bit0 on mismatch.
- `sub_312BC` does not initialize the whole byte: bits 2–7 of `FFFF8445` are preserved. `sub_30DAC` only clears bit0 or bit1 and likewise preserves the other bits.
- The other apparent +1 reference at `0x38F98` uses literal pointer `0x00008445` (ROM), not runtime `FFFF8445`. `sub_3F478` uses GBR=FFFF8444 but reads offset 0 and a separate +0xF9 field, not +1.
- Thus selector-`0x37`'s `FFFF8445 & 0xFD` return is still not bounded to states 0–8 until the runtime upper-bit initializer or any indirect/bulk-copy writer is resolved. RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 — V24: FFFF8445 full-byte reset and conditional selector-0x37 bound

`EVIDENCE/EL19A_PATH_B_FFFF8445_FULL_BYTE_RESET_AND_CONDITIONAL_STATE_BOUND_V24_2027-01-02.md` corrects V23's assumption that the direct inventory contained only the low-bit read/modify/write operations.

- A second whole-byte writer is `sub_31070@0x31130`: it writes R11 to `FFFF8445` (base R6=`FFFF8444`, offset +1), then writes the same R11 to `FFFF8444`.
- R11 is set to zero unconditionally at `0x3110E). The called `sub_5CF44` saves R11 on entry and restores it from the stack in its RTS delay slot at `0x5D0D2); its internal R11 mask temporary therefore does not change the caller's zero. The pair writes are confirmed zero initialization of E5 and E4.
- `sub_31070` has two direct call sites, both within State-6 child `sub_30B2C): `0x30BFA) and `0x30CCE), both guarded by `U32[FFFF8440] < 3). This is a conditional selector-0x34 setup/reset path, not proof that all selector-0x37 entries have passed through it.
- After this reset, `sub_312BC` only sets E5.bit1 (sum equality) or E5.bit0 (sum mismatch), preserving upper bits; `sub_30DAC` clears selected low bit(s). Thus the E5-derived selector-0x37 masked return is conditionally bounded to 0 or 1 when the reset precedes the relevant producer/consumer sequence.
- The special selector-0x37 `sub_2B792(R4=0x37,R6=0)` returns (10 or E2|0x80) remain out-of-domain; no universal sequencing claim is made. RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 — V25: selector-0x34 sub_30B2C return contract

`EVIDENCE/EL19A_PATH_B_SELECTOR34_SUB_30B2C_RETURN_CONTRACT_V25_2027-01-02.md` resolves the State-6 selector-`0x34` child returns.

- The main `loc_30B58` route splits by `U32[FFFF8440]): count 3 sets stack status 1; count 2 sets status 1 or 0 from the FFFFB36E / FFFF1D12+0x36 checks; other counts call a generic response helper but then reload the initial stack status 0 into R0, overwriting the helper return.
- Main-route status 0 returns explicit zero (State 0). Status 1 appends response bytes and returns generic `message_update_state` output (out-of-domain).
- `loc_30C08` direct error-response paths and accepted response path return generic message/SCI-state output. The `loc_30CD6` helper path calls `sub_2B792(R4=0x34,R6=0)` and returns literal 10 or `FFFF82E4|0x80`, both out-of-domain.
- Thus this child returns either explicit 0 or an out-of-domain response/status value; no return 1 or 2 is identified. The V24 `sub_31070` reset is conditional and does not normalize these R0 values. No live transaction or state transition observed. RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 — V26: selector-0x11 sub_30EF4 return contract

`EVIDENCE/EL19A_PATH_B_SELECTOR11_SUB_30EF4_RETURN_CONTRACT_V26_2027-01-02.md` closes both exits of the count-below-2 State-6 selector-`0x11` child.

- If secondary `FFFF8004==0x80), the child appends response byte `0x51) and calls `sub_2B734`; its final R0 is the generic `message_update_state` result.
- For any other secondary byte, it calls `sub_30830(R4=0x11,R5=0x12)) and returns that generic result.
- Neither branch rewrites R0 in the common epilogue. Both results are necessarily outside outer states 0–8 per V20. No explicit state-valued branch exists in this child.
- This may be an intentional response-complete/idle sentinel; no live failure is claimed. RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 — V27: selector-0x14 sub_2D0B4 final return

`EVIDENCE/EL19A_PATH_B_SELECTOR14_SUB_2D0B4_RETURN_CONTRACT_V27_2027-01-02.md` closes the count-below-2 State-6 selector-`0x14` child.

- `sub_2D0B4` appends response byte `0x54) and calls `sub_2B734`, but the generic message_state R0 is temporary.
- It then sets R0 to literal `0x3A8` and stores dword FFFF9904 at FFFFA378+`0x3A8`. The epilogue restores GBR/PR without replacing R0.
- Final child return is therefore exactly `0x3A8`, not the generic message-state result. The State-6 caller stores it to FFFF821C; it misses outer states 0–8 and reaches the no-match exit. Treat as a fixed non-state token/offset; do not infer meaning. RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 — V28: selector-0x1A sub_2F470 return contract

`EVIDENCE/EL19A_PATH_B_SELECTOR1A_SUB_2F470_RETURN_CONTRACT_V28_2027-01-02.md` traces all exits of the count-below-2 State-6 selector-`0x1A` child.

- If FFFF99E9.bit5 is set and FFFF860D.bit5 is set, FFFF845A.bit7 clear takes the `BT/S` branch to `sub_2B792(R4=0x1A,R6=0)), returning 0x0A or FFFF82E4|0x80. If FFFF845A.bit7 is set, the alternate R4=0 path builds a response and returns generic message_update_state output.
- If FFFF99E9.bit5 is set and FFFF860D.bit5 is clear, the child clears E9.bit5, calls sub_2B792 with R4=0, then builds a generic error response.
- If E9.bit5 is clear, staged secondary byte FFFF8005 values 0x80/0x81/0x82 build data responses and return generic message_update_state; other than 0x83 uses generic error response; 0x83 either uses generic error response when FFFF860D.bit5 set or returns FFFF99E9|0x20 when clear.
- All return classes are outside outer states 0–8. The 845A polarity is confirmed: BT/S at 0x2F496 branches when bit7 is clear. No live transaction or failure is inferred. RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 — V29: selector-0x09 sub_2DE1C return contract

`EVIDENCE/EL19A_PATH_B_SELECTOR09_SUB_2DE1C_RETURN_CONTRACT_V29_2027-01-02.md` closes the count-below-2 State-6 selector-`0x09` child.

- sub_2DE1C has a single common epilogue at `0x2E6E2–0x2E6EE). Its nine identified branches to that epilogue follow calls to either sub_2B734 or sub_30830.
- Both helpers propagate the generic message_update_state output without normalization. No later R0 assignment occurs in the common epilogue.
- Therefore every identified completed exit returns E2 with bit4 set or SCI1 SCR1|0x84, both outside outer states 0–8. No explicit state-valued return branch found. RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 — VVT calibration readiness / V24 definition correction

WO90395 records a bounded VVT calibration-readiness correction for the noncanonical V24 preview. V24 XML descriptions now distinguish the 0x0AF72 raw feed-forward request/correction surface from a cam-angle target; 0x0A452 is described as the centered-request P-term coefficient calculation, not a confirmed closed-loop phase gain; 0x0EA5C is correctly recorded as eight zero stock cells and a neutral secondary request-difference contribution; and 0x0ADF2 remains the all-0x80 neutral companion. The V24 register now marks the 0x0ADF2 software path as closed to PB5/TO7B while keeping its calibration disposition keep-stock-only.

The machine-readable readiness register and report preserve the remaining gates: terminal-65 PHASE receive/measurement, PB5-to-terminal-73 board/solenoid connection, command-to-phaser transfer, AF72 X/Z physical domains, oil/hydraulic readiness, engine-specific optimum schedule, and coverage after the separately planned Stage-1 RPM-axis rescaling. No ROM or calibration cell/axis values changed. The V24-specific workflow is regenerating the matching XDF/manifest from the corrected preview XML. V23 remains canonical and V24 remains `NONCANONICAL_PREVIEW_NOT_APPROVED`.


## 2027-01-02 — MR18DE/MR20DE service timing and ECM pin fingerprint

Published `EVIDENCE/EL19A_MR18DE_MR20DE_VVT_SERVICE_TIMING_AND_ECM_PIN_FINGERPRINT_V1_2027-01-02.{md,tsv}` under WO90395.

- Nissan MR18DE service data (2009 Versa, revision October 2008) and MR20DE cross-family data match the user's timing values: 8° ATDC to 32° BTDC intake opening, 52° to 12° ABDC intake closing, fixed 25° BBDC exhaust opening and 7° ATDC exhaust closing. This is a 40° crank intake-phase shift (20° camshaft rotation), with 224° intake duration and 212° exhaust duration unchanged.
- C11 MR18DE service wiring separates cam PHASE F21 pin 3 -> ECM terminal 65 from crank/POS F15 pin 3 -> ECM terminal 61 (with separate sensor supplies/grounds). ECM terminal 73 is identified as the IVT solenoid output in C11/2007 Versa MR18DE service data. Solenoid longer ON pulse advances, shorter ON pulse retards, equal ON/OFF holds current phase. The F26/F41 connector labels belong to a different Z12 MR18DE manual and are not transferred to C11.
- This strongly identifies the F501 Channel-7B/PB5 software chain as an MR18DE-style intake-IVT command-path candidate and gives a mechanical phase envelope. It strengthens the physical function match for the coolant-indexed 0x0F48E neutral/base-duty curve, but not its final electrical-duty mapping.
- No AF72 raw Z-to-degree conversion is assigned; 0x0AF72 remains a raw feed-forward request/correction surface. F501 board PB5-to-terminal-73 net and ECM terminal-65-to-SH7058 input/consumer remain unproven. Keep numeric VVT changes on hold.

No ROM bytes, calibration cells, axes, ECU state or hardware were changed.


## 2027-01-02 — MR18DE PHASE receive-path cross-check

- Corrected the earlier negative on a second ATU-II receive path. Target `sub_258A4` configures `PDIOR=0x30EF`, `PDCRH=0x0055`, and `PDCRL=0x0104`; PD4 is an input and PD4MD selects TIO1E. The previous Port D note incorrectly described this second initializer as `PDCRH/PDCRL=0`; it is superseded.
- Target `sub_243AE` writes `TIOR1C=0x06` at PC `0x24400` (IO1E2:0=`110`, falling-edge capture into GR1E) and `TIER1A=0x0010` at PC `0x24422` (IME1E enabled). This corrects the older `EL19A_PHASE_REFERENCE_IGNITION_OUTPUT_CROSSWALK_2026-12-25.md` statement that IME1E had no resolved setter and the handler was likely inactive.
- Vector entry `0x20194` targets `INT_ATU12_IMI1AE` at `0x26F46`. That handler reads GR1E (`FFFFF44C`) and performs timer-difference/interval processing. The adjacent ICI0A/IMI1E code includes a temporary TIOR1C/GR1E compare/re-arm handoff. No live interrupt was observed.
- This forms a strong firmware-side match for the separate MR18DE PHASE input (C11 F21 pin 3 → ECM65), distinct from the channel-0 PA0/ICI0A POS/crank candidate (C11 F15 pin 3 → ECM61). The external ECM65-to-F501-board-to-PD4 net remains unproven, and no GR1E-count-to-angle scale or first-cylinder sync reference is established.
- P0340 `FFFF98CE` remains a copied/filtered timer-derived qualifier, not a measured cam-phase angle. `FFFF1113–FFFF1116` remain donor-derived analogies rather than proven GR1E samples. Do not infer an AF72 raw Z degree scale from the mechanical 40° crank envelope.
- Evidence report: `EVIDENCE/EL19A_MR18DE_PHASE_RECEIVE_PATH_CROSSCHECK_V1_2027-01-02.md`. Record-only: no ROM, XML/XDF/A2L calibration, axes, hardware, ECU or flash state changed.

- Port D mux clarification: in the later active `sub_258A4` configuration, `PDCRH=0x0055` selects PD8/PULS0, PD9/PULS1, PD10/PULS2 and PD11/PULS3 APC outputs. Prior `PD8–PD11` GPIO-input/discrete-sensor interpretations and associated PDDR descriptions are withdrawn; PDDR is the data register, and those references are APC output/state qualification. The distinct PHASE receiver candidate is PD4/TIO1E.

- GR1E interval side-path: `INT_ATU12_IMI1AE` at PC `0x27034` subtracts retained word `FFFF1290` (`FFFF1054+0x23C`) from captured GR1E and stores the delta at `FFFF1C50` (`FFFF1990+0x2C0`). The ISR also writes a GR1E-derived calculated value to `FFFF85E4` at PC `0x271F2`; a separate consumer later uses `FFFF85E4` to calculate `FFFF8596`. `FFFF85E4` is shared timer-derived state: the ICI0A-side `sub_257AC` also writes it from its own capture history. Do not treat it as a unique cam-phase/angle sample or as the direct selector bridge.


## 2027-01-02 — GR1E phase-class to event-slot selector bridge

- `INT_ATU12_IMI1AE` reads and services GR1E, then under its handler gates increments `FFFF1101` at PCs `0x26FFE–0x27022`.
- Later in the same handler, PCs `0x27546–0x27558` use `FFFF1101` to select ROM table `0x13C1E` for indices 0–4; indices 5+ take the `IVECT1` sentinel path (low byte `0x4E`).
- PCs `0x27560–0x27562` store the selected class byte to both `FFFF1146` (F2 staging) and `FFFF85C4[0]`.
- The ICI0A path can mirror F2 back into `FFFF85C4[0]` via ROM `0x13C23` at PC `0x268CA`. Its selector consumer reads that class at `0x262D6`, maps through ROM `0x13C0F` at `0x262DE`, and stores the resulting internal slot to `FFFF3382` at `0x262E4`, subject to nonzero-class, source equality and event-validity gates.
- Composition for valid counter values: `FFFF1101` 1→class 3→slot 2; 2→1→4; 3→4→1; 4→2→3. Counter 0 maps to class 0 and skips the selector update; 5+ maps to sentinel `0x4E`, not a promoted valid slot.
- This statically closes the GR1E/IMI1E-to-`FFFF3382` dataflow via the renewal-counter/class route. It does not prove live ISR chronology, last-writer precedence between IMI1E and ICI0A, a physical cylinder identity for slots, the cylinder-1 anchor, ECM65-to-PD4 board continuity, or any timer-count-to-angle conversion. The physical firing order 1–3–4–2 and coil ECM terminals 17/22/21/18 remain an external reference, not a proven slot mapping.
- `EVIDENCE/EL19A_GR1E_PHASE_CLASS_TO_FFFF3382_EVENT_SELECTOR_TRACE_V1_2027-01-02.md` is the detailed record. No ROM/calibration/XML/XDF/A2L/axis/hardware/ECU changes.


## 2027-01-02 — superseded selector query / physical-cylinder assumptions

The older phase/misfire notes that left the normal `0x262DA` query source unknown are superseded by the GR1E-to-selector trace. Normal query is `U8[FFFF85C4[0]]`; IMI1E can produce it from renewal counter `FFFF1101` via ROM `0x13C1E`; ICI0A maps it through `0x13C0F` into `FFFF3382` under the recorded admission gates. Counter 1–4 composes to internal slots 2,4,1,3; counter 0 is null-class and 5+ takes `0x4E` sentinel. The old MEDIUM-confidence proposal that `FFFF3382` values 1–4 are physical cylinders 1–4 is withdrawn as a promoted claim. The 1→3→4→2 downstream branch-order match with MR18DE firing order remains correlation only; physical cylinder-1 anchoring and slot-to-cylinder identity are open.


## 2027-01-02 — ATU12 counter arming-pass chronology refinement

The static IMI1E class-to-selector mapping is conditional across distinct ISR branches. `FFFF1E64.bit0==0` can enter the `0x26FAC` path, increment `FFFF1101` at `0x27022` under timer/re-arm gates, and exit before the class writer. `FFFF1E64.bit0==1` enters the main path; if `FFFF866F.bit6` is clear, the `0x276AC–0x276D2` arming path sets bit6, writes `IVECT1` (low byte `0x4E`) to `FFFF1101`, increments the sentinel, and exits. A later main-path visit with bit6 already set may reach the class store at `0x27560–0x27562`, if intervening conditions pass. ICI0A Path A/Path B can reset `FFFF1101` at `0x26C32` / `0x26AA2`. This supersedes the earlier shorthand that the first ATU12 invocation simply arms bit6 and advances the renewal counter to 1. The table rows 1–4 describe conditional state values, not the first four physical cam edges. See §10 of `EVIDENCE/EL19A_GR1E_PHASE_CLASS_TO_FFFF3382_EVENT_SELECTOR_TRACE_V1_2027-01-02.md`.

- Shared phase-class writer refinement: `FFFF85C4[0]` has at least three statically identified writers: IMI1E `0x27562` maps `FFFF1101` through ROM `0x13C1E`; ICI0A Path A `0x26D00` maps F2 through ROM `0x13C14`; and the ICI0A early F2 mirror `0x268CA` maps through ROM `0x13C23`. Composed with class-to-slot ROM `0x13C0F`, the source-specific slots differ: IMI1E counter 1–4 → 2,4,1,3; ICI0A Path A F2 1–4 → 3,1,4,2; ICI0A early mirror F2 1–4 → 4,3,2,1. The counter 0 and 5+ sentinel caveats apply to the IMI1E source only. Do not treat any of these internal slots as physical cylinders before the first-cylinder sync anchor and live writer precedence are resolved.

- Selector/class sequencing clarification: ICI0A selector consume/store at `0x262D6–0x262E4` occurs earlier in the handler than its class-refresh stores at `0x268CA` and `0x26D00`; no backward branch to `0x262D0` was found in the bounded review. Treat those ICI0A stores as next-pass class refreshes. The separate IMI1E writer at `0x27562` can provide a class before a later ICI0A selector pass only depending on live interrupt chronology; no live priority/order measurement exists.
