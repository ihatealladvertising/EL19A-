# V4Y713 / Juke / V6 / M4R five-A2L donor reconciliation v1

**Status:** Initial identity and symbol-census checkpoint; read-only source inspection.  
**Date:** 2026-12-15  
**Target boundary:** EL19A VERSA f501.bin, FID 8CMCKRN5.  
**No source A2L, S19, HEX, ROM, calibration, XML, or existing donor index was modified.**

## Executive result

The upload contains one genuinely new A2L source, upload/4y713/64601000_m3.a2l, but the three accompanying S19 images are not demonstrated to belong to that FCC A2L. Their embedded program-version string is 7V4YHZEB2, matching the existing V6 A2L 64811000p2_m.a2l, while the new FCC A2L declares 7V4Y9VE9.

The correct corpus model therefore keeps five A2L sources with distinct roles:

1. M4R-746 RD9A0200_INV.A2L — primary MR20DE-family functional reference.
2. M4R-712 RD96C000_INV.A2L — related MR20DE-family variant for declaration and calibration cross-checking.
3. Juke RFCC_2XHK19BDF1.a2l — SH7058RFCC Nissan-native donor.
4. V6 64811000p2_m.a2l — SH7058RFCC Nissan-native donor.
5. V4Y713 64601000_m3.a2l — new SH7058FCC sibling donor.

The M4R pair should receive first priority for functional interpretation, but remains cross-architecture donor evidence. Juke/V6 are SH7058RFCC, not SH7058FCC. V4Y713 is SH7058FCC. Shared symbol names do not erase this hardware distinction.

## 1. Pinned A2L identities

| Source key | Repository path | Git blob SHA-1 | Declared version | CPU identity |
|---|---|---|---|---|
| V4Y713-FCC | upload/4y713/64601000_m3.a2l | 10c31082eb13e9582fd80f4a34f3ea39c6b49efb | 7V4Y9VE9 | SH7058FCC NO EXTERNAL ROM |
| V6-RFCC | EVIDENCE/64811000p2_m.a2l | 017f82c337667ead4780eb24316eae5420d88d54 | 7V4YHZEB2 | SH7058RFCC NO EXTERNAL ROM |
| JUKE-RFCC | EVIDENCE/RFCC_2XHK19BDF1.a2l | b99e142f781c9e6d7982a439609172a069a9a2d8 | 0KHDCFDZ7 | SH7058RFCC NO EXTERNAL ROM |
| M4R-746 | EVIDENCE/renault new/m4r/RD9A0200_INV.A2L | SHA-256 bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d | ASAP2 1.41; project RD8 | Processor identity not established by this source header |
| M4R-712 | EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L | SHA-256 46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c | ASAP2 1.41; project RD8 | Processor identity not established by this source header |

The V6 A2L upload copy at upload/4y713/64811000p2_m.a2l is an exact duplicate of the already indexed V6 source; it is not a sixth donor.

The Juke A2L's own header explicitly warns that its SH7058RFCC definition must not be used with SH7058FCC ECMs. The V6 A2L carries the same warning and CPU designation. Thus V4Y713's FCC designation must remain a separate hardware partition even though its A2L shares substantial symbol vocabulary with V6.

## 2. Declaration census and name overlap

Counts below are direct declaration-name scans of the pinned A2L source files. The established M4R relational export remains authoritative for its normalized record counts and relationships.

| Source | CHARACTERISTIC | MEASUREMENT | AXIS_PTS | COMPU_METHOD | FUNCTION |
|---|---:|---:|---:|---:|---:|
| V4Y713-FCC | 4,995 | 16,572 | 151 | 853 | 360 |
| V6-RFCC | 4,456 | 17,021 | 158 | 849 | 366 |
| JUKE-RFCC | 7,260 | 12,365 | 416 | 978 | 0 declared FUNCTION blocks |
| M4R-746 | 6,804 | 10,297 | 317 | 576 | 788 |
| M4R-712 | 5,601 | 8,981 | 257 | 491 | 688 |

Unique-name intersections:

| Pair | Shared CHARACTERISTIC names | Shared MEASUREMENT names |
|---|---:|---:|
| V4Y713 / V6 | 4,392 | 16,201 |
| V4Y713 / Juke | 2,815 | 6,628 |
| V6 / Juke | 2,541 | 6,737 |
| M4R-746 / M4R-712 | 5,475 | 8,810 |
| V4Y713 / either M4R | 0 exact names |
| Juke / either M4R | 0 exact names |

The lack of exact M4R/Nissan symbol-name overlap is expected to require relational comparison, not an absence of useful M4R evidence. The M4R dictionary preserves descriptions, units, conversions, axes, MEASUREMENT input joins, characteristic-to-axis references and FUNCTION edges. Those are the primary bridges for cross-family functional interpretation.

The two M4R variants share 5,475 characteristic names and 8,810 measurement names, but are related versions and must not be counted as independent votes.

## 3. S19/HEX identity: these are V6-version images, not proven V4Y713-FCC images

The uploaded S19 64810223F121200000.s19 contains the embedded printable strings:

- 7V4YHZEB2
- SH705822N

The version string matches the existing V6 A2L 64811000p2_m.a2l (7V4YHZEB2), not the new V4Y713 FCC A2L (7V4Y9VE9).

This supports associating the S19 family with the V6-version calibration set. The S19's SH705822N string is recorded literally; it is not silently normalized to the A2L's SH7058RFCC CPU label.

### S19 versus HEX

The S19 decodes to 1,048,576 populated bytes at 0x000000–0x0FFFFF. The HEX decodes to 1,047,552 populated bytes at 0x000400–0x0FFFFF.

- All 1,047,552 overlapping bytes are identical.
- The S19 alone supplies exactly 0x000000–0x0003FF (1,024 bytes).
- No overlapping byte differs.

Therefore the HEX is a strict partial-address representation of the S19, not a conflicting calibration.

### PT4 and PT53 variants

Compared with the base S19:

- PT4 differs at 343 bytes.
- PT53 differs at 525 bytes.

The changed payload bytes overlap existing V6 A2L inventory declarations, including scalar parameters and calibration objects such as mMADVTRMH, mMADVTRMR, mMKTR_RSA, mMTFA_RSA, mMRHVTI, mTMAXPTQ, and mTKREGR. The comparison found 45 declaration rows touched by PT4 and 48 by PT53; aliases sharing an address are retained as aliases, not counted as independent physical objects.

This is a useful V6 calibration-variant crosswalk. PT4/PT53 are not new A2L definitions and should not be treated as independent engine/ECU families.

## 4. Existing donor work to reuse

### Juke

- A2L: EVIDENCE/RFCC_2XHK19BDF1.a2l (same blob as its nested repository copies).
- Existing donor calibration inventory: EVIDENCE/JUKE_9APCTDEM06_A2L_CALIBRATION_PAYLOADS_2026-11-27.tsv.
- Existing scalar/axis inventory: EVIDENCE/JUKE_9APCTDEM06_A2L_SCALARS_AND_AXES_2026-11-27.tsv.
- Existing OLS embedded ROM SHA-256: 4bcde3a7cab646917509beea312aa15eedfb23a59e1e5c43526eae9b0fa3fba0, matching the historical extracted Juke ROM payload.

Do not repeat the OLS extraction or Juke donor inventory unless a specific missing relation is identified.

### M4R

The existing relational work is substantially more complete than a simple A2L symbol list:

- 12,405 CHARACTERISTIC records.
- 19,084 normalized MEASUREMENT records.
- 574 source-scoped AXIS_PTS rows (317 M4R-746; 257 M4R-712).
- 2,008 characteristic-to-axis reference edges.
- Source-local MEASUREMENT joins, conversion declarations, raw axis vectors, FUNCTION associations and per-source provenance.
- 11,207 target/donor comparison rows across 280 EL19A target addresses.
- 44 strong value-shape rows across 14 target addresses; these remain hypotheses and are not semantic transfers.

Primary existing artifacts:

- EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/M4R_AXIS_CATALOGUE_V1.md
- EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/EL19A_M4R_AXIS_CROSSWALK_V1.md
- EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/M4R_EL19A_RELATIONAL_TRIAGE_V1.md
- EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/M4R_EL19A_RELATIONAL_RANK_V1.md
- EVIDENCE/NISSAN_ROM_FAMILY_INDEX/workbench/rr_roms_reference_index.json

The M4R axis crosswalk already documents 59 target ROM axes, 574 donor axes and 33,866 pair comparisons. Its explicit boundary remains cross_arch_donor, sh705x_compatible=false, is_target_proof=false.

## 5. Required next integration

The next bounded task should not reparse Juke, V6 or the two M4R sources from scratch. It should:

1. Reuse the existing Juke, V6 and M4R source-scoped relational inventories.
2. Ingest only the new V4Y713 64601000_m3.a2l into the canonical relational parser/index as a separate SH7058FCC source.
3. Preserve source-scoped identity for every symbol, conversion, axis, function and address. Never collapse equal names across A2Ls.
4. Build an explicit FCC/RFCC/M4R source compatibility matrix. The V4Y713/V6 common vocabulary is a cross-processor lead, not proof of identical storage or firmware layout.
5. Keep M4R-746 and M4R-712 paired as correlated MR20DE-family observations and prioritize their functional relationships when investigating EL19A candidate roles.
6. Associate the S19/PT4/PT53 set with the V6-version 7V4YHZEB2 evidence; retain the HEX as the exact 0x400–0xFFFFF partial representation.
7. Do not pair the V4Y713 FCC A2L with these S19 images absent a matching version/processor/calibration identity.
8. Do not promote any donor name, unit, conversion, axis, or strategy into EL19A XML without target-side reader/writer and bounds evidence.

## Evidence links

- [Juke A2L](RFCC_2XHK19BDF1.a2l)
- [V6 A2L](64811000p2_m.a2l)
- [M4R-746 A2L](renault%20new/m4r/RD9A0200_INV.A2L)
- [M4R-712 A2L](renault%20new/m4r/m4r_2/RD96C000_INV.A2L)
- [M4R relational axis catalogue](M4R_MR18_FAMILY_FOLLOWUP/M4R_AXIS_CATALOGUE_V1.md)
- [M4R / EL19A axis crosswalk](M4R_MR18_FAMILY_FOLLOWUP/EL19A_M4R_AXIS_CROSSWALK_V1.md)


## 6. V4Y713 canonical relational ingestion — completed

The canonical parser was run against the pinned V4Y713 source. The parser regression suite passed (15 tests). Generated outputs are committed under `EVIDENCE/V4Y713_DONOR_INGEST/`.

### Source identity

- SHA-256: `47adaa711dc1404bb868243f3367f78f82b2fc48e13e43d316294cdcabc3118b`
- Git blob SHA-1: `10c31082eb13e9582fd80f4a34f3ea39c6b49efb`
- Project/version: `TK_X91_EUR_VC / 7V4Y9VE9`
- CPU: `SH7058FCC NO EXTERNAL ROM`
- Byte order: `MSB_FIRST`
- Calibration and EL19A target pairing: `UNPAIRED`

### Parsed source-local graph

| Record type | Count |
|---|---:|
| CHARACTERISTIC | 4,995 |
| MEASUREMENT | 16,572 |
| AXIS_PTS | 151 |
| COMPU_METHOD | 853 |
| FUNCTION | 360 |
| Raw RECORD_LAYOUT declarations | 8 |
| Canonical RECORD_LAYOUT names | 7 |

The canonical parser retained 21,718 symbols and 1,416 duplicate-address keys. One layout, `REC_AXIS_UWORD`, was retained as a raw declaration but not indexed by the canonical layout parser. It is explicitly reported rather than silently dropped. The generated graph preserves source-scoped symbol IDs, duplicate addresses, conversion declarations, functions, and axis edges.

### Axis recovery

All 542 CHARACTERISTIC axis descriptors were classified:

- 215 `COM_AXIS` descriptors resolve to declared `AXIS_PTS` symbols.
- 327 `FIX_AXIS` descriptors use `FIX_AXIS_PAR_DIST`.
- All 327 fixed vectors were decoded and their point counts agree with `AXIS_DESCR`.
- All 327 fixed vectors have supported inverse affine `RAT_FUNC` conversions.
- 56 fixed axes have RPM units.
- 98 fixed axes have coolant-temperature units.

The fixed-axis physical values use the same inverse affine `RAT_FUNC` convention as the established M4R exporter. For example:
- `mTENGMAP`: 16 RPM breakpoints from 400 through 6,400 in 400-RPM steps.
- `mTPAGBD`: 16 coolant-temperature breakpoints from −40°C through 110°C in 10°C steps.

The 215 external `AXIS_PTS` declarations are resolved structurally, but their stored vectors are not extracted from a V4Y713 calibration image because no matching image is supplied. The S19 set is not paired with this FCC A2L.

### M4R relational comparison

The ingestion reused, without rebuilding, the existing:
- 32,063-symbol M4R relational JSONL export;
- 574-row M4R axis catalogue;
- 11,207-row M4R/EL19A target join.

Results:
- 0 exact V4Y713/M4R symbol-name matches.
- 7,026 description candidate rows.
- 247 near-exact description matches across 245 distinct V4Y713 characteristics.
- 20 exact physical axis-vector matches across 8 V4Y713 characteristics and 3 M4R axis names.

The 20 physical-vector matches are:
- `mTADLM21`, `mTADLM22`, `mTRELM21`, `mTRELM22` ↔ M4R `Ntb_cyl` (0–7).
- `mMGRTQLIM`, `mTBALHNH`, `mTBALHNSP`, `mTDGEAR` ↔ M4R `Ntb_gear` (−1–6).
- The same four V4Y characteristics ↔ M4R-746 `Ctb_dt_tq_rat` (−1–6).

M4R-746 and M4R-712 remain correlated variants. The duplicate M4R observations are not independent votes. These are exact axis-vector/unit/point-count correspondences, not proof that the associated characteristics share identical functions or storage.

### EL19A transitive candidate bridge — low tier only

The description-to-M4R-to-EL19A join emitted 478 candidate rows involving 6 V4Y713 characteristics and 74 EL19A addresses. The bridge carries existing target-side query and domain metadata where available; an earlier statement that these fields were unpopulated was incorrect.

- 281 rows are `GEOMETRY_AND_PAYLOAD_AVAILABLE`; 197 are `GEOMETRY_ONLY`.
- No row reaches the stronger `NORMALIZED_16_BIN_EXACT` or `PEARSON_GE_0_990` payload-match classes.
- 43 distinct EL19A addresses have target query call/caller/operand provenance in the bridge.
- 181 rows carry `RAW_ROM_AXIS_ESTABLISHED`; 100 carry `INDEX_OR_FIXED_GRID_ESTABLISHED`; 197 have no physical-domain status in this bridge.

These rows are still a navigation shortlist, not a direct V4Y713-to-EL19A match. The 281 payload-available rows mean both sides have values available for comparison, not that their values agree. Donor description and dimensions do not prove table identity or function.

One useful triage example is V4Y713 `mTPAGBD`: its A2L declares a 16-point fixed coolant-temperature axis from −40°C to 110°C and a description identifying an idle-speed setpoint dependent on coolant temperature in Drive. EL19A `0x100BE` is also 16×1 and is queried with `U8[FFFF84B8]`, which the existing diagnostic-query crosswalk identifies as the rescaled AN27 ECT input. However, the target trace shows its result is staged at `FFFF1878`, added to the separate `0x100DE` result, capped, and then selected against `FFFF10CA`; the ultimate table purpose/output unit is not established. The companion `0x100DE` query uses `U8[FFFF85A9]` (25 RPM/LSB), not the V4Y713 coolant axis. This is a promising domain-level comparison, not a semantic promotion.

