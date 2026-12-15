# WO90288 Phase 3–5 — CF48D full-corpus metadata search and DAT provenance

**Work order:** WO90288 (Phase 1 and Phase 2 complete and not repeated here)
**Status:** OPEN — this phase does not close WO90288.
**Base commit:** `03abbdfb` (Phase 2 manifest commit)
**Deliverable root:** `EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/`
**Repository:** `https://github.com/ihatealladvertising/EL19A-`

## Executive result (negative result, preserved)

- Corpus searched: **5,201,014 records** (exact match to Phase 2 manifest).
- CF48D primary-token records: `CF48D` 6,851 records / 338 sources; `1CF48D` 1,208 / 20; `6GIZ7N4` 110 / 23; `CF40A` 47 / 31. Match types are classified per field (`exact_value` / `token_boundary` / `substring`); substring hits inside hex hashes are **not** identity evidence.
- DAT candidates identified from metadata: **70** distinct `.dat` basenames. All 70 resolve to a filesystem file by basename in the Phase 1 inventory (29 basenames are ambiguous — multiple inventory paths).
- DAT candidates decode-justified under the strict rules in §4: **0**. Decoded: **0**. Exact CF48D binary matches via DAT: **0**.
- Existing-index exact-hash matches for the pinned CF48D ROM: **0** in `nissan_rom_scan_sources.tsv`, `nissan_rom_image_index.tsv`, machine DAT reprocessing, and the EVIDENCE binary inventory, apart from the reference file itself (`EVIDENCE/CF48D.bin`, SHA-256 `fceae3e6…52b04f1`). No indexed image carries the reference FID `6ZV5UN11`.
- Strong firmware relationships (non-reference): **none established**.
- Strongest available non-reference leads: two indexed 350Z images whose indexed FID equals CF48D's XML case-id token `6GIZ7N4` (`EVIDENCE/rr roms/cf43a.zip`, decoded `4a05815b…`; `EVIDENCE/rr roms/2006 Nissan 350Z Base 6MT.zip`, decoded `57df8bf0…`) — a token collision, **not** CF48D identity — plus 129 SH7058 1 MiB donor images as application/structural leads only.
- No CF48D Nissan ECM part number (`23710-*`) linked to `CF48D`/`1CF48D` by exact/boundary same-record metadata was found anywhere in the corpus or indexes. `31020-*` hits are the AT/TCM namespace and are rejected.

## 1. Inputs and integrity verification

| Input | Path | Bytes | SHA-256 | Verification |
|---|---|---:|---|---|
| Metadata corpus | `EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/repro_metadata_records.tsv.gz` | 156,707,037 | `41A72D02E0E676A3700E620D6F62564E94C1CD37E6603AE72343D073B92CA708` | MATCH to Phase 2 manifest; uncompressed 2,380,066,043 B (gzip ISIZE-exact); data records 5,201,014 = manifest |
| Phase 2 manifest | `…/repro_manifest.json` | — | — | loaded read-preserved; Phase 3–5 section appended by finalize step |
| Readable-source register | `…/repro_readable_source_register.tsv` | 6,095,751 | `65a6c3bdf9eded2da736b1f0bd88503f0a554aec5c172d2bd672a680fc128414` | present; Phase 1/2 not repeated |
| File inventory | `…/repro_file_inventory.tsv` | 5,057,821 | `fa54a7b65d2cc4b453311068743ebceccbbe57cc281d6a91368aa46918058e4a` | present; used for path/SHA resolution |
| Search anchors (43 rows) | `CF48D_SEARCH_ANCHORS.tsv` | 5,308 | `a5f75b75ed5fc62a0189bd662ddce96fc520106639afbe298c53a5aec25827ab` | all 43 tokens searched with original classifications |
| Reference ROM | `EVIDENCE/CF48D.bin` | 1,048,576 | `fceae3e61f6517b1eb287c4938984498bfa5164688c3985d98baeeaaf52b04f1` | MATCH to pinned identity |
| Reference XML | `EVIDENCE/CF48D.xml` | 17,805 | `7797437d5f86c0d45699e6ec51d802020e1e78ba96fc0c770e4413b7869994b2` | xmlid `CF48D`, ecuid `1CF48D`, caseid `6GIZ7N4` |
| DAT loader tool | `tools/sh705x_rom_loader.py` | — | see manifest | existing tool, read-only use |
| Checksum workbench | `tools/nissan_sh705x_workbench.py` | — | see manifest | existing tool, read-only use |
| Index datasets | `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/` (`nissan_rom_scan_sources.tsv` 15,274 rows; `nissan_rom_image_index.tsv` 11,292; `nissan_master_rom_code_index.tsv`; `SH7058_BIN_ROM_INVENTORY_2026-12-02.tsv` 61; `SH7058_DAT_ARCHIVE_INVENTORY_2026-12-02.tsv` 923; `DAT_COPY_BUNDLE_REPROCESSING_2026-12-14.tsv` 19; `SH7058_ECU_IDENTIFIER_CANDIDATES_2026-12-02.tsv` 694) | — | — | read-only joins only; not modified |

Corpus header: `source_path, rel_path, source_sha256, row_number, headers, raw_values, malformed, truncated, extraction_error, note` (TSV, JSON-encoded `headers`/`raw_values`). Original source files were preserved (all steps read-only).

## 2. Method — full-corpus search (`scratch/phase345_fullcorpus_search.py` v1.0.2)

Streaming single pass over the gzip corpus (hash verified first; mismatch aborts). Every record was searched; only prefiltered records were JSON-parsed.

