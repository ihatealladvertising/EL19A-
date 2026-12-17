# EMS3110/M4R Calibration-to-Signal and Function Graph V1

**Work order:** WO90325 (CLOSED — BOUNDED COMPLETE, 2026-12-17)

## Scope and provenance

Source-scoped graph built from the persisted relational A2L export, without re-parsing the A2L sources.

- Input: `EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/m4r_relational_a2l_v1.jsonl.gz`
- Input SHA-256: `4f3c0c6825b606039f38a665d22ad3208d7c1cd7379e3c29065c0b59c8c5f85e`
- M4R-746: `EVIDENCE/renault new/m4r/RD9A0200_INV.A2L` / SHA-256 `bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d`
- M4R-712: `EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L` / SHA-256 `46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c`

## Denominator reconciliation

- Input records: **36797**
- Symbols: **32063** = CHARACTERISTIC 12405, MEASUREMENT 19084, AXIS_PTS 574
- Functions: **1476**; COMPU_METHOD 1067; COMPU_TAB 131; RECORD_LAYOUT 52; characteristic-axis edges 2008
- Graph nodes: **34791**; graph edges: **35950**
- Axis input-quantity to MEASUREMENT exact name matches: **533**; unresolved axes: **41**
- Edges with missing from-node: **0**; missing to-node: **194** (all FUNCTION_OUT_MEASUREMENT target names absent from the symbol export; retained as unresolved references)

Edge relations:
- AXIS_INPUT_MEASUREMENT: 533
- CHARACTERISTIC_HAS_AXIS: 2008
- CORRELATED_VARIANT_PAIR: 1
- FUNCTION_DEF_CHARACTERISTIC: 12979
- FUNCTION_OUT_MEASUREMENT: 19277
- FUNCTION_REF_CHARACTERISTIC: 8
- FUNCTION_SUB_FUNCTION: 1144

## Domain inventory (keyword-tag yield, not semantic proof)

| Domain | M4R-712 CHAR | M4R-712 MEAS | M4R-746 CHAR | M4R-746 MEAS |
|---|---:|---:|---:|---:|
| ignition_spark | 363 | 679 | 406 | 739 |
| injection_fuel | 631 | 879 | 891 | 1050 |
| torque_load_air | 1255 | 1430 | 1438 | 1565 |
| idle | 239 | 224 | 258 | 241 |
| throttle | 816 | 492 | 946 | 619 |
| cam_valve_timing | 439 | 556 | 508 | 627 |
| thermal | 655 | 762 | 895 | 942 |
| diagnostics | 1504 | 1755 | 2090 | 2180 |
| actuator_output_candidate | 360 | 502 | 415 | 536 |

All listed domains are declared in A2L names/descriptions/function strings; the tags are heuristic yields only.

## Graph contents and limits

- Each node keeps source application, kind, name, address, datatype, unit, description, conversion method, record layout and function count.
- Each edge keeps source A2L key/path, from/to node, relation type, symbol ID, source record type, evidence class and `is_target_proof=false` / `semantic_equivalence_asserted=false`.
- Function/group edges are A2L declarations only. They are not runtime call paths.
- No hardware output boundary, injector pulse, coil dwell or actuator peripheral write is asserted.
- Missing target references and unmatched axes are retained explicitly under `unresolved` in the JSON.

