# EMS3110 / M4R A2L Signal-Graph Seed V0

Date: 2026-12-16
Work order: WO90325 (IN_PROGRESS)
Purpose: establish a reproducible starting graph from the existing A2L relational export and the already-published Kangoo EMS3110/M4R candidate crosswalk. This is a seed, not the final M4R-746/M4R-712 calibration-to-runtime graph.

## 1. Canonical M4R relational baseline

Inputs:
- EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/m4r_relational_a2l_manifest_v1.json (Git blob SHA-1 adfd521818daf270575c8bc626427e67443ae802)
- EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/m4r_axis_catalogue_manifest_v1.json (Git blob SHA-1 756a172447d6f3f79cd0afb41610c0f653c7e334)

| Record family | M4R-746 | M4R-712 | Combined |
|---|---:|---:|---:|
| Relational records | — | — | 36,797 |
| CHARACTERISTIC declarations | 6,804 | 5,601 | 12,405 |
| MEASUREMENT declarations | 10,200 | 8,884 | 19,084 |
| AXIS_PTS declarations | 317 | 257 | 574 |
| FUNCTION declarations | 788 | 688 | 1,476 |
| GROUP declarations | 0 | 0 | 0 |
| RECORD_LAYOUT declarations | 26 | 26 | 52 |
| COMPU_METHOD declarations | 576 | 491 | 1,067 |
| COMPU_TAB declarations | 82 | 49 | 131 |

The axis catalogue preserves 574 source-scoped rows and 2,008 characteristic-to-axis reference edges. Of those axes, 563 have one or more characteristic references; all 574 carry FUNCTION_DEF_REF associations; none has FUNCTION_LIST membership or GROUP associations in the current parsed data. These are A2L declaration relationships only, not evidence of execution order or runtime call graph.

Axis and conversion coverage:
- 557/574 axes have decoded raw vectors; 17 lack a declared point count.
- 533 have exactly one exact input-MEASUREMENT match; 24 have no exact measurement match; 17 declare no input quantity.
- 554 axes have invertible affine RAT_FUNC conversions; 3 conversion-table references are retained but not evaluated; 17 have no COMPU_METHOD.
- Raw values remain authoritative; no non-linear conversion or undocumented physical role is invented.
- All rows remain donor-only, sh705x_compatible=false, is_target_proof=false.

## 2. Existing same-family EMS3110 symbol bridge

Source matrix: EVIDENCE/RENAULT_RD89C000_KANGOO_EMS3110_EL19A_LEADS_V1.tsv (Git blob SHA-1 4a4880d77bf2b4ce375cab16cb1c16c80107d937). It contains 63 target-lead rows / 20 unique RD89 symbols. 59 rows state that the symbol is also present in M4R-712 RD96C000_INV.A2L. De-duplicating by RD89 symbol/type/address yields 18 unique symbols also present in M4R-712.

This is the useful comparative architecture signal: M4R-712 and Kangoo RD89C000 are both registered EMS3110 applications, and a broad subset of named calibration/axis symbols is shared. It is stronger than a purely cross-processor shape match as a search lead, but still not proof that the code, function assignment, calibration values, or output scheduling are identical. The function associations and units below come from the Kangoo RD89C000 A2L, while the M4R flag only records same-symbol presence in RD96C000. Do not rewrite the RD89 functions as M4R-712 function membership.

### Seeded domains

| Domain seed | Shared symbol(s) | RD89C000 A2L association | What this safely tells us |
|---|---|---|---|
| Injection / fuel quantity | Ctp_tco_pinj_fim (CURVE, mg/stk, 0xA0024EC0) | CbFfwTsp_Pinjxxx | A same-named M4R-712 curve is a candidate fuel/injection calibration anchor. No injector pulse-width or actuator sink is established. |
| Knock | ldpm_n_32_1_knck, ldpm_n_32_2_knck, ldpm_n_32_3_knck (AXIS_PTS, rpm) | KNCK_Activation_cond, KNCK_Detection, KNCK_Control, KNCK_Acq_chain_diag | RPM-axis declarations associated with knock-related functions in RD89. A knock-control path in M4R is not yet traced. |
| Engine speed / crank diagnostics | ldp_n_32_id_v_mcps_thd, ldpm_n_32_1_ensd (AXIS_PTS, rpm) | Crank_sensor_circuit_diag__A0E0, C_4_ENSD | Named speed axes are associated with engine-speed/crank-diagnostic functions in RD89. They do not prove a crank input acquisition or spark scheduling path. |
| Air/load | Ctb_eal (AXIS_PTS, unit not declared in matrix) | InAsiIaf_Airwhxx | A shared axis name occurs in an airflow-related RD89 function. Unit and physical quantity remain unresolved. |
| Intake / coolant temperature | ip_tia_mes, ip_tco_mes (CURVE, declared deg C) | BiAsiIat, BiCliCoi | Temperature-conversion/measurement candidates are named. The RD89 A2L association does not prove M4R runtime sensor wiring. |
| Torque/idle-state / temperature modifiers | Ctb_sta_n, Ctb_owe_toil, Ctb_owe_toil_fac, Ctb_owe_toil_off, Ctb_owe_toil_sta, Ctp_owe_toil | TqLimMnt_Statqxx, cllubwea_oxixxxx | Additional speed and oil-temperature-related symbol families worth including in later domain extraction. The raw names are retained; no exact physical role beyond A2L units is inferred. |
| Supply voltage / temperature input | ldpm_vb_1_igre, ldp_tco_ip_id_temp_fac | C_6_IGRE | Candidate voltage and temperature axis names in an RD89 association. No target transfer or measurement source is proven. |

Complete candidate rows, including exact RD89 addresses, raw units, Pearson scores, and EL19A target candidate addresses, are in EMS3110_M4R_SIGNAL_GRAPH_SEED_V0.tsv.

## 3. Useful negative result and missing coverage

- This seed contains no verified M4R-712 ignition base-table to spark-advance to coil-event path.
- No injector driver/peripheral sink or coil dwell/spark event output has been identified from these seed relationships.
- No A2L GROUP hierarchy exists in the current export; FUNCTION_DEF_REF edges exist, but FUNCTION_LIST memberships are zero.
- A2L characteristic/axis links and function references do not establish that the function reads a calibration object at runtime.
- The 18 shared symbols are selected by the existing RD89-to-EL19A shape-candidate matrix; they are not a complete A2L domain census, nor are they independent M4R/EL19A semantic confirmations.

## 4. Next extraction required

1. Query the full M4R-746 and M4R-712 relational records for characteristics and MEASUREMENTS in ignition, injection, knock, torque/load, air charge, idle, cam/VVT and thermal domains.
2. Resolve every selected CHARACTERISTIC's AXIS_PTS_REF to a same-source axis and connect its axis input quantity to the exact same-source MEASUREMENT, retaining conversion and record-layout references.
3. Resolve FUNCTION_DEF_REF and FUNCTION_LIST separately. Do not infer FUNCTION_LIST edges where none are declared.
4. Identify which MEASUREMENTs represent peripheral/sensor acquisition, calculated internal quantities, commands, feedback or diagnostics. Use A2L descriptions/type/address/units and corroborating binary evidence; name fragments alone are insufficient.
5. Produce final source-scoped TSV/JSON graph outputs, preserving duplicate symbol/address declarations and correlated M4R-712/M4R-746 provenance.

## Evidence boundary

This graph seed is donor-side reference information. It may be consumed by WO90327 as non-tunable hypotheses with is_target_proof=false and semantic_equivalence_asserted=false. No M4R name, physical axis, scaling, unit, table or actuator meaning is authorized for EL19A production/tunable XML.