- **Identity-specific tier (28 tokens):** `CF48D`, `1CF48D`, `6GIZ7N4`, `CF40A`, child codes `CF41A CF41B CF41D CF41E CF42A CF44B CF44C CF49A CM80A ZC070 CF44D CF50A CM30C CM32C CM40C ZH96E ZH98E ZK03C`, `CF48D.bin`, `CF48D.xml`, `CF48D.bin.lst`, `CF48D_7797437d.xml`, `CF48D_fceae3e6`, full pinned SHA-256. Substring search per parsed field; match classified `exact_value` (whole field) / `token_boundary` (`(?<![A-Z0-9])TOKEN(?![A-Z0-9])`) / `substring` (embedded, e.g. inside a hex hash or longer code). The four primary tokens are flagged `primary_identity_token=True` and counted independently.
- **Derived FID tier (1 token):** `6ZV5UN11`, extracted independently from `EVIDENCE/CF48D.bin` with `parse_nissan_metadata` (loader `LOADER60`, CPU `SH705823N`, fid_addr 16740). Searched as a boundary token; it is **not** one of the 43 anchors and is labelled `fid_derived_from_reference_bin`.
- **Context tier (3 tokens):** `350Z`, `SH7058`, `VQ35DE` — substring search, never identity evidence alone.
- **Generic-anchor tier (12 tokens):** `2401 2006 USDM Nissan Touring AT Big Nisprog 1024kb Pytrex v1.0 1048576` — exact whole-field value only (line prefilter on the exact JSON-string pattern, then verified on the parsed field). Limitation: an exact generic value occurring only inside free text of an unparsed/truncated corpus line could be missed by this tier; identity-tier substring search is unaffected.
- `rel_path` was also searched as pseudo-field `__rel_path__`. Raw values in the hits file are exact field values with TAB/CR/LF escaped (`\t`/`\r`/`\n`); values longer than 4,000 chars are capped with `raw_value_truncated_in_output=True`.
- 182 prefiltered corpus lines failed TSV/JSON parsing (truncated mega-records); they were preserved as `__unparsed_corpus_line__` snippet hits (`header_name=__unparsed_corpus_line__`, `field_index=-2`) instead of being dropped.

Result: 336,754 hit rows (3,475,114 bytes gz; SHA-256 in manifest), of which 10,682 records hit an identity/derived token across 367 source files. Full parsed fields for identity-tier records were kept in scratch (`phase345_identity_hit_records.tsv.gz`, not committed) for §3–§4.

### Per-token hit counts

Rows = hit rows in `repro_cf48d_full_corpus_hits.tsv.gz`; Recs = corpus records; Srcs = distinct `rel_path`; E/B/S = exact / boundary / substring rows. `1048576` dominates only because size columns equal it exactly in SH7058 inventories.

| Token | Tier | Rows | Recs | Srcs | E | B | S |
|---|---|---:|---:|---:|---:|---:|---:|
| 1048576 | generic_exact | 135,269 | 122,776 | 42 | 135,269 | 0 | 0 |
| SH7058 | context | 119,965 | 106,641 | 1,660 | 2,327 | 31,729 | 85,909 |
| 350Z | context | 16,405 | 15,397 | 66 | 1,511 | 14,886 | 8 |
| AT | generic_exact | 11,102 | 10,473 | 13 | 11,101 | 0 | 1 |
| VQ35DE | context | 10,867 | 8,546 | 87 | 5,585 | 5,275 | 7 |
| CF48D | **primary** | 10,797 | 6,851 | 338 | 1,707 | 7,830 | 1,260 |
| Nissan | generic_exact | 7,346 | 7,346 | 10 | 7,345 | 0 | 1 |
| Big | generic_exact | 5,767 | 5,699 | 15 | 5,766 | 0 | 1 |
| CF49A | identity | 6,111 | 2,320 | 61 | 486 | 4,209 | 1,416 |
| CF48D.xml | identity | 3,022 | 1,857 | 92 | 29 | 2,986 | 7 |
| fceae3e6…52b04f1 (full hash) | identity | 2,411 | 2,345 | 56 | 362 | 2,045 | 4 |
| 2006 | generic_exact | 1,582 | 1,199 | 35 | 1,581 | 0 | 1 |
| CF48D_fceae3e6 | identity | 1,389 | 1,389 | 10 | 0 | 1,389 | 0 |
| 1CF48D | **primary** | 1,210 | 1,208 | 20 | 395 | 804 | 11 |
| CF41E | identity | 715 | 315 | 45 | 56 | 432 | 227 |
| CF41A | identity | 589 | 267 | 24 | 5 | 342 | 242 |
| CF42A | identity | 564 | 241 | 22 | 14 | 335 | 215 |
| CF48D.bin | identity | 338 | 269 | 84 | 0 | 334 | 4 |
| CF41B | identity | 250 | 231 | 37 | 5 | 19 | 226 |
| CF44B | identity | 243 | 226 | 33 | 5 | 17 | 221 |
| 6GIZ7N4 | **primary** | 113 | 110 | 23 | 91 | 18 | 4 |
| CF41D | identity | 104 | 63 | 36 | 5 | 19 | 80 |
| CF44C | identity | 92 | 75 | 40 | 5 | 17 | 70 |
| CF40A | **primary** | 71 | 47 | 31 | 5 | 17 | 49 |
| CF44D | identity | 71 | 49 | 40 | 15 | 20 | 36 |
| CF48D.bin.lst | identity | 63 | 63 | 30 | 0 | 63 | 0 |
| CF50A | identity | 46 | 31 | 17 | 13 | 12 | 21 |
| CM40C | identity | 36 | 17 | 11 | 13 | 19 | 4 |
| CM32C | identity | 32 | 16 | 11 | 13 | 15 | 4 |
| CM30C | identity | 29 | 14 | 11 | 13 | 12 | 4 |
| 2401 | generic_exact | 27 | 27 | 24 | 26 | 0 | 1 |
| ZC070 | identity | 27 | 12 | 10 | 13 | 10 | 4 |
| CM80A | identity | 20 | 10 | 9 | 13 | 3 | 4 |
| 6ZV5UN11 (derived FID) | derived | 16 | 16 | 14 | 0 | 16 | 0 |
| ZH96E / ZH98E / ZK03C | identity | 15 ea | 6 ea | 6 ea | 12 ea | 3 ea | 0 |
| CF48D_7797437d.xml | identity | 14 | 12 | 10 | 0 | 14 | 0 |
| 1024kb, Nisprog, Pytrex, Touring, USDM, v1.0 | generic_exact | 1 ea | 1 ea | 1 ea | 0 | 0 | 1 ea |

