# UpRev Nissan Tuning Guide Rev2 → EL19A V23 table match matrix V1

**Disposition:** RECORD_ONLY — comparative documentation review.  
**Target ROM:** `VERSA f501.bin`, EL19A, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB.  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**V23 XML:** `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`, inspected blob `9ecd26b5922fc40d4a67f16ec976a0c20e052813`.  
**Guide:** `UpRev-Nissan-Tuning-Guide-Rev2.pdf`, inspected blob `8278c10a041fd709acecfde5f5b9ec176545f0ae`; document revision shown in PDF: Rev 8, February 2022.  
**Repository baseline:** `main` at `77b5c12b9d5cca1d18d7d091a18dc9ac9a809aaa` before this report was added.  
**Change boundary:** no ROM, XML, A2L, XDF, LST, calibration value, or work-order lifecycle record was changed.

## 1. Purpose and method

This record maps visible table geometry, axis labels, descriptions, and stated behavior in the UpRev Nissan Tuning Guide Rev2 to existing EL19A V23 candidates. It is a pattern-and-function comparison, not an assertion that the guide describes the EL19A ECU or that UpRev table names transfer directly.

The guide's embedded tuning screenshots and explanatory text were reviewed together. The most useful examples are:

| Guide page (PDF page number) | Visible table/documentation signature |
|---|---|
| 10 | Fuel Compensation Main: 16×16; X = Volumetric Flow Ratio, Y = RPM; cells are percentages around 100 and modify calculated injector pulse width. Main versus Cold selection is coolant-temperature dependent. |
| 11 | Fuel Target example: approximately 8×10; X = BFS, Y = RPM; cells are AFR targets. A separate MAF curve is a one-dimensional sensor-voltage-to-airflow relationship. |
| 12 | Cranking Enrichment Initial Value: coolant-temperature indexed; guide says the value is the raw injector pulse width for the first cranking injection. Priming curves and multipliers are separate functions. |
| 13–14 | Ignition Timing Trim: load/BFS × RPM family; values trim internally calculated ignition timing. The guide explicitly warns there is no conversion from the table values to degrees BTDC. Knock Windows are binary 0/1 enable surfaces sharing ignition axes. |
| 15–16 | Throttle A: Flow Potential × RPM, output interpreted as estimated torque; paired with Estimated Torque Delivered. |
| 16–17 | Acc. Throttle Request: two 16-point examples, accelerator degree to commanded opening degree. Throttle Opening Area and Throttle Valve Opening Target are additional, separate ETC tables. |
| 17 | Throttle Opening Area: throttle-opening degree to duct-area conversion. Throttle Valve Opening Target works with the area map; the guide says the paired targets must match. Throttle Flow Potential for Fuel Comp X Trace (Low/High) describes a flow-indexed tracer for the fuel-compensation lookup. |
| 18 | Estimated Torque Delivered: BFS × RPM, output Newton-metres; guide states it is used by automatic-transmission applications for torque/line-pressure information. |

The screenshot dimensions are visual approximations where the guide does not print an explicit point count. EL19A dimensions, payloads, axes, and target behavior below come from the pinned V23 XML/ROM and the cited in-repository evidence. A family-level match is not automatically an exact table identity.

## 2. Overall match ranking

