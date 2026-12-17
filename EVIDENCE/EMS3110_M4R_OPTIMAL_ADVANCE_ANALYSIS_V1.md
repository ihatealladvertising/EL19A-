# EMS3110 / M4R Optimal Ignition Advance Map Architecture V1

**Date:** 2026-12-16  
**Work order:** WO90329 (CLOSED — BOUNDED COMPLETE, 2026-12-17)  
**Evidence class:** DIRECT_A2L_DECLARATION  
**Scope:** Two M4R EMS3110 A2Ls. No executable consumer/writer path claimed.

## 1. Key result

The M4R normal-running ignition reference is not represented solely by the bench-mode table inside `CbIgnSpt_Igfinxx`. Both M4R A2Ls also define a distinct `CbIgnOpt_Optigxx` function with three 20×16 optimal-advance maps indexed by engine speed and engine air load, one for each VVT reference strategy (minimum angle, maximum angle, and warm-engine valve timing). A separate flex-fuel optimal-advance correction map is also defined.

This is the strongest A2L-based candidate for the normal-running spark advance reference, but the function-to-function runtime hand-off into nominal/applied ignition timing remains unproven until code tracing.

## 2. Source identities and maps

M4R-712 A2L SHA-256: `46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c`  
M4R-746 A2L SHA-256: `bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d`

| Application | Symbol | Address | Type | Declared purpose | Axes |
|---|---|---:|---|---|---|
| M4R-712 | `Cmp_eal_n_vvtc_off_otl_iga` | `0xA002264C` | MAP | Optimal advance, VVT minimum reference angle | `Ctb_n` × `Ctb_eal` |
| M4R-712 | `Cmp_eal_n_vvtc_on_otl_iga` | `0xA002278C` | MAP | Optimal advance, VVT maximum reference angle | `Ctb_n` × `Ctb_eal` |
| M4R-712 | `Cmp_eal_n_vvtc_otl_iga` | `0xA00228CC` | MAP | Optimal advance, warm-engine valve timing | `Ctb_n` × `Ctb_eal` |
| M4R-712 | `Cmp_eal_n_vvtc_otl_iga_alco` | `0xA002E44C` | MAP | Flex-fuel optimal-advance correction | `Ctb_n` × `Ctb_eal` |
| M4R-746 | `Cmp_eal_n_vvtc_off_otl_iga` | `0xA0027504` | MAP | Optimal advance, VVT minimum reference angle | `Ctb_n` × `Ctb_eal` |
| M4R-746 | `Cmp_eal_n_vvtc_on_otl_iga` | `0xA0027644` | MAP | Optimal advance, VVT maximum reference angle | `Ctb_n` × `Ctb_eal` |
| M4R-746 | `Cmp_eal_n_vvtc_otl_iga` | `0xA0027784` | MAP | Optimal advance, warm-engine valve timing | `Ctb_n` × `Ctb_eal` |
| M4R-746 | `Cmp_eal_n_vvtc_otl_iga_alco` | `0xA00273C4` | MAP | Flex-fuel optimal-advance correction | `Ctb_n` × `Ctb_eal` |

Both A2Ls declare 20 RPM breakpoints and 16 engine-air-load breakpoints for these maps. The characteristic record layout is `_REC_A1MAP_20_u1_u2_u2`. The A2L conversion methods differ by software revision (`_CNV_A_R_IGRE_LINEA_48_CM` in M4R-712 vs `_CNV_A_R_IGRE_LINEA_47_CM` in M4R-746, and respective fuel-correction conversions); keep the conversions source-specific.

## 3. A2L-declared outputs of CbIgnOpt_Optigxx

Both A2Ls declare the same six measurement outputs:

| Signal | Meaning | M4R-712 RAM | M4R-746 RAM |
|---|---|---:|---:|
| `Vsx_otl_iga_vld` | Optimal advance validity status | `0xD0004C21` | `0xD0006695` |
| `Vxx_otl_iga` | Optimal advance | `0xD0004C22` | `0xD0006696` |
| `Vxx_raw_otl_iga` | Optimal advance vs engine speed, air load and VVT intake angle | `0xD0004C23` | `0xD0006697` |
| `Vxx_vvtc_off_otl_iga` | Reference optimal advance at VVT minimum angle | `0xD0004C24` | `0xD0006698` |
| `Vxx_vvtc_on_otl_iga` | Reference optimal advance at VVT maximum angle | `0xD0004C25` | `0xD0006699` |
| `Vxx_vvtc_otl_iga` | Optimal advance for warm-engine valve timing | `0xD0004C26` | `0xD000669A` |

The naming and output set indicate a likely VVT-position-dependent selection/interpolation among the reference maps. This is a functional interpretation of the A2L declarations; the actual blend formula, validity gate, VVT input address and runtime execution order remain unresolved.

The flex-fuel variant adds:
- `Vxx_vvtc_otl_iga_alco` @ M4R-712 `0xD0004A72`;
- `Vxx_vvtc_otl_iga_alco` @ M4R-746 `0xD0006694`.

These are described as flex-fuel optimal-advance corrections, not a fourth ordinary VVT reference map.

## 4. Distinct ignition stages and outputs

`CbIgnSpt_Igfinxx` separately declares:
- `Vxx_nom_iga` — M4R-746 says "applied ignition advance before knock correction";
- `Vxx_iga_appl` — applied advance after knock correction;
- `Vxx_iga_pred` — applied advance after knock correction for next TDC in M4R-746.

Addresses:
| Signal | M4R-712 | M4R-746 |
|---|---:|---:|
| `Vxx_nom_iga` | `0xD0004F95` | `0xD00066A9` |
| `Vxx_iga_appl` | `0xD0004F93` | `0xD00066A4` |
| `Vxx_iga_pred` | `0xD0004F94` | `0xD00066A5` |