The six generic tokens with a single substring row each occur only in the unparsed-fallback `CF48D.xml` corpus record; they have no exact-field corpus occurrence. Child-code substring rows are mostly hex-hash embeddings (e.g. `…cf41bf6f…`) or longer part-number strings — classified, not promoted.

Derived-FID records (16) all describe the reference `CF48D.bin` itself (workbench/docs); none links `6ZV5UN11` to a DAT or part number.

## 3. Identifier relationships (`repro_cf48d_identifier_relationships.tsv`, 16,769 rows)

Extracted from the 10,682 identity-tier records: same-record file references (14,599), `rel_path` token hits (1,584), `23710-*` part numbers (408), dashed part numbers (39), checksum-header values (139). Evidence classes: `explicit_same_record` 12,912; `cooccurrence_mega_field` 3,604 (donor-list summaries/serialized JSON — preserved but never identity proof); `substring_only_rejected_for_identity` 253. No `fid`-headed field relationships occurred in identity records.

Key explicit relationships (all in `repro_existing_rom_matches.tsv` M0014/M0015 and relationships file):

- Master index: `CF40A` → MasterROM `CF48D`, and `CF48D` is master, 2006 350Z VQ35DE AT, source `EVIDENCE/master rom table/uprev ecus.txt` line 68 ("CF40A, CF48D"). Sibling groups: `CF44C/CF44B → CF44D` (line 65), `CF41B/CF41A/CF41D → CF41E` (line 71).
- The only other explicit same-record CF48D↔DAT links are namespace collisions: `BLNK_9_IK_Z33160610.CSV` lines pair `31020-CF40A` with `3102075787.dat` (AT TCM), and `BLNK_9_IK_V35150525.CSV` pairs `31020-CM30C` with `3102075754.dat`. `31020-*` ≠ ECM `23710-*`.
- Hash-substring false links preserved as rejected: e.g. container SHA-256 of `237A03JK8B.dat` `1654b4821fdacf48d2b…` contains `cf48d`; decoded SHA-256 of `237107FP5B.dat` ends `…cf48d5c8285c6`. These explain most `candidate_tasks.json` child-code hits (`…cf41bf6f…` etc.).

## 4. DAT candidates, justification, and decoding (`scratch/phase345_resolve.py` v1.0.2)

Generation: every `.dat` basename referenced in an identity-tier record (70 distinct), plus inventory-stem, archive-member, and existing-index exact-hash/FID joins (none added new basenames). All 70 resolve on the filesystem by basename (ROOT-held Consult DATs); 29 basenames have multiple inventory paths (ambiguous, unresolved). Historical mass-scan status (join on filename): `DETAILED_POSITIVE;SCANNED` 36, `SCANNED` 17, `LOAD_REJECTED` 15, not in index 2 (test fixtures).

A candidate is decode-justified only by: **J1** existing index `decoded_sha256` == pinned CF48D hash; **J2** existing index FID == `6ZV5UN11`; **J3** same-record explicit link (CF48D-family token exact/boundary in a short non-hash, non-mega identity field, DAT in same/next field; serialized donor-list mega-fields over 5,000 chars are co-occurrence only); **J4** DAT filename stem contains a CF48D-family token at a boundary. TCM `31020-*` and test fixtures are rejected outright.

Outcome: **J1 0, J2 0, J4 0; J3 only for the 6 TCM `31020-*` files (rejected by namespace). Decode-justified = 0, decoded = 0, exact matches = 0.** Dispositions: `not_justified_not_decoded` 49 (mega-field co-occurrence in donor summaries such as `PROFILED_DONOR_VERSA_MATCHES`/`WO70026_summary.json`, where CF48D is one listed donor and the DAT belongs to a different donor), `rejected_substring_only_link_in_hash` 13, `rejected_namespace_collision_tcm_31020` 6, `rejected_test_fixture` 2 (`synthetic_dat_percent6.dat`, `truncated_dat_percent6.dat`). Provenance for every candidate (484 rows: 310 corpus records, 104 historical-index rows, 70 inventory rows) is in `repro_dat_candidate_provenance.tsv`; per-candidate outcomes in `repro_dat_candidate_register.tsv` and `repro_dat_candidate_decode_results.tsv` (all rows `not_decoded_no_justification` with container SHA-256/size from the filesystem/inventory).

Transparency note: an initial loose co-occurrence rule (resolver v1.0.0, superseded and not used in the published outputs) decoded 11 of the mega-field-co-occurrence DATs. All 11 proved non-CF48D: decoded FIDs `2JCS62D8` (SH705828N), `9CMCVAPD31` and `4CMCB1PDM1` (SH705520N), sizes 524,288/1,048,576, no pinned-hash match; 38 further loose-rule attempts failed in the current loader (`Hitachi ECM-CAN key recovery ambiguous` / invalid frame) although the historical index holds decoded hashes for several of those families (e.g. `237101FB1D.dat` → `017ce649…`), indicating loader-version differences. The tightened J3 rule and the historical-index joins in the register replace those exploratory decodes; no CF48D claim rests on them.

