# EL19A APC PULS selector, Timer11 validation and Timer5 event sequence — 2026-12-23

**Disposition:** ADDITIVE RECORD_ONLY evidence note. This is a technical follow-up, not a new work order and not a reopening or rewrite of WO65106, WO90278, or WO90320.  
**Target:** `VERSA f501.bin` · FID `8CMCKRN5` · SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned LST:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst` · SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Corrected RAM xref:** `WO65803_ram_byte_bit_xref_corrected.tsv` · 22,308 rows · blob `2e7771338842e6700874ca00bfafea5fe8f1ceee`  
**Execution:** Read-only disassembly/xref reconciliation. No ROM, LST, A2L, XML, workbook, scripts, or tools changed.

## 1. Result in brief

The latest trace separates four different layers that had been easy to conflate:

1. **Selector index:** `FFFF1146` is a bounded index/staging byte (reviewed producers preserve 0–4); it is not itself a one-hot PULS mask.
2. **Timer11B selector source:** `FFFF1154` is the live indexed selector byte written by more than one path. `FFFF133A` is a conditional mirror of that byte.
3. **Current one-hot channel mask:** Timer11B maps the selected index through ROM `0x13C2D` = `[0,4,1,8,2]` and writes the resulting mask to `FFFF1151`. The prior mask is staged at `FFFF1152`.
4. **Timer5-to-Timer11 event handoff:** Timer5 A/B handlers qualify pending masks against the live Port-D pin-state bits, then schedule the corresponding Timer11 compare and update APC output-control state.

The validated nonzero mask ring is `1 → 4 → 8 → 2 → 1`. With the established Port-D mux, that is **PULS0 → PULS2 → PULS3 → PULS1 → PULS0**. This is an ECU output-channel sequence only; it is **not** a cylinder firing-order or connector-wiring assignment.

## 2. `FFFF1154` has multiple producers; `FFFF1146` is upstream

The bounded selector domain remains supported by [WO90278 V20](EL19A_WO90278_PATH_B_SELECTOR_DOMAIN_CLOSURE_V20.md) and the subsequent ATU02/ATU12 branch reconciliation in [WO90320](../CONTROL/WO90320.md). The latest listing pass adds the following distinctions.

### 2.1 ATU12 producer and copy path

In `INT_ATU12_IMI1AE`:

- The handler reads `FFFF1101`, checks it against five, and uses ROM `0x13C1E` = `[0,3,1,4,2]` for the in-range selection (the out-of-range path yields zero).
- The mapped result is stored to `FFFF1146` at PC `0x27560`.
- The handler then reads `FFFF1146` and copies it to `FFFF1154` at `0x27594–0x275A0`.

This is a confirmed ATU12 route from the bounded index into the Timer11 selector-source byte. The previously established two-stage arming behavior remains: the first qualifying clear-`FFFF866F.bit6` pass arms/increments state and does not execute this later F2/`FFFF1146` writer; later qualifying passes can reach it.

### 2.2 Two indexed stores in `INT_ATU11_IMI11A`

The handler has two mutually exclusive indexed store sites to `FFFF1154`:

- At `0x279D8`, when `FFFF8684.bit7` is clear, it maps `FFFF1146` through ROM `0x13C28` = `[0,3,1,4,2]`, then stores the result to `FFFF1154`.
- At `0x27A9A`, when `FFFF8684.bit7` is set, it maps `FFFF1146` through ROM `0x13C19` = `[0,1,2,3,4]` (identity), then stores the result to `FFFF1154`.

The `0x13C28` payload is identical to the five-byte prefix at `0x13C1E`. These are three confirmed indexed `FFFF1154` store sites across the two reviewed handlers (`0x275A0`, `0x279D8`, `0x27A9A)); this wording is limited to the traced paths and is not a claim that every possible computed or external writer has been excluded.

The two `INT_ATU11_IMI11A` mappings compose with the later `0x13C2D` lookup as follows:

| `FFFF8684.bit7` | `FFFF1146` → `FFFF1154` mapping | After `0x13C2D` → one-hot mask |
|---|---|---|
| clear | `[0,3,1,4,2]` | `[0,8,4,2,1]` |
| set | identity `[0,1,2,3,4]` | `[0,4,1,8,2]` |

