# ReproProgramming CSV Cross-Reference & Expanded J10 `MR20DE` Cohort (`WO90292`)

## Summary

This report preserves and independently verifies the 2026-12-15 ReproProgramming CSV survey (`out/jd60b_repro_csv_xref/`) against live repository indexes, committed J10 CSVs (`REPR_1_ECM_J10_MR20_Final.csv`, `REPR_1_ECM_J10+2_MR20_Final.csv`), `EVIDENCE/master rom table/uprev ecus.txt`, `E1JD60D.dat`, and `bins.zip`.

- **Scope & Boundaries:** CSV programming-pair transitions (`source_part -> target_part -> .dat`) and UpRev master-ROM code overlaps are **application/provenance links only**—not proof of binary equivalence, ECU identity, or calibration semantics.
- **No modifications** were made to source ROMs, CSVs, DATs, XML definitions, `A2L`s, or shared `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/*` tables.

---

## 1. Survey Packet Verification & Repository Reconciliation

| Metric | Survey Packet (`run_stats.json`) | Live Repo Reconciliation | Disposition |
|---|---:|---:|---|
| Repro directory files / CSVs / DATs | `16,582` / `362` / `11,740` | External `E:\Nissan Consult\ReproProgramming` (not mounted in repo) | Preserved from hash-pinned survey packet |
| CSV data rows / master-hit rows | `71,408` / `5,808` (`1,432` codes across `17` CSVs) | `7,867` master-hit records + `800` J10-MR20 rows verified (`8,667` rows in TSV) | Reconciled in `REPROPROGRAMMING_ROW_XREF_V1.tsv` |
| Distinct `.dat` files referenced in CSVs | `8,958` (`8,958` on disk / in inventory & scan sources) | `8,958 / 8,958` found in `nissan_rom_scan_sources.tsv` (`0` missing) | `100%` repo match |
| Survey `.dat` `SCANNED` / structural profile | `6,981` / `6,981` | `6,981` / `6,981` (`0` `scan_status` diffs vs `nissan_rom_scan_sources.tsv`) | Exact match (`REPROPROGRAMMING_DAT_INVENTORY_XREF_V1.tsv`) |
| `REPR_1_ECM_J10_MR20_Final.csv` | `152` rows | `152 / 152` rows verified verbatim (`0` mismatches) | Verified against committed CSV |
| `REPR_1_ECM_J10+2_MR20_Final.csv` | `64` rows | `64 / 64` rows verified verbatim (`0` mismatches) | Verified against committed CSV |
| `REPR_1_ECM_J10_MR20_IPDM_Final.csv` | `64` rows | Not present in repo tree; all `64` survey rows match `REPR_1_ECM_J10+2_MR20_Final.csv` line-for-line | Documented discrepancy; duplicate table in survey packet |
| UpRev `MR20DE` master lines / codes | `37` codes / `20` Master IDs / `9` hits in CSVs | `20` `MR20DE` lines verified in `EVIDENCE/master rom table/uprev ecus.txt`; `nissan_master_rom_code_index.tsv` absent from checkout | Master-code index discrepancy explicitly noted |
| `E1JD60D.dat`–`E1JD67D.dat` in `bins.zip` | `8` `524,288`-B `SH705520N` images | `8 / 8` container sizes and SHA-256 hashes verified inside `bins.zip` | `100%` verified |

### Survey Packet Input Pins (`out/jd60b_repro_csv_xref/`)