| Rank | EL19A object(s) | Best Rev2 correspondence | Assessment | Important qualification |
|---:|---|---|---|---|
| 1 | `0x0A552` | Fuel Compensation Main | **HIGH — family/function match** | Target-side TP correction is established, but its X query is not proven to be UpRev's Volumetric Flow Ratio/BFS. |
| 2 | `0x09B2E`, `0x09C2E`, `0x09DAE` | Ignition Timing Trim family | **HIGH — family match** | XDF labels support cold / warm-high-octane / warm-regular variants; target cell units and bit-7 handling remain raw/unresolved. |
| 3 | `0x0F712` ↔ `0x10F8A` (plus mirrors) | Throttle Opening Area ↔ Throttle Valve Opening / Q(TVO) conversion family | **STRONG — paired conversion family** | Target reciprocal lookup relationship and A2L donor names support the family; the guide's exact map axes/output conversions are not copied. |
| 4 | `0x10EEA` ↔ `0x1100A`; `0x10F2A` ↔ `0x1104A` (plus mirrors) | Throttle Flow Potential for Fuel Comp X Trace, Low/High | **STRONG — flow-potential family** | Exact target mirror payloads and SH7058 A2L corroboration; the exact UpRev tracer/lookup role is still an analogue, not a proven one-to-one identity. |
| 5 | `0x10FEA` | Cranking Enrichment Initial Value | **MODERATE — initial-value family analogue** | ECT-indexed 8-point UWORD TP-like initial quantity; UpRev describes raw injector pulse width, which is not established as the EL19A stored unit. |
| 6 | `0x10206`, `0x10226` (and selected/identical alternate placements) | Acc. Throttle Request curves | **MODERATE — upstream pedal-demand analogue** | Both are 16-point pedal-input curves, but EL19A output is internal pedal demand, not a proven throttle-opening-degree request. |
| 7 | `0x0C0D6` | Estimated Torque Delivered / Throttle A torque-model concept | **LOW–MODERATE — provisional torque analogue** | 16×16 UWORD surface and load/RPM axes are plausible, but EL19A semantic role and Nm scale remain unproven; orientation/domain differ from the guide. |
| 8 | `0x0F3D6`, `0x0F3DE` | Throttle Valve Opening Target / ETC limit concept | **LOW — related ETC function, not shape match** | Target is an 8-point RPM-indexed upper-limit schedule; guide's TVO Target is described by throttle-opening-degree axis and its relationship to the area map. |
| — | `0x0FEE0` | No direct Rev2 table match | **NO EXACT MATCH** | Target is a 64-entry UWORD lookup in ETC throttle-target conditioning/filtering; it is neither the guide's 1D MAF voltage curve nor its throttle-opening-degree area curve. |
| — | `0x0AB22` | No direct Rev2 match | **REJECTED AFR/fuel-target resemblance** | 8×8 RPM/load geometry looks superficially similar to Fuel Target, but target-side arithmetic converts every current cell to neutral 128 after hysteresis. |
| — | `0x0B012`, `0x0B112`, `0x0B212` | No direct Knock Windows match | **REJECTED** | EL19A values are multilevel UBYTE slice data, not the guide's binary 0/1 Knock Windows. |

## 3. Detailed match records

### 3.1 `0x0A552` — Fuel Compensation Main

**Target structure:** 16×16 UBYTE; X data/axis at `0x0E339` retained raw; Y RPM axis at `0x0E291` displayed at ×50 RPM. Cell values are 112–138; current V23 data scaling is `raw × 0.78125%`, giving 128 = 100%, 112 = 87.5%, and 138 = 107.8125%.

**Why it matches:** this is an exact 16×16 geometry/family resemblance to the guide's Fuel Compensation Main screenshot, and the XDF bridge entry `19BE2A.xdf 0xA2D1` is explicitly labelled “Fuel compensation - main” and maps to EL19A `0x0A552`. The XDF percent equation is equivalent to the V23 percent scaling.

**Target-side behavior:** the TP reconciliation report establishes that the curve at `0x10FEA` supplies an initial TP-like quantity and `0x0A552` supplies a multiplicative correction:
`N = floor(W × M / 512)`, then `FFFF8496 = min(4 × N, 0xFFFF)`. Raw 128 is the neutral multiplier. This is a fuel/TP correction surface, not a global MAF K scalar.

**Mismatch/caveat:** UpRev defines X as Volumetric Flow Ratio. EL19A's actual X query is `FFFF857A`, whose physical domain remains unresolved. Do not rename the target X axis to BFS, load, or volumetric flow ratio from the guide. Also, EL19A uses this correction in a TP-like calculation rather than proving the guide's exact MAF × K → BFS pipeline.

**Disposition:** highest-confidence cross-reference. Preserve current target symbol, raw X axis, and established percentage scaling; annotate UpRev correspondence as a family/function match.

### 3.2 `0x09B2E`, `0x09C2E`, `0x09DAE` — Ignition Timing Trim family

**Target structure:** three 16×16 UBYTE maps sharing target X = absolute-load axis `0x0E4AC` and Y = RPM axis `0x0E4BC` (×50 RPM). The XDF anchors map `0x9951 → 0x09B2E`, `0x9A51 → 0x09C2E`, and `0x9B51 → 0x09DAE`, with labels cold, warm/high-octane, and warm/regular respectively. Target mode selection supports the existence of variants, though exact map semantics remain provisional.

**Why it matches:** Rev2's ignition section describes a family of trim tables after internally calculated MBT and before knock-strength feedback. This fits the target ignition scheduling family far better than interpreting the maps as independent base spark tables.

**Mismatch/caveat:** Rev2 describes the X domain as BFS, whereas EL19A V23 uses an absolute-load presentation. The target code has not established a raw-byte-to-degree conversion. Rev2 Rev8 explicitly says there is no conversion of these values to degrees BTDC; use dyno/ECU behavior rather than a guessed scale. Older guide text calling these “burn rate” is superseded by Rev2's clarified timing-trim explanation.

