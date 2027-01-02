# Path-B outer-State-5 bootstrap gate and packet-copy dependency cycle — V6 (2027-01-02)

## Executive finding

This bounded static audit joins selected-boot initialization, the `sub_2B4A4` outer-state transitions, the `sub_2C220` State-5 dispatcher, and every explicit call to `sub_2BDA6`.

**Finding:** on the selected f501 Path-B boot, RAM starts with `U32[FFFF821C]=0` and `FFFF82E0=0`. The ordinary outer-State-2 transition into State 3 is gated by `FFFF82E0.bit2` being set. If that bit is clear, `sub_2B4A4` returns with outer state still 2. The alternate State-4-to-State-3 re-entry is not a cold-start bypass: it requires a prior outer State 4, which is only stored by the State-5 or State-6 return paths, or a nonzero `FFFF8444 & 0xC0` flag mask.

The packet-directed writer `sub_2BDA6` has two explicit call sites, both inside the outer-State-5 dispatcher `sub_2C220`. It can in principle write `FFFF82E0.bit2`, `FFFF8440`, and `FFFF8444`, but cannot provide the first `FFFF82E0.bit2` seed through its known callers unless outer State 5 has already been entered. This is a **bootstrap dependency cycle** in the currently identified fixed-ROM paths.

This is not proof that the ECU is globally unable to enter Path-B service: an unlocated writer, alternate boot context, retained/preloaded RAM, a computed/indirect store, or an external hardware/service context may supply the prerequisite. No such source or accepted transaction is proven here.

## 1. Selected boot initializes the relevant state to zero

The controlling selected-boot audit `EL19A_PATH_B_ALT_SCHEDULER_RAM_INITIALIZATION_AUDIT_V1_2027-01-01.md` establishes that the selected f501 route is:

`Poweron_Reset -> VBR=0x20004 -> TRAPA #0x3E -> INT_TRAPA62 -> sub_24C70`.

`sub_24C70` is called at `0x25062` before the recurring scheduler loop. It zero-fills `[FFFF8000, FFFF8474)` in longword steps. The span includes:

- `U32[FFFF821C]` — outer state, starts at zero;
- `U32[FFFF8220]` — phase, starts at zero;
- `U32[FFFF8224]` — progression, starts at zero;
- `FFFF82E0..FFFF82E3` — all four bytes zero, including `FFFF82E0.bit2` and the E3 parser bits.

The State-1 helper `sub_2C164 -> loc_2C00E` does not seed `FFFF82E0.bit2`: its `AND #0xDC` operation at `0x2C022` preserves bit2, while the selected-boot initializer has already made that bit zero. The V4 flag correction also establishes that `loc_2C00E` writes zero to `FFFF8444/45`, not `FFFF8444=0x80`.

## 2. Initial outer-State-2 transition is gated by E0.bit2

At the `sub_2B4A4` state-2 entry (`0x2B4A4..0x2B4C8`):

1. The routine confirms `U32[FFFF821C] == 2` at `0x2B4AE..0x2B4B2`.
2. It checks the `FFFF82E1` status mask `0xA0` at `0x2B4B8..0x2B4BC`; a nonzero masked result takes the early `loc_2B562` path.
3. It reads `FFFF82E0` at `0x2B4BE` and executes `TST #4` at `0x2B4C0`.
4. `BF loc_2B4C8` at `0x2B4C2` takes the longer phase/checksum/header progression only when bit2 is **set**. With bit2 clear, control branches to `loc_2B678`, which reloads the unchanged outer state 2 and exits that state-selection pass without storing state 3.

When bit2 is set, the phase-zero route then checks the segmented checksum and header fields; it requires `FFFF8001` in `{0x10,0x11,0x01}`, `FFFF8002==0xFD`, and `FFFF8003==0x81` before storing outer state 3 at `0x2B504`. The nonzero phase route (`FFFF8220==1` or `3`) also requires its additional checksum/length/header conditions and `FFFF8003==0x81` before reaching `loc_2B662` and the common outer-state-3 store at `0x2B676`.

Thus, for the selected zero-initialized state, ordinary outer State 2 has no transition to State 3 until `FFFF82E0.bit2` becomes set. The `0x81` frame checks are downstream of this bit2 gate; they do not bypass it.

## 3. State-4 re-entry does not independently bootstrap the first State 5

The separate State-4 branch in `sub_2B4A4` can also store outer state 3 at `0x2B676`, but it is not a cold-start entry:

- Outer State 4 is written by the return paths from outer State 5 (`0x2B70E`) or outer State 6 (`0x2B71A`). The selected boot starts outer state at zero.
- Within the State-4 handler, the `FFFF82E0.bit2`-set branch performs its own checksum/phase tests before the common state-3 store.
- If E0.bit2 is clear, the alternate route tests `FFFF8444 & 0xC0` at `0x2B65E`. A zero mask leaves outer state at 4; a nonzero mask can reach outer state 3.
- The normal fixed flag setters do not solve this initial dependency: `sub_2C00E` clears `FFFF8444/45`, `sub_31070` also clears both bytes, and the fixed `0x30B88` / `0x30C86` setters are inside the outer-State-6-dispatched `sub_30B2C` path. State 6 itself is selected only after the outer State-3/State-4 gate logic.

Consequently, State-4 re-entry can continue an already-established session, but it cannot be treated as an independent fixed-code first entry from the selected zeroed boot state.

## 4. Packet-directed copy is downstream of outer State 5

The pinned listing identifies only two explicit `sub_2BDA6` call sites:

| ROM call PC | Caller path | Outer-state prerequisite |
|---|---|---|
| `0x2C58E` | `sub_2C574`, selector `0x34` | `sub_2C220` State-5 dispatcher |
| `0x2CE36` | `loc_2CE04`, selector `0x80` / subcommand `0x19` | `sub_2C220` State-5 dispatcher |

`sub_2C220` has one direct caller at `0x2B6F8`, selected by the outer-State-5 arm of `sub_2B4A4`. The second `sub_2C574` call at `0x2C90E` is not an independent State-6 ingress: V5 proves it is in `sub_2C74E`, whose only direct caller is `loc_2C634` at `0x2C6CC`, and whose only direct branch-in (`0x2C29A`) is from the State-5 `sub_2C220` selector-`0x80` / subcommand-`0x08` path.

Both explicit packet-directed copy call sites are therefore descendants of outer State 5. The generic copy helper can write to a packet-supplied destination without a local destination whitelist; a successful copy could in principle change `FFFF82E0.bit2` and/or prepare `FFFF8440` plus `FFFF8444`. But that capability is downstream of the first outer-State-5 entry, not an identified source for the entry prerequisite itself.

`sub_1C5C`, the separately registered service copy, has a destination lower bound of `FFFF8500` and cannot supply the earlier `FFFF82E0` byte. The SCI1 receive parser `sub_2B9A4` stages the message in the `FFFF8000` buffer; it is not itself the generic arbitrary-destination copy.

## 5. Combined bootstrap dependency

The relevant first-entry dependencies are:

1. Selected Path-B boot clears `FFFF82E0.bit2`, outer state, phase, and the surrounding parser state.
2. Outer State 2 does not advance to State 3 with E0.bit2 clear.
3. The first fixed outer-State-4 route depends on State 4 already having been reached; fixed stores of outer state 4 are downstream of prior State-5/State-6 handler calls.
4. The alternative State-4 route with E0.bit2 clear requires `FFFF8444 & 0xC0 != 0`, but the audited fixed initialization/return paths clear that flag byte; the fixed setters that could alter it are themselves inside the later State-6 service path.
5. The only two explicit `sub_2BDA6` calls that could supply arbitrary RAM bytes are both behind outer State 5.

Therefore the known fixed-ROM paths contain a **bootstrap barrier**: no fixed-code-only route from the selected zeroed boot state into the packet-copy callers has been demonstrated. Once some independent source supplies E0.bit2 (or otherwise establishes the required outer-state/flag context), the existing State-5 packet-copy capability could alter the later inner-state/flag gates. The source of that first independent seed remains the next unresolved discriminator.

## 6. Scope limits and what is not concluded

- This does not prove global unreachability. Computed pointers, unresolved indirect callbacks, alternate VBR paths, external loader/boot-ROM behavior, retained or preloaded RAM outside the selected reset assumptions, and non-serial writes remain separate possibilities.
- The `sub_2B4A4` routine itself contains no local SR mask/unmask instruction in its inspected extent. Whether SCI1 receive processing can interleave between the outer-state/header tests and the subsequent dispatcher call depends on caller interrupt context and priority. No such race or accepted frame is established; it cannot by itself explain the earlier E0.bit2 prerequisite unless an independent writer exists.
- The State-5 `0x81` route, when the bit2/header gate is satisfied and the selector remains unchanged, dispatches `0x81` to `loc_2CBD8`, which builds an outgoing response. It does not itself invoke `sub_2BDA6` or convert the selector to `0x34`.
- The V2 bounds-check defect and V3 `FFFF844E` block cursor correction remain valid. V4 flag-initialization and V5 State-5 poller-tail corrections also remain in force.
- No accepted packet, live memory write, state transition, valid RAM callback image, vector installation, `0x4B34` invocation, or flash operation is established.

**Disposition: RECORD_ONLY. Full flash chain remains NO-GO.** Static listing/ROM analysis only; no ECU, bus, J2534, pin/RAM/SFR, boot-mode, erase, write, or programming operation.

## Source anchors

- Selected boot clear: `INT_TRAPA62` `0x25062`; `sub_24C70` `0x24D2C..0x24D40`; range `[FFFF8000, FFFF8474)`; see `EL19A_PATH_B_ALT_SCHEDULER_RAM_INITIALIZATION_AUDIT_V1_2027-01-01.md`.
- State-2 bit2 and header gates: `sub_2B4A4` `0x2B4A4..0x2B504` and `0x2B514..0x2B550`.
- State-4 alternate gate: `0x2B570..0x2B676`; C0 test at `0x2B65A..0x2B660`.
- State-3 phase selection and State-5/6 stores: `0x2B678..0x2B6B8`; outer State-5/6 calls `0x2B6F8` and `0x2B718`.
- `sub_2BDA6` direct call sites: `0x2C58E` and `0x2CE36`; only direct `sub_2C220` caller: `0x2B6F8`.
- Poller-tail ancestry: `EL19A_SUB2C574_SECOND_CALLSITE_STATE5_TAIL_RECONCILIATION_V5_2027-01-02.md`.
- E0.bit2 direct-writer negative and State-4 detail: `CONTROL/WO90391.md` 2027-01-01 State-4 alternate State-3 addendum.
- `sub_2C00E` / `sub_31070` zeroing corrections: `EL19A_FFFF8444_FLAG_INIT_AND_OUTER6_BLOCK_DISPATCH_RECONCILIATION_V4_2027-01-02.md`.