FIDs/ECUIDs/checksums for the reference (independent extraction, `parse_nissan_metadata`): FID `6ZV5UN11` @16740, loader `LOADER60` @7196, CPU `SH705823N`; internal ID string at file offset `0x2400` = `1CF48D`, at `0x2401` = `CF48D` (matches XML `internalidaddress 2401`). XML **std** checksum verified on the reference: BE32 word sum/xor over the full image excluding stored dwords reproduces sum@`0x8C38`=`0xADD2A987`, xor@`0x8C30`=`0xA9FC26D7` (workbench `ck_std OK sumt@0x08C38 xort@0x08C30`). XML **alt** checksum (sum@`0x240C`, xor@`0x2410`, range `0x2414–0x4162`): stored BE32 `0xBCA51E03`/`0xDFE3A261`; none of the trialled variants (BE32 range, BE32 zeroed-locations, BE16 range) reproduces both on the reference — recorded as unverified, not extrapolated to any candidate.

## 5. Existing EVIDENCE cross-reference

- `repro_existing_evidence_binary_inventory.tsv` (273 rows): every EVIDENCE file with a ROM-ish extension from the Phase 1 inventory, classified as full ROM image/binary (52; 12 of them exactly 1,048,576 B), DAT container (29), PDX/archive container (155), XML definition (21), A2L/DAMOS (10), other container/non-ROM (6). Family keywords are matched on the path only (limitation: most files are part-number-named, so path-keyword counts — M4R 10, Juke 9, MR18DE 5, EL19A 5, 350Z 5, CF48D 2, 8W83B 2, EL13A 2, EE310 1, EMS3110 1, 370Z 1 — understate family membership; index joins and corpus relationships carry the part-number-level cross-reference). M4R/EMS3110 artifacts (10 + 1 rows, e.g. `EVIDENCE/renault new/m4r*`, `…_EMS3110_….ols`) are inventoried and **quarantined**: they are excluded from SH7058 donors and no firmware-equivalence claim is made for them.
- `repro_existing_rom_matches.tsv` (30 rows): reference self-match (1), BIN-inventory reference row (1), substring-in-hash rejections (4: `237107FP5B.dat`, `237109BN0B.dat`, `237109PH0A.dat`, `237A03JK8B.dat`), `6GIZ7N4` indexed-FID collisions (4 rows = 2 images: `cf43a.zip` observed rom code `CF43A`, `2006 Nissan 350Z Base 6MT.zip`), master-index identifier relationships (20). `nissan_rom_identifier_links.tsv` contains **zero** CF48D-family boundary identifiers (negative result).
- Existing `.bin` metadata scan: all 33 EVIDENCE `.bin` files were parsed (`parse_nissan_metadata` + internal ID at `0x2400`); only `EVIDENCE/CF48D.bin` matches pinned hash / FID `6ZV5UN11` / internal `1CF48D`.
- `repro_sh7058_donor_candidates.tsv` (130 decoded images, all 1,048,576 B; 129 excluding the reference): historical-scan decoded images with SH7058 CPU tags (`SH705828N` 118, `SH7058` 9, platform-inferred 3), grouped by decoded SHA-256 with source DAT paths. Relationship class is `cpu_and_size_structural_only`; firmware equivalence = none. These are application/structural leads for a future overlay, not CF48D matches.

## 6. CF48D candidate shortlist and binary-overlay preparation

`repro_cf48d_candidates.tsv` (92 rows): `REF-001` pinned reference; 70 DAT candidates (§4 dispositions); `IDXIMG-001/002` the two `6GIZ7N4`-collision indexed images (application leads); `XMLDEF-001…019` grouped child-code XML definitions (19 distinct member SHA-256s from `NissanDefinitions` zip members and/or filesystem XMLs — most are 392–687 B stubs; full-size definitions are CF48D 17,805 B (`7797437d…`, identical to `EVIDENCE/CF48D.xml`), CF49A 18,156 B (`7444dd69…`, zip member) and CF49A 12,906 B (`eff5780d…`, `EVIDENCE/CF49A.xml` ×4 paths), CF41E 5,136 B, CF42A 4,353 B, CF41A 4,347 B). No child code has a ROM/DAT candidate (19 unresolved rows, one per code).

**Most promising candidate:** there is no non-reference CF48D firmware candidate. `REF-001` (`EVIDENCE/CF48D.bin`) remains the only exact CF48D binary. The strongest non-identity leads for any future DAT identification are, in order: (1) a DAT whose existing-index FID is `6ZV5UN11` or whose decoded SHA-256 is the pinned hash — none exists in the current indexes, so any newly acquired CF48D DAT must be joined by J1/J2 before decoding; (2) `IDXIMG-001/002` (350Z application + case-id token collision — useful for proving `6GIZ7N4` is not CF48D-unique, not as donors); (3) the 129-image SH7058 donor set for structural comparison only.

**Overlay preparation (XML/binary, no definitions modified or promoted):** reference facts for an independent overlay — `CF48D.xml` declares 265 `<table>` elements; the published binary scan `EVIDENCE/SH7058_CROSS_ROM_SCANS_V1/tsv/CF48D_fceae3e6.tables.tsv` has 281 data rows (`.calls.tsv` 375, `.helpers.tsv` 34); FID/loader/internal-ID/checksum anchors are in §4. ChatGPT can overlay XML declarations against the scan's table boundaries, storage widths, physical extents and child-axis placement directly from those committed files; labels/units/scalings must not be transferred without binary + reader evidence. The XML alt-checksum variant and the missing CF48D part number remain open (§7).

## 7. Unresolved references and blockers (`repro_unresolved_references.tsv`, 113 rows)

By type: conflicting container SHA-256 for same DAT basename in historical index 36; ambiguous basename with multiple inventory paths 29; substring-only links rejected 13; TCM namespace collisions 6; generic anchors occurring only in the unparsed fallback record 6; child codes with no ROM/DAT found 19; `caseid_token_collision_6giz7n4` 1; CF48D part number not found 1; XML alt checksum variant unverified 1; corpus unparsed fallback records (182 lines) 1. No decode failures exist in the final outputs because no candidate met the decode-justification rules.

## 8. Outputs, schemas, and reproduction

