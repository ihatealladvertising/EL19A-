# C11 firmware-listing reconciliation into the Nissan ROM source register

**Disposition:** RECORD_ONLY — the edited source is preserved as a supplemental firmware-identifier register. The authoritative UpRev MasterROM code crosswalk and group assignments are unchanged.

## Source pins

| Item | Identity |
|---|---|
| Edited source | `EVIDENCE/uprev ecus.txt` |
| Source Git blob | `ad88a647fcc84854da190fe4bb50877d64b538ee` |
| Canonical UpRev crosswalk | `EVIDENCE/NISSAN_ROM_ID_CROSSWALK_2026-11-27.tsv` |
| Crosswalk Git blob | `98e697db830b9b4e3529a84b792a7d80f36a441d` |
| Supplemental register | `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_ecu_firmware_identifier_register.tsv` |
| Register Git blob after readback | `cd0c8524c51d22018a442ae2108d4f1628527200` |

The new C11 section is the source text beginning at line 2504. The normalized register preserves all 213 identifier rows from lines 2519–2784, their original line numbers, section headers, full raw lines, descriptor fields and page-level metadata. Duplicate entries are retained.

## Population

| Namespace | Rows | Meaning |
|---|---:|---|
| `23710` / `NISSAN_ECM_PART_NUMBER` | 210 | ECM part-number observations |
| `23701` / `NISSAN_ROM_DATA_ID` | 1 | ROM-data identifier |
| `31036` / `NISSAN_TCM_PART_NUMBER` | 2 | TCM part-number observations |
| **Total** | **213** | **Three separate identifier namespaces** |

The 210 ECM rows contain 205 distinct 23710 suffixes. Five suffixes are repeated in the source and remain separate observations: `ED00C`, `ZW80D`, `ZW81D`, `ZW82D` and `ZW83D`. The `ED00C` rows differ by the additional IMPUL/ASCD descriptor; the four ZW codes recur in HR16DE and MR18DE sections. The 23701 and 31036 records are not coerced into the ECM namespace.

The page-level supported-vehicle list contains eight aliases: Tiida Sedan C11, Tiida Latio C11, Tiida Latio Sedan C11, Nissan Latio C11, Nissan Versa C11, Dodge Trazo C11, Venucia R50 and Venucia D50. These remain page-level aliases; the listing does not assign every alias to every individual part number. Raw source timestamp and contributor markers are retained as page-level metadata, not treated as per-record publication dates.

## Exact 23710 suffix reconciliation

The 205 distinct ECM suffixes were joined to `ROM_ID_Normalized` by exact whole-token equality only. Seven suffixes match a current UpRev ROM-code row; 198 have no exact row in that crosswalk.

| 23710 part number | Existing code → MasterROM_ID | UpRev master flag | C11 listing metadata | Existing UpRev row | Reconciliation |
|---|---|---|---|---|---|
| `23710-EE910` | `EE910 → EE910` | YES | 2005 HR16DE AT | 2007 Tiida MR18DE AT | Conflict: year and engine |
| `23710-EL19A` | `EL19A → EL19A` | YES | 2008 MR18DE 5MT | 2008 Sentra MR20DE MT | Manufacturer TSB confirms part number is 2008/2009 Versa C11 MR18DE MT; exact part-number-to-UpRev-code identity remains unresolved |
| `23710-EL52D` | `EL52D → EL52D` | YES | 2007 MR18DE 5MT | 2007 Versa MR18DE MT | Consistent on year/engine/transmission |
| `23710-EL54E` | `EL54E → EM43A` | NO | 2007 MR18DE 5MT | 2007 Versa MR18DE MT | Consistent; exact variant membership in EM43A group |
| `23710-EL72D` | `EL72D → EM49A` | NO | 2007 MR18DE CVT | 2007 Versa MR18DE CVT | Consistent; exact variant membership in EM49A group |
| `23710-ZW81C` | `ZW81C → ZW81C` | YES | 2009 MR18DE 5MT | 2010 Versa MR18DE AT | Conflict: year and transmission |
| `23710-ZW84B` | `ZW84B → EM75A` | NO | 2009 MR18DE 4AT | 2010 Versa MR18DE AT | Conflict: year |

Across the four conflicting exact joins, the source-vs-register discrepancy counts are three year conflicts, two engine conflicts and one transmission conflict. These overlap across records. The firmware page's vehicle aliases are page-level, so model names are not compared as if each alias were a row-specific vehicle assignment.

Two consequences are worth retaining:

1. An exact five-character 23710 suffix is a useful cross-reference key, but it is not sufficient by itself to assert that the part number, firmware identifier, UpRev ROM code and binary image all denote the same application. `EE910`, `EL19A` and `ZW81C` are direct examples where exact token equality coexists with conflicting source metadata.
2. `EL54E` provides a clean exact link to the **EM43A MasterROM group as a variant** (`IsMasterROM=NO`, `MasterROM_ID=EM43A`). `EL72D` similarly resolves to `EM49A`; it must not be folded into EM43A.

## Manufacturer service-bulletin reconciliation — EC09-024 / NTB09-116