The other candidate families also need per-target discrimination:
- `mTPAGBDR`: coolant-temperature fixed axis, but the current transitive bridge includes target rows whose query domains are not uniformly coolant temperature.
- `mTPFOBISS`: 16-point RPM COM_AXIS; the matching target rows require query-source confirmation.
- `mTDGEAR`: 8-point ordinal fixed axis −1 through 6; no target gear-selector identity is established by the bridge.
- `mMGRTQLIM`: two axes (RPM COM_AXIS plus the −1 through 6 ordinal axis), while bridge targets are 8×1; this is a dimensional mismatch, not a direct map candidate.
- `mTBFILFAP`: 16-point RPM COM_AXIS; bridge target arrays are 8×1, so dimensions do not align.

The bridge cannot authorize XML semantics. Reuse existing target traces and query maps; only investigate a target further where its own reader, query producer, bounds, and consumer chain support the same physical domain/function.

### Committed generated outputs

- [V4Y713 source manifest](V4Y713_DONOR_INGEST/v4y713_a2l_manifest_v1.json)
- [Source-scoped relational JSONL](V4Y713_DONOR_INGEST/v4y713_a2l_relational_v1.jsonl.gz)
- [All 542 axis descriptors](V4Y713_DONOR_INGEST/v4y713_axis_descriptor_catalogue_v1.tsv.gz)
- [RPM fixed-axis catalogue](V4Y713_DONOR_INGEST/v4y713_rpm_fixed_axis_catalogue_v1.tsv.gz)
- [Coolant-temperature fixed-axis catalogue](V4Y713_DONOR_INGEST/v4y713_coolant_fixed_axis_catalogue_v1.tsv.gz)
- [Exact M4R physical-axis crosswalk](V4Y713_DONOR_INGEST/v4y713_m4r_exact_physical_axis_crosswalk_v1.tsv.gz)
- [M4R description candidates](V4Y713_DONOR_INGEST/v4y713_m4r_description_candidates_v1.tsv.gz)
- [EL19A transitive geometry candidate bridge](V4Y713_DONOR_INGEST/v4y713_m4r_el19a_target_candidate_bridge_v1.tsv.gz)
- [Exact symbol-name crosswalk](V4Y713_DONOR_INGEST/v4y713_m4r_exact_name_crosswalk_v1.tsv.gz)

All generated V4Y713 rows remain `evidence_class=donor` and `is_target_proof=false`. No EL19A XML or target semantics were modified.


## 7. Five-source corpus manifest

A machine-readable five-source manifest is now published:

- [Five-A2L donor corpus manifest](V4Y713_DONOR_INGEST/five_a2l_donor_manifest_v1.json)

It records the five logical sources, source identities available from repository evidence, processor/application partitions, the exact V6 upload alias, the V6-version S19/HEX/PT4/PT53 association, and the M4R correlation group. The V6 alias is not counted as a sixth A2L. Missing M4R CPU identity and unavailable Juke/V6 SHA-256 values are left explicitly null/absent rather than inferred.

The corpus manifest is an identity/compatibility register; it does not merge source-local addresses or records across architectures.


## 8. Cross-family engine context overlay — 2026-12-15

A compact, separately source-scoped engine-family overlay has been added:

- `EVIDENCE/ENGINE_FAMILY_CONTEXT/ENGINE_FAMILY_CONTEXT_OVERLAY_V1.md`
- `EVIDENCE/ENGINE_FAMILY_CONTEXT/engine_family_context_v1.tsv`

It records four context groups without merging ECU identities:

1. Nissan MR20DE / Renault M4R family context. Nissan Alliance material identifies MR20DE in common Nissan/Renault applications; later Alliance material lists M4R in Renault Clio/Laguna/RSM SM5 applications. Existing M4R-746/-712 A2Ls remain the primary functional reference pair and one correlated observation group.
2. Nissan VQ35 / Renault V4Y context. Nissan Alliance material identifies the Nissan VQ35 supplied to Renault Vel Satis/Espace; Renault's official Vel Satis manual identifies its 3.5 V6 engine type as V4Y, 3,498 cc. The two repository A2Ls remain separate: V6-RFCC 7V4YHZEB2 / SH7058RFCC and V4Y713-FCC 7V4Y9VE9 / SH7058FCC.
3. VQ35DE 350Z/G35 catalogue branches: CF48D versus CM30C/CM32C/CM40C remain distinct.
4. VK56DE Armada/QX56 catalogue branches: ZC020/ZC060 versus ZC070/ZC065 remain distinct; ZC070 is QX56-supported, not Armada-confirmed.

