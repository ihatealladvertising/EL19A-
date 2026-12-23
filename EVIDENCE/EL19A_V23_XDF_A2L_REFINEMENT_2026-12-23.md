# EL19A curated V23 XDF and A2L refinement — 2026-12-23

## Scope and result

This is an additive, deliberately permissive label pass against the existing curated V23 XML, the donor XDF `19BE2A.xdf`, the V6 SH7058 A2L `EVIDENCE/64811000p2_m.a2l`, the in-repository A2L candidate crosswalk `v19_a2l_compu_candidates.tsv`, and the target-side trace records cited below.

- Target: Nissan Versa f501 / FID `8CMCKRN5`, SH7058, 1 MiB.
- Base: `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`, prior blob `4041e8c2b6acc48a1ee082d330aef67f9ee1ddad`.
- Initial XDF/A2L label pass: 428 roots before and after. The subsequent RomRaider screenshot pass adds three justified radiator-fan candidates; current branch total is 431 roots (109 Main / 322 Other).
- Generic root-name count under the simple `2D IMPL` / `2D AXIS` / `RAW` naming rule: 184 in the initial base, 180 after the XDF/A2L label pass; the three screenshot-added roots are named candidates and do not increase that generic count.
- The first XDF/A2L pass changed labels and evidence descriptions. The later screenshot pass additionally added three provisional fan objects, one static ordinal axis, two TVO screenshot-display scales, and withdrew two unsupported QDSPT percent scales. No ROM bytes or existing target storage extents were changed.
- Donor physical units/scalings are not transferred without target support. Exact RomRaider screenshot display matches are labelled as display-only; unresolved cells and axes remain raw.

## XDF-derived refinements

| EL19A target | XDF donor | Decision |
|---|---|---|
| `0x09B2E` | `0x9951`, “Ignition timing trim - cold engine” [~] | Rename to cold-engine ignition-trim candidate. Keep raw cells; bit7 and x-minus-64 unresolved. |
| `0x09C2E` | `0x9A51`, “Ignition timing trim - warm, high octane” [~] | Rename to warm/high-octane trim candidate. Keep raw cells; bit7 and x-minus-64 unresolved. |
| `0x09DAE` | `0x9B51`, “Ignition timing trim - warm, regular fuel” [~] | Rename to warm/regular-fuel trim candidate. Keep raw cells; bit7 and x-minus-64 unresolved. |
| `0x0A552` | `0xA2D1`, “Fuel compensation - main” [OK] | Promote the XDF synonym in the title. XDF `X/128*100` exactly equals the existing target `x*0.78125%` definition. |
| `0x0B012` | `0xB191`, “Misfire detection threshold (A)” [?] | Keep target-side Knock Slice Map 1 as primary; record XDF misfire label as unresolved alternative. |
| `0x0B112` | `0xB291`, “Misfire detection threshold (B)” [?] | Keep target-side Knock Slice Map 2 as primary; record XDF misfire label as unresolved alternative. |
| `0x0B212` | `0xB391`, “Misfire detection threshold (D)” [?] | Keep target-side Knock Slice Map 3 as primary; record XDF misfire label as unresolved alternative. |

XDF block relationships are structural offsets, not literal target-address parity. The XDF is a VQ40DE donor; its [~] and [?] tags remain confidence warnings, not target proof.

## A2L labels added or refined