**Disposition:** high family confidence; retain raw UBYTE and current unresolved bit-7 interpretation. Do not import degree units or XDF x-minus-64 scaling.

### 3.3 `0x0F712` ↔ `0x10F8A` — TVO/area reciprocal conversion pair

**Target structure:** both are 32-point UWORD_BE vectors. Main mirrors are `0x128FE` and `0x12D58` respectively. Existing SH7058 A2L comparison relates the pair to `mATGTVO` (opening-area vector) and `mTTGTVO` (target throttle opening Q/TVO). Target callers use the two vectors in reciprocal lookup roles.

**Why it matches:** Rev2 describes a Throttle Opening Area of Duct Area Calculation map indexed by throttle-opening degrees and a TVO target/flow relationship. The EL19A pair is the clearest existing structural candidate for that angle/area conversion boundary.

**Mismatch/caveat:** UpRev's displayed function is a table relationship and calibration workflow, not a direct proof of EL19A's UWORD units. The donor `COMP_0130` interpretation has an existing parser-versus-ASAM normalization disagreement; do not import a copied degrees-per-count scale.

**Disposition:** strong reciprocal conversion-family match; preserve raw UWORD data pending target conversion reconciliation.

### 3.4 `0x10EEA` ↔ `0x1100A` and `0x10F2A` ↔ `0x1104A` — Low-/high-flow QH0 families

**Target structure:** each pair is a 32-point UWORD_BE reciprocal data/axis family. Exact target mirror payloads are present (`0x10EEA == 0x12BDE`, `0x1100A == 0x12CBE`; high-flow equivalents `0x10F2A == 0x12B9E`, `0x1104A == 0x12C7E`). V6 and Juke SH7058 A2L declarations converge on the low-flow `mTTGADNV` / `mTTQH0ST` names and high-flow counterparts; target readers use the vectors reciprocally.

**Why it matches:** Rev2 explicitly names Low and High Throttle Flow Potential for Fuel Comp X Trace. That function is consistent with a pair of flow-potential conversion families, and the EL19A evidence is much stronger than dimensions alone because it has reciprocal use, exact mirror pairs, and donor A2L corroboration.

**Mismatch/caveat:** the guide's wording describes where an X-trace through the fuel compensation table is located; target-side work confirms reciprocal flow-potential data but has not yet proved an identical tracer implementation. Donor physical conversions remain consensus/provisional.

**Disposition:** strong flow-potential family correspondence; do not claim an exact UpRev map assignment or import donor scale.

### 3.5 `0x10FEA` — Cranking initial-value analogue

**Target structure:** 8×1 UWORD_BE monotonic-decreasing curve, values `26624, 25006, 23654, 22323, 20890, 19640, 18514, 17531`. Target consumer indexes it from AN27/ECT and identifies the output as an initial TP-like quantity in the fueling calculation. The M4R/CF48D donor A2L has a similarly shaped eight-point `mTTPINT` “TP initial value” definition, but its 1/2048 ms scale remains donor evidence only.

**Why it matches:** the guide's Cranking Enrichment Initial Value is also coolant-temperature indexed and describes an initial fueling quantity for the first crank injection.

**Mismatch/caveat:** UpRev calls its values raw injector pulse width. EL19A target evidence says TP / pulse-width-equivalent cylinder-air quantity, not final injector on-time. The guide's separate priming-decay curves and RPM multipliers have not been identified as direct matches in this candidate pool.

**Disposition:** moderate initial-fueling-family analogy. Keep EL19A raw UWORD; no ms conversion.

### 3.6 `0x10206` / `0x10226` — Pedal Progressivity curves versus Acc. Throttle Request

**Target structure:** two 16×1 UWORD_BE curves sharing the normalized APS input axis at `0x109B4` and query `FFFF9878`. Their output is an internal pedal-demand quantity. They are blended using a Q15 weight surface and gain/limit processing before the pedal-demand value at `FFFF1000`. Identical/alternate and mirror placements exist (including `0x10CC2`, `0x10CE2`, and the `0x12A4E` / `0x12A6E` mirrors).

**Why it matches:** Rev2's Acc. Throttle Request screenshots show two 16-point low-/high-speed accelerator-input curves, so the point count and upstream accelerator-input purpose are consistent.

