# Path-B State-3 immediate child dispatch and phase split — V17 (2027-01-02)

## Scope and disposition

This pass follows both State-3 stores in `sub_2B4A4` into the immediately following State-3 dispatcher logic, then traces the phase-zero child and the nonzero-phase branches to their first child routines.

**Timing correction:** State 3 is not consumed on a later ATU31 callback. Both accepted paths store outer State 3 and fall through to the State-3 consumer at `0x2B678` within the same invocation of `sub_2B4A4`.

Target: stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

Pinned listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

Disposition: **RECORD_ONLY**. No ROM, calibration, XML/XDF/A2L, tooling, ECU state, or hardware was changed. No accepted frame, live checksum, service command, interrupt event, or state transition is observed.

## 1. State-3 is consumed in the same invocation that stores it

### Phase-zero acceptance

In the phase-zero State-2/receive path, after checksum equality and selector/header qualification:
- Selector byte at `FFFF8001` is accepted as `0x10`, `0x11`, or `0x01`.
- `FFFF8002` must equal `0xFD`.
- `FFFF8003` must equal `0x81`.
- `0x2B502` loads `R0=3`; `0x2B504` stores it to `FFFF821C`.
- The path then branches to `loc_2B678` at `0x2B510`, with `0x2B512` writing the computed byte to `FFFF82DF` as its delay-slot side effect.

### Phase-one/three acceptance

The alternate phase 1/3 path checks the matching checksum, selector `0x10` or `0xFE` with its E1.bit6 qualifier, and `FFFF8003==0x81`. On success:
- `0x2B662` branches to `loc_2B676`.
- Its delay slot at `0x2B664` loads `R0=3`.
- `0x2B676` stores `R0) to `FFFF821C`.
- Execution then falls through to `loc_2B678`.

### Common immediate consumer

At `0x2B678–0x2B67E`, the routine reloads `FFFF821C`, compares it with 3, and moves the state into R6 in the branch delay slot. When it is 3, it immediately reads phase `U32[FFFF8220]` at `0x2B680` and branches into the common State-3 phase split. There is no return to the ATU31 wrapper between the state store and this consumer.

This corrects any interpretation that State 3 is merely a pending state for a later callback.

## 2. Phase zero: immediate State-5 handoff to the FFFF8003 command dispatcher

When the common State-3 consumer reads phase `U32[FFFF8220]==0`:
- `0x2B682 TST R0,R0` leaves T set; the following `BF loc_2B68A` is not taken.
- The delay-slot path at `0x2B688` loads `R6=5`.
- `0x2B6B6–0x2B6B8` stores outer state 5 to `FFFF821C`.
- The same invocation reaches `0x2B6F0`, identifies R6=5, and calls `sub_2C220` at `0x2B6F6–0x2B6F8`.

`sub_2C220` reads the staged selector byte at **`FFFF8003`** (`0x2C220–0x2C228`). Its top-level dispatch is:

| Byte at `FFFF8003` | Immediate target |
|---:|---|
| `0x80` | Secondary selector dispatch from `FFFF8004` at `loc_2C27A` |
| `0x81` | `loc_2CBD8` |
| `0x1A` | `loc_2CCDC` |
| `0x34` | `sub_2C574` |
| `0x35` | `loc_2CCB0` |
| `0x36` | `loc_2CC1C` |
| `0x3E` | `loc_2C978` |
| `0xA0` | `loc_2C97C` |
| `0xA1` | `loc_2CA64` |
| Other values | `sub_2CEDA` with error/status argument `0x12` |

For the `0x80` family, the secondary byte at `FFFF8004` selects:
- `0x18 → loc_2CD58`
- `0x19 → loc_2CE04`
- `0x31 → loc_2C5C4`
- `0x08 → loc_2C634`
- `0x25 → loc_2CF30`
- `0x26 → loc_2CF8E`
- Other values → `sub_2CEDA(0x12)`.

### Selector-0x34 path is a confirmed data-copy/validation child, not a flash primitive

The `0x34` arm branches to `sub_2C574`. That child:
- obtains a segmented buffer offset through `sub_2BD74`;
- reads a length byte from `FFFF8009`;
- calls `sub_2BDA6` to copy the specified range from the `FFFF8005` staging area;
- calls `sub_2BDEA` to validate/check the copied data;
- selects a response/status helper (`sub_2CE70` or `sub_2CEDA`) based on that result.

This reaches the previously documented selector-`0x34` copy/handler lineage. It establishes command dispatch plus a bounded buffer-copy/validation path; it does **not** establish a flash erase/write primitive or a successful programming transaction.

Other notable phase-zero commands:
- `0x36` reaches `loc_2CC1C`, which assembles/finalizes/checksums a response buffer and updates message state.
- `0x35` reaches `loc_2CCB0`, which extracts a staged field, writes a state word at `FFFF822C), sets E1.bit2, and branches to `sub_2CE70`.
- The `0x80` family is a secondary command family, not the same dispatch table as the one-byte top-level selectors.