| EL19A target | Donor symbol / role | Target-side fit and disposition |
|---|---|---|
| `0x0E434` | `mTA5TP`, intermediate coolant-temperature retard basic-value table | Structural-consensus lead; target U16 query `FFFF8494` and destination `FFFF105E`. Input domain unresolved; candidate label only. |
| `0x0E590` | `mTCRADV`, CRADV curve | 8-point UBYTE and target AN27 ECT query `FFFF84B8`; target Celsius axis matches donor -40..100 C domain. Symbol lead good; acronym expansion and Z scale unresolved. |
| `0x0E7E0` | `mTFPON`, fuel-rise waiting-time table | Payload/helper match; target query includes ECT and writes `FFFF1E71`. Donor ms scale not transferred. |
| `0x0E9BC` | `mTINWFT`, TWF initial-value table | Payload/helper match; target IAT query supports existing wall-wetting-initial-factor label. Target output remains raw/dead in the recorded path. |
| `0x0E9C4` | `mTISCPAMB`, idle-speed-control ambient-pressure compensation | Payload/helper plus structural-consensus lead. Target input pair is not physically resolved; donor percent scaling not transferred. |
| `0x0E9EC` | `mTISCTA`, idle-speed-control intake-air-temperature compensation | Payload/helper plus structural-consensus lead. Same target RAM pair currently appears as for `0x0E9C4`; keep the two assignments provisional. |
| `0x0EA90` | `mTKHTTW1`, high-coolant-temperature fuel enrichment | Payload/helper match and target ECT query; raw Z retained. |
| `0x0EE96` | `mTPAMBHK`, WOT filling-efficiency atmospheric-pressure compensation | Payload/helper match; target `FFFF85A9` producer/domain unresolved. Candidate label only. |
| `0x0EEDE` | V6 `mTPDNSLIM` versus Juke `mTVTCKTN` | **No winner.** WO90223 target query/consumer boundary remains unresolved and donor labels conflict; table retitled as raw VTC-context lookup, with both leads recorded. No physical units. |
| `0x0EF9C` | `mTQATHM`, “A table for TOQATH” | Structural-single only; target query is stack-local with no recovered source. Symbol candidate only. |
| `0x0F0DE` | `mTSQASL`, SQASL characteristic | Payload/helper match; target query `FFFF84B7` domain unresolved. No donor conversion. |
| `0x0F256` | `mTTHVSR`, “A table for THVSPR” | Payload/helper plus structural-single match; target axis resolves to VSS 0–120 km/h, giving a good domain fit. Donor percent scaling not transferred. |
| `0x0F2A6` | `mTTMHOS`, element/lead initial-temperature compensation | Payload/helper match; target query/return RAMs align with element/heater control state. Raw result scaling retained. |
| `0x0F39E` | `mTTVBHOS`, voltage-compensation value table | Payload/helper match; target voltage-source detail remains unproven. The “battery voltage” expansion is not promoted. |
| `0x0F426` | `mTTXNEL`, fuel-cut prohibition speed table | Payload/helper match; target AN27 ECT query and target Celsius axis align. Donor RPM/count factor 12.5 is not transferred. |
| `0x102FC` | `mTCALABF`, A/F conversion table | Low-confidence structural-single UWORD/16-point lead. `mMABFSFT` is eliminated because donor is an 8x8 MAP, not this 16-point curve. Target domain still unresolved. |
| `0x1064C` | `mTFNCRADV`, start-up ignition-timing rotation compensation | Structural-single UWORD/16-point lead. Target inputs `FFFF84B8` and `FFFF84F8` are not yet reconciled with the donor RPM axis; raw candidate only. |
| `0x10954` | `mTMAXPTQ`, maximum engine-output torque curve | Payload/helper plus structural-consensus match; target reader `sub_22F80` and raw axis `0x0F912` recorded. Donor Nm conversion not target-proven. |

### Existing SH7058 consensus families reaffirmed

- Low-flow QH0: `0x10EEA` `mTTGADNV` ↔ `0x1100A` `mTTQH0ST`.
- High-flow QH0: `0x10F2A` `mTTGADNVH` ↔ `0x1104A` `mTTQH0STH`.
- TVO conversion: `0x0F712` `mATGTVO` ↔ `0x10F8A` `mTTGTVO`.
- V6 and Juke SH7058 A2Ls independently support the QH0 pair declarations. Existing target caller paths and exact mirror payloads support the pair identities. Donor conversions remain consensus/provisional.
- The TVO pair is supported by donor A2L linkage plus target reciprocal calls and exact mirror payloads; target physical units are not closed.

## Explicit eliminations and non-promotions