This is application and family context only. It does not establish ECU interchangeability, firmware equivalence, calibration transfer, or EL19A target semantics. All donor evidence remains `is_target_proof=false`; no ROM, LST, A2L source, calibration image, or EL19A XML was modified.


## 9. Five-source comparative layer — 2026-12-15

The existing Juke and V6 source-local inventories are now incorporated into the V4Y713 comparison outputs. This closes the five-source comparison integration step without repeating Juke ROM extraction, V6 calibration inventory, or either M4R export.

### Source inventory coverage

| Logical source | Source-local coverage reused | Comparison boundary |
|---|---|---|
| M4R-746 | Part of the 32,063-record combined M4R relational export; source-local axes, conversions, MEASUREMENT links, FUNCTION edges and target joins | Cross-architecture functional donor; correlated with M4R-712 |
| M4R-712 | Same combined relational export; 5,601 CHARACTERISTIC, 8,981 MEASUREMENT and 257 AXIS_PTS declarations in its own source | Related M4R variant, not an independent vote |
| JUKE-RFCC | 20,041 parsed symbols (7,260 CHARACTERISTIC, 12,365 MEASUREMENT, 416 AXIS_PTS); existing 6,748-row scalar/axis inventory and 7,676-row payload inventory | SH7058RFCC donor; calibration payload inventory reused |
| V6-RFCC | 21,635 source-local A2L symbol nodes, 564 AXIS_DESCR, 849 COMPU_METHOD, 366 FUNCTION and eight indexed RECORD_LAYOUT declarations | SH7058RFCC donor; own companion HEX association retained; no EL19A pairing |
| V4Y713-FCC | 21,718 parsed symbols (4,995 CHARACTERISTIC, 16,572 MEASUREMENT, 151 AXIS_PTS), 542 axis descriptors, 853 COMPU_METHOD and 360 FUNCTION | SH7058FCC donor; calibration and target pairing remain UNPAIRED |

The Juke payload inventory records 7,676 complete-extent rows. Its separate scalar/axis export contains 6,748 rows: 6,332 VALUE rows and 416 AXIS_PTS rows. These are inventory denominators, not replacements for the full Juke A2L declaration census.

### Exact-name and declaration-level comparisons

| Pair | Shared CHARACTERISTIC names | Shared MEASUREMENT names | Additional measured overlap |
|---|---:|---:|---|
| V4Y713 / V6 | 4,392 | 16,201 | 148 shared AXIS_PTS names; 325 shared FUNCTION names |
| V4Y713 / Juke | 2,815 | 6,628 | — |
| V6 / Juke | 2,541 | 6,737 | — |
| M4R-746 / M4R-712 | 5,475 | 8,810 | Correlated variants |
| V4Y713 / either M4R | 0 | 0 | No exact symbol-name bridge |
| Juke / either M4R | 0 | 0 | No exact symbol-name bridge |

For V4Y713/V6, normalized COMPU_METHOD signatures were compared by coefficient tuple, unit and conversion type (not by COMPU_METHOD identifier): 787 signatures are shared from 790 distinct V6 signatures and 795 distinct V4Y713 signatures. This is conversion-structure overlap only; it does not erase FCC/RFCC partitioning or establish firmware/calibration equivalence.

### Exact physical fixed-axis crosswalks

The generated V4Y713 manifest and compressed crosswalk outputs record:

| V4Y713 comparison source | Exact vector/unit/point-count pair rows | V4Y713 characteristics represented | Donor fixed-axis descriptors |
|---|---:|---:|---:|
| V6-RFCC | 5,266 | 315 | 336 |
| JUKE-RFCC | 5,651 | 277 | 402 |
| M4R-746 / M4R-712 combined correlated corpus | 20 | 8 | 574 axis-catalogue rows searched |