**Mismatch/caveat:** EL19A's output is not shown to be a throttle-opening degree. The target value range is 0–840 internal demand, and the curves are part of a blended progressivity architecture. Their numeric values differ; the guide's two displayed examples look near-identical. The target selector polarity for alternate placements has an existing conflicting record and is not reconciled here.

**Disposition:** moderate upstream demand-shaping analogue; do not label as a direct TVO/degree command.

### 3.7 `0x0C0D6` — Estimated Torque Delivered / Throttle A analogue

**Target structure:** 16×16 UWORD_BE, with X and Y query axes at `0x0FBF0` and `0x0FB02`; current target XML retains raw data and provisional axis/torque interpretations. Payload values are 143–1600. The table's origin is marked EL13A-diff and the target semantic mapping is not established.

**Why it matches:** Rev2 has two torque-related tables: Throttle A (flow-potential × RPM) and Estimated Torque Delivered (BFS × RPM), with Nm output. A 16×16 UWORD surface with load/RPM-like axes is a plausible candidate family for a torque estimate.

**Mismatch/caveat:** Rev2's two examples have different X domains (flow potential or BFS), both use RPM, and its screenshots appear to have 16 columns by 17 RPM rows. EL19A's 16×16 axis interpretation is not yet proven equivalent to BFS or Flow Potential, and the provisional ×0.1 Nm conversion has no target-side proof. Rev2 says Estimated Torque Delivered is used by automatic-transmission applications; the target consumer/AT line-pressure path has not been established for this candidate.

**Disposition:** retain only as a provisional torque-model analogue. Do not promote to a confirmed Estimated Torque Delivered or Throttle A symbol.

### 3.8 `0x0F3D6` / `0x0F3DE` — TVO upper-limit schedules

**Target structure:** two separate 8-point UBYTE schedules with identical data and axis payloads. Target readers are distinct; interpolation is multiplied by 13 and clamped in the TVO ceiling calculation.

**Why it is related:** both target schedules influence a throttle-opening/TVO ceiling. This is within the same broader ETC/TVO subsystem as the UpRev TVO Target and Throttle Opening Area tables.

**Mismatch/caveat:** EL19A axes are RPM-indexed. Rev2's Throttle Valve Opening Target is described as indexed by throttle-opening degrees and working together with the area calculation map. Thus the target schedules are more specifically speed-dependent upper limits, not an exact copy of the UpRev TVO Target geometry.

**Disposition:** related ETC function only; do not map the guide's TVO Target label directly to these addresses.

### 3.9 `0x0FEE0` — no direct Rev2 match

**Target structure:** 64×1 UWORD_BE monotonically increasing lookup; target query `FFFF184C << 4`; result enters clamp and first-order ETC throttle-target conditioning/filtering and is compared with throttle-position feedback. Target geometry and sink do not fit a conventional MAF voltage curve.

**Rejected alternatives:** Rev2's MAF sensor curve is a one-dimensional voltage-to-airflow conversion, while EL19A `0x0FEE0` is a 64-point internal ETC target-conditioning lookup. Rev2's duct-area map is indexed by throttle-opening degrees and is not the same as the target's 64-entry fixed-grid helper.

**Disposition:** no exact UpRev table equivalent. Keep as target-identified ETC target-conditioning lookup.

### 3.10 `0x0AB22` — superficial Fuel Target resemblance rejected

**Target structure:** 8×8 UBYTE; RPM × load-like axes visually resemble the guide's 8×10 AFR target example. However, the pinned target arithmetic centres the cell on 128, multiplies by the constant 128 vector at `0x0EBB0`, and passes the result through 129/130 hysteresis. Every non-neutral payload cell asserts local state bit 7 and is then neutralized; `FFFF1302` is 128 for all current cells.

**Disposition:** not a target AFR setpoint, continuous fuel multiplier, or UpRev Fuel Target match. Keep V23 description `[P] RPM × Load Hysteretic Threshold Surface`; state identity remains unresolved.

### 3.11 Knock window comparison rejected

Rev2 Knock Windows are described as binary 0/1 enable values and share axes with ignition maps. The EL19A `0x0B012`, `0x0B112`, and `0x0B212` objects have multilevel numeric payloads and a separate knock-slice query role. Despite being 16×16 maps, their data behavior does not match the documented binary window function.

**Disposition:** do not relabel EL19A Knock Slice Maps as UpRev Knock Windows.

## 4. Other Rev2 features without a defensible match in this pass