1. `0x10266` and byte-identical `0x10D42`: do not label as `mTAISMX`, `mTBASTFS`, `mTAISNH`, or `mTSTSTFS`. WO90192 target query is `min(FFFF1000 * 0x51, 0xFFFF)`, which does not match the donor temperature/throttle axes.
2. `0x0F536`: do not label as donor `mTKCVSP`. WO90185 has a conditional `0x0F52E/0x0F536` base selection, a scaled `FFFF2150+0xA90` query and no identified consumer; the donor VSS coefficient contract is not established.
3. `0x0EEDE`: neither `mTPDNSLIM` nor `mTVTCKTN` is accepted as target identity. Keep both as competing hypotheses and preserve raw.
4. Knock Slice Maps 1–3: the XDF misfire-threshold labels are retained as alternatives, not promoted over the target-side knock-slice evidence.
5. MAF transfer function and global K multiplier: not solved by this XDF/A2L pass; do not infer either from `0x0FEE0`, the XDF donors, or these compensation curves.

## QDSPT donor-label correction — 0x0924E

The previous V23 title `mDDPAPO — QDSPT Enable Factor` incorrectly attached a donor A2L symbol to this target address. WO65817's target-side trace identifies `0x0924E` as a UWORD binary enable factor read in `sub_403D8`: zero disables the QDSPT factor and `0x00FF` enables it; the value is applied to the QDSPT table result. The donor `mDDPAPO` is a separate UWORD scalar at donor address `0x90EA`; its EL19A target address remains unknown, and the donor crosswalk candidates `0x9258` / `0x9290` are disputed. The XML now uses the target-supported title `QDSPT Enable Factor (0x0924E)` and explicitly rejects the donor-symbol assignment.

This correction does **not** identify the screenshot's single `Throttle Reduction Rate = 52.34%` item. That screenshot item remains unresolved; `mDDPAPO` remains donor-only.

## Sources used

- `19BE2A.xdf` and `EVIDENCE/EL19A_V23_XDF_BRIDGE_EVIDENCE_V1.md` (pinned XDF block crosswalk and confidence flags).
- `EVIDENCE/64811000p2_m.a2l` (V6 SH7058 donor declarations and FUNCTION_LIST context).
- `v19_a2l_compu_candidates.tsv` (donor-symbol, geometry, query/destination and match-basis crosswalk).
- `EVIDENCE/A2L_FUNCTION_ANCHORS/a2l_function_anchors_v1_2_reconciliation.md` (donor-side FUNCTION_LIST associations are not EL19A semantic proof).
- `EVIDENCE/EL19A_WO90192_TRACE_V1.md`, `EVIDENCE/EL19A_WO90185_TRACE_V1.md`, `EVIDENCE/EL19A_WO90223_VTC_MAF_CVT_REVIEW_V1.md`, `EVIDENCE/EL19A_WO90228_RESIDUAL_TRACE_V2.md`, `CONTROL/WO70009.md`, `CONTROL/WO90220.md`, and `EVIDENCE/EL19A_V8_THROTTLE_FLOW_POTENTIAL_PROMOTION_V1.md`.

No work order was created, closed, or altered by this refinement.


## Definitive RomRaider tree screenshots — EL19A tree reconciliation (2026-12-23)

### Source identity and what is visibly present

Reviewed both native screenshots in the Library and their repository copies:
- `EVIDENCE/EL19A.PNG`: RomRaider v1.0.0, window title identifies `VERSA_EL19A_8CMCKRN5_SH705822N_Stock.bin`; tree subtitle shows `EL19A, 08 Nissan Versa/Sentra C11X, MT`.
- `EVIDENCE/Rev Hang.PNG`: same ECU definition/window, with `Electronic Throttle Control → Dashpot (Rev Hang) → Throttle Control Decel` expanded.

The visible tree includes named entries under Cooling (radiator fan coolant hysteresis, radiator fan high coolant, radiator fan switching), Electronic Throttle Control (Dashpot/Rev Hang and Limiters/Degree Based), Fuel (Fuel Compensation, Fuel Injector Latency Adder, Fuel Target, Individual Cylinder Fuel Trims, Injector Latency at 14V, K-Value, Load Base Fuel Schedule, Minimum Injector Pulse Width), Ignition Timing (Knock Control/Main), Misfire Detection, Starting, Torque Management, Transmission (Final Drive and five-speed/reverse gear-ratio tables), and Variable Cam Timing.

