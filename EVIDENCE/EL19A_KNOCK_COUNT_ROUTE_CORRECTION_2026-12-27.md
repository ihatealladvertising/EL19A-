# EL19A knock-count investigation — route correction and next discriminator

**Date:** 2026-12-27  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Disposition:** Additive static-evidence checkpoint. No ROM, calibration bytes, XML, XDF, A2L, or annotated listing changed.

## 1. Objective

Identify whether the ECU maintains a combustion-knock event count, what qualifies an event, where its counter is updated, and whether a diagnostic service exposes it. Do not equate a knock-sensor circuit DTC, status bit, ignition correction, or generic internal counter with a knock count.

## 2. Route correction: B-family is no longer the leading knock-count candidate

The three 16×16 UBYTE surfaces at `0x0B012`, `0x0B112`, and `0x0B212` were previously considered possible knock-count/protection qualification maps based partly on a donor Nissan `mMKNKCPRT` geometry/name analogy. That was donor-side hypothesis, not target proof.

Subsequent target evidence materially changes the ranking:

- The ECU configures PA0 as ATU-II `TI0A` input and captures falling-edge timer events.
- `INT_ATU02_ICI0A` reads `ICR0AH` at `0xFFFFF434`, retains prior capture state, calculates an absolute interval difference, and stages sample/history data through `FFFF17D0`.
- `sub_7A4D8` and helpers consume interval-derived state and update dynamic threshold/state values including `FFFF2E04`, `FFFF2E0C`, and `FFFF2E0D`.
- B-family outputs are unsigned threshold/sentinel operands, not decoded spark-retard degrees.
- Qualification branches update bit 0 of rolling histories `FFFF2D44`, `FFFF2D46`, and `FFFF2D48`. `sub_79D38` popcounts each history's low byte and retains a maximum recent count; `sub_79D9C` combines that event-count term with related values in `FFFF2150+0x704/+0x706/+0x708`.

This is a stronger fit for rotational-irregularity / misfire qualification than combustion-knock counting. The B-family is provisionally classified as misfire / rotational-roughness threshold and qualification maps (medium confidence). The exact P0300–P0304 DTC handoff remains unproven.

**Physical-input caveat:** PA0/TI0A is proven as the timer input path; its vehicle harness identity is not. Call it a rotational pulse/interval source, not definitively the crank sensor.

## 3. Candidate fields: current disposition

| RAM fields | Current evidence-based interpretation |
|---|---|
| `FFFF2D44/FFFF2D46/FFFF2D48` | Rolling event-history bytes in the interval/roughness qualification path |
| `FFFF2150+0x704/+0x706/+0x708` | Related count/state terms consumed by `sub_79D9C`; not identified as combustion-knock counts |
| `FFFF39F0/FFFF39F1` | Downstream status/qualification candidates; not proven knock counters |
| `FFFF2870/FFFF2871` | B-family-derived unsigned threshold/sentinel result bytes |
| P0327/P0328 path | Knock-sensor circuit-voltage diagnostics; not proof of accepted combustion-knock events |

The earlier knock-count surface candidate register remains useful for geometry, query, selector and sink facts, but its candidate ranking is superseded by the December 23 misfire classification.

## 4. Revised route to combustion-knock counts

Do not continue treating the B-family or its rolling histories as the primary knock-count route. Start at the independent knock-sensor acquisition side:

1. **Acquisition:** identify ADC configuration/channel selection and the RAM destination for raw knock-sensor samples. Keep circuit-open/short diagnostic acquisition separate from combustion-knock processing.
2. **Conditioning:** trace filtering, peak/envelope detection, background/noise reference, RPM/load or crank-angle windowing, and threshold comparisons applied to the sample.
3. **Accepted-event predicate:** locate the exact branch that accepts a combustion-knock event. Establish cylinder/window selectors and mode gates from target code.
4. **Counter update:** enumerate writers to candidate event counters; classify increment, saturation, decay, rolling-window, reset and snapshot behavior. Trace the update predicate back to the accepted-event branch.
5. **Diagnostic exposure:** follow CONSULT-specific serialization and supported diagnostic identifiers to determine whether a live count, accumulated count, or monitor result is exposed. Do not assume generic OBD Mode $06 provides it; existing diagnostic-dispatch evidence records an unsupported response for the tested request.

