# WO90015 — Non-uniform candidate evidence join (2026-12-04)

**Disposition:** exact source-row reconciliation completed; evidence coverage extended; no semantic promotion.

## Source reconciliation

- Full geometry: 155,276 source rows; SHA-256 verified against `3ae7d3c7414b17ac43953ca7d44e0edfea32bfc8b9bc2c8f60274518c14c6623`.
- Candidate pairs: 1,471 (G35 715; MR18 756).
- Candidate endpoint appearances: 2,942; distinct observation IDs: 1,091.
- Source endpoint joins: 100% exact; missing/mismatched: 0.
- Observation IDs were recomputed by directly calling `lib.romtool.calibration_lineage._row_id`; all copied source fields were compared, including payload, geometry, axis storage descriptors, conflict flags and source identity.
- Candidate source archives: G35 SHA-256 `894ea029609e0651a132afdbd25d29f34895781c69ade95c0e6e991dc07f237f` (run 46907558203, artifact 15618474242; ZIP integrity passed); MR18 SHA-256 `b3584bee064465fc14c2b42ee590c25df802ad4df741bcb0a87e895aeade546d` (run 46907558203, artifact 15619112960; ZIP integrity passed).

## Evidence coverage

- Axis storage descriptors present on 577/1,091 endpoints. Raw axis bytes, decoded axis values and axis placement: 0 available in this source export.
- Exact XML crosswalk joins by decoded-ROM SHA + address + extent + payload: 9,517 endpoint-to-crosswalk rows across 228 distinct endpoints.
- XML independence classes by unique document: `{"copied_a2l": 2, "independent": 19, "inherited_xml": 2, "near_duplicate": 46}`. Repeated crosswalk fan-out is retained in the detail output; independent document counts are deduplicated by `xml_doc_id`.
- Exact-ROM Reader Trace matches: 2 endpoint observations across exact EL19A rows only; G35 matches: 0. The two EL19A endpoints fan out to 6 MR18 pair rows.
- XML geometry comparison: `{"CONFLICT": 1783, "YES": 7734}` (complete dimensional agreement / explicit conflict / incomplete). Conflicts are retained in the detail rows and never filtered into apparent agreement.
- XML-declared axis metadata (not raw target axis bytes): `{"counterpart": {"axis_detail_entries": 8462, "axis_detail_entries_with_static_values": 2486, "axis_detail_entries_with_storage_address": 5980, "crosswalk_match_rows": 6414, "distinct_endpoint_observations_with_axis_details": 225, "distinct_endpoint_observations_with_axis_storage_signature": 118, "distinct_xml_documents_with_axis_details": 69, "note": "XML-declared axis metadata only; storage addresses/static values are not raw target ROM axis bytes or target-side query proof. Duplicate declaration fan-out is retained at row level.", "rows_with_axis_details_json": 6390, "rows_with_axis_storage_signature": 4210}, "linked": {"axis_detail_entries": 4294, "axis_detail_entries_with_static_values": 1354, "axis_detail_entries_with_storage_address": 2940, "crosswalk_match_rows": 3103, "distinct_endpoint_observations_with_axis_details": 46, "distinct_endpoint_observations_with_axis_storage_signature": 26, "distinct_xml_documents_with_axis_details": 9, "note": "XML-declared axis metadata only; storage addresses/static values are not raw target ROM axis bytes or target-side query proof. Duplicate declaration fan-out is retained at row level.", "rows_with_axis_details_json": 3103, "rows_with_axis_storage_signature": 1865}}`. Storage addresses and static-value declarations remain source metadata and are not promoted to target-side query/axis proof.
- Every XML crosswalk row remains `is_target_proof=false`; XML declaration correspondence is context, not target-side calibration proof.

## Application context (separate from table semantics)

- G35 image context: `{"RESOLVED_UNIQUE_APPLICATION": 4}`. Four exact image records are resolved in WO90012's application-aware input; the 2006 MT image remains transmission-confounded against the 2003/2004 AT images, and the two 2003 images are distinct MasterROM IDs.
- MR18 image context: `{"exact_catalogue_claims_present_review_required": 1, "no_exact_vehicle_catalogue_join": 2}`. The EL19A exact catalogue row carries preserved engine/model conflicts against the documented Versa/MR18DE context (catalogue MR20DE/Sentra); EL13A and 8W83B have no exact vehicle-catalogue join. No catalogue winner is asserted as target vehicle identity.