### Phase-zero return-state decision

After `sub_2C220` returns, its caller reads `FFFF8003) again at `0x2B6FC` and compares it with `0xA1` at `0x2B702–0x2B706`:
- If the byte is `0xA1`, the no-branch path selects outer state 0.
- If it is not `0xA1`, the branch-delay path selects outer state 4.

The final value of the staged selector byte therefore participates in the caller's State-4 versus State-0 decision. This is a static post-handler test; the byte's value after any particular child is not observed.

## 3. Phase one/three: independent State-6 / State-7 routing

For phase nonzero (the accepted phase family here is 1 or 3), the same State-3 consumer evaluates a distinct set of gates:

1. Reads byte `FFFF8444` at `0x2B68A–0x2B68C`; `TST #0xC0` followed by `BF loc_2B6B4` sends **either bit set** to the State-6 path. The continuation requires bits 7:6 clear.
2. Reads E2 at `FFFF82E2) from `0x2B692–0x2B696`; `TST #0x10` followed by `BF loc_2B6B4` sends **E2.bit4 set** to State 6. The continuation requires E2.bit4 clear.
3. Reads progression `U32[FFFF8224]` at `0x2B69A`.
   - If progression equals 2, R6 becomes internal selector 8. It then checks the longword at `FFFF8440): value 3 or 4 stores outer state 7; other values call `sub_2B268` and store outer state 0.
   - If progression is not 2, it tests byte `FFFF82E7` at `0x2B6AE–0x2B6B2). A nonzero byte leaves R6=3, so outer State 3 is retained. A zero byte moves to outer State 6.

### State-6 child: sub_2C2C0

When either of the State-6 qualifiers above is met, or the progression-not-2/`FFFF82E7==0` route selects State 6:
- `0x2B6B4–0x2B6B8` writes 6 to the outer state word.
- `0x2B714–0x2B71A` calls `sub_2C2C0` with R0 initialized to 4; the JSR delay slot stores the returned R0 to `FFFF821C`.

`sub_2C2C0` is distinct from `sub_2C220`, but it also reads `FFFF8003` (`0x2C2CE`). It establishes GBR=`FFFF8440`, applies command-specific gates involving `FFFF8444`, and dispatches the staged byte to multiple helper families. It returns to the caller, which commits the returned state value. The helper's many individual command branches are not exhaustively solved in this pass.

### State-7 child: sub_31354 is a terminal fail-stop

When progression equals 2 and the longword at `FFFF8440` is 3 or 4:
- `0x2B6D4–0x2B6D8` commits outer state 7.
- `0x2B720–0x2B726` calls `sub_31354`.

`sub_31354` masks SR with `0xFFFFFF0F`, ORs `0xF0`, and writes SR at `0x3135C`, setting the SH-2 interrupt mask to 15. It then branches forever at `loc_3135E`. The following RTS is not reachable by the fixed branch. This is a terminal fail-stop path, not a returning State-7 service handler.