All outputs are under `EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/`. `rows` excludes the header; SHA-256/byte counts are recomputed in the manifest (`phase345.outputs`).

| File | Rows | Schema (fields, in order) |
|---|---:|---|
| `repro_cf48d_full_corpus_hits.tsv.gz` (3,475,114 B) | 336,754 | hit_id, source_path, rel_path, source_sha256, corpus_record_index, source_row_number, header_name, field_index, raw_value, raw_value_truncated_in_output, matched_token, token_type, token_classification, primary_identity_token, search_tier, match_type, associated_filename, record_malformed |
| `repro_cf48d_identifier_relationships.tsv` | 16,769 | relationship_id, subject_tokens, relationship_type, related_value, header_name, source_rel_path, source_sha256, corpus_record_index, source_row_number, raw_value_excerpt, evidence_class |
| `repro_dat_candidate_register.tsv` | 70 | candidate_id, dat_basename, resolved_path, archive_member_path, container_path, container_sha256_fs, container_sha256_inventory, container_size_bytes, artifact_type, justification_flags, decode_justified, justified_by, historical_mass_scan_status, historical_decoded_sha256_prefix, decoded_sha256, decoded_size_bytes, evidence_record_count, ambiguous_inventory_paths, candidate_disposition |
| `repro_dat_candidate_provenance.tsv` | 484 | candidate_id, dat_basename, evidence_source_kind, source_rel_path, source_sha256, corpus_record_index, source_row_number, header_name, matched_tokens, best_match_type, full_reference, raw_excerpt |
| `repro_dat_candidate_decode_results.tsv` | 70 | candidate_id, dat_basename, resolved_path, archive_member_path, container_sha256, container_size_bytes, member_sha256, extraction_method, decoded_sha256, decoded_size_bytes, decode_status, exact_cf48d_hash_match, size_match_1048576, fid_extracted, fid_cpu, loader_tag, ecuid_at_0x2400, internalid_at_0x2401, ascii_cf48d_offsets, ck_std_status, ck_std_sumt, ck_std_xort, xml_std_stored_sum_be32, xml_std_computed_sum_be32, xml_std_xor_match, xml_alt_stored_sum_be32, xml_alt_validation, identical_byte_fraction_vs_reference, block64k_identity_fractions, error |
| `repro_existing_rom_matches.tsv` | 30 | match_id, match_source_dataset, source_path, member_path, matching_key, match_class, decoded_sha256, container_sha256, size_bytes, fid, cpu_tag, relationship_class, disposition |
| `repro_existing_evidence_binary_inventory.tsv` | 273 | rel_path, abs_path, extension, size_bytes, sha256, detected_type, artifact_class, family_keywords_in_path, cf48d_identity_token_in_basename, is_pinned_cf48d_file |
| `repro_sh7058_donor_candidates.tsv` | 130 | decoded_sha256, decoded_size_bytes, cpu_tags, fid_tags, source_paths, source_count_in_index, container_sha256s, is_pinned_cf48d, relationship_class, firmware_equivalence_claim, quarantine_note |
| `repro_cf48d_candidates.tsv` | 92 | candidate_id, candidate_kind, original_path, container_sha256, archive_member_path, decoded_rom_sha256, decoded_size_bytes, fid, ecuid, nissan_part_number, rom_code, metadata_references, technical_comparisons, conflicts, candidate_disposition |
| `repro_unresolved_references.tsv` | 113 | unresolved_id, unresolved_type, candidate_id, subject, detail, source |
| `repro_investigation_report.md` | — | this file |
| `repro_manifest.json` | — | Phase 1/2 sections preserved + `phase345` section (inputs, scripts, outputs with SHA-256/rows/schema, results) |

Reproduction (from repo root; scripts are read-only w.r.t. inputs):

```text
python EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/scratch/phase345_fullcorpus_search.py   # v1.0.2
python EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/scratch/phase345_resolve.py             # v1.0.2
python EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/scratch/phase345_finalize.py            # manifest update
python EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/scratch/phase345_verify.py              # final verification
```

Scratch intermediates (`phase345_token_counts.json`, `phase345_identity_hit_records.tsv.gz`, `phase345_summary.json`, `inspect*.py`) are not evidence outputs; the two step scripts and finalize/verify scripts are committed for reproducibility. The full corpus and the DAT collection were not committed. No ROM, XML, A2L, LST, master-register, calibration-definition, or existing scanner/index file was modified (verification: §9 of the completion record; `git status` shows only deliverable-root changes).

## 9. Limitations and next actions for Phase 3–5 continuation

- Generic-anchor tier is exact-field only (see §2 limitation); identity-tier results are unaffected.
- DAT justification J3 rejects donor-summary mega-record co-occurrences by design; a DAT explicitly linked to CF48D only inside such a summary would need external corroboration (part-number catalogue) before decoding.
- Family cross-reference in the binary inventory is path-keyword based; part-number-named files are cross-referenced through indexes/corpus relationships instead.
- Current loader ECM-CAN key ambiguity (observed in the superseded exploratory run) vs historical decoded hashes: any future justified decode should record loader version and, if ambiguous, use the historical decoded hash only as an index claim until reproduced.
- Next: (1) independent CF48D XML↔binary overlay on `REF-001` using the committed scan TSVs (§6 anchors); (2) obtain the CF48D `23710-*` part number from an external Nissan catalogue/EPC source, then resolve `23710-<suffix>.dat` by J4/J1; (3) if a candidate DAT surfaces, decode under J1/J2 and require hash + FID + internal-ID + std-checksum agreement before declaring identity; (4) resolve the `6GIZ7N4` FID collision provenance in `EVIDENCE/rr roms/`; (5) determine the XML alt-checksum algorithm from a second SH7058 sample with known-good alt values.

**WO90288 remains OPEN.**


## 8. Follow-up — reconcile DAT basename/container-SHA ambiguity (2026-12-15)

