# EMS3110 / M4R ignition–VVT–sensor scoped control subgraph V1

**Parent work order:** WO90325 (IN_PROGRESS)  
**Related work order:** WO90329 (IN_PROGRESS)  
**Generated:** 2026-12-16  
**Scope:** Selected, source-qualified A2L declarations plus source-paired normal optimal-advance calibration payloads; not a full ECU runtime graph.

## Sources and provenance

This graph is integrated from the existing published exports; no parser or corpus rebuild was performed.

| Input export | Git blob |
|---|---|
| `EVIDENCE/EMS3110_M4R_OPTIMAL_ADVANCE_MAPS_V1.tsv` | `0b641bdcad25bff2cf189484fa736936f6ac1d7d` |
| `EVIDENCE/EMS3110_M4R_VVT_SIGNAL_MAP_V1.tsv` | `03362ed8cc661f141c7a32e387c983507cef6ef7` |
| `EVIDENCE/EMS3110_M4R_FUNCTION_SIGNAL_MAP_V1.tsv` | `898552b6ceb4beb749bd6dc1d8589d1102130935` |
| `EVIDENCE/EMS3110_M4R_SENSOR_LINEARIZATION_GRAPH_V1.tsv` | `665dafd00aad9986418ebfc197703bb45d93bdc2` |
| `EVIDENCE/EMS3110_M4R_OPTIMAL_ADVANCE_RAW_EXTRACT_V1.tsv` | `4dff6ec356a6a1fe28a51e18b6f0e89da962e91a` |

The A2L/S19 source pairs are source-scoped:
- **M4R-712 ED_2:** A2L SHA-256 `46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c`; S19 `EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_2.S19`.
- **M4R-746 DOSMOT:** A2L SHA-256 `bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d`; S19 `EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.S19`.

## Graph yield

- Nodes: **112**
- Edges: **170**
- Node-kind counts: `A2L_SOURCE` 2; `CALIBRATION_IMAGE` 2; `CALIBRATION_CHARACTERISTIC` 26; `AXIS_PTS` 12; `A2L_FUNCTION` 20; `RAM_MEASUREMENT` 44; `AXIS_INPUT_MEASUREMENT` 6.
- Edge-relation counts: `PAIRED_CALIBRATION_IMAGE` 2; `A2L_DECLARES_CHARACTERISTIC` 26; `CALIBRATION_IMAGE_CONTAINS_PAYLOAD` 20; `CHARACTERISTIC_AXIS_PTS_REF` 46; `CHARACTERISTIC_FUNCTION_ASSOCIATION` 26; `MEASUREMENT_DECLARED_FUNCTION_CONTEXT` 32; `FUNCTION_DECLARED_OUTPUT_MEASUREMENT` 6; `FUNCTION_DECLARED_MEASUREMENT` 6; `AXIS_INPUT_QUANTITY` 6.
- Eight optimal-advance calibration maps are paired to their exact M4R S19 source image and two source-local axes apiece.
- Three ordinary VVT-reference maps are kept separate from the flex-fuel correction map for each application.
- Both applications retain distinct A2L source identities, RAM measurement addresses and function associations.

The common source-local RPM grid converts to 400–6,400 rpm in both applications. The engine-air-load axis differs materially: M4R-712 spans 0.0625–1.0, while M4R-746 spans approximately 0.1–1.8. Do not merge those axes. Raw map bytes and exact conversion declarations remain in the linked raw extraction ledger.

## Declared ignition structure

1. `Cmp_eal_n_vvtc_off_otl_iga`, `Cmp_eal_n_vvtc_on_otl_iga` and `Cmp_eal_n_vvtc_otl_iga` are three separate 20×16 maps associated with `CbIgnOpt_Optigxx`; the flex-fuel correction has its own `CbIgnOpt_Alcoxxx` association.
2. `CbIgnOpt_Optigxx` declares validity, optimal advance, raw optimal advance and the three reference-angle advance measurements as output observables.
3. `CbIgnSpt_Igfinxx` separately associates `Vxx_nom_iga`, `Vxx_iga_appl` and `Vxx_iga_pred`. They are not connected by an inferred edge to the optimal-advance group.
4. The VVT acquisition/function context includes measured, filtered and raw angle measurements; the VVT controller context separately includes setpoint, target, feed-forward and PWM observables.
5. IAT/ECT curves retain their source-local voltage-axis and °C conversion declarations, separate from the ignition function graph.

## Explicitly unresolved — no fabricated edges

- The A2Ls do not declare an `IN_MEASUREMENT` edge for `CbIgnOpt_Optigxx`; measured/filtered/raw intake-VVT angle signals are candidates, not proven inputs.
- No direct A2L function or measurement edge proves `Vxx_otl_iga → Vxx_nom_iga` or the later knock-corrected applied/next-TDC hand-off.
- A2L RAM observables do not identify the final coil timer/driver register or physical spark event.
- The VVT PWM description does not expose the final peripheral register write.
- The torque/efficiency advance-parabola branch remains separate from the three VVT-reference tables.
- The M4R IAT/ECT declarations do not establish EL19A sensor identity; the target-side 0x0EB40 query is state-derived, not a demonstrated 0–5 V sample.

## Files

- `EMS3110_M4R_IGNITION_VVT_SCOPED_SUBGRAPH_V1.md`: this interpretation and provenance report.
- `EMS3110_M4R_IGNITION_VVT_SCOPED_SUBGRAPH_V1.tsv`: edge ledger.
- `EMS3110_M4R_IGNITION_VVT_SCOPED_SUBGRAPH_V1_NODES.tsv`: node ledger.
- `EMS3110_M4R_IGNITION_VVT_SCOPED_SUBGRAPH_V1.json`: structured node, edge and unresolved-relation data.

All edges remain `DIRECT_A2L_DECLARATION` or A2L-plus-S19 source evidence; all carry `is_target_proof=false` and `semantic_equivalence_asserted=false`. A2L function associations are not executable call-flow proof. This subgraph does not satisfy the full WO90325 acceptance criterion and does not close it.
