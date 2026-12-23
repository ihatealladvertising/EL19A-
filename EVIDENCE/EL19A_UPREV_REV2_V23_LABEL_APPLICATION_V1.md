# UpRev Rev2 → EL19A V23 label application V1

**Disposition:** requested provisional label application; no work-order lifecycle change.  
**Target:** VERSA `f501.bin`, FID `8CMCKRN5`, EL19A / SH7058 / SH705822N.  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f9d64fd6a`.  
**Updated XML:** `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`.  
**XML update commit:** `e333394cf3be688eca80722dd710ff14a37a0367`.  
**New XML blob:** `709ea9be929800221010649a75e40987494b735d`.  
**Comparison basis:** `EVIDENCE/EL19A_UPREV_REV2_V23_MATCH_MATRIX_V1.md`.  
**Disposition boundary:** provisional table titles and explanatory descriptions only. No cell data, axis data, storage types, scaling expressions, table geometry, categories, ROM bytes, XDF/A2L files, or work-order statuses were changed.

## 1. Applied title prefixes and labels

| EL19A address | V23 title prefix after update | Rev2 table/function correspondence | Label confidence |
|---|---|---|---|
| `0x0A552` | `mMKTR_RSA?` | Fuel Compensation Main | High family/function match; candidate symbol |
| `0x09B2E` | `mMADVTRMC?` | Cold-engine Ignition Timing Trim | High family match; donor subtype candidate |
| `0x09C2E` | `mMADVTRMH?` | High-octane Ignition Timing Trim | High family match; target selector supports variant |
| `0x09DAE` | `mMADVTRMR?` | Regular-fuel Ignition Timing Trim | High family match; donor subtype candidate |
| `0x0F712` | `mATGTVO` (existing) | Throttle Opening Area / TVO conversion pair | Strong family correspondence |
| `0x10F8A` | `mTTGTVO` (existing) | Paired target throttle opening Q(TVO) vector | Strong family correspondence |
| `0x10EEA` / `0x1100A` | `mTTGADNV` / `mTTQH0ST` (existing) | Low-flow Throttle Flow Potential family | Strong cross-ROM/target pair; UpRev trace role remains analogue |
| `0x10F2A` / `0x1104A` | `mTTGADNVH` / `mTTQH0STH` (existing) | High-flow Throttle Flow Potential family | Strong cross-ROM/target pair; UpRev trace role remains analogue |
| `0x10FEA` | `mTTPINT` (existing) | Cranking Enrichment Initial Value analogue | Moderate; target quantity is TP-like, not final injector PW |
| `0x10206` | `mTBASPDL1?` | Acc. Throttle Request first/low-speed curve analogue | Moderate; pedal-progressivity output |
| `0x10226` | `mTBASPDL2?` | Acc. Throttle Request second curve analogue | Moderate; pedal-progressivity output |
| `0x0C0D6` | `mMRDRTQSP?` | Estimated Torque Delivered / Throttle A analogue | Provisional; torque semantics and units unresolved |

A trailing `?` is an intentional audit marker for the symbol prefix, not part of the donor identifier. Existing high-confidence family prefixes (e.g. `mATGTVO`, `mTTGTVO`, `mTTGADNV`, `mTTQH0ST`) were retained unchanged.

## 2. Rationale and caveats written into the XML descriptions

### Fuel compensation — `0x0A552`

The title now starts with candidate `mMKTR_RSA?`. The generic Nissan SH7058 definition describes `mMKTR_RSA` as a 16×16 Fuel Compensation Map with percentage cells, QH0-like X and RPM Y. The UpRev Rev2 Guide describes Fuel Compensation Main as a 16×16 RPM × Volumetric Flow Ratio correction table. EL19A's XDF anchor independently maps XDF `0xA2D1` to target `0x0A552` as Fuel Compensation Main, while target-side arithmetic confirms a multiplicative TP correction with raw 128 as unity.

**Caveat:** EL19A's target X query is `U8[FFFF857A]`; its physical domain is unresolved. The symbol/role resemblance does not establish that this is a QH0, Volumetric Flow Ratio, or BFS axis. No donor axis conversion was imported.

### Ignition trim — `0x09B2E`, `0x09C2E`, `0x09DAE`

Candidate symbols `mMADVTRMC`, `mMADVTRMH`, and `mMADVTRMR` are documented in the V6 SH7058 donor material as low-coolant, high-octane, and regular-fuel ignition trim maps. Their 16×16 layout matches the EL19A family; the target XDF anchors also label the corresponding target placements cold, warm/high-octane, and warm/regular-fuel. The target selector path for `0x09C2E` is recorded.

**Caveat:** these are donor-family prefixes/subtype matches, not proof of identical symbol addresses or calibration semantics. Keep EL19A cell storage Raw_UBYTE. No `x-64`, degree, MBT, or bit-7 conversion is applied by this label update. Rev2's clarified timing-trim explanation is the reference; older UpRev burn-time wording is not used.

### Throttle opening-area / TVO vector pair — `0x0F712` / `0x10F8A`

Existing `mATGTVO` and `mTTGTVO` prefixes are retained. The target vectors are reciprocal 32-point UWORD lookups with exact mirrors and donor A2L linkage. This is the best current EL19A family-level counterpart to the guide's Throttle Opening Area and Throttle Valve Opening relationship.

**Caveat:** donor physical opening-area units and any degrees/count conversion remain unresolved. A family match does not prove identical UpRev axes or a directly editable angle schedule.

### QH0 low/high flow-potential families

Existing symbols retained:
- Low: `mTTGADNV` at `0x10EEA` and `mTTQH0ST` at `0x1100A`.
- High: `mTTGADNVH` at `0x10F2A` and `mTTQH0STH` at `0x1104A`.

The XML descriptions now cross-reference Rev2's Low/High Throttle Flow Potential for Fuel Compensation X-Trace sections. The EL19A reciprocal lookup roles, target mirror payloads, and SH7058 donor A2Ls provide strong support for the vector family.

**Caveat:** Rev2 describes an X-trace in the fuel-compensation table; the exact same trace UI/consumer implementation has not been demonstrated in EL19A. Donor percent and area-per-rev display conversions remain provisional.

### Initial TP curve — `0x10FEA`

Existing `mTTPINT` prefix retained. The UpRev Cranking Enrichment Initial Value section is added as a functional analogue because both are temperature-indexed initial-fueling quantities.

**Caveat:** target evidence identifies an initial TP-like / pulse-width-equivalent cylinder-air quantity, not final injector pulse width. The donor A2L's 1/2048 ms method is not made a target unit.

### Pedal curves — `0x10206` / `0x10226`

Candidate title prefixes `mTBASPDL1?` and `mTBASPDL2?` make the existing Nissan-style names explicitly provisional. Rev2's two Acc. Throttle Request curves are a relaxed upstream pedal-demand analogue.

**Caveat:** EL19A's two curves are queried by normalized APS count and feed a blended internal pedal-progressivity demand. There is no proof their output is throttle-opening degrees or that their branch selection exactly matches the UpRev low/high-speed examples. Raw UWORD storage and APS-count axis are retained.

### Torque surface — `0x0C0D6`

Candidate prefix changed to `mMRDRTQSP?`. The UpRev Estimated Torque Delivered / Throttle A sections are recorded as a provisional torque-model analogue.

**Caveat:** the symbol is a donor candidate from the CF48D/V6 SH7058 comparison, and this EL19A surface retains EL13A-difference provenance. Target reader and geometry are known, but target torque role, Nm conversion, and equivalence to UpRev BFS/flow-potential domains remain unproven. No scaling was changed.

## 3. Explicit non-changes

- `0x0AB22` remains `[P] RPM × Load Hysteretic Threshold Surface`; its target arithmetic contradicts a direct AFR or continuously varying fuel-target interpretation.
- `0x0FEE0` remains a target ETC target-conditioning lookup, not a physical MAF voltage-to-airflow curve or the UpRev throttle-opening-area table.
- `0x0F3D6` and `0x0F3DE` remain RPM-indexed TVO upper-limit schedules; they were not relabelled as direct throttle-opening-degree target maps.
- Ignition maps remain Raw_UBYTE; torque map remains on its existing provisional scaling; all UWORD vector and pedal-curve scalings remain unchanged.
- No new symbols were invented for the UpRev-only functions that lack a defensible EL19A address match.

## 4. Validation

After the XML update was committed to `main`:
- The file was fetched back from GitHub; blob SHA is `709ea9be929800221010649a75e40987494b735d`.
- A structural tag-stack check found no mismatched or unclosed XML tags.
- An entity scan found no unescaped ampersands.
- All eleven updated table descriptions/titles were found at the expected target addresses.
- No work-order status was changed.

## 5. Sources

- UpRev, *Nissan Tuning Guide Rev2*, Rev 8 (February 2022): https://www.uprev.com/wp-content/uploads/2023/05/UpRev-Nissan-Tuning-Guide-Rev2.pdf
- Nissan Definitions A2L: https://github.com/Pytrex/NissanDefinitions/blob/master/Nissan%20Definitions/A2L.xml
- In-repository SH7058 donor symbol records: `CONTROL/WO65306.md`, `CONTROL/WO65312.md`, `CONTROL/WO65315.md`.
- EL19A XDF bridge: `EVIDENCE/EL19A_V23_M4R_XDF_CELL_CROSSWALK_V1.md` and `out/19be2a_bridge/xdf_el19a_crosswalk.json`.
- Pedal/ETC target evidence: `EVIDENCE/EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.md`.
- QH0 / TVO pattern register: `EVIDENCE/EL19A_THROTTLE_TABLE_PATTERN_MATCH_REGISTER_2026-12-22.md`.
- TP / fuel correction reconciliation: `EVIDENCE/EL19A_TP_INITIAL_VALUE_FUEL_CORRECTION_RECONCILIATION_2026-12-23.md`.
- Torque candidate boundary: `EVIDENCE/EL19A_V23_RPM_AXIS_SANITY_CORRECTION_PASS_2026-12-22.md`.
- Earlier Rev2 comparison: `EVIDENCE/EL19A_UPREV_REV2_V23_MATCH_MATRIX_V1.md`.

**Final disposition:** requested relaxed symbol/title application complete. The markers and caveats preserve provisional status for later audit; no donor scaling or unverified physical units were promoted.