**Disposition: all 49 distinct DAT basenames resolved by metadata joins; no new decoding performed.** This follow-up addresses only the 36 `conflicting_container_sha_for_basename_in_historical_index` rows and 29 `ambiguous_basename_multiple_inventory_paths` rows in the original unresolved register. The original `repro_unresolved_references.tsv` is preserved unchanged; this section and the separate reconciliation TSV provide the resolution overlay.

### Method and results

The join used the existing full-corpus file inventory and `nissan_rom_scan_sources.tsv`:

1. Match each unresolved basename case-insensitively to inventory `rel_path` basename and historical scan `filename`.
2. Normalize the optional leading `dat:` namespace prefix in `container_sha256`; do not alter the hexadecimal digest.
3. Require exactly one normalized historical container SHA-256 and exactly one inventory SHA-256, with exact equality.
4. For multiple inventory paths, require all path records to carry the same SHA-256 and byte size.

| Original unresolved flag | Count | Resolution |
|---|---:|---|
| Conflicting historical container SHA | 36 | All 36 reduce to one digest after removing the optional `dat:` prefix; each equals the inventory SHA-256. No genuine two-image conflict remains. |
| Multiple inventory paths | 29 | All 29 have two path records with identical SHA-256 and byte size; these are duplicate content identities with preserved path provenance. |
| Both flags | 16 | Counted in both categories above, but only once in the unique basename total. |
| **Distinct basenames** | **49** | **49/49 resolved; zero mismatches or unresolved cases in this bounded set.** |

Resolution classes in the new 49-row TSV: 20 prefix-normalization only; 13 duplicate-path identity only; 16 both conditions. Forty-two subjects already have decoded-image SHA-256 values in the historical scan source; seven have existing loader-rejection dispositions. These records were reused as-is. **No DAT was decoded again.**

### Reproducible examples

- `237101FB1D.DAT`: inventory SHA-256 `0ec7218cebf83d4a5377ffdf799ff19019ea0073df4bb5337e34b901dbedf260`. The `direct_dat_431` row stores `dat:0ec721...`; the `historical_mass_scan` row stores `0ec721...`. After namespace normalization, both equal the inventory digest. Existing decoded image SHA-256 is `017ce6492800fa39c043fb98045e4e0fb24ba437845f0435b9bbc29c33d88dc0`.
- `237108W94B.dat`: inventory contains both `237108W94B.dat` and `EVIDENCE\\237108W94B.dat`, each 540,947 bytes and SHA-256 `906e7465d949d8480eaf19d2dafdf6a4d5e756abcb5572e3585fb9c0eb62ff9e`. These are two recorded paths for identical bytes, not competing content. Existing decoded image SHA-256 is `5783e52caf76fb89739034338efa9a75b9f6ce2ddaf820fe747ab1195e25de88`.

The seven historical loader rejections remain explicit and untouched: `310364EM1C.dat`, `310364EP1B.dat`, `8201032726.dat`, `D9_BR60B.dat`, `D9_BR61B.dat`, `D9_JD08B.dat`, and `D9_JD09C.dat`. The existing scan records classify the six 310364/D9 files as TCM or transmission-side content and 8201032726 as a partial KWP calibration; none was reinterpreted as an SH705x ECU ROM.

### Published outputs

- `repro_dat_identity_reconciliation.tsv` — 49 rows, preserving unresolved IDs/types, all inventory paths and record IDs, inventory SHA/size, historical SHA forms, decoded-image hashes, scan statuses, and disposition.
- `scratch/resolve_dat_identity_reconciliation.py` — deterministic metadata-only regeneration script; it asserts exactly 49 rows and refuses to pass any non-matching case.
- `repro_manifest.json` — follow-up reconciliation inputs, method, counts, output and script Git blob identities recorded under `follow_up_reconciliation`.

**Scope boundary:** this resolves basename/container-hash bookkeeping only. It does not start the separate 19 EPC/catalogue lookups, acquire loader/reset evidence, change any prior decode or scan result, or alter the CF48D negative finding. No ROM, DAT, LST, A2L, XML, calibration data, or family-index source was modified.


## 9. First-pass public catalogue lookup for the 19 CF48D child-code labels (2026-12-15)

**Disposition: 14/19 code labels now have a public 23710-series ECM part-number candidate; five remain without a verified ECM part number. This is not a VIN-specific Nissan FAST/EPC resolution.** The complete row-level lookup matrix is `repro_child_code_public_catalogue_lookup.tsv`.

### Results

| Code group | Result |
|---|---|
| 23710-series part number located | 14 of 19 |
| No ECM part number located in this pass | 5: CF41B, CF49A, CF50A, ZH96E, ZH98E |
| Application conflict requiring resolution | CM80A |
| Supersession chains found | CF40A → CF48D; CF41A/CF41D → CF41E; CF44B/CF44C → CF44D; ZK03C → ZK03A |

The located suffixes are CF40A, CF41A, CF41D, CF41E, CF42A, CF44B, CF44C, CF44D, CM30C, CM32C, CM40C, CM80A, ZC070 and ZK03C. Source quality varies by row: several are in Nissan/Infiniti dealer catalogue pages; CF42A is supported by Japanese-market parts listings; CM80A and ZC070 have community/third-party ECU crosswalk evidence rather than a VIN-specific OEM FAST extract. The TSV identifies each source class and preserves the URLs.

### Important application boundaries