- `repro_csv_xref.py`: `d77236fa3cfa172231d526823338cd77f583eb79bd34131014ecb7eef3e87c16` (`19,558` B)
- `raw/run_stats.json`: `d0b584f60818afcaf6a0d62576eaa289635de1258205e910436c1a216a57258b` (`1,895` B)
- `csv_inventory.tsv`: `0725fb9b2583abe40e5814ffe7a18b7db059473b1c9fbdc8e15f1d845147cc1e` (`18,782` B)
- `row_master_hits.tsv`: `d1c401eea3bfec5ce25f91ba2e96e813f83fcc18eb7d69649f70ce02f060c18d` (`1,319,240` B, `7,867` rows)
- `target_code_master_xref.tsv`: `efe0a1c6ebd3a747d812efc5c6ded68137f28b4be8a5f5fca0b72b7d45aca04e` (`175,611` B, `7,816` rows)
- `dat_xref.tsv`: `e794972f7d3d75b3746ff68a1e3df7ddd3e97f27b47bea8e04a0b0069d4cfe08` (`2,337,837` B, `8,958` rows)
- `j10_mr20_related_rows.tsv`: `e3a5f2ee20eb4584020b50dedbad6bd395919a7c2ab7936dff0401b276d8d38a` (`196,823` B, `800` rows)
- `mr20_dat_summary.tsv`: `b799971143c76b87fbc961fb07535865229d09e662da36349dab4823067ac624` (`15,293` B, `48` rows)
- `master_mr20_xref.tsv`: `e8a9ecd0211cd2fe119fa3210ccb37121521e768ae43e23eb1b24200a5fb7642` (`3,129` B, `37` rows)

---

## 2. Verified `JD60B -> JD60D` (`E1JD60D.dat`) Anchor

All three J10 focus CSVs establish the exact source-to-target programming transition (without implying binary equivalence between `JD60B` and `JD60D`):
- `REPR_1_ECM_J10_MR20_Final.csv` line `137`: `B|23710 JD60B|To:23710-JD60D|E1JD60D.dat|DDL2_ECM_SC001.ini|_J10_MR20DE_MT_2WD_VDC_ASCD` (verbatim from committed CSV)
- `REPR_1_ECM_J10+2_MR20_Final.csv` line `42`: `B|23710 JD60B|To:23710-JD60D|E1JD60D.dat|DDL2_ECM_SC001.ini|J10_MR20DE_MT_2WD_VDC_ASCD` (verbatim from committed CSV)
- `REPR_1_ECM_J10_MR20_IPDM_Final.csv` line `42` (survey packet): `B|23710 JD60B|To:23710-JD60D|E1JD60D.dat|DDL2_ECM_SC001.ini|J10_MR20DE_MT_2WD_VDC_ASCD` (duplicate row of `REPR_1_ECM_J10+2_MR20_Final.csv`, verified across all 64 rows).

Pinned `E1JD60D.dat` identity (`bins.zip` + `E1JD60D.dat` + `nissan_rom_image_index.tsv`):
- Container: `645,965` B, SHA-256 `bbb9408c33a1fea4f1f2378372d6d48b75f67428cf61935ee78a9a6112b26330`
- Decoded image: `ROMIMG:7af167c5d0aac16e`, `524,288` B, SHA-256 `7af167c5d0aac16e2c0d8714bea51c3d4d481cfa21a095bf2f364a96e4034c5d`, CPU `SH705520N`, FID `4CMCB1PDM1`, Loader `LOADER40`, `37` helpers, `253` tables.

---

## 3. Master-List Overlap Handling (`MR20DE`)

Nine UpRev `MR20DE` code tokens match ReproProgramming CSVs (`3HN8A`, `9SA1A`, `JD66A`, `BB13D`, `9AH2C`, `9AH3C`, `9AH3D`, `9AH3E`, `4ME6B`), with **`JD66A`** being the sole overlap in the J10 `MR20DE` focus CSVs:
- Master list description: `JD66A` (`MasterROM_ID=JD66A`, `Nissan Qashqai`, `2007`, `MR20DE`, `CVT`).
- CSV rows (`REPR_1_ECM_J10_MR20_Final.csv:143`, `REPR_1_ECM_J10+2_MR20_Final.csv:51`, `REPR_1_ECM_J10_MR20_IPDM_Final.csv:51`): `23710 JD66A -> To:23710-JD66D -> E1JD66D.dat` (`J10_MR20DE_CVT_4WD_VDC_ASCD`).
- Kept strictly as a code-level cross-reference (`JD66A` != `JD66D` binary equivalence). Note also `520` non-focus CSV rows reuse `23710` part suffixes across `M9R`, `HR16`, and `K9K` CSVs (`SHARED_CODE_OR_DAT`), confirming that suffix strings alone are not firmware identity.