### Screenshot-to-V23 disposition

| Screenshot item | V23 correspondence | Current conclusion |
|---|---|---|
| Rev Hang Airflow | `0x0E678`, member A of the 16-point UBYTE QDSPT pair | Strong screenshot/display match: raw cells ×2 produce every displayed L/min value. Implicit helper grid `0,16,...,240` displayed ×25 produces the screenshot's 0–6000 RPM grid in 400-RPM steps. Which screenshot title belongs to this ROM address is not established. |
| Rev Hang Airflow Alt | `0x0E688`, member B of the same pair | Same full display-value and geometry match. Target arrays at E678/E688 are byte-identical but separately selected by code. Primary/Alt order and V6 Drive/Neutral branch mapping remain unproven. XML retains raw target query behavior and explicitly provisional family labels. |
| Coolant Temp Min for Rev Hang = `-40 °C` | `0x08550` / `mDSHCUT` candidate | Scalar alignment v2 maps V6 `mDSHCUT` to target `0x08550` (Tier A); target byte is `0x0A`, and the current V23 `x-50` scaling displays -40°C exactly as the screenshot. Caveat: V6 `COMP_0035` is described as `X-50`, but its A2L coefficients and generated scalar fragment materialize the offset as `+50`; therefore donor conversion is not accepted as scale proof. Keep the target scaling screenshot-fit/provisional until the original EL19A definition or target calculation resolves the sign. Target reader / gate writer remain open; donor address `0x84C4` is not imported. |
| Throttle Reduction Rate = `52.34 %` | No confirmed V23 address | Still unresolved. The screenshot shows one scalar. Do not assign the paired target bytes `0x0848A/0x0848B`; their donor D/N leads are separate hypotheses and their previous percent display conversion was withdrawn in this pass. `mDDPAPO` also remains donor-only. |
| TVO Upper Limit Table | `0x0F3D6` with axis `0x0F3C6` | Exact RomRaider display fingerprint: raw cells ×0.3575 yield the displayed degrees, and axis cells ×25 yield the displayed RPM values. XML now uses explicitly named `TVO_Degrees_x0p3575_RR` scaling to reproduce the tree display. This is a UI/display conversion; target runtime instead multiplies the interpolant by 13 and applies clamps / downstream comparison. |
| TVO Upper Limit Table 2 | `0x0F3DE` with axis `0x0F3CE` | Same exact display fingerprint; arrays are byte-identical to the first table/axis but have separate readers and downstream paths. XML uses the same display-only conversion and does not assign an operating-mode meaning to “Table 2”. |
| Fuel Compensation | `0x0A552` | Already supported by the XDF [OK] “Fuel compensation - main” donor entry and exact target scale equivalence. The screenshot folder/item name provides independent tree-level context. |
| Fuel Cut | `0x0868D/0x0868E` | Already represented as `mEXNFC/mEXNRC` cut-in and resume thresholds. Screenshot shows the Decel Fuel Cut category; it does not add new address/scale evidence. |
| Ignition Timing → Knock Control / Main | Existing V23 ignition and knock groups | Tree hierarchy is consistent with the existing category split. It does not settle the XDF's separate “Misfire detection threshold” alternative for `0x0B012/0x0B112/0x0B212`; keep that conflict open. |
| Radiator Fan Switching Table; Radiator Fan High Coolant (Celsius); Radiator Fan Coolant Temperature Hysteresis | `0x08BD2–0x08BE9`, `0x08BEA`, `0x08BEB` | Scalar alignment v2 maps the contiguous 24-byte switching family to `mRFTW1–mRFTW24` (all Tier A, `KF7-377.1A[19]`); `0x08BEA` maps to `mRFTWHI`; `0x08BEB` maps to `mRFTWHYS`. Added a 24-byte raw group plus two raw scalars as provisional entries. Do not import the donor Celsius conversion; COMP_0035 sign presentation conflicts across the A2L description and generated fragment. Target reader/consumer closure remains outstanding. |
| Fuel Injector Latency Adder; Injector Latency at 14V; Minimum Injector Pulse Width | No confirmed EL19A assignment | WO64902's voltage-query candidates `0x0FB32/0x10A74` and `0x0FC40/0x110DA` are not accepted as latency: WO90227 resolves active query `FFFF84BE` to AN27/NTC-derived input, not battery voltage. `0x08446` / `FFFF1E81` has a donor-taxonomy hint only, with target physical meaning unproven. Minimum pulse width and injector dead-time remain not located; the known injector timer sink does not establish any of these calibration names. Keep each screenshot item separate and unassigned. |
| Fuel Target; Individual Cylinder Fuel Trims; K-Value; Load Base Fuel Schedule | No confirmed V23 name/address assignments from screenshots | These are priority vocabulary/search leads. Current evidence explicitly does not establish global K or direct MAF transfer. `0x08438` is PID-10 reporting scale, `0x0FEE0` is ETC conditioning, `0x0A552` is a fuel correction surface, and `0x883A` is a VSS-conditioned correction-blend weight—not a proven K item. |
| Transmission → Final Drive / Gear Ratio tables | No new address mapping from screenshots | Keep as named tunable candidates only; five-speed/reverse labels are consistent with the manual-transmission tree but no table address is assigned here. |
| Variable Cam Timing | No new target assignment | The folder name alone is not target proof. EL19A is single-intake-cam; existing VTC-context candidates remain provisional and donor dual-cam schedules are not transferred. |

