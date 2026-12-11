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
| `23710-EL19A` | `EL19A → EL19A` | YES | 2008 MR18DE 5MT | 2008 Sentra MR20DE MT | Conflict: engine |
| `23710-EL52D` | `EL52D → EL52D` | YES | 2007 MR18DE 5MT | 2007 Versa MR18DE MT | Consistent on year/engine/transmission |
| `23710-EL54E` | `EL54E → EM43A` | NO | 2007 MR18DE 5MT | 2007 Versa MR18DE MT | Consistent; exact variant membership in EM43A group |
| `23710-EL72D` | `EL72D → EM49A` | NO | 2007 MR18DE CVT | 2007 Versa MR18DE CVT | Consistent; exact variant membership in EM49A group |
| `23710-ZW81C` | `ZW81C → ZW81C` | YES | 2009 MR18DE 5MT | 2010 Versa MR18DE AT | Conflict: year and transmission |
| `23710-ZW84B` | `ZW84B → EM75A` | NO | 2009 MR18DE 4AT | 2010 Versa MR18DE AT | Conflict: year |

Across the four conflicting exact joins, the source-vs-register discrepancy counts are three year conflicts, two engine conflicts and one transmission conflict. These overlap across records. The firmware page's vehicle aliases are page-level, so model names are not compared as if each alias were a row-specific vehicle assignment.

Two consequences are worth retaining:

1. An exact five-character 23710 suffix is a useful cross-reference key, but it is not sufficient by itself to assert that the part number, firmware identifier, UpRev ROM code and binary image all denote the same application. `EE910`, `EL19A` and `ZW81C` are direct examples where exact token equality coexists with conflicting source metadata.
2. `EL54E` provides a clean exact link to the **EM43A MasterROM group as a variant** (`IsMasterROM=NO`, `MasterROM_ID=EM43A`). `EL72D` similarly resolves to `EM49A`; it must not be folded into EM43A.

## EL13A discrepancy requiring separate resolution

Source line 2702 records `23710-EL13A` as `C11_08MY_MR18DE_NAM_4AT`. The repository's same-FID sibling image is named `EVIDENCE/23710-EL13A-08-C11-MR18DE-CVT.bin` (decoded SHA-256 `50acb08f0e913a048d96846b0a87da633e787627b33dfea29110bd8b5d1af54a`). This is a direct 4AT-versus-CVT description conflict. The 23710 suffix `EL13A` has no exact UpRev ROM-code row in the current crosswalk. Neither descriptor is promoted into a corrected transmission identity by this register update.

## Integration boundary

- The new 213-row table is supplemental to the MasterROM/year/model index and is now listed in the index and application-context documentation.
- `nissan_master_rom_code_index.tsv`, `nissan_master_rom_groups.tsv` and `NISSAN_ROM_ID_CROSSWALK_2026-11-27.tsv` were not rewritten.
- No new MasterROM_ID was invented for the 198 unmatched ECM suffixes.
- 23701 ROM-data IDs and 31036 TCM part numbers remain separate namespaces.
- No FID, ECUID, decoded ROM SHA, firmware equivalence or per-row EPC fitment is inferred from this source.
- `nissan_external_catalogue_claims.tsv` and the generated MasterROM application-context snapshot were not changed. The firmware listing is not silently presented as an EPC application claim.

**Result:** the edited C11 firmware listing is captured and searchable in the master source register with exact crosswalk candidates and metadata conflicts exposed, while authoritative UpRev MasterROM membership remains unchanged.
