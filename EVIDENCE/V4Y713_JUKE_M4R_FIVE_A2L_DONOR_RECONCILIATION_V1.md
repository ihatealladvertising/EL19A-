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
