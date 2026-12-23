# EL19A curated V23 XDF and A2L refinement — 2026-12-23

## Scope and result

This is an additive, deliberately permissive label pass against the existing curated V23 XML, the donor XDF `19BE2A.xdf`, the V6 SH7058 A2L `EVIDENCE/64811000p2_m.a2l`, the in-repository A2L candidate crosswalk `v19_a2l_compu_candidates.tsv`, and the target-side trace records cited below.

- Target: Nissan Versa f501 / FID `8CMCKRN5`, SH7058, 1 MiB.
- Base: `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`, prior blob `4041e8c2b6acc48a1ee082d330aef67f9ee1ddad`.
- Root objects: 428 before and 428 after (unchanged).
- Generic root-name count under the simple `2D IMPL` / `2D AXIS` / `RAW` naming rule: 184 before, 180 after.
- This pass changes labels and evidence descriptions only. No ROM bytes, table geometry, table dimensions, axes, storage types, or scaling definitions are changed.
- Donor units/scalings are not transferred unless the target-specific evidence already proves them. All uncertain cells/axes remain raw.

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

## Sources used

- `19BE2A.xdf` and `EVIDENCE/EL19A_V23_XDF_BRIDGE_EVIDENCE_V1.md` (pinned XDF block crosswalk and confidence flags).
- `EVIDENCE/64811000p2_m.a2l` (V6 SH7058 donor declarations and FUNCTION_LIST context).
- `v19_a2l_compu_candidates.tsv` (donor-symbol, geometry, query/destination and match-basis crosswalk).
- `EVIDENCE/A2L_FUNCTION_ANCHORS/a2l_function_anchors_v1_2_reconciliation.md` (donor-side FUNCTION_LIST associations are not EL19A semantic proof).
- `EVIDENCE/EL19A_WO90192_TRACE_V1.md`, `EVIDENCE/EL19A_WO90185_TRACE_V1.md`, `EVIDENCE/EL19A_WO90223_VTC_MAF_CVT_REVIEW_V1.md`, `EVIDENCE/EL19A_WO90228_RESIDUAL_TRACE_V2.md`, `CONTROL/WO70009.md`, `CONTROL/WO90220.md`, and `EVIDENCE/EL19A_V8_THROTTLE_FLOW_POTENTIAL_PROMOTION_V1.md`.

No work order was created, closed, or altered by this refinement.