These equations describe this `INT_ATU11_IMI11A` path; they must not be generalized to every producer path, because the ATU12 route first maps `FFFF1101` into `FFFF1146` and then copies that result to `FFFF1154`.

### 2.3 `FFFF8684.bit7` is a remapping-mode latch

The corrected fixed-address xref and listing identify two OR-only set sites for `FFFF8684.bit7`:

- `INT_ATU02_ICI0A`: `0x25EAC–0x25EAE`.
- `INT_ATU12_IMI1AE`: `0x27220–0x27226`.

The reviewed fixed-address writer set contains no direct clear of this bit. This supports treating it as a latched remapping-mode selector along the traced paths. The runtime predicates and event history that cause either set path to occur are not fully reconciled here; indexed/computed aliases are not globally excluded.

## 3. Direct versus mirrored selector source

`FFFF8680.bit7` is a separate source-selection state; it is not the `FFFF8684.bit7` remapping latch.

### 3.1 Conditional mirror refresh in `sub_27720`

The copy from `FFFF1154` to mirror `FFFF133A` occurs only after all three gates pass:

1. At `0x27802`, the selected Port-D PDDR pin-state bit at `FFFFF746` matches the dynamic channel mask based on `FFFF1054+0xEA` (shifted into the PD8–PD11 bit positions).
2. At `0x27810–0x27816`, `U8[FFFF1B94]` is at least `0x28`.
3. At `0x27818–0x2781C`, `FFFF1E64.bit0` is set.

On the qualified path, `0x27826` reads `U8[FFFF1154]`, `0x2782A` writes it to `U8[FFFF133A]`, and `0x2782C–0x27830` sets `FFFF8680.bit7`.

`sub_27720` is called by the normal advance/spark scheduling path `sub_470CC` at `0x47180`. The mirror refresh therefore belongs to the same scheduler-side service, but its three gates remain independent conditions.

### 3.2 Timer11B source choice

At `0x27DF0`, `INT_ATU11_IMI11B` reads `FFFF8680`:

- If bit 7 is set, it selects the direct source `FFFF1154`.
- If bit 7 is clear, it selects mirror `FFFF133A`, maps that value, and leaves/keeps the source bit clear on the reviewed path.

The Path-B startup fill recorded by [WO90278 V20](EL19A_WO90278_PATH_B_SELECTOR_DOMAIN_CLOSURE_V20.md) covers `[FFFF1000, FFFF2118)` before interrupt-mask lowering, so `FFFF8680`, `FFFF1154`, and `FFFF133A` start at zero on that initialized path. The initial Timer11B source state is consequently the mirror branch until the gated refresh sets bit 7. This does not resolve the chronological first ATU02-versus-ATU12 peripheral event; [WO90320](../CONTROL/WO90320.md) retains that boundary.

## 4. Timer11B mask validation

After selecting direct or mirrored source, Timer11B maps the index through ROM `0x13C2D` = `[0,4,1,8,2]` and writes the new one-hot mask to `FFFF1151`. The old mask is read from `FFFF1151` and snapshotted to `FFFF1152` before replacement.

When `FFFF8695.bit6` is clear, the handler performs a one-time transition check against this required nonzero sequence:

- old `1` → new `4`
- old `4` → new `8`
- old `8` → new `2`
- old `2` → new `1`

A mismatch sets `FFFF868D.bit7`; a match clears it. Both paths set `FFFF8695.bit6`, preventing the same validation from repeating on every pass. The mismatch flag is not dead state: the shared `service_ATU11_timer_compare_and_state` path reads `FFFF868D.bit7` at PC `0x27CFE`.

This is a check on the ECU's one-hot output-channel mask transition. It is not evidence of cylinder numbering or mechanical firing order.

## 5. Timer5 A/B qualification and Timer11 compare scheduling

The separate `FFFF8695.bit7` phase bit controls which pending-mask byte is used by the Timer5 stage:

- Set: pending mask is staged in `FFFF114F` for `INT_ATU51_IMI5A`.
- Clear: pending mask is staged in `FFFF1150` for `INT_ATU51_IMI5B`.

The two handlers then:

- Read their corresponding pending mask.
- Align the mask with Port-D PD8–PD11 positions and test it against the live PDDR value at `FFFFF746`.
- On a qualifying pin-state match, schedule Timer11 `GR11A` (`FFFFF5C2`) or `GR11B` (`FFFFF5C4`) at the observed `TCNT11 + 2` compare offset.
- OR the selected mask into the APC output-control word at `FFFFF700`.
- Set `FFFF8692.bit7` on the qualified path.

The target initialization `PDCRH=0x0055` selects all four APC alternate functions: PD8/PULS0, PD9/PULS1, PD10/PULS2, and PD11/PULS3. The relevant `PDDR` reads are therefore treated here as live pin-state qualification in the established alternate-function setup, not as a direction-register test. See the Port-D register and mux correction in [the V23 RPM/APC review](EL19A_V23_RPM_AXIS_SANITY_CORRECTION_PASS_2026-12-22.md).

**APC byte/edge caution:** this note records the mask OR at the APC word and the Timer11 compare scheduling, but does not assign that exact OR instruction to SOE or ROE. The earlier V23/APC note describes SOE/ROE behavior from the SH7058 manual; the current indexed-mask/shift sequence should be reconciled at the instruction/byte level before carrying those edge labels into this specific Timer5 write. No exact physical spark edge is claimed here.

## 6. State-bit separation

| State | Role supported by this trace |
|---|---|
| `FFFF8680.bit7` | Timer11B direct (`FFFF1154`) versus mirror (`FFFF133A`) source selection |
| `FFFF8684.bit7` | `INT_ATU11_IMI11A` selector remapping mode |
| `FFFF8695.bit6` | one-time transition-validation gate |
| `FFFF8695.bit7` | Timer5 A/B pending-mask phase selection |
| `FFFF868D.bit7` | transition-mismatch marker, later consumed |
| `FFFF8692.bit7` | set by qualified Timer5 A/B paths |

Do not collapse these bits into a single generic “phase” or “channel” flag.

## 7. Confidence and retained unknowns

**High confidence:** the three traced `FFFF1154` indexed store sites; the two `INT_ATU11_IMI11A` remapping alternatives; the direct/mirror source gate; the `1→4→8→2→1` one-hot mask validation; the Timer5 A/B pending-mask split; and the Timer5-to-Timer11 compare scheduling on the pinned target listing.

**Still unresolved:**

- Which ATU02 or ATU12 interrupt is chronologically first after startup and the exact first runtime writer to `FFFF1146`.
- The runtime conditions/cadence that reach each `FFFF8684.bit7` set site, and whether any dynamic alias changes the latch.
- Physical cylinder-to-PULS channel mapping, connector/harness destinations, and external driver topology.
- Exact physical edge attribution for the mask OR in this Timer5 path until the byte/shift sequence is reconciled against the APC register fields.
- Physical time units of the compare intervals and whether the E708-dependent component is specifically coil dwell or another ignition-synchronous pulse-timing correction.

No calibration name, axis conversion, Z scaling, cylinder assignment, or new physical-device attribution is promoted by this note.

## 8. Reproduction sources and non-repeat boundary

- [WO90278 V20 selector-domain closure](EL19A_WO90278_PATH_B_SELECTOR_DOMAIN_CLOSURE_V20.md) — Path-B zero-fill, bounded `FFFF1146` producer domain and selector-path context.
- [WO90320](../CONTROL/WO90320.md) — ATU02 mutually-exclusive F2 paths, ATU12 arming pass and unresolved first-writer chronology.
- [WO65106](../CONTROL/WO65106.md) — established Timer11/Timer5/APC control loop; its former PDDR “direction” wording is superseded by the later Port-D mux correction.
- [V23 RPM/APC review](EL19A_V23_RPM_AXIS_SANITY_CORRECTION_PASS_2026-12-22.md) — target PDCRH/PDIOR/PDDR decode, four PULS alternate functions, normal ignition scheduler cross-link and APC manual context.
- [Corrected RAM xref](WO65803_ram_byte_bit_xref_corrected.tsv) — fixed-address bit writers/readers; indexed stores above are additionally confirmed from the pinned annotated listing.
- Pinned annotated listing and target ROM identities stated above.

**Stop boundary:** additive static reconciliation only. Do not reopen the closed WOs, perform a broader peripheral scan, infer the physical cylinder order, or edit calibration XML/workbook as part of this record.