### Progression-2 alternate reset

When progression equals 2 but the `FFFF8440` longword is neither 3 nor 4, the routine calls `sub_2B268` and stores outer state 0. The bounded helper:
- clears several bytes/blocks based at `FFFF9BF0` and `FFFF9BD4`;
- clears status bytes `FFFF83FB` and `FFFF83FA`;
- clears bytes at `FFFF843A`;
- clears bit 6 in `FFFF9A0B`;
- calls `sub_BE2B8` with a byte drawn from `FFFF33D8`.

The target effects support describing this as a broad state/work-buffer reset routine. No more specific Nissan service name is assigned.

## 4. Reconciled State-3 decision table

| Current phase | Immediate condition | Result in same invocation |
|---|---|---|
| 0 | State-3 acceptance complete | State 5; call `sub_2C220`; dispatch selector at `FFFF8003`; afterwards State 0 if selector byte is `0xA1`, else State 4 |
| 1 or 3 | `FFFF8444 & 0xC0 != 0` | State 6; call `sub_2C2C0`; store its returned value |
| 1 or 3 | E2.bit4 set | State 6; call `sub_2C2C0`; store its returned value |
| 1 or 3 | Both gates clear; progression = 2; `U32[FFFF8440]` = 3 or 4 | State 7; enter `sub_31354` terminal IMASK-15 spin |
| 1 or 3 | Both gates clear; progression = 2; `U32[FFFF8440]` neither 3 nor 4 | Call `sub_2B268` reset; State 0 |
| 1 or 3 | Both gates clear; progression ≠ 2; `FFFF82E7 != 0` | Retain State 3 |
| 1 or 3 | Both gates clear; progression ≠ 2; `FFFF82E7 == 0` | State 6; call `sub_2C2C0`; store its returned value |

## 5. Interpretation and confidence boundary

The key State-3 distinction is now resolved:

- **Phase zero** consumes the validated staging buffer immediately through the State-5 `sub_2C220` command dispatcher. Selector `0x34` demonstrably enters the buffer-copy/validation helper `sub_2C574`; other staged selectors have separate child handlers. This is not proof of a flash write.
- **Phase 1/3** does not enter the same State-5 dispatcher. It is steered by the `FFFF8444`, E2.bit4, progression and `FFFF82E7` gates into a State-6 command-helper path, a State-0 reset path, a State-7 terminal spin, or a retained State-3 condition.

The State-3 state store and its phase dispatch are same-invocation control flow. No intervening callback, ISR, accepted frame, or live state change is claimed.

## 6. Source anchors

Pinned listing windows:
- `0x2B4A4–0x2B526`: phase-zero State-3 store and its fall-through.
- `0x2B51E–0x2B566`: phase-one/three validation, selector/header test and State-3 store.
- `0x2B678–0x2B730`: same-invocation State-3 phase split and State-5/6/7 dispatch.
- `0x2B268–0x2B304`: State-0 bulk-reset helper.
- `0x2C220–0x2C2B6`: State-5 staged-selector dispatcher.
- `0x2C574–0x2C5B4`: selector-`0x34` copy/validation branch.
- `0x2C2C0–0x2C558`: separate State-6 command-helper dispatch.
- `0x31354–0x31362`: terminal SR IMASK-15 spin.

Instruction branch polarity follows the SH-2 T-bit semantics documented in V14 and WO90391.

## 7. Next discriminator

The phase-zero State-5 selector dispatch is now mapped at its first child boundary. The next most useful bounded pass is the **State-6 `sub_2C2C0` return/dispatch contract**: map the staged selector values that reach each handler, determine what R0 values they return to `FFFF821C`, and compare only the common helpers/commands against the State-5 `sub_2C220` table. Keep any flash-programming label withheld until a child reaches a proven program/erase primitive.

**Final disposition: RECORD_ONLY.** No service command, checksum result, live buffer copy, flash operation, or terminal spin is observed. Full flash chain remains **NO-GO**.
