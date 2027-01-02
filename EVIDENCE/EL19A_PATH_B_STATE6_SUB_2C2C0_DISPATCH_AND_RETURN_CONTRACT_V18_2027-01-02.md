# Path-B State-6 dispatcher and return contract — V18

Date: 2027-01-02  
Status: **RECORD_ONLY**; full flash chain remains **NO-GO**.  
Target: stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.  
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
Primary listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Scope and result

This pass resolves the State-6 child-dispatch tree at `sub_2C2C0 (0x2C2C0)`, including the selector inputs, the `FFFF8440` count split, the two independent secondary fields, and the caller's return-value storage.

The primary structural result is high confidence: State 6 invokes `sub_2C2C0` with `R0=4`, the child dispatches based on staged message fields, and its common epilogue restores `GBR` / `PR` without replacing `R0`. The caller then stores that returned `R0` into `U32[FFFF821C]` in the JSR delay slot at `0x2B71A`.

This is **not** a uniform success/failure return convention. Some child paths return explicit state-like values and update `FFFF8440`; generic response paths propagate a value produced by the shared message/SCI1 state helper. Many other children remain to be audited at their own exits.

## Entry, selectors, and control fields

At `0x2B714–0x2B71A` the State-6 branch initializes `R0=4`, calls `sub_2C2C0`, and stores the returned `R0` to `U32[FFFF821C]`. The child saves the incoming `GBR` / `PR`, changes `GBR` to `FFFF8440`, and sets `R5=FFFF8000`.

The dispatcher reads:

| Field | Address | Use |
|---|---:|---|
| Primary staged selector | `FFFF8003` | Main command/selector byte |
| Secondary selector / mode | `FFFF8001` | `0xFE` escape to the generic response helper |
| Secondary command byte | `FFFF8004` | Additional gate for primary `0x34`; consumed by child handlers such as `0xBF` |
| Count / progression word | `U32[FFFF8440]` | Splits the direct-selector path from the count-dependent path |
| Gate byte | `FFFF8444` | Bit-7 / bit-6 tests in the special-selector and count-dependent routes |

**Address distinction:** `FFFF8440` is the 32-bit count/progression word. `FFFF8444` is a separate byte at offset `+4` used by bit gates. They must not be conflated.

### Special early selectors

The dedicated handlers below are selected only when both `FFFF8444.bit7` and `FFFF8444.bit6` are clear:

| Primary selector | Child | Static condition |
|---|---|---|
| `0x81` | `sub_2FE6C (0x2FE6C)` | Both gate bits clear |
| `0x82` | `sub_30688 (0x30688)` | Both gate bits clear |
| `0x3E` | `sub_30884 (0x30884)` | Both gate bits clear |

When either gate bit is set, those dedicated branches are bypassed and dispatch continues through the remaining selector logic. This is the polarity encoded by the `TST` / `BF` branches: the dedicated route is taken only for clear bits.

Before the count split, the dispatcher reads `FFFF8001`. If it equals `0xFE`, control goes to `sub_30830` with `R5=0x10`; the primary selector remains in `R4`. This is distinct from the `FFFF8004` secondary byte used by individual command handlers.

## Count-dependent dispatch tree

The dispatcher compares `U32[FFFF8440]` with 2.

### Count below 2

For count values below 2, the direct primary-selector table is:

| Primary | Child / route |
|---|---|
| `0xA3` | `sub_2F324 (0x2F324)` |
| `0x12` | `sub_2F6E8 (0x2F6E8)` |
| `0x14` | `sub_2D0B4 (0x2D0B4)` |
| `0x21` | `sub_2EF6C (0x2EF6C)` |
| `0x22` | `sub_2E97C (0x2E97C)` |
| `0xA4` | `sub_2F864 (0x2F864)` |
| `0xAC` | `sub_2FEFC (0x2FEFC)` |
| `0x3B` | `sub_308B0 (0x308B0)` |
| `0x27` | `sub_2FC6C (0x2FC6C)` |
| `0x34` | `sub_30B2C (0x30B2C)` only when `FFFF8004==0x83`; otherwise falls through to the later table/default |
| `0x11` | `sub_30EF4 (0x30EF4)` |
| `0x1A` | `sub_2F470 (0x2F470)` |
| `0x30` | `sub_2D450 (0x2D450)` |
| `0x02` | `sub_2DE04 (0x2DE04)`, a tail wrapper to `sub_30830` with `R4=2, R5=0x11` |
| `0x06` | `sub_2DE10 (0x2DE10)`, a tail wrapper to `sub_30830` with `R4=6, R5=0x11` |
| `0x09` | `sub_2DE1C (0x2DE1C)` |
| `0x31` | `sub_306D0 (0x306D0)` |
| `0x32` | `sub_30540 (0x30540)` |
| `0x33` | `sub_2FB8C (0x2FB8C)` |
| `0xA0` | `sub_2D104 (0x2D104)` |
| Other / unmatched | `sub_30830` with `R4=primary selector, R5=0x11` |

### Count 2 or greater

When `U32[FFFF8440] >= 2`, the dispatcher uses a narrower set of special cases:

| Count / selector condition | Child / route |
|---|---|
| Count exactly 4 and primary `0xBF` | `sub_30E6C (0x30E6C)` |
| Count exactly 4 and primary `0x37` | `sub_30DAC (0x30DAC)` |
| Count exactly 4, other selector | `sub_30830`, `R5=0x11` |
| Count not 4 and primary `0x34` | `sub_30B2C (0x30B2C)` |
| Count not 4, primary not `0x34`, and either gate bit 7/6 is set | `sub_30B2C (0x30B2C)` |
| Count exactly 3, both gate bits clear, primary `0x36` | `sub_30D04 (0x30D04)` |
| Count exactly 3, both gate bits clear, primary `0x37` | `sub_30DAC (0x30DAC)` |
| Count exactly 3, both gate bits clear, primary `0x27` | `sub_2FC6C (0x2FC6C)` |
| Count not 3/4, both gate bits clear, primary `0x27` | `sub_2FC6C (0x2FC6C)` |
| Remaining cases | `sub_30830`, `R5=0x11` |