- **CF40A / CF41A / CF41D / CF41E / CF44B / CF44C / CF44D:** Nissan 350Z ECM catalogue entries. The catalogue records the supersession chains shown above; those are part-number/service-replacement relationships, not proof of byte-identical ROMs.
- **CF42A:** the located part is for Nissan Fairlady Z Z33. A Japanese used-part listing identifies a 2006 CBA-Z33, VQ35DE, 6MT example. Do not silently merge this with the US-market 350Z CF48D application.
- **CM30C / CM32C / CM40C:** Infiniti G35 ECM part numbers with different body/transmission/drive application descriptions in Infiniti parts catalogues. Keep these applications distinct.
- **CM80A:** 23710-CM80A is present in an ECU crosswalk as ROM ID 1CM80A and FID 6ZV5WN62. The application is conflicting: one forum source calls it a 2006 FX45 4.5AT / VK45DE / SH705823N; another index calls the same identifiers FX35 S50 3.5. This remains an unresolved application conflict, not a selected engine identity.
- **ZC070:** public sources associate 23710-ZC070 / ROM ID 1ZC070 / FID 5ZHUXNB1 with the 2005 Armada VK56DE application. The exact MCU identity was not independently established in this lookup.
- **ZK03C:** the public Nissan parts catalogue identifies 23710-ZK03C as superseded by 23710-ZK03A; the successor is listed for 2005–2007 Maxima SE, VQ35DE.
- **CF41B:** no 23710-series ECM part number was verified. The same suffix appears in unrelated 47660-CF41B ABS-modulator and 24820-CF41B instrument-cluster parts. These are explicit namespace collisions, not ECM matches.
- **CF49A / CF50A:** the non-OEM Nissan ROM configuration list gives 2006 350Z RevUp / China RevUp application leads, respectively, but this search did not establish a 23710-series ECM part number for either.
- **ZH96E / ZH98E:** no public 23710-series ECM part number or independent application mapping was located in this pass. Their status remains the XML child labels only.

### Why the EPC task is not closed

Nissan TechInfo describes an ECU lookup workflow using the current ECU part number, ECU TYPE-ID and EPC-linked FAST file. Nissan's reprogramming bulletin states that when the old/current ECM cannot be accessed and its part number cannot be read, the VIN is entered into the EPC to retrieve the software program part number. The public pages located here are catalogue-level evidence and cannot replace that VIN/FAST step. No donor VINs, readable ECU labels for the unresolved cases, or authenticated FAST extracts were available. Therefore, the five unmatched codes and the CM80A application conflict remain open; even the 14 located part numbers are part-number/application leads, not firmware-equivalence evidence.

The child-code list in the public CF48D XML and the third-party ROM configuration list are discovery leads. Neither source, nor a shared 23710 suffix, proves firmware equivalence to CF48D. In particular, CM80A and ZC070 point to distinct engine/application families and must remain quarantined from direct CF48D semantics.

**Next bounded action:** obtain source VINs or readable ECU labels for the five unresolved codes and CM80A, then use Nissan/Infiniti TechInfo / FAST to confirm exact 10-digit software P/N, ECU TYPE-ID, applicability and build date. Until then, keep the five rows unresolved and CM80A conflicted. No additional ROM decoding is justified by this catalogue pass alone.


## 10. Public child-definition XML metadata cross-check (2026-12-15)

A second pass inspected the public `Pytrex/NissanDefinitions` Git tree (210 entries) and fetched the exact per-code XML files that exist there. **15 of the 19 child-code labels have a per-code XML file; CM80A, ZH96E, ZH98E and ZK03C do not appear in that repository tree.** The 19-row result, including each path and Git blob SHA, is in `repro_child_code_xml_metadata_crosscheck.tsv`.

This is a third-party definition repository, not Nissan OEM documentation. Its internal `romid` fields are recorded as source claims and are not silently reconciled with directory names, parts catalogues, or other ROM lists.

### XML-defined clusters and conflicts

- **CF40A:** XML says 2006 USDM Nissan 350Z Touring AT, SH7058, caseid `6GIZ7N4`, with `rom base="CF48D"`. This agrees with the broad 350Z AT catalogue lead.
- **CF41A / CF41B / CF41D / CF41E:** XMLs say 2006 JDM Nissan 350Z Base MT, SH7058, caseid `6GIZ7N4`. CF41A/B/D use CF41E as their `rom base`; CF41E is the base/A2L definition. This is a definition-family relationship, not binary equivalence or a 23710 part-number proof.
- **CF42A:** XML says 2006 JDM Nissan Fairlady Z Base MT, SH7058, caseid `6GIZ7N4`, with `rom base="CF49A"`. This is consistent with the Japanese Fairlady Z catalogue lead.
- **CF44B / CF44C / CF44D:** XMLs say 2006 USDM Nissan 350Z AT, SH7058, caseid `6GIZ7N4`; CF44B/C use CF44D as their `rom base`.
- **CF49A:** XML says 2006 Nissan 350Z, market `Unknown(JDM?)`, submodel `Unknown`, transmission AT, caseid `6GIZ7N4`, and `rom base="A2L"`. Its XML comment lists children CF42A, CF43A and CF44A. This conflicts with the separate ROM configuration list's 2006 350Z VQ35RevUp MT description. Keep the market/transmission unresolved; do not choose one source.
- **CF50A:** XML says 2006 USDM Nissan 350Z AT, caseid `6GIZ7N4`, `rom base="CF48D"`. The separate ROM configuration list describes a 2006 China 350Z VQ35RevUp MT. This is a direct market/transmission conflict; preserve both claims.
- **CM30C / CM32C:** files are stored under `G35/`, and the public parts catalogue identifies their 23710 numbers as Infiniti G35 ECMs. However, both XMLs' internal `romid` fields say 2006 USDM Nissan 350Z AT, caseid `6GIZ7N4`, with `rom base="CF48D"`. This is an unresolved folder/catalogue-versus-internal-metadata conflict, not permission to relabel the XML or promote a G35 calibration as CF48D-equivalent.
- **CM40C:** XML says 2006 USDM Infiniti G35 Sport AT, SH7058, caseid `6ZV2RN10`, with `rom base="CF40D"`. The caseid differs from CF48D's `6GIZ7N4`; its G35 parts-catalogue application does not make it a CF48D same-case child.
- **ZC070:** file is stored under `QX56/`; internal XML says 2006 JDM Nissan QX56 Base MT, SH7058, caseid `6GIZ7N4`, with `rom base="A2L"`. The separate ROM list and aftermarket ECM catalogue instead describe a 2005 Armada VK56DE application. QX56/Armada platform similarity is not an exact application identity; retain the discrepancy.

