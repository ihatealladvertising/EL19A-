# Theory-led cartography spot-check: Z17 boundary and Z16 event/history (2026-12-27)

**Disposition:** RECORD_ONLY. This note records the latest Z17 state-boundary result and a theory-led functional spot-check of Z16. It does not change ROM bytes, the pinned LST, calibration values, axes, scaling, XML/XDF, tooling, zone boundaries or work-order lifecycle.

**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Working method: theory → prediction → target spot-check

For the next cartography passes, use existing V23 XML/XDF and A2L context to propose a likely function before opening the listing. Extract two or three discriminators that should be visible if the theory is right (table geometry/query domain, caller/task context, state or output endpoint). Spot-check only those discriminators. Keep three outcomes distinct:

- **Supported:** target mechanics match the theory's specific predictions.
- **Partly supported / narrowed:** one layer matches, but the broad zone or physical interpretation does not.
- **Rejected / unsupported:** target evidence conflicts with the prediction or the necessary link is absent.

Donor naming is a vocabulary lead, not target proof. A failed theory is useful when it moves the semantic boundary to the right place.

## 2. Z17 — FFFF3565 bit-4 state boundary

The bounded direct-xref inventory for byte `FFFF3565` contains seven references:

| PC | Routine | Recorded access |
|---|---|---|
| `0xA132C` | `sub_A1090` | read, bit-test `0x20` |
| `0xA134E` | `sub_A1090` | whole-byte write |
| `0xA1AD4` | `sub_A1A88` | whole-byte read |
| `0xA1B6E` | `sub_A1A88` | whole-byte write |
| `0xA1F40` | `sub_A1DBE` | read, bit-test `0x40` |
| `0xA1F8E` | `sub_A1F70` | read, bit-test `0x40` |
| `0xA65B4` | `sub_A659E` | read, bit-test `0x40` |

No direct-xref record explicitly tests mask `0x10`. `sub_A1A88` is the only identified whole-byte read/write pair that could consume or propagate bit 4; the xref alone does not tell us which bits its logic preserves or tests.

In the ordered `sub_A6B30` task sequence, `sub_A1A88` executes before `sub_A4664`. The latter's temperature-derived comparison path updates bit 4 of `FFFF3565`. If `sub_A1A88` consumes that bit, the task order predicts a previous-pass/delayed-latch relationship rather than same-pass feedback. That is a testable hypothesis, not yet a confirmed bit-4 consumer.

**Disposition:** retain `FFFF3565.bit4` as an unresolved state boundary. The next instruction-level discriminator is the exact operation between `sub_A1AD4` and `sub_A1B6E` in `sub_A1A88`; do not infer its meaning from whole-byte xrefs alone. The associated `sub_A4664` branch remains a multi-monitor routine, and no exact P0456-to-bit4 identity is promoted here.

## 3. Z16 theory — misfire/roughness monitor family?

**Zone:** `Z16 = 0x080000–0x090000`.

### Calibration/A2L hypothesis

V23 identifies three active-looking 16×16 UBYTE surfaces:

- `0x0B012`: Misfire detection threshold / qualification map A [P]
- `0x0B112`: Misfire detection threshold / qualification map B [P]
- `0x0B212`: Misfire detection threshold / qualification map D [P]

They share target axes `0x0E0BE` and `0x0E0E2`; their two runtime query inputs are `U8[FFFF85A4]` and the high byte of `U16[FFFF8494]`. The M4R A2L symbol `mCRCAT` is described as “Misfire judgement catalyst criteria”, making misfire/roughness a reasonable semantic hypothesis. However, the donor object is a five-point UBYTE curve, not an equivalent 16×16 target surface. Its name is contextual evidence only.

Target-side evidence independently supports the working classification of this B-family as rotational-interval / roughness threshold qualification: the target captures an ATU-II TI0A pulse interval, derives differences through the `FFFF17D0` path, compares B-family-derived unsigned threshold/sentinel bytes, and updates rolling histories `FFFF2D44/FFFF2D46/FFFF2D48` plus related count/state terms. The established B-family threshold consumer `sub_7A4D8` and the history/count routines at `0x79xxx` lie in **Z15**, not Z16.

### Z16 spot-check

The Z16 evidence does not support relabelling the entire zone as the B-family misfire calculator:

1. Z15 `sub_7FFCC` performs an ordered handoff into Z16 routines `sub_8007C`, `sub_80216`, `sub_8029A` and several conditional siblings. This supports a scheduled monitor/task relationship across the Z15/Z16 boundary.
2. Z16 `sub_8B8A4` is a separate threshold/event path. It compares the selected `FFFF2150+0xB2E` value against `FFFF2150+0x30E`, uses `sub_22494`, stages the result at `FFFF2150+0x2C8`, and can dispatch event selector `0x58` when the result exceeds `0x64) and its additional status gate passes.
3. Event `0x58` is not a proven P030x or misfire identity. Its descriptor row is `0x13258` (row+0 `0x2205`, row+4 `0x00000605`, row+8 `0x00`). `sub_71F74` follows the `sub_722FE` route, not `sub_72A2A`. The `0x13780` entry is metadata, not a code callback; the selected metadata block has word `0x43E3), which skips `sub_8081C` and reaches `sub_80884`. That path ORs `0x10` into the selected event-record byte+2 and sets `FFFFA378+0xB56` under the documented branch conditions.
4. This event-58 branch uses a separate correction/state source from the B-family's `FFFF17D0` interval/threshold calculations. No direct edge from the B-family maps or rolling histories to event `0x58` is established.
5. The other distinct Z16 feature, `sub_815B0`, samples pointer cohorts from R20/R21 into RAM min/max accumulators. This supports a mixed history/extrema role, not a single-purpose misfire module.

### Result

**Partly supported, but the zone-level theory is narrowed.** The wider EL19A monitor architecture includes a target-supported rotational-roughness/misfire qualification family, with strong calibration/A2L vocabulary clues. Its threshold and rolling-event core is in Z15. Z16 is better described as a mixed event/history/status-support zone: it receives scheduled monitor tasks, contains independent threshold-to-event dispatch paths, and includes the RAM-extrema sampler. The specific event `0x58` must not be relabelled P0300–P0304 without a separate descriptor/status join.

No Mode $06 per-cylinder result-writer bridge, final P030x handoff, physical crank-sensor harness identity, or physical output is established by this spot-check.

## 4. Next high-leverage theory candidate

After this Z16 pass, **Z18 (`0x0AE670–0x0AFB1A`)** is the best next theory-led candidate, not because its VVT identity is established but because it offers a compact, falsifiable crosswalk:

- V23/A2L context suggests possible intake-cam/VTC-related interpretations for `0x0EEDE` and the paired `0x0ADF2/0x0AF72` lookups.
- Z18 callback `loc_AE670` invokes `sub_AE8CE`, which reads the paired 8×8 tables, and a separate path updates ATUII `BFR7B` at `FFFFF592`.
- Existing target evidence says the paired lookups' Y query is the RPM/400 bucket and their X query is A552-derived state; no operand-level edge from either lookup result or `0x0EEDE` to the BFR7B calculation is established. The timer/port route and physical function of Channel 7 remain unresolved.

The rapid test should therefore ask whether Z18 is a coherent cam-control path or a periodic callback containing independent state lookups and an unrelated Channel-7 output path. Preserve the two hypotheses until operand-level convergence is found.

## 5. Files/evidence reused

- `EVIDENCE/EL19A_Z17_CHILD_RAM_CONTRACTS_AND_Z13_R3_0784_RETRACE_V16_2026-12-26.md`
- `EVIDENCE/EL19A_ROM_CARTOGRAPHY_V14_DETAILED_ZONE_INSPECTION_2026-12-26.md`
- `EVIDENCE/EL19A_MISFIRE_B_FAMILY_CLASSIFICATION_2026-12-23.md`
- `EVIDENCE/EL19A_WO90234_POSTPROCESS_AND_SINK_FOLLOWTHROUGH_V4.md`
- `EVIDENCE/EL19A_WO90234_EVENT_53_58_DISPATCH_V5.md`
- `EVIDENCE/EL19A_WO90242_TRACE_V1.md`
- `EVIDENCE/EL19A_CHANNEL7_BFR7B_STATE_PATH_TRACE_2026-12-25.md`
- `EVIDENCE/EL19A_VVT_DN_AIR_QUANTITY_CLASSIFICATION_2026-12-25.md`

**Final boundary:** theory-led synthesis and bounded confirmation only. No calibration names, axes, scaling, table values, monitor DTC identity, actuator identity or zone boundaries are promoted by this note.