The separation between optimal advance (`Vxx_otl_iga`) and nominal/applied timing is directly documented by the separate A2L function groups and measurement labels. Do not infer that `Vxx_otl_iga` is copied directly into `Vxx_nom_iga`; prove this with executable readers/writers.

## 5. Keep the torque-model parabola separate

Both A2Ls declare `Cmp_iga_efv_degr_a` under `TqMdlSsp_Igefyxx`:
- M4R-712: `0xA00257FC`;
- M4R-746: `0xA00363AC`;
- description: coefficient a of an advance parabola vs engine speed and engine air load;
- outputs include `Vxx_iga_efv_degr_a`, `Vxx_max_iga_efy`, `Vxx_min_iga_efy`, `Vxx_stat_min_iga_efy`.

This may be a torque/efficiency or advance-envelope model and is not yet proven to supply the optimal advance maps or final spark angle. Keep a separate branch until its inputs/outputs and code consumer are established.

## 6. Critical exclusions

- `Cmp_n_map_cart_iga_bch` at M4R-712 `0xA0023120` and M4R-746 `0xA0027918` is explicitly a **bench-mode-only** RPM/manifold-pressure ignition map. It is not the normal-running optimal-advance family.
- Starting maps `Cmp_n_tco_sta_iga` and flex-fuel starting maps belong to start-specific subfunctions; do not confuse them with the normal-running optimal-advance family.
- Knock, slow-combustion, minimum/maximum timing and dwell calibrations are separate correction/limit/preparation domains. Their arbitration order remains to be traced.
- These A2L declarations do not identify the final ignition coil driver, timer compare register, or physical spark event.

## 7. EL19A comparison hypothesis

The optimal-advance family provides a better donor-side signature for EL19A candidate ignition objects than the bench map:
- RPM × air-load maps, 20×16 in these M4R versions;
- three distinct VVT-reference timing surfaces;
- an explicit optimal-advance output observable and validity state;
- separate nominal, knock-corrected applied and next-TDC advance observables;
- independent timing correction and torque-efficiency model branches.

Compare these structural and signal relationships with EL19A ignition candidates `0x09B2E`, `0x09C2E`, `0x09DAE` and associated readers/writers. Similar table shape or units alone do not establish equivalence. Every M4R-derived candidate remains `is_target_proof=false` and `semantic_equivalence_asserted=false`.

## 8. Next proof points

1. Extract exact axis vectors, values and record layout for all eight maps from each matching calibration image.
2. Identify actual VVT intake-angle measurement, validity gate and blending/selection function.
3. Trace `Vxx_vvtc_off_otl_iga`, `Vxx_vvtc_on_otl_iga`, `Vxx_vvtc_otl_iga` → `Vxx_otl_iga` → `Vxx_nom_iga` → `Vxx_iga_appl` / next-TDC observable.
4. Trace minimum/maximum/knock/slow-combustion corrections and determine where the nominal advance is clipped or arbitrated.
5. Trace dwell preparation separately to coil/timer output.
6. Compare the confirmed signal/dataflow fingerprints with target EL19A ignition candidate addresses, maintaining strict donor/target proof separation.


## 9. Final evidence dispositions — 2026-12-17

| Required item | Disposition | Basis |
|---|---|---|
| Eight map contents and exact payload bytes | POSITIVE | Source-local raw extract in `EMS3110_M4R_OPTIMAL_ADVANCE_RAW_EXTRACT_V1.tsv`; 20x16 UBYTE maps; source-scoped conversions. |
| Axis vectors, dimensions and conversion methods | POSITIVE | 20-point RPM axis and 16-point EAL axis for both variants; variant-specific EAL vectors and conversions retained. |
| VVT selection/interpolation logic | UNRESOLVED | A2L declares three reference outputs and VVT-dependent optimal advance, but no input measurement or blend formula. Ghidra TC176x toolchain is validated (WO90328), but no executable reader/selector path is proven. |
| Timing-limit / knock / slow-combustion / flex arbitration | UNRESOLVED | A2L declarations separate these branches; no runtime arbitration order is traced. |
| `Vxx_otl_iga -> Vxx_nom_iga -> Vxx_iga_appl/Vxx_iga_pred` hand-off | UNRESOLVED | Separate A2L output groups and RAM observables exist; no executable writer/reader chain is proven. |
| Torque-model coefficient `Cmp_iga_efv_degr_a` role | UNRESOLVED | Separate A2L function and outputs; no code consumer is proven. |
| EL19A candidate crosswalk `0x09B2E`, `0x09C2E`, `0x09DAE` | UNRESOLVED / DONOR-ONLY | Structural signal hypotheses only; no target proof and no production XML change. |

### Bounded executable-reference check

A raw little-endian scan of the 785,408-byte outside-CAL code candidate (`region_01_A0040000_A00FFC00_OUTSIDE_A2L_CAL_UNCLASSIFIED.bin`, SHA-256 `245b5da448ca3310368636cf57b1f179253986fb80fc38d53ecc820cb7b147f4`) found zero occurrences of the eight absolute map addresses and zero occurrences of their `0xA0020000`-relative 32-bit offsets. One literal `0xA0020000` base pointer was found at `0xA004B429`.

This is a direct-byte negative only. It does not exclude computed addresses, partial-address arithmetic, pointer tables or analysis of a different code region. The map reader and spark hand-off remain unresolved.

WO90329 closes as BOUNDED COMPLETE with the above positive and unresolved dispositions. No ROM, A2L, XML, calibration or ECU write was made.