These are pair rows, not independent confirmations or counts of distinct calibrations. Repeated donor vectors can match multiple V4Y713 characteristics. The matches establish only exact physical-vector, unit and point-count correspondence. They do not establish characteristic function, storage identity, calibration equivalence or EL19A meaning.

V4Y713 has 327 FIX_AXIS descriptors, all decoded with point-count agreement and supported inverse affine RAT_FUNC conversion; 56 are RPM axes and 98 are coolant-temperature axes. Its 215 COM_AXIS descriptors resolve to declared AXIS_PTS symbols, but no matching V4Y713 calibration image is available to extract those external axis payloads.

### RECORD_LAYOUT parser boundary retained

- V4Y713: eight raw RECORD_LAYOUT declarations; seven indexed. `REC_AXIS_UWORD` remains raw-retained and unindexed in this source-local canonical parse.
- V6: eight declarations are indexed by the V6 source-local adapter, including `REC_AXIS_UWORD`.
- Juke: the existing scalar/axis inventory contains 224 rows using `REC_AXIS_UWORD`; this does not by itself assert a canonical graph-index result.

The V6 adapter's successful local handling is a concrete implementation reference for the remaining V4Y713 parser-gap work. The shared canonical parser and unrelated source outputs were not modified in this comparison step.

### Pairing and promotion safeguards

- V6 A2L/HEX pairing remains its own donor-image association; V6-to-EL19A remains UNPAIRED.
- Juke remains its own RFCC donor source.
- V4Y713 remains SH7058FCC, version 7V4Y9VE9, with no matching calibration image and no EL19A pairing.
- M4R-746/-712 remain one correlated cross-architecture functional-reference group.
- All comparison rows remain donor evidence with `is_target_proof=false`. No EL19A XML, symbol, unit, scaling, axis or semantic promotion occurred.

**Disposition:** the five-source comparative-layer integration is complete. The `REC_AXIS_UWORD` parser gap and target-side validation of the 74-address V4Y713 transitive shortlist remain open.


## 8. Five-source exact-axis expansion and parser-gap closure

The extended workflow compares V4Y713 fixed physical vectors against the existing source-local V6 RFCC graph, Juke A2L, and M4R axis catalogue. Latest successful workflow run: `49635771584` at commit `1f2acb6c239756120c609d00f5feb9810d8a8ec9`.

| Cross-check | Exact vector/unit/point-count pairs | V4Y713 characteristics represented |
|---|---:|---:|
| V6-RFCC | 5,266 | 315 |
| Juke-RFCC | 5,651 | 277 |
| M4R-746/-712 correlated corpus | 20 | 8 |

The V6 graph artifact was reused and source-hash checked; the Juke A2L was parsed source-locally and its Git blob identity pinned. M4R rows/catalogue and the M4R/EL19A target join were reused rather than regenerated.

The V4Y713 `REC_AXIS_UWORD` parser gap is now closed in the source-local adapter. It locally normalizes all eight raw RECORD_LAYOUT declarations without modifying the shared canonical parser. The latest manifest reports eight indexed layout names and an empty `record_layout_raw_names_not_indexed` list. The workflow also verifies the expected UWORD axis datatype. This correction is source-local and covered by the successful ingestion workflow.

The generated five-source artifact includes separate V6 and Juke exact-axis crosswalks. All rows remain donor-only and `is_target_proof=false`; pair counts are not independent evidence votes and do not collapse the FCC/RFCC compatibility partition.

## 9. Target-side discriminator from the existing EL19A traces

A focused reuse of the existing reader/query traces separates two of the most interesting 16-point candidates:

| Donor candidate | Donor A2L evidence | EL19A target-side evidence | Current assessment |
|---|---|---|---|
| V4Y713 `mTPAGBD` | Exact description: idle-speed setpoint dependent on coolant temperature in Drive; 16-point FIX_AXIS `[-40, -30, …, 110] °C`. | `0x100BE` is 16×UWORD and its reader at `0x41240` queries `U8[FFFF84B8]`; WO65724 identifies that cell as the rescaled AN27 ECT input. | Strong coolant-domain correspondence; target output purpose and unit remain unresolved. |
| V4Y713 `mTPFOBISS` | Exact description: idle-speed table used to avoid critical engine speed requested by A/C; 16-point COM_AXIS with unit RPM and conversion `raw×50`. External axis values are unavailable without its paired calibration image. | `0x100DE` is 16×UWORD; reader at `0x41254` queries `U8[FFFF85A9]`. The target's static grid was independently promoted in V18 to 0–6,000 RPM in 400-RPM steps; the same query cell has a proven 25-RPM/LSB producer on this path. | Strong RPM-domain correspondence; A/C gating and output function are not established by the available trace. |