| Rev2 table/function | Current result |
|---|---|
| Fuel Compensation Cold | The main compensation family at `0x0A552` is identified; a distinct EL19A Cold counterpart has not been established. Do not assume one of the three ignition maps is it. |
| AFR/Fuel Target table (BFS × RPM) | No target-side setpoint table matched. `0x0AB22` is specifically excluded by its target arithmetic. |
| MAF sensor voltage-to-airflow curve | No physical MAF transfer curve confirmed. `0x0FEE0` is not that curve. |
| MAF × K / BFS calculation and Load Point Scaler | Global airflow-to-load K and MAF transfer remain unlocated; no exact Rev2 match. |
| Cylinder Trim | No per-cylinder UBYTE/UWORD multiplier family confirmed in this pass. Do not conflate with the per-channel fuel/timer pipeline. |
| Cranking priming/decay curves and RPM multiplier | `0x10FEA` is a possible initial-fueling analogue, but companion decay and multiplier tables were not identified. |
| Injector minimum / injector latency | No exact candidate assigned from this pool. |
| Calculated Load versus RPM | No exact target curve identified. Keep separate from `0x0A552`'s correction multiplier and the unlocated MAF/K chain. |
| Cam Phasing | No direct EL19A table match claimed; this is a single-cam MR18DE context, so do not import unrelated V6/multi-cam donor structures. |

## 5. Confidence and naming rules

1. **High/family match** means several independent clues converge (shape, role, XDF/A2L naming, and/or target use). It does not authorize copying the guide's units or axis labels.
2. **Strong family candidate** means the pair/function relationship is supported, but a precise one-to-one UpRev screenshot or function identity remains unproven.
3. **Moderate/low analogy** means the broad subsystem or input/output purpose resembles the guide, but key target semantics or axes do not match.
4. **No match / rejected** means a key target-side behavior contradicts the UpRev description, or the geometry/value coding is materially different.
5. Keep raw storage scales unless EL19A target code proves the conversion. Specifically: no ignition degrees from the guide; no AFR conversion for `0x0AB22`; no donor pulse-width milliseconds for `0x10FEA`; no UpRev BFS/Volumetric Flow labels for unresolved target X queries; no donated TVO degrees for the raw UWORD vectors.
6. The guide is a comparison aid, not a definition file for FID `8CMCKRN5`. Parameter availability and layout differ by ECU/ROM/application.

## 6. Source records

### External reference
- UpRev, *Nissan Tuning Guide Rev2*, Rev 8 (February 2022): https://www.uprev.com/wp-content/uploads/2023/05/UpRev-Nissan-Tuning-Guide-Rev2.pdf
  - PDF pages 10–11: fuel compensation, target AFR and MAF curve.
  - PDF page 12: cranking/priming and injector functions.
  - PDF pages 13–14: ignition timing trim, knock windows and cam phasing.
  - PDF pages 15–18: throttle, flow potential, throttle-area conversion and estimated torque.

### EL19A repository evidence
- `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml` — V23 table addresses, current names, geometry, axes and descriptions.
- `EVIDENCE/EL19A_THROTTLE_TABLE_PATTERN_MATCH_REGISTER_2026-12-22.md` — pedal, flow-potential, TVO conversion, TVO ceiling and ETC target-conditioning family register.
- `EVIDENCE/EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.md` — target-side pedal/ETC architecture, main/mirror pairs and consumers.
- `EVIDENCE/EL19A_TP_INITIAL_VALUE_FUEL_CORRECTION_RECONCILIATION_2026-12-23.md` — `0x10FEA` initial TP-like curve and `0x0A552` multiplicative correction mechanics.
- `EVIDENCE/EL19A_0AB22_MODE_FLAG_ARITHMETIC_ADJUDICATION_V2.md` — target arithmetic contradicting direct AFR/fuel-target semantics for `0x0AB22`.
- `EVIDENCE/EL19A_V23_M4R_XDF_CELL_CROSSWALK_V1.md` and `out/19be2a_bridge/xdf_el19a_crosswalk.json` — XDF bridge anchors (including the `0xA2D1 → 0x0A552` fuel-compensation anchor).

## 7. Final disposition

**Record-only match matrix complete.** This report does not change V23 definitions. The best confirmed correspondence remains `0x0A552` ↔ Fuel Compensation Main; the three ignition maps remain the ignition-trim family; the two reciprocal ETC vector families correspond strongly to the guide's throttle-area/flow-potential concepts. The pedal-progressivity, initial TP, torque and TVO upper-limit items remain explicitly graded analogues, not exact imported definitions. The target-side rejection of an AFR interpretation for `0x0AB22` is retained.

No XML or calibration values were changed. No new work order was created and no existing work-order state was changed.
