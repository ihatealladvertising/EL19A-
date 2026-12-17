# EMS3110 / M4R ignition–VVT–sensor scoped control subgraph V1

**Parent work order:** WO90325 (IN_PROGRESS)  
**Related work order:** WO90329 (IN_PROGRESS)  
**Generated:** 2026-12-16  
**Scope:** Selected, source-qualified A2L declarations plus source-paired optimal-advance calibration payloads; not a complete ECU runtime graph.

## Source exports

Reused existing exports without rebuilding parsers or corpora:

| Input export | Git blob |
|---|---|
| `EVIDENCE/EMS3110_M4R_OPTIMAL_ADVANCE_MAPS_V1.tsv` | `0b641bdcad25bff2cf189484fa736936f6ac1d7d` |
| `EVIDENCE/EMS3110_M4R_VVT_SIGNAL_MAP_V1.tsv` | `03362ed8cc661f141c7a32e387c983507cef6ef7` |
| `EVIDENCE/EMS3110_M4R_FUNCTION_SIGNAL_MAP_V1.tsv` | `898552b6ceb4beb749bd6dc1d8589d1102130935` |
| `EVIDENCE/EMS3110_M4R_SENSOR_LINEARIZATION_GRAPH_V1.tsv` | `665dafd00aad9986418ebfc197703bb45d93bdc2` |
| `EVIDENCE/EMS3110_M4R_OPTIMAL_ADVANCE_RAW_EXTRACT_V1.tsv` | `4dff6ec356a6a1fe28a51e18b6f0e89da962e91a` |

The optimal-advance export contains both MAP and MEASUREMENT rows. This graph explicitly filters the eight MAP rows and separately handles measurement rows through the VVT/function exports; no measurement output is represented as a calibration table.

Source identities:
- **M4R-712 ED_2:** A2L SHA-256 `46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c`; source S19 `EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_2.S19`.
- **M4R-746 DOSMOT:** A2L SHA-256 `bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d`; source S19 `EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.S19`.

## Reconciled graph yield

- **98 nodes**; **114 edges**.
- Node-kind counts: `A2L_SOURCE`: 2; `CALIBRATION_IMAGE`: 2; `CALIBRATION_CHARACTERISTIC`: 14; `AXIS_PTS`: 10; `A2L_FUNCTION`: 20; `RAM_MEASUREMENT`: 44; `AXIS_INPUT_MEASUREMENT`: 6.
- Edge-relation counts: `PAIRED_CALIBRATION_IMAGE`: 2; `A2L_DECLARES_CHARACTERISTIC`: 14; `CALIBRATION_IMAGE_CONTAINS_PAYLOAD`: 12; `CHARACTERISTIC_AXIS_PTS_REF`: 22; `CHARACTERISTIC_FUNCTION_ASSOCIATION`: 14; `MEASUREMENT_DECLARED_FUNCTION_CONTEXT`: 32; `FUNCTION_DECLARED_OUTPUT_MEASUREMENT`: 6; `FUNCTION_DECLARED_MEASUREMENT`: 6; `AXIS_INPUT_QUANTITY`: 6.
- Exactly **8 MAP characteristics** are represented: six VVT reference maps (three per application) and two flex-fuel corrections.
- Every optimal-advance MAP is linked to its exact source-local S19 payload and two source-local AXIS_PTS references.
- IAT/ECT and the two safety-curve declarations are separate characteristic nodes; only the four extracted IAT/ECT payloads have an S19 payload edge.

## Declared ignition structure

1. `Cmp_eal_n_vvtc_off_otl_iga`, `Cmp_eal_n_vvtc_on_otl_iga` and `Cmp_eal_n_vvtc_otl_iga` are three separate 20×16 maps associated with `CbIgnOpt_Optigxx`; the flex-fuel correction has its own `CbIgnOpt_Alcoxxx` association.
2. `CbIgnOpt_Optigxx` declares validity, optimal advance, raw optimal advance and three reference-angle advance observables.
3. `CbIgnSpt_Igfinxx` separately associates `Vxx_nom_iga`, `Vxx_iga_appl` and `Vxx_iga_pred`. No inferred edge connects these to the optimal-advance group.
4. The VVT acquisition/function context includes measured, filtered and raw angle measurements; the VVT controller context separately includes setpoint, target, feed-forward and PWM observables.
5. IAT/ECT curves preserve their local voltage-axis and °C conversion declarations.

Both variants share the same RPM axis (400–6,400 rpm after RAT_FUNC inversion); their EAL axes differ (M4R-712 0.0625–1.0; M4R-746 approximately 0.1–1.8). Keep source-specific vectors and maps separate.

## Unresolved relations — no fabricated edges

- Neither A2L declares an `IN_MEASUREMENT` relation for `CbIgnOpt_Optigxx`; measured/filtered/raw intake VVT angle signals are candidates, not proven function inputs.
- No direct A2L edge proves `Vxx_otl_iga → Vxx_nom_iga` or the later knock-corrected applied/next-TDC hand-off.
- RAM observables do not identify final coil timer/driver registers or the physical spark event.
- The VVTC PWM description does not reveal the final peripheral write.
- The torque/efficiency advance-parabola branch remains separate.
- M4R IAT/ECT declarations do not establish EL19A sensor identity; target 0x0EB40 input evidence contradicts a direct voltage-sample assumption.

All graph links remain donor-side. `is_target_proof=false` and `semantic_equivalence_asserted=false` throughout. This is a scoped subgraph only and does not satisfy the complete WO90325 acceptance criterion.