The pair is not a direct one-to-one proof. At `0x41270`, the two results are summed and capped into `FFFF109C`; the subsequent selection writes `FFFF10CC = min(FFFF10CA, FFFF109C)`. `FFFF10CC` later participates in the `FFFF1630` calculation. The trace does not identify a terminal actuator/output unit or prove that the donor idle-speed functions transfer to these target roots.

This discriminator weakens the earlier apparent pairing of `mTPAGBDR` with `0x100DE`: the target query domain at that call is RPM, whereas `mTPAGBDR` declares a coolant-temperature FIX_AXIS. Do not map that pair without contrary target evidence.

Relevant already-completed target evidence reused:
- `EVIDENCE/EL19A_WO90191_TRACE_V1.md` and `CONTROL/WO90191.md`: exact `0x100BE/0x100DE` callsites, inputs, stores, and local sum/cap.
- `CONTROL/WO65724.md`: `FFFF84B8` = NTC AN27 rescaled ECT; `0x100BE` is one of its 17 consumers.
- `EVIDENCE/EL19A_V18_ACTION_A_TO_C_AND_AXIS_CONSOLIDATION_V1.md` and `CONTROL/WO90228.md`: `FFFF85A9` = 25 RPM/LSB on the established producer path; `0x100DE` static grid 0–6,000 RPM in 400-RPM steps.
- `EVIDENCE/EL19A_WO90228_43_ROOT_RECONCILIATION_V30.md`: downstream role of `FFFF10CC` in the `FFFF1630` chain; no terminal actuator meaning established.

No new reader/helper trace was performed in this discriminator pass. The purpose is to use existing target proof to reject weaker donor pairings and prioritize the remaining work.

### Current priority for remaining target-side checks

1. Keep `mTPAGBD ↔ 0x100BE` and `mTPFOBISS ↔ 0x100DE` as high-priority domain/function hypotheses, not promoted names.
2. Resolve the downstream consumer and operational context of `FFFF10CC` / `FFFF1630` only if this would identify the table output's physical role.
3. Do not spend time repeating the already closed reader/helper geometry for `0x100BE` and `0x100DE`.
4. Keep the other four donor characteristics (`mMGRTQLIM`, `mTBFILFAP`, `mTDGEAR`, `mTPAGBDR`) quarantined until their query domains and dimensionality align with specific EL19A roots.

The exact-axis comparison and source-local parser integration are complete. WO90316 remains open only for bounded target-side validation of the candidate shortlist; no donor semantics or XML changes are authorized.

### Downstream constraint on the idle-speed hypotheses

The `FFFF10CC` chain does not terminate at a proven idle-speed or actuator output. Existing evidence shows:
- `FFFF10CC` is read as one of the query inputs to the bidirectional 32-point `0x10F8A` / `0x0F712` lookup family (WO65300, WO65089, WO70014).
- The broader `0x0F712/0x10F8A` work identifies software-level transfer/normalization and subsequent RAM-state calculations; it does not establish an air-mass engineering unit or a terminal fuel/actuator endpoint (WO65098, WO65316, WO65813).
- `FFFF1632` is a separate output with no direct same-base consumer in the bounded WO90244 scan. Do not use it as corroboration for the 0x100BE/0x100DE donor meanings.

Therefore the ECT and RPM query matches above are input-domain correspondences only. They do not yet validate the donor idle-speed function descriptions. The target-side evidence actually cautions against assuming that these tables are conventional idle-speed setpoint maps. Keep both hypotheses provisional and do not promote either name or scaling.