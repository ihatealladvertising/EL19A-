# MasterROM Application Context Model

**Schema:** \`nissan-masterrom-application-context-v1\`  
**Status:** Implemented additive provider, graph projection, full-corpus snapshot, exact-image observation attachment and external catalogue integration (current CI build/tests verified); broad tool-specific adoption remains  
**Parent:** \`CONTROL/CROSS_ROM_CALIBRATION_INTELLIGENCE_PLAN.md\`  
**Implementation:** \`lib/romtool/application_context.py\` and \`lib/romtool/evidence/masterrom_provider.py\`

## 1. Purpose and identity boundaries

MasterROM application context is the shared application-level organising layer for Nissan ROM analysis. It lets scanners, workbench commands, evidence graphs, A2L/XML tools and future recognition/evolution analysis identify the vehicle/ECU application in which an image was catalogued and compare that application with others.

It is not a replacement ROM identity, firmware-equivalence class or second ROM-family index.

- **ROM image identity:** decoded ROM SHA-256, already represented by the existing image/artifact identity.
- **Application identity:** exact UpRev \`MasterROM_ID\`, represented by \`masterrom:<MASTERROM_ID>\`.

Two ROMs in one MasterROM group may contain different firmware or calibration payloads. ROMs in different MasterROM groups may nevertheless share substantial code, calibration structures or behaviour.

## 2. Identifier namespaces

| Namespace | Example | Meaning |
|---|---|---|
| \`NISSAN_ECM_PART_NUMBER\` | \`23710-8J164\` | Full Nissan ECM part number |
| \`UPREV_ROM_CODE\` | \`8J164\` | UpRev ROM-code token |
| \`MASTERROM_ID\` | \`8J164\` or another master | UpRev application grouping key |
| \`NISSAN_FID\` | Binary firmware FID | Identifier detected in a decoded image |
| \`NISSAN_ECUID\` | ECU catalogue ECUID | ECU inventory identifier |
| \`ROM_IMAGE_SHA256\` | 64-hex digest | Exact decoded ROM image identity |

The 23710 prefix and its five-character suffix remain one ECM part-number identity. The suffix is only used as an exact lookup key into the UpRev ROM-code namespace. It is never retyped as a FID, ECUID or image hash.

## 2A. Manufacturer service-bulletin application evidence

A manufacturer service-bulletin table may provide a separate, part-number-level application edge without changing ROM identity. Nissan EC09-024 / NTB09-116 (2009-10-23) Table A is represented by `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/NTB09-116_VERSA_C11_MR18DE_ECM_APPLICATION_CROSSWALK.tsv` and exact-suffix overlays in `nissan_ecu_firmware_identifier_register.tsv`.

The bulletin applies to 2007–2009 Versa (C11), MR18DE only, for its stated P1421/no-drivability-symptom procedure. Table A is a current-ECM-part-number filter for that procedure, not a complete production parts catalogue. Therefore:
1. An exact match to a Table A part number supports only the application fields stated in that row.
2. A missing part number in Table A is not evidence of non-fitment.
3. The manufacturer part-number application does not prove an UpRev ROM-code token, MasterROM_ID, FID, ECUID or decoded ROM image is the same object.
4. Page-level C11 aliases such as Tiida, Latio, Dodge Trazo and Venucia names must not be copied onto Versa Table A rows; the bulletin's own model wording is Versa (C11).
5. Preserve conflicts with other source records as explicit evidence edges; do not overwrite the canonical UpRev code/group registers without an independent identity proof.

## 3. Resolution paths

Part-number path:

\`\`\`text
image.source_paths
  -> complete 23710xxxxx part number
  -> exact suffix match to ROM_ID_Normalized / ROM_ID_AsListed
  -> matched ROM-code row
  -> explicit MasterROM_ID membership
  -> MasterROM application
\`\`\`

Rules:
1. Extract only a complete \`23710\` plus five-character token at a filename/path token boundary. Preserve the raw token, normalized full part number, suffix and source path.
2. Match by exact normalized equality. No substring, prefix, model-name or chronology fallback.
3. Preserve every matching ROM-code row and every source-path occurrence.
4. Resolve through the matched code row's explicit \`MasterROM_ID\`. A master code may self-reference only when \`IsMasterROM=YES\`.
5. Keep master-code and variant-code matches distinct.
6. If one code token maps to multiple MasterROM_ID values, retain all candidates and mark the application ambiguous. Never select by row order.
7. Unmatched part numbers remain first-class searchable records.

Separate FID/ECUID path:

\`\`\`text
decoded image FID
  -> exact FID match in ECU/FID inventory
  -> inventory ECUID
  -> exact ECUID match to ROM-code catalogue
  -> explicit MasterROM_ID
\`\`\`

This is a separate typed chain, not a fallback for either ROM-code path. A missing stage remains explicitly unresolved.

Existing exact ROM-code path:

```text
family-index image identifier link (UPREV_ROM_CODE)
  -> exact normalized ROM code
  -> matched ROM-code catalogue row
  -> explicit MasterROM_ID