## Cohort coverage

| Cohort | Candidate pairs | Distinct observations | XML-matched observations | Pair rows with XML match | Reader-matched observations | Axis descriptors |
|---|---:|---:|---:|---:|---:|---:|
| G35 | 715 | 465 | 194 | 376 | 0 | 157 |
| MR18 | 756 | 626 | 34 | 58 | 2 | 420 |

## Interpretation and limits

- G35/MR18 pair rows remain structural/payload hypotheses; the row join does not establish semantic equivalence, application-year causation or calibration evolution.
- XML links are split by direct-linked and counterpart sides, with source document independence preserved. `near_duplicate`, `copied_a2l` and `inherited_xml` documents are not independent votes. `counterpart_target_role` remains a donor/candidate relationship field and does not become target proof.
- Reader evidence is attached only to exact decoded-ROM SHA + address + extent + payload matches already pinned in the WO90015 checkpoint. It is not transferred across ROMs. Exactly two EL19A endpoint observations match, represented by six MR18 pair rows; both reader traces retain unresolved physical meanings.
- Application context is joined by exact selected image IDs. G35 catalogue/application fields remain source-tagged. MR18 documented-source context and exact ROM-code catalogue rows are preserved side-by-side, including conflicts; no preferred engine/model/year interpretation is chosen.
- No raw axis payload/value source is present in the pinned full-geometry export. Do not synthesize axes from table shape or donor A2Ls.
- No table names, units, conversions, calibration concepts or evolution events are promoted.

## Outputs

- `NONUNIFORM_CANDIDATE_EVIDENCE_JOIN_2026-12-04.tsv` — exactly one row per original candidate pair (1,471 rows).
- `NONUNIFORM_CANDIDATE_ENDPOINT_EVIDENCE_2026-12-04.tsv` — one row per distinct candidate observation (1,091 rows).
- `NONUNIFORM_CANDIDATE_XML_DECLARATION_LINKS_2026-12-04.tsv` — each exact crosswalk row-to-endpoint match, retaining source document and independence metadata.
- `NONUNIFORM_CANDIDATE_EVIDENCE_SUMMARY_2026-12-04.json` — denominators, hashes, coverage metrics and limitations.

## Output hashes and publication boundary

| Output | Rows | Bytes | SHA-256 |
|---|---:|---:|---|
| NONUNIFORM_CANDIDATE_EVIDENCE_JOIN_2026-12-04.tsv | 1,471 | 2,656,930 | `cd2d48656a3d5e88fc27094b10c23ef3eb5f401320ce4cbbe64f57f4ca280319` |
| NONUNIFORM_CANDIDATE_ENDPOINT_EVIDENCE_2026-12-04.tsv | 1,091 | 1,827,859 | `43f2cf3448d8fe57736e8731ea84358422f0ea708512305b1232159104d52143` |
| NONUNIFORM_CANDIDATE_XML_DECLARATION_LINKS_2026-12-04.tsv | 9,517 | 10,147,511 | `1ea4f0a0a1d04dd87cbc994907bf99c7d1d16100e4ee07671231b19ea6983f8a` |
| NONUNIFORM_CANDIDATE_EVIDENCE_SUMMARY_2026-12-04.json | — | 17,555 | `97e49f179898a9f524b3ce2ace6ac01f1852102b1ce0435866300e1902706eaf` |

Five-file ZIP bundle: `WO90015_nonuniform_evidence_join_2026-12-04.zip`, SHA-256 `e85e12aaf8a530220d8e980942f08b2df18aa730db055519293f0573069c9f3a`.

**Remote publication status:** the report and compact summary were published to `main` and read back in commit `27481d689b7776faf51ea10955c9449e7815e23b`. The three detailed TSVs are computed, validated and packaged in the ZIP, but are not yet individually committed to remote `main`. WO90015 remains IN_PROGRESS until these three paths are published and read back; the local bundle is not remote publication.