No per-code XML was found for **CM80A, ZH96E, ZH98E or ZK03C** in this public repository snapshot. The earlier public part-number findings remain as stated in §9, but the missing XMLs and the metadata contradictions reinforce why those part numbers cannot be used as firmware-identity evidence.

### Consequence for CF48D interpretation

The XMLs show that the CF48D child-label list spans multiple definition bases and application metadata patterns: CF48D, CF41E, CF49A, CF44D, CF40D and A2L. Some records share the caseid `6GIZ7N4`; CM40C does not. These are useful definition-organization clues, but the XML repository itself contains internal application inconsistencies. **No child has been promoted to CF48D-equivalent firmware, and no calibration semantics have been transferred.**

Output: `repro_child_code_xml_metadata_crosscheck.tsv` (19 rows; 15 XML files found; 4 absent). Public source snapshot: `Pytrex/NissanDefinitions`, branch `master`, tree not truncated; individual XML Git blob SHAs are recorded row by row. No XML source was modified.


## 11. Bounded Nissan / Infiniti engine-family and ECM application context (2026-12-15)

This is a deliberately small public-catalogue context overlay prompted by the observed Nissan/Infiniti model-family relationship. It is not an expanded EPC crawl and does not modify any ROM, calibration, definition, or family-index source.

### VQ35DE: 350Z and G35

- Nissan's 2006–2007 350Z catalogue lists ECM `23710-CF48D`, replacing `23710-CF40A` and `23710-CF40D`. Its notes distinguish production date, transmission and base-model applicability. Source: https://parts.nissanusa.com/parts/nissan-engine-control-module-ecm-23710cf48d
- Infiniti's 2006 G35 powertrain catalogue separately lists `23710-CM30C` for sedan automatic 2WD and `23710-CM31C` for sedan manual without AWD; it also lists `23710-CM41C` for coupe manual. Source: https://parts.infinitiusa.com/v-2006-infiniti-g35--base--3-5l-v6-gas/electrical--powertrain-control?assembly=1
- The 2006 G35 coupe ECM catalogue identifies the VQ35DE and distinguishes additional applications, including `23710-CM32C` (4WD) and `23710-CM40C` (coupe automatic), with separate supersession chains. Source: https://www.infinitipartsdeal.com/parts-list/2006-infiniti-g35-coupe/engine_electrical/engine_control_module.html

**Interpretation:** G35 is a strong VQ35DE engine-family context donor for understanding 350Z-era Nissan powertrain systems. The ECM part numbers are not the same as CF48D, and the catalogues explicitly split by body, transmission, drivetrain and production date. This supports contextual comparison—not ECM interchangeability, firmware identity, or calibration transfer.

### VK56DE: Armada and QX56

- The 2005 Armada ECM catalogue lists `23710-ZC020` for 4WD SE and `23710-ZC060` for 4WD SE/LE, each with its own supersession. It separately lists ZH-series 2WD/4WD applications. Source: https://www.nissanpartsdeal.com/parts-list/2005-nissan-armada/engine_electrical/engine_control_module.html
- The 2004 QX56 catalogue identifies `23710-ZC070` for LE 5.6L VK56DE, replaced by `23710-ZC07A`, and separately lists `23710-ZC065` / `23710-ZC06A`. Source: https://www.infinitipartsdeal.com/oem-2004-infiniti-qx56-engine_control_module.html

**Interpretation:** Armada and QX56 are useful VK56DE-era platform-family comparators. The public catalogues show distinct ECM part-number branches; do not transfer ZC070 to Armada or assume matching software. The earlier ZC070 child-code crosswalk should be labelled QX56-supported, not Armada-confirmed.

### Machine-readable overlay and boundaries

- `repro_nissan_infiniti_family_context.tsv` contains eight bounded ECM/application rows, with source class, URL, fitment notes and an explicit `NOT_ESTABLISHED` firmware-equivalence field.
- Evidence classes are public OEM-branded parts catalogues/catalogue mirrors. These are catalogue-level fitment leads, not VIN-specific FAST extracts. Supersession means service replacement, not binary identity.
- No additional ROM/DAT decode, firmware comparison, A2L/XML promotion, or calibration-semantic transfer was performed. No CF48D candidate status changed.
- This pass does not attempt to enumerate all Nissan/Infiniti badge counterparts. It records only the two engine-family pairs relevant to the current CF48D context.


## 12. MR20 comparison workflow terminal record (2026-12-15)

GitHub Actions run `49620856615` completed successfully. The job passed the crosswalk regression tests, decoded and compared the five-DAT set with EL19A and `1TRKH1HN6`, validated that the five-DAT population was complete, and uploaded the comparison evidence.

Recorded job summary: 9 images scanned; 36 pairwise comparisons; 4,069 BB13D/9AH3E difference runs; 4,338 exact table-payload-plus-geometry matches; 5,208 structural function-profile candidates; 2 donor-definition XML leads. The run log reports the complete five-DAT set and the six-function crosswalk as present. These are comparison outputs/candidate counts, not proof that all profiles are equivalent or that donor calibration semantics transfer.

Artifact: `mr20-firmware-comparison-b851c345d05ebbd5393e5dcb17d7c7e57b34a161.zip`, 35,827,702 bytes, SHA-256 `edb8983b0512b719462deed344b7e822adca049fa75e93ca0b06d85dd7c4641e`, artifact ID `16918896511`. URL: https://github.com/ihatealladvertising/EL19A-/actions/runs/49620856615/artifacts/16918896511