For count not equal to 4, a primary `0x34` selector reaches `sub_30B2C` before the later gate/count refinement. The `0x34` / `FFFF8004==0x83` route at count below 2 is a separate earlier path into that same child.

## Return-value contract

### Dispatcher and caller

The common epilogue at `0x2C558–0x2C55C` restores the saved `GBR` and `PR` and executes `RTS` without assigning a new value to `R0`. Thus the selected child controls the returned value. Back in the State-6 caller, `0x2B71A` stores that value into `U32[FFFF821C]`.

The caller's initial `R0=4` is only an input/default seed. It is not a proven universal return value because the selected child often modifies `R0`.

### Shared generic response path

`sub_30830` constructs a response in the staging/message buffer and calls `sub_2B734`. `sub_2B734` calls, in order:

1. `message_finalize_fields` (`0x2BE1C`),
2. `message_buffer_checksum` (`0x2BCF8`),
3. `message_update_state` (`0x2C10C`).

It then returns without replacing the final `R0`. The generic `sub_30830` wrapper likewise does not normalize that value before returning.

`message_update_state` uses the phase word `U32[FFFF8220]` and byte `FFFF82E2` as part of its exit path. On its phase-nonzero route, if `FFFF82E2.bit4` is set, it exits with the loaded `FFFF82E2` byte in `R0`. Otherwise (including phase zero), it loads SCI1 SCR1, ORs `0x84`, writes that result back, and returns the resulting SCR1 value in `R0`. It also sets `FFFF8210=1` and writes the staged BRR value from `FFFF810A` to SCI1 BRR1.

Therefore generic response routes can return a raw sign-extended byte or SCI1 register value; this is **not** a fixed small state code. The parent nevertheless stores the returned value to `FFFF821C`. The static listing establishes this data flow, not a live execution or a claim that every possible returned value is subsequently accepted by the outer state machine.

### Explicitly state-valued subpaths

- **Primary `0xBF`, count 4:** `sub_30E6C` reads `FFFF8004`. For secondary byte `0x01`, it builds its response, sets `R0=5`, and writes `U32[FFFF8440]=5` in the delay slot at `0x30ED2`. It then returns `R0=5`. Secondary `0x00` and other values use different response-builder routes; they do not share this fixed return.
- **Primary `0x27`: `sub_2FC6C` reads `FFFF8004` and distinguishes secondary values `0x01` and `0x02`. Its validated secondary-`0x01` path writes `U32[FFFF8440]=1` and returns `R0=1`. The accepted secondary-`0x02` progression path builds a response, sets `U32[FFFF8440]=2`, sets `FFFF82E2.bit3`, and returns `R0=2`. Error/default subpaths use the generic response helper and therefore have a different, dynamically produced return. This is not a blanket `0x27→1` mapping.
- **Primary `0x82`, dedicated gate-clear route:** `sub_30688` checks `FFFF82E2.bit3`. When set, it appends its response field, calls `sub_2B734`, then reads `FFFF82E3`, ORs `0x40`, writes it back, and returns that updated `FFFF82E3` byte in `R0`. When the bit is clear, it uses the generic response builder (`sub_30830`, `R4=0x82, R5=0x10`).

Other special children (including `sub_2FE6C`, `sub_30B2C`, `sub_30D04`, `sub_30DAC` and the larger direct-selector routines) have not all had every exit enumerated. Their return contract remains **child-specific / unresolved**; no fixed value is assigned to them in this report.

## Interpretation and limits

1. State 6 is a staged-selector dispatch engine, not one single command handler.
2. `FFFF8440` is both a count/progression input to the dispatcher and a state-like field explicitly updated by some child handlers. `FFFF8444` is a distinct bit-gate byte.
3. The outer caller stores the raw child return into `FFFF821C`. Shared generic responses can return SCI1/control data, whereas some child paths explicitly return `1`, `2`, or `5` and update `FFFF8440` accordingly.
4. This pass does not prove that any selector was received, accepted, or executed. It does not establish a complete D-flash/ROM flash-programming sequence, erase/program primitive, unlock sequence, or bootloader handoff. No flash operation is promoted from selector names or staged-buffer handling alone.

## Exact listing anchors

- State-6 caller and return store: `0x2B710–0x2B71A`.
- Dispatcher setup, primary selector and `0x81/0x82/0x3E` gates: `0x2C2C0–0x2C32A`.
- Secondary `FFFF8001` escape and direct-selector routes: `0x2C32C–0x2C47C`.
- Count `>=2` branches and common return: `0x2C47E–0x2C55C`.
- Generic message builder / finalize / checksum / state update: `0x30830–0x30878`, `0x2B734–0x2B756`, `0x2BE1C–0x2BE9E`, `0x2BCF8–0x2BD16`, `0x2C10C–0x2C162`.
- Selector `0x82` return branch: `0x30688–0x306C6`.
- Selector `0xBF` explicit `5` return: `0x30E6C–0x30EE4`.
- Selector `0x27` subcommand/progression branches: `0x2FC6C–0x2FE52`.

**Disposition:** V18 closes the State-6 selector tree and proves the raw child-return storage contract. The remaining high-value work is child-level exit auditing for the unresolved routes and then caller-side adjudication of which returned values are valid outer-state transitions. Static-only; RECORD_ONLY; full flash chain NO-GO.