---

## 4. Expanded J10 `MR20DE` Cohort & Compatible Subcohort Separation (`52` DATs)

Across the `280` J10 focus rows, `52` distinct `.dat` targets exist (`48` `MR20DE`-labelled, `4` `HR16DE`-labelled). All `48` `MR20DE` DATs decode to `524,288`-byte `SH705520N` (`LOADER40`) images, **but split cleanly into two distinct FID/firmware families** that must never be merged blindly:

1. **`COHORT_A1_4CMCB1PDM1_JD60_JD67_CLOSED_WO90290` (`8` images: `E1JD60D`–`E1JD67D`):**
   - `SH705520N`, FID `4CMCB1PDM1`, `37` helpers, `253` tables; non-RUS `J10_MR20DE` **with `ASCD`** (`MT/CVT × 2WD/4WD × VDC/no-VDC`). Byte diff **completed (`WO90290` `CLOSED`)** from `bins.zip`.
2. **`COHORT_A2_4CMCB1PDM1_JD80_JD87_NEXT_PRIORITY` (`8` images: `E1JD80D`–`E1JD87D`):**
   - Exact compatible sibling subcohort (`SH705520N`, FID `4CMCB1PDM1`, `37` helpers, `253` tables): non-RUS `J10_MR20DE` **without `ASCD`** across the same `MT/CVT × 2WD/4WD × VDC/no-VDC` grid. **Recommended immediate next byte-comparison cohort** once raw `.dat` binaries are supplied.
3. **`COHORT_B_4CMCB1PDM1_BZ14_BZ29_RUS` (`16` images: `E1BZ14C`–`E1BZ29C`):**
   - Same `4CMCB1PDM1` FID (`37` helpers, `253` tables), Russian-market (`_RUS_`) `MT/CVT × 2WD/4WD × VDC/ASCD`. Separate follow-up cohort after `JD80D`–`JD87D`.
4. **`COHORT_C_9CMCVAPD31_BR_BT_SEPARATE_FID` (`16` images: `E1BR20E`–`E1BR53E` MT, `E1BT40A`–`E1BT63A` CVT):**
   - Explicitly `MR20DE`-labelled rows only (`REPR_1_ECM_J10_MR20_Final.csv`), but carry a **different FID (`9CMCVAPD31`, `36` helpers, `265` tables)**. Must remain strictly separated from `4CMCB1PDM1` byte diffs.
5. **`EXCLUDED_HR16DE_NON_MR20DE` (`4` images: `E1BR00C`–`E1BR03C`):**
   - Lines `1–8` of `REPR_1_ECM_J10_MR20_Final.csv` carry `_J10_HR16DE_MT_2WD_*`; explicitly excluded despite sharing the `E1BR*` folder/prefix.

---

## 5. Deliverables & SHA-256 Pins

- `EVIDENCE/REPROPROGRAMMING_CSV_XREF_V1.md` (this report)
- `EVIDENCE/REPROPROGRAMMING_ROW_XREF_V1.tsv` (`8,667` rows, SHA-256 `7302cef8d46583d67e76bcf2e521c46c4b8dd22b310f4c8f59703224c2e8cf95`)
- `EVIDENCE/REPROPROGRAMMING_DAT_INVENTORY_XREF_V1.tsv` (`8,958` rows, SHA-256 `b820a3806c33366d03d96e093a42ef564876267c9c25e87d63786bc5e8d3a550`)
- `EVIDENCE/J10_MR20DE_EXPANDED_COHORT_V1.tsv` (`52` rows: `48` `MR20DE` + `4` `HR16DE` controls, SHA-256 `2e8ef9bf03cf8eacffaf0217dd37a59d3b8a2f4c20a9c81f830da72b1bda24f2`)

## Verification Command

```bash
python3 out/jd60b_repro_csv_xref/build_wo90292_deliverables.py
```