## 5. Proof standard and boundaries

A combustion-knock count requires a continuous target-code path:

`knock-sensor sample → conditioning/window qualification → accepted knock event → counter update`

A diagnostic count additionally requires a proven serialization/read path from that counter. If acquisition feeds only P0327/P0328 circuit diagnostics, that is not a combustion-knock detector. If a candidate path feeds interval/roughness histories, classify it as misfire/roughness unless separate knock-specific evidence exists.

Do not infer the sensor's physical pin/harness identity from ADC channel number alone, or cylinder-specific counts from the number/order of RAM fields. No runtime knock-count value has yet been observed; findings remain static target-code analysis.

## 6. Evidence reused

- `EVIDENCE/EL19A_MISFIRE_B_FAMILY_CLASSIFICATION_2026-12-23.md` — timer capture, ISR interval processing, B-family qualification, rolling histories, popcount, M4R `mCRCAT` donor vocabulary, and P030x-link limitations.
- `EVIDENCE/EL19A_KNOCK_COUNT_SURFACE_CANDIDATE_REGISTER_2026-12-22.md` — historical donor comparisons and B-family query/selector/consumer facts; candidate ranking superseded.
- `EVIDENCE/EL19A_WO90234_KNOCK_AND_CORRECTION_SINK_GRAPH_V2.md` — B-family result sinks and negative finding for direct retard/actuator interpretation.
- `CONTROL/WO64830.md` and `CONTROL/ARCHIVE/2026-12-13/WO65824.md` — bounded B-family threshold/history consumer traces.
- `EVIDENCE/EL19A_QUERY_RAM_PRODUCER_TRACE_V8.md` — prior PA0/TI0A setup and capture freshness evidence.

## 7. Repository impact and next task

This is an additive evidence checkpoint. It does not rename or modify V23 XML/XDF definitions, alter calibration payload, or close/change an existing work order. The next bounded investigation is the knock-sensor ADC acquisition-to-first-consumer trace, followed by an event-counter writer audit only after an accepted-knock predicate is identified.


## 2026-12-27 continuation — timing-input provenance and AN26 separation

The follow-through from the circuit-diagnostic acquisition found the source of the first timing-correction byte, but not a combustion-knock event predicate:

- loc_467CE invokes sub_43CA0 at 0x467D4–0x467D8. sub_43CA0 writes FFFF B4A8[0] (0x43D1E / 0x43D38), using FFFF3628 state gates and one of FFFF9BD8[0], FFFF8506, or FFFF2150+0x91. Exact branch polarities, signed limits and the FFFF8506 piecewise transform are recorded in EVIDENCE/EL19A_KNOCK_SENSOR_TIMING_CORRECTION_TRACE_2026-12-27.md.
- sub_20DCE copies 0x5C bytes FFFF B4A8 → FFFF B374 after its callback loop. This corrects the older 0x134-byte wording in FND-000087 and REC-000092. sub_46E42 adds FFFF B374 to the FFFF1992 timing-state calculation in a delay slot on both FFFF9BC0.bit2 outcomes.
- FFFF8506 is the snapshot alias of FFFF8566; its physical source remains unknown. FFFF9BD8[0] and FFFF2150+0x91 are likewise not physically identified.
- The traced AN26 sample reaches FFFF99D0 and the P0327/P0328 knock-sensor electrical circuit diagnostics. No reviewed dataflow connects that diagnostic byte to the sub_43CA0 timing correction. This is a bounded path separation, not proof that no independent knock detector exists.

**Next bounded target:** locate the real producer(s) of FFFF8566 and FFFF9BD8[0], then test for a separate event-qualification edge. Defer counter-writer audits until an accepted combustion-knock event predicate is found. No knock-control label is promoted; no calibration or definition changed.