```

Only `EXACT_CATALOGUE_CODE_MATCH` and `EXACT_CATALOGUE_CODE_VIA_ECUID` links in the `UPREV_ROM_CODE` namespace are accepted. Prefix candidates are not promoted to application membership.

## 4. Graph identities

The shared evidence graph additionally recognises:

- \`rom_image\`: existing family-index image ID; decoded SHA-256 remains the binary key;
- \`masterrom_application\`: \`masterrom:<MasterROM_ID>\`;
- \`ecm_part_number\`: \`nissan-ecm-part:<full-part-number>\`;
- \`uprev_rom_code\`: \`uprev-rom:<normalized-ROM-code>\`;
- \`nissan_fid\`: \`nissan-fid:<FID>\`;
- \`nissan_ecuid\`: \`nissan-ecuid:<ECUID>\`.

Source records become provenance-bearing graph observations and typed references. Repeated rows remain repeated observations; shared entity nodes may be deduplicated. Application claims retain original source rows, source line, source path and URL.

## 5. Output and command contract

The provider emits:
- \`applications\`: every MasterROM_ID, retaining master-group and vehicle-catalogue claims, ROM-code membership and metadata conflicts;
- \`part_numbers\`: every distinct full 23710 identifier, exact code rows, source-path occurrences, candidate applications and resolution disposition;
- \`part_number_links\`: per-image/per-path/per-code relationships;
- \`fid_ecuid_application_links\`: separate exact FID → inventory → ECUID → ROM-code paths and unresolved stages;
- \`images\`: per-image application candidates and evidence basis, including images with no exact application link;
- \`graph_records\`: graph-ready application, identifier and membership records;
- \`summary\`, \`input_sources\` and \`context_sha256\`: population accounting and reproducibility.

Build the snapshot:

\`\`\`powershell
python tools/masterrom_application_context.py build
\`\`\`

Query it:

\`\`\`powershell
python tools/masterrom_application_context.py query --master-rom-id CD102
python tools/masterrom_application_context.py query --part-number 23710-8J164
python tools/masterrom_application_context.py query --rom-code CD102
python tools/masterrom_application_context.py query --image-id ROMIMG:...
\`\`\`

The CLI writes \`nissan_masterrom_application_context.json\` and a byte/hash-pinned manifest under the existing \`EVIDENCE/NISSAN_ROM_FAMILY_INDEX/\` directory. It does not rewrite the family index or its technical relationship scores.

The typed \`MasterRomApplicationContextProvider\` implements the shared optional-evidence provider contract. Missing or hash-mismatched sources return an explicit unavailable state, not an authoritative empty result.

## 6. Context propagation

Every tool observation attaches first to its exact ROM image. Application context is then resolved through exact source-backed membership. Results can consequently be queried by image SHA/image ID, MasterROM_ID, 23710 part number, UpRev ROM code, FID or ECUID, while preserving each identifier's namespace.

The application relationship matrix is an application-level projection of the existing technical family graph, not a replacement for it. Catalogue co-membership, engine/model/year proximity, code hashes, strict geometry overlap, shape similarity, payload matching and reader/function lineage remain separate evidence dimensions. Matrix cells count the source image-pair evidence by relationship type; they do not collapse or average independent metrics. A relationship rank may order investigation but cannot collapse these dimensions.

## 7. External catalogue expansion

New repository or public OEM/parts records can extend the provider's claim inputs. Each addition should preserve exact identifier and namespace, source URL, retrieval date, source text/field, vehicle/model/year/engine/transmission as separate claims, source revision and confidence.

Supersessions, alternatives, market variants and multiple fitments remain many-to-many claims. A public part-number listing does not automatically prove an ECM-to-FID or part-number-to-ROM-code equivalence.

### Repository C11 firmware listing — separate source register

The edited `EVIDENCE/uprev ecus.txt` contains a separate C11 firmware identifier listing. Its 213 line-level observations are preserved in `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_ecu_firmware_identifier_register.tsv`. This table records 23710 ECM part numbers, a 23701 ROM-data identifier and 31036 TCM part numbers in distinct namespaces, together with source lines, raw firmware descriptors, candidate year/engine/transmission fields and page-level vehicle aliases.

This firmware-listing source is **not** the UpRev ROM-code catalogue or an EPC application claim. An exact 23710 suffix match to an existing UpRev code is shown only as a candidate cross-reference; it does not create or change `MasterROM_ID` membership, and conflicts remain explicit. The page's vehicle aliases are page-level claims, not per-part-number fitment assignments. The current supplemental table is not silently injected into the external EPC claims ledger or used to attach applications to decoded images; that requires a separately justified source relation and exact image path/identity evidence.

## 8. Current limitations

The additive provider, typed-provider adapter, per-application image memberships, exact existing-ROM-code links, image-pair relationship enrichment, MasterROM relationship matrix, graph projection, exact-image observation attachment API and JSONL CLI are implemented. The canonical full-corpus snapshot covers 11,294 images and all 62,653 existing technical relationship rows. It contains 814 uniquely assigned images, 10 with multiple candidates, 10,470 unresolved; 306 MasterROM-pair cells; and 125,394 graph nodes / 329,438 edges with zero unmatched references. The current parser reports 8,791 distinct 23710 tokens, 780 exact code matches (624 master / 156 variant), versus the user-provided baseline of 8,684 / 774 / 620 / 154. That 107-token / six-match difference remains open for independent reconciliation by WO70120. Public catalogue expansion and broad adoption in every existing tool remain subsequent work.

No ROM binaries, family-index relationship scores, calibration Findings, A2L/XML declarations or released EL19A definitions are modified by this model.


## 9. Implementation status update — 2026-12-02

This status update supersedes the earlier pending-work wording in section 8.

The complete-catalogue build has been executed against the pinned family index, vehicle catalogue and ECU/FID catalogue. The output contains 11,294 decoded images, 2,161 MasterROM application groups, all 3,691 ROM-code rows, all 2,161 vehicle catalogue rows and all 43 ECU/FID rows.

Observed exact-link coverage:
- 8,879 source-path occurrences produced 8,791 distinct 23710 identifiers.
- 780 exact part-number-suffix-to-ROM-code matches: 624 master-code and 156 variant-code matches.
- 8,011 part numbers have no exact ROM-code match.
- 66 additional images have exact existing UPREV_ROM_CODE identifier links.
- 580 image FID → ECU/FID inventory → ECUID → ROM-code chain rows.
- 814 images have one exact application, 10 have multiple application candidates, and 10,470 have no exact application link.

The full 62,653-row technical family relationship set is retained and projected to 306 MasterROM application-pair matrix cells. There are 189 uniquely resolved image-pair application assignments, 169 ambiguous candidate expansions, and 62,295 pairs with at least one unresolved application endpoint. The graph contains 125,394 nodes and 329,438 edges, with zero unmatched graph references. These unresolved endpoints are not evidence that the ROMs are unrelated.

The user-provided part-number baseline (8,684 distinct / 774 exact / 620 master / 154 variant) differs from the current parser result (8,791 / 780 / 624 / 156). The discrepancy remains open for independent population and extraction-rule reconciliation in WO70120.

### Attach existing tool observations

Any tool output can now be annotated against the shared context by exact image identity. Each JSONL object must carry image_id or decoded_rom_sha256. Supplying both requires them to identify the same image. There is no filename, source_path, model-name, FID-text or similarity fallback.

Example:

\`\`\`powershell
python tools/masterrom_application_context.py attach --input-jsonl EVIDENCE/reader_trace/observations.jsonl --output-jsonl EVIDENCE/reader_trace/observations_masterrom.jsonl
python tools/masterrom_application_context.py attach --master-rom-id CD102 --input-jsonl EVIDENCE/reader_trace/observations.jsonl --output-jsonl EVIDENCE/reader_trace/CD102_observations.jsonl
python tools/masterrom_application_context.py attach --master-rom-id CD102 --include-ambiguous --input-jsonl EVIDENCE/reader_trace/observations.jsonl --output-jsonl EVIDENCE/reader_trace/CD102_candidates.jsonl
\`\`\`

Programmatic functions are attach_application_context, resolve_image_application_context and attach_observations_to_masterrom in lib.romtool.application_context. By default, MasterROM-scoped selection returns uniquely assigned images only. Ambiguous candidates require explicit opt-in.

### Verification

- The dedicated application-context/provider test step passed 17 tests in GitHub Actions run 46813396244.
- The aggregate suite in that run executed 349 tests and retained the same three existing failures assigned to WO70121: two stale A2L formula-parity expectations and one SH705x processor-profile golden-output mismatch.
- The full-catalogue build and artifact upload succeeded in that run as artifact 15570994537 (32,229,873 bytes; archive SHA-256 4651835004c4466f3d5e4286c4fadd7509d08126028798863fdd208eb720094e).
- Application context is now a reusable shared provider and attachment API. Existing scanner implementations have not all been changed to emit their own MasterROM-specific views yet; adoption is through the common attachment interface as each tool's output contract is integrated.


## 10. Post-2000 external Nissan catalogue extension — 2026-12-02

An additive adapter is implemented in `lib/romtool/external_nissan_catalogue.py` and is consumed optionally by the existing application-context builder/provider.

- Scope is `POST_2000_ONLY`: a source row must state an explicit year or catalogue period wholly on/after 2000. Pre-2000, cross-boundary and undated claims are excluded.
- Identifier namespaces remain separate: `NISSAN_ECM_PART_NUMBER` (23710), `NISSAN_ROM_DATA_ID` (23701), and `NISSAN_BLANK_ECM_PART_NUMBER` (23703).
- Vehicle-application nodes are distinct from `MASTERROM_ID`; external catalogue claims never create or modify MasterROM membership.
- Image attachment requires an exact complete part-number token in a source path. No suffix-only, model-name, address or structural-similarity fallback is allowed.
- Replacement claims become directed `SUPERSEDES` edges, not proof of binary identity, firmware lineage, fitment of the replaced part, or calibration equivalence.
- Duplicate source rows, EPC sections, raw dates, page URLs and retrieval dates are preserved.

The dated starter corpus covers Tiida/MR18DE, X-Trail/QR25DE, Civilian/TB45E, Qashqai/HR16DE, Murano/VQ35DE, Rogue/QR25DE, Sentra/MR20DE, Titan/VK56DE and Maxima/VQ35DE. See `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/POST_2000_NISSAN_ECM_CATALOGUE_SEED_2026-12-02.md` and `nissan_external_catalogue_claims.tsv`.

The PartSouq Tiida subset has two exact repository image path hits (237108W94B and 237108W95B). This increases attributed application metadata only and does not assert ROM equivalence. External TSV hashes are included in the provider snapshot when the file is present; its absence does not make the original MasterROM provider unavailable.


## 11. Nissan service-bulletin part-number evidence — 2026-12-02

The external application context now includes current ECM P/Ns from three Nissan North America service bulletins:
- NTB17-053a: 2016–2017 Titan (VK56VD), applied vehicles Titan/Titan XD (A61), RE7R01B transmission. Table A contains 48 P/N rows and separate 2WD/4WD variants; the printed `EX19B` is retained verbatim, not silently corrected to `EZ19B`.
- NTB18-050A: amended Table A for 2014–2017 Rogue with QR25DE (T32), a voluntary service campaign limited to certain 2014–2017 Rogue vehicles registered in Arizona or Nevada in July 2018; QR25DE; campaigns PC633 and P8325; eligibility must be confirmed through Service COMM/DBS.
- NTB20-021a: 2019–2020 named Nissan applications under campaigns PC734, PM940 and P0A05. Campaign eligibility is checked through Service COMM/DBS.

The 316 source rows cover 315 distinct ECM P/Ns. Exact full-token matches link 213 part numbers to 213 ROM-image IDs (0 overlap the EPC seed). Relation type is `SERVICE_BULLETIN_APPLICABILITY`, never `DIRECT_FITMENT`. Each row retains URL, table/page locator, explicit model year and any source-stated engine/transmission/campaign context.

Optional `drive_type` and `campaign_id` fields are part of the same TSV/provider schema. `drive_type` participates in application identity, preventing Titan 2WD and 4WD claims from collapsing together. The consolidated ledger remains `nissan_external_catalogue_claims.tsv`.


## 12. Infiniti VR30DDTT ECM claims — ITB17-050B

Added 239 exact image-path current ECM P/N observations from Infiniti bulletin EC17-031B / ITB17-050B (amended 2023-11-06):
- 2016–2018 Q50 (V37) and 2017 Q60 (CV37); applied engine VR30DDTT.
- Table A contains 264 distinct current ECM numbers; 240 appear in the indexed ROM image paths; 239 of these remain unmatched to the UpRev ROM-code crosswalk and are now included.
- Applicability requires the bulletin's stated MIL/exhaust-gas-temperature DTC condition and matching current ECM P/N. Each row remains `INFINITI_NA_SERVICE_BULLETIN` / `SERVICE_BULLETIN_APPLICABILITY`, not universal direct-fit evidence.

These 239 exact token links identify 239 additional images without overlap against the prior 215-image external catalogue set. The consolidated ledger remains `nissan_external_catalogue_claims.tsv`.


## 13. Rogue Sport and Maxima replacement claim additions

- NTB17-113 (2017-11-06): 24 current ECM P/Ns for 2017 Rogue Sport (J11), all exact image-path hits and all unmatched to UpRev. Relation: `SERVICE_BULLETIN_APPLICABILITY`, limited to the bulletin's post-soak cold-start/hesitation/misfire condition. No engine code is inferred.
- NissanPartsDeal 23710-ZX71A: explicit 2009–2011 Maxima VQ35DE fitment for ZX71A, with ZX71B and ZX71C listed as replaced numbers. The repository includes ZX71C; this is retained as a directed supersession edge only. The new part's Maxima fitment is not propagated to the old image, and no calibration equivalence is inferred.

These records are additive claims in the same external catalogue TSV/provider. The 24 Rogue Sport claims attach to 24 new ROM-image IDs; the single NissanPartsDeal lookup adds part-replacement metadata but no exact image link for ZX71A.


## 14. Further Nissan campaign part-number evidence — NTB16-073 and NTB22-006

Added 45 exact source-path claims from two campaign tables:
- NTB16-073 / R1620 (2016-07-28): 21 matches across 2015–2016 Altima, Juke, 2016 Maxima, 2015–2016 Murano, Pathfinder and Quest. Applied engines are populated only for Altima because only Altima has an explicit engine restriction in the bulletin's applied-vehicle list.
- NTB22-006 / P1A25 (2022-02-09): 24 matches across 2013–2016 Sentra (B17), California-specification SULEV only.

Both use `SERVICE_BULLETIN_APPLICABILITY`; their campaign, year and model/option constraints are retained. NTB14-104 (Versa) and NTB24-061 (Titan XD diesel) had no exact image-path hits and were not added as zero-hit claims.


## 15. Sentra NTB16-086b and Pathfinder replacement-chain evidence

- NTB16-086b (amended 2018-04-19): 10 exact, previously unlinked current-ECM P/N observations for 2013–2014 Sentra (B17), six MY2013 and four MY2014. The bulletin requires the stated hot-ambient engine-off/hesitation condition and restart ability; Table A P/N match determines whether reprogramming is needed. Engine code remains unspecified.
- NissanPartsDeal 23710-ZL93A explicitly fits 2009–2011 Pathfinder VQ40DE and replaces ZL97A/ZL93C. The corpus image token is the old ZL97A; its application is not inferred from the new part's fitment. Only a directed supersession edge is created.

These records remain in the same external catalogue ledger and MasterROM provider.


## 16. External catalogue integration build — verified 2026-12-02

The canonical external catalogue ledger is consumed by the production MasterROM application-context builder and pinned in the generated context manifest.

- Workflow run: [46896975703](https://github.com/ihatealladvertising/EL19A-/actions/runs/46896975703), head commit `8b9528a1fc7ba1f651882ce596324886a40dbc9f`; scanner, provider and synthetic regression steps succeeded.
- Artifact: `masterrom-application-context`, ID `15611009798`, archive SHA-256 `d01599b5ef5b96f3293d9f733871d386f3b64bd3ac630b081c11869af734c988`.
- Context JSON SHA-256 `26e0d7b1fa3c634b1f37172778f9c806b316560c741e91e4d5d2234965afa150`; manifest SHA-256 `5e4fe7937737e7311a6a5994b9456800b87145378499966b0e127a5c28935cbd`.
- The manifest pins `nissan_external_catalogue_claims.tsv` at 716,125 bytes / SHA-256 `801deeec5e88859f180cb31390faf9fd16025810b27b76f8011a026c80c46f47`, matching all 695 canonical claims.
- The external context contains 695 included post-2000 claims, 694 distinct part numbers, 533 exact matched P/Ns and images, 534 image-part-number rows, 49 vehicle applications and 26 directed supersession links. The provider states `masterrom_membership_changed=false`.
- Application graph manifest: 127,729 nodes / 337,766 edges; 181,679 resolved references; zero unmatched references and zero unavailable sources. JSONL output hashes and row counts match both manifests.
- PartSouq and NissanPartsDeal batch 0001 outcomes remain 20 `PAGE_UNAVAILABLE` attempts each. There were zero new claims; the canonical ledger remains unchanged.

The generated context JSON/graph are retained as the Actions artifact, not as ordinary repository blobs. The artifact retention is 30 days. This build validation does not establish calibration equivalence or physical table semantics.


## 17. Current-main provider rebuild — 2026-12-02

The current workflow run that also executed the bounded G35 matcher rebuilt and re-uploaded the MasterROM application context from the then-current main commit:

- [Workflow run 46903131456](https://github.com/ihatealladvertising/EL19A-/actions/runs/46903131456), head `558d45cec73df10e37f37d8143d16af5e563c5b9`, SUCCESS.
- Artifact `masterrom-application-context`, ID `15617880255`, 33,071,106 bytes, archive SHA-256 `1cfffa3351fe2bca5159a7768b6946ff0c4a84e6ae52a65d4c6d0eeb49d086da`; ZIP integrity passed.
- Context JSON SHA-256 `26e0d7b1fa3c634b1f37172778f9c806b316560c741e91e4d5d2234965afa150`; manifest SHA-256 `5e4fe7937737e7311a6a5994b9456800b87145378499966b0e127a5c28935cbd`.
- The manifest still pins the canonical external ledger at 716,125 bytes / SHA-256 `801deeec5e88859f180cb31390faf9fd16025810b27b76f8011a026c80c46f47`.
- Graph remains 127,729 nodes / 337,766 edges / 100,850 source records / 181,679 resolved references / zero unmatched references / zero unavailable sources. All JSONL/manifest hashes match.
- The external catalogue projection remains 695 included claims, 694 distinct part numbers, 533 exact matched images, 534 image/part-number links, 49 applications and 26 directed supersession links; `masterrom_membership_changed=false`.

The latest artifact is the preferred current-main build snapshot. It reproduces the previous verified context and graph hashes; the G35 candidate run did not introduce provider-input changes.