The user-supplied Nissan bulletin PDF was opened and parsed directly from `https://www.autocodes.com/uploads/nissan/NTB09-116.pdf`. It identifies **Classification EC09-024, Reference NTB09-116, dated 2009-10-23**. Page 1 states the applied vehicle is **2007–2009 Versa (C11), MR18DE engine ONLY**. The procedure is conditional: the ECM part number shown on the C-III reprogramming screen must match a current part number in Table A. The bulletin condition is DTC P1421 stored with no drivability symptoms. It is therefore a manufacturer service-procedure application crosswalk, not a complete production fitment catalogue.

Table A on printed page 3 contains 74 distinct 23710-series ECM part-number entries:
- 34 for 2007 Versa MR18DE (ten transmission/equipment configurations).
- 40 for 2008/2009 Versa MR18DE (ten transmission/equipment configurations).

The structured 74-row extraction is published at `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/NTB09-116_VERSA_C11_MR18DE_ECM_APPLICATION_CROSSWALK.tsv`. The 213-row C11 source register now adds 13 separate Nissan-bulletin overlay columns; only exact `23710-` suffixes present in Table A are populated. A blank overlay means only that a source-row suffix was not found in this bulletin's Table A. It is **not** evidence that the part number was not fitted to the vehicle.

### Resolved part-number applications

| Part number | C11 listing source row | NTB09-116 Table A result | Disposition |
|---|---:|---|---|
| `23710-EL19A` | 2715 | 2008/2009 Versa C11, MR18DE, MT | Confirms the C11 listing's 2008/MR18DE/5MT application. The exact-token-matched UpRev catalogue row still says 2008 Sentra/MR20DE/MT; preserve this as an unresolved **part-number-to-UpRev-code relationship conflict**, not a reason to rewrite MasterROM membership. |
| `23710-EL13A` | 2702 | 2008/2009 Versa C11, MR18DE, AT_ASCD | Confirms the C11 listing's 2008/MR18DE/automatic/ASCD application. The source descriptor's `4AT` is consistent with the bulletin's `AT` category, though the bulletin does not specify gear count. The repository filename `...MR18DE-CVT.bin` conflicts with both the source descriptor and Table A; treat `CVT` as an unresolved **filename label**, not as the proven transmission for this part number. |
| `23710-EL13B` | 2703 | 2008/2009 Versa C11, MR18DE, AT_ASCD | Same Table A configuration as EL13A; does not establish that both part numbers identify the same binary image. |
| `23710-EL52D` | 2720 | 2007 Versa C11, MR18DE, MT_ASCD | Confirms the 2007/MT/ASCD C11 listing fields. |
| `23710-EL54D` | 2724 | 2007 Versa C11, MR18DE, MT | Confirms the 2007/MT C11 listing fields. |

### Boundaries that remain

- The bulletin's model wording is **Versa (C11)**. It supports those Versa applications; it does not assign the separate page-level Tiida/Latio/Dodge Trazo/Venucia aliases to these individual rows.
- Table A uses `AT`, `MT` and `CVT` configuration classes plus ABS/ASCD options. Do not manufacture a gearbox-speed claim unless another source says so.
- The table lists `EL72A/B/C`, not the C11 listing's `EL72D`; likewise, it does not list `EL54E`, `ZW81C`, `ZW84B` or `EE910`. Their absence from this **P1421 service bulletin** does not disprove their application.
- The exact `EL19A` token join remains a candidate cross-reference. The Nissan bulletin identifies the ECM part number `23710-EL19A`; it does not certify that an UpRev ROM-code token `EL19A`, MasterROM membership or a decoded binary image is the same identity.
- No binary was renamed, rewritten or relabelled. No canonical UpRev ROM-code row, MasterROM group, FID, ECUID or decoded-image identity was changed.

Source: [Nissan NTB09-116 PDF](https://www.autocodes.com/uploads/nissan/NTB09-116.pdf), especially printed pages 1 and 3.

## Integration boundary

- The 213-observation, 56-column C11 firmware identifier register remains supplemental to the MasterROM/year/model index. Exact Nissan bulletin overlays are populated on 24 observations covering 24 distinct part-number suffixes.
- The separate NTB09-116 Table A crosswalk contains all 74 listed 23710 ECM part numbers (34 for 2007 and 40 for 2008/2009) and is indexed in the tool and application-context documentation.
- `nissan_master_rom_code_index.tsv`, `nissan_master_rom_groups.tsv` and `NISSAN_ROM_ID_CROSSWALK_2026-11-27.tsv` were not rewritten.
- No new MasterROM_ID was invented for the 198 unmatched ECM suffixes.
- 23701 ROM-data IDs and 31036 TCM part numbers remain separate namespaces.
- No FID, ECUID, decoded ROM SHA, firmware equivalence or per-row EPC fitment is inferred from this source.
- `nissan_external_catalogue_claims.tsv` and the generated MasterROM application-context snapshot were not changed. The firmware listing is not silently presented as an EPC application claim.

**Result:** the edited C11 firmware listing is captured and searchable in the master source register with exact crosswalk candidates and metadata conflicts exposed, while authoritative UpRev MasterROM membership remains unchanged.