### XML changes made for this screenshot pass

- Renamed `0x0E678` and `0x0E688` to the two Rev Hang Airflow pair candidates, retaining unresolved primary/Alt and Drive/Neutral ordering.
- Renamed `0x08550` to the provisional Coolant Temp Min for Rev Hang / mDSHCUT candidate.
- Renamed `0x0F3D6` and `0x0F3DE` to the screenshot's TVO Upper Limit Table and Table 2 labels and added the named display scaling `TVO_Degrees_x0p3575_RR`. Axes remain x25 and target algorithm caveats remain in descriptions.
- Demoted `0x0848A` and `0x0848B` from percent display to Raw_UBYTE and relabeled them as paired QDSPT reduction-rate donor candidates, not the single screenshot scalar.
- The screenshot-only tree names for unaligned remaining fuel items, transmission gear ratios, and Variable Cam Timing remain search vocabulary; no address was guessed for those items.

### Validation boundary

- The updated XML now has 431 parent calibration objects (109 Main / 322 Other), 877 table nodes, 877 scaling nodes, and 437 axis nodes.
- XML table tag stack is balanced; no XML tag errors were detected.
- The screenshot pass modified ten root objects: `0x0E678`, `0x0E688`, `0x08550`, `0x0F3D6`, `0x0F3DE`, `0x0848A`, `0x0848B`, and new entries `0x08BD2`, `0x08BEA`, `0x08BEB`. Existing axes remain unchanged; one synthetic ordinal axis was added for the 24-byte radiator-fan group. All target storage extents are retained.
- No ROM, LST, A2L, workbook, or work-order lifecycle status was changed.


Additional cross-check sources for the screenshot follow-up:
- `EVIDENCE/EL19A_scalar_alignment_v2.tsv` and `EVIDENCE/EL19A_scalars_A2L_aligned_v2_fragment.xml`: A2L-to-EL19A address/value alignments for mRFTW1–24, mRFTWHI, mRFTWHYS, and mDSHCUT.
- `CONTROL/WO64902.md` and `CONTROL/WO90227.md`: injector-latency-family candidates and the later correction that the FFFF84BE lookup's active query source is AN27/NTC, not a proven 14-V axis.
- `CONTROL/WO65297.md`: bounded no-match for global K, injector dead time/latency, target AFR and individual cylinder trims.
