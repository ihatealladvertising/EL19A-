# EL19A 1.0 Definition Build Contract v0.1

<!-- CONTRACT_META_START -->
{
  "contract_id": "EL19A_1_0_BUILD_CONTRACT",
  "version": "v0.1",
  "status": "SPECIFICATION",
  "target": "existing 77-object CALIBRATIONS/EL19A_1.0.xml",
  "owner": "aistudio-sh705x-worker1",
  "work_order": "WO70072",
  "created": "2026-11-29",
  "branch": "main",
  "read_only": true
}
<!-- CONTRACT_META_END -->

**Contract status:** SPECIFICATION — no implementation, regeneration or release claim is made here.  
**Baseline policy:** The selected `CALIBRATIONS/EL19A_1.0.xml` is a read-only baseline at Git blob SHA-1 `cd84845a8c8faab360cdd5ea84e8e5a9d43345db` (raw-byte SHA-256 `518f4bb06d0f6902a16b723a9a9e28bdc0ad2c37af78a46f35d43f78deea5ded`, 49,809 bytes). It MUST NOT be overwritten, patched in place or silently regenerated.

## 1. Scope and authority

This contract defines the R7 catalogue-to-definition lineage contract for the existing EL19A 1.0 user-facing candidate. It specifies:

1. one auditable build record per XML object, nested axis and held/excluded item;
2. deterministic source pinning, precedence and conflict retention;
3. a build-manifest envelope that can be checked byte-for-byte;
4. non-destructive preview/rebuild behavior;
5. the R3/R5 and WO70006 gates that must close before any implementation acceptance can claim R7 PASS.

Authority is limited to named, pinned sources. A prior report, summary, filename or narrative assertion is NOT a substitute for a required source artifact. Every consumed text source MUST be pinned by exact Git blob SHA-1; every consumed binary input MUST be pinned by exact byte count and raw-byte SHA-256. Git blob SHA-1 and raw-byte SHA-256 are distinct identifiers and MUST NOT be interchanged.

This work order is read-only specification. It does NOT modify `CALIBRATIONS/EL19A_1.0.xml`, `CALIBRATIONS/EL19A_1.0_manifest.md`, scope matrices, the canonical address register, Findings, the catalogue, ROM/LST/BIN/A2L inputs, the exporter, tools or any other lane’s lifecycle.

## 2. Current baseline facts

The pinned 1.0 XML has these source-grounded facts:

- RomRaider header: `xmlid=EL19A_1_0_UsableTuning`, `internalidaddress=0x13A98`, `internalidstring=8CMCKRN5`, `ecuid=1EL19A`, `year=2008`, `market=USDM`, `make=Nissan`, `model=Versa`, `submodel=MT`, `memmodel=SH7058`, `endian=Big`, `flashmethod=Nisprog`, `filesize=1024kb`.
- Eight scaling declarations: `Raw_UBYTE`, `Raw_UWORD`, `Raw_SWORD`, `Raw_SBYTE`, `QDSPT_Airflow_UserDisplay`, `RPM_UserDisplay`, `Percent_Reduction_UserDisplay`, `Axis_Raw`.
- 77 top-level calibration objects: 53 `3D`, 4 `2D`, 20 `1D`.
- 110 nested axis tables: 36 `X Axis`, 38 `Y Axis`, 17 `Static X Axis`, 19 `Static Y Axis`.
- The 1.0 manifest states 53 multidimensional maps + 4 ETC one-axis schedules + 20 scalar entries = 77 top-level objects.
- The exact command line, runtime version and per-output hash manifest that produced this XML are **NOT FOUND** in the named sources. WO70053 published a 73-object version (53 `3D`, 20 `1D`); WO70054 added `0xE678`, `0xE688`, `0xF3D6`, `0xF3DE` to reach 77 and recorded owner-directed display edits. `tools/romraider_xml_export.py` is preview-only (`preview_only=True`) and refuses writes into `CALIBRATIONS/`; therefore it MUST NOT be represented as the in-place 1.0 generator.

The raw target binary `EVIDENCE/VERSA f501.bin` is **UNAVAILABLE** from remote `main`. Its size, MD5 and SHA-256 may be quoted only as inherited values from pinned reports; no fresh raw-byte read is claimed.

## 3. Lineage matrix contract

`EVIDENCE/WO70072_definition_lineage_matrix.tsv` is the machine-checkable lineage artifact. It MUST be a tab-separated UTF-8 file with exactly these 32 columns:

1. `row_class` — `object`, `axis` or `held_or_excluded`.
2. `lineage_id` — unique row identifier.
3. `xml_line` — source line in the pinned 1.0 XML, or `NOT_APPLICABLE`.
4. `xml_name` — exact XML `name` attribute, or `NOT_APPLICABLE`.
5. `xml_category` — exact XML `category` attribute, or `NOT_APPLICABLE`.
6. `xml_type` — exact XML `type` attribute, or `NOT_APPLICABLE`.
7. `xml_storageaddress_raw` — exact source spelling, `STATIC_INLINE`, or an explicit address token.
8. `xml_blob_sha1` — Git blob SHA-1 of the pinned 1.0 XML.
9. `xml_sha256` — raw-byte SHA-256 of the pinned 1.0 XML.
10. `address_domain` — one of the pinned register domain values, `STATIC_INLINE`, `UNRESOLVED`, `UNAVAILABLE`, `NOT_APPLICABLE` or `NOT_EXPORTED_IN_PINNED_TARGET_CANDIDATE_SET`. It MUST NOT be inferred from low address bits or global assumptions.
11. `address_normalized` — eight-hex-digit canonical key only when proven; otherwise `UNRESOLVED`, `UNAVAILABLE` or `NOT_APPLICABLE`.
12. `target_rom_sha256` — inherited pinned target hash or `UNAVAILABLE`.
13. `register_join_status` — `JOINED_BY_address_normalized`, `NOT_JOINED_TO_CANONICAL_REGISTER` or `NOT_APPLICABLE`.
14. `canonical_register_record` — source spelling of the joined address, or `UNAVAILABLE`.
15. `register_id` — canonical register identity, or `UNAVAILABLE`.
16. `register_status` — joined validation/structural/semantic/export statuses.
17. `catalogue_join` — candidate ID, catalogue presence and evidence tiers, or `UNAVAILABLE`.
18. `findings_ids` — applicable FND/REC IDs, or `UNAVAILABLE`.
19. `scope_r1_disposition` — R1 scope disposition, or `UNAVAILABLE`.
20. `axis_role` — axis kind for axis rows; otherwise `UNAVAILABLE`/`NOT_APPLICABLE`.
21. `axis_owner_id` — parent object lineage ID for axis rows.
22. `axis_lineage_ids` — semicolon-delimited axis IDs for object rows.
23. `axis_source_kind` — `ROM_BACKED_REGISTER_JOINED`, `STATIC_INLINE_SAMPLE_INDEX`, `UNRESOLVED_ROM_ADDRESS` or `NOT_APPLICABLE`.
24. `raw_extent` — byte count, element count or `UNAVAILABLE`.
25. `storage_geometry` — storage type, endian, scaling and dimensions.
26. `payload_sha256` — pinned target payload hash where available, otherwise `UNAVAILABLE`.
27. `presentation_source` — exact pinned comment/source text or source reference.
28. `presentation_scope` — the typed presentation layer; physical units MUST NOT be promoted from donor evidence.
29. `donor_evidence_class` — `NONE` for all 1.0 rows; donor values MUST NOT populate target fields.
30. `confidence_status` — structural/semantic/export eligibility status from named sources, or `UNRESOLVED`.
31. `unresolved_fields` — explicit unresolved field list.
32. `omission_or_hold_reason` — explicit reason for held/excluded rows, otherwise `UNAVAILABLE`.

Required row invariants:

- Exactly one `object` row per top-level XML table: 77 rows; 53 `3D`, 4 `2D`, 20 `1D`.
- Exactly one `axis` row per nested XML table: 110 rows, each tied to its owning object.
- At least one `held_or_excluded` row for every explicit exclusion, blocked gate, unresolved domain or known source conflict. The current matrix has 12 such rows.
- `lineage_id` values MUST be unique.
- All XML object and axis rows MUST carry the pinned XML blob SHA-1 and raw-byte SHA-256.
- An address row MUST NOT claim a normalized address unless its domain and source join are proven. Rows whose join depends on the unresolved global `rom_ea == file_offset` question MUST remain unresolved.
- Duplicate source declarations, aliases, mirrors and overlapping non-identical spans MUST remain separate; no last-write-wins flattening is permitted.
- The malformed R1 scope row at line 71 (`0x0924E`, 18 fields for 17 columns) MUST be retained as a raw row with an explicit reason; no silent field-shift repair.

The current matrix satisfies these structural counts: 199 data rows = 77 objects + 110 axes + 12 held/excluded; join counts are 151 joined, 41 not joined and 7 not applicable; donor evidence class is `NONE` for all rows.

## 4. Per-object build record

Every future deterministic rebuild MUST emit one build record with, at minimum, these fields:

- `target_rom_path`, `target_rom_size_bytes`, `target_rom_sha256`, and MD5 only if already pinned by a named source;
- `address_domain`, `address_domain_provenance`, and `address_normalized` only when proven;
- `raw_extent_start`, `raw_extent_end_exclusive`, `byte_length`, `element_type`, `element_width_bytes`, `signedness`, `byte_order`, `byte_order_evidence`;
- `dim1`, `dim2`, `element_count`, `payload_sha256`;
- `axis_lineage_ids`, `axis_role`, `axis_source_kind`, `axis_resolution_status`;
- `catalogue_row`, `candidate_id`, `canonical_register_record`, `registry_id`, `registry_status`;
- `findings_record_ids`, `reconciliation_ids`, `scope_r1_disposition`, `scope_base_disposition`;
- `presentation_source`, `presentation_scope`, `confidence_status`, `semantic_status`, `export_eligibility_status`;
- `omission_or_hold_reason`, `unresolved_fields`, `source_lineage_join_keys`, `source_manifest_refs`.

A build record MUST be explainable solely from pinned source fields. Where a value is absent, the value MUST be `UNAVAILABLE`, `UNRESOLVED` or an explicit hold reason; it MUST NOT be blank success.

## 5. Deterministic precedence and conflict policy

Precedence is a typed-evidence policy, not a single winner-takes-all merge. Rules, in order:

1. **Target bytes first.** Verified target-byte extent, storage and payload identity outrank donor metadata, narrative labels and presentation preferences. The raw binary is currently `UNAVAILABLE`; inherited hashes do not authorize a fresh raw-byte claim.
2. **Numeric authority.** WO70051’s frozen canonical address register v1 and source crosswalk are authoritative for numeric address, address space, extent, storage and geometry. Findings/index records remain semantic authority. Register v1 is frozen; corrections require a new additive revision with old/new comparison.
3. **Conflicts retained.** Conflicting observations remain as variants plus explicit conflict flags. `0x0924E` (mDDPAPO/percent versus target correction binary enable factor), `0x08550` (coolant identity) and `0x0848A`/`0x0848B` (D/N semantics; ROM/RAM domains separated) MUST be retained with no invented winner.
4. **Scope dispositions are inputs, not promotions.** `RELEASE1_SCOPE_MATRIX.csv`, `RELEASE1_SCOPE_MATRIX_R1.csv` and `EVIDENCE/WO70045_release1_scalar_scope_reconciliation.*` contribute dispositions and conflict notes. A provisional inclusion does not become an established target fact.
5. **Findings authority is semantic only.** Applicable FND/REC IDs MUST be recorded. Structural evidence grade is never semantic confidence. Donor names, units, conversions and physical meanings are never promoted without target-side evidence.
6. **Presentation is a separate typed layer.** User-approved display instructions (for example raw×2 RPM display or ×0.78125 percentage display) may populate presentation fields only. They do not define runtime query semantics, physical domains, interpolation/clamp behavior or downstream consumers.
7. **Donor evidence cannot override target evidence.** Donor rows are `evidence_class="donor"`, `is_target_proof=False`. Donor names, units, axes, scalings, conversions and physical meanings MUST NOT populate EL19A target fields.
8. **Address domain is explicit.** `rom_ea == file_offset` is confirmed only at eight bounded anchors in WO70065 and is `UNRESOLVED_GLOBAL`. No global domain normalization is authorized; a join that depends on it remains unresolved.
9. **Missing inputs are unavailable.** A missing or stale input yields `UNAVAILABLE`/`STALE`/`AMBIGUOUS`, never an empty successful result. WO70006’s raw-output gate remains `BLOCKED`; no narrative summary may fill the missing package.
10. **Additive evolution.** Future enrichment may add rows/revisions but MUST NOT silently overwrite frozen v1 records, the 1.0 baseline or historical findings.

## 6. Build-manifest envelope

A deterministic build MUST write a manifest with schema id `el19a-definition-build-manifest-v0.1` and these fields:

- `schema_id`, `schema_version`, `build_id`, `run_id`, `deterministic_id`;
- `target`: path, size, SHA-256, MD5 only when pinned, address-domain status;
- `pinned_inputs[]`: original path, snapshot path where applicable, Git blob SHA-1 for text sources, byte count and raw-byte SHA-256; status `PRESENT`/`UNAVAILABLE`/`STALE`/`AMBIGUOUS`;
- `tool_name`, `tool_version`, `tool_source_sha256`, `python_version`, `runtime_version`, `cwd`, `environment_policy`, `exact_argv`, `exit_status`;
- `captured_stdout`: path, exists, size, SHA-256; `captured_stderr`: path, exists, size, SHA-256;
- `outputs[]`: path, exists, size, SHA-256 for every preview/provenance/validation/unresolved artifact;
- `object_counts`: top-level, `3D`, `2D`, `1D`, axes by kind, held/excluded, unique addresses;
- `validator_results`: schema id, `valid`, `errors`, `warnings`, `unavailable_evidence`, summary counts;
- `gate_status`: `R3`, `R5`, `WO70006_raw_output`, each `PASS`, `FAIL`, `BLOCKED` or `NOT_RUN`;
- `deterministic_policy`: states that wall-clock timestamps are kept in operational logs only and excluded from the deterministic payload hash so repeated runs can be byte-identical.

`deterministic_id` MUST be computed as `sha256(run_id + json_dump(deterministic_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False))`. The `run_id` MUST be derived from pinned input identities plus exact argv, not from wall-clock time. A manifest MUST be written for every producing command, including failures.

The current 1.0 file has no such manifest. Any later claim that the current file was deterministically rebuilt MUST first produce this envelope from a real attributable run; this contract does not retrofit it.

## 7. Non-destructive preview and rebuild behavior

A future implementation MUST:

1. require at least one authoritative input source and use explicit `--catalogue`/`--rom`/`--ref-index` style inputs, never implicit file discovery;
2. write only to an explicit preview output directory outside `CALIBRATIONS/`, with an explicit stem;
3. emit preview XML, provenance, validation and unresolved artifacts with per-output hashes;
4. refuse to write into `CALIBRATIONS/` or overwrite the selected 1.0 baseline;
5. compare preview object counts, header identity and per-object hashes to the baseline and report differences as changes requiring review;
6. keep provisional/unknown rows visibly labelled, or exclude them with an explicit `omission_or_hold_reason`;
7. preserve the frozen register, Findings history, scope matrices, catalogue, ROM/LST/A2L and workbook unchanged;
8. treat validator output as structural evidence only; a structurally valid XML is not a semantic or release approval.

## 8. Deterministic acceptance tests

Implementation acceptance MUST include all of the following checks. A failure or unavailable gate MUST block the affected claim; no silent bypass is allowed.

| ID | Acceptance check | Expected evidence |
|---|---|---|
| A01 | Pin audit | All 33 named text sources in WO70072’s report are `PRESENT` at the pinned commit with matching blob SHA-1, byte count and raw-byte SHA-256; raw target binary remains `UNAVAILABLE`. |
| A02 | XML identity | Baseline blob `cd84845a8c8faab360cdd5ea84e8e5a9d43345db`, raw SHA-256 `518f4bb06d0f6902a16b723a9a9e28bdc0ad2c37af78a46f35d43f78deea5ded`, 49,809 bytes, header fields and eight scalings unchanged. |
| A03 | Inventory | 77 top-level objects (53/4/20), 110 nested axes and 32 matrix columns. |
| A04 | Matrix completeness | 199 rows = 77 objects + 110 axes + 12 held/excluded; unique IDs; every axis has an owning object; every object lists its axes. |
| A05 | Join integrity | 151 joined, 41 not joined, 7 not applicable; no normalized address without a proven join; unresolved domain rows remain unresolved. |
| A06 | Conflict retention | `0x0924E`, `0x08550`, `0x0848A`/`0x0848B`, malformed R1 line 71 and Findings-revision drift remain explicit; no winner invented. |
| A07 | Donor boundary | `donor_evidence_class=NONE` for all current 1.0 rows; no donor name, unit, conversion or physical meaning populated into target fields. |
| A08 | Manifest schema | All envelope fields present; pinned inputs, tool source hash, runtime, exact argv, output hashes, counts and validator results are recorded. |
| A09 | Byte determinism | Two runs with the same pins/runtime/argv produce byte-identical preview outputs and matching `deterministic_id`; wall-clock time does not enter the hashed payload. |
| A10 | Non-destructive output | No write into `CALIBRATIONS/`; baseline blob unchanged; protected paths unchanged. |
| A11 | Validator honesty | Structural validity, errors, warnings and unavailable evidence reported separately; `rom_absent` and `reader_source_absent` remain explicit. |
| A12 | Gate enforcement | R3, R5 and WO70006 raw-output statuses recorded; implementation cannot claim R7 PASS while WO70006 is `BLOCKED` or R3/R5 are not `PASS`. |
| A13 | stdlib/runtime floor | Python 3.10+ syntax compatibility and CI Python 3.11 execution; no new dependency. |
| A14 | Findings disposition | `NOT REQUIRED`; no FND/REC created or changed by this specification. |

## 9. Gate effects and current status

- **R3 (gate 2):** requires byte-identical repeated runs and a manifest pinning container, decoded image, tool source hash, runtime, argv and every output hash. Until that is demonstrated, build status is `NOT DEMONSTRATED`.
- **R5 (gate 2):** requires numeric claims supported by target bytes or mapping evidence and documented catalogue identity/register joins. Current 1.0 has documented joins, but the raw target binary is `UNAVAILABLE`, so no fresh target-byte re-read is claimed.
- **R7 (gate 4):** requires deterministic regeneration, per-object traceability, visible provisional labels and no baseline overwrite. This contract defines the acceptance tests; it does not claim R7 implementation PASS.
- **WO70006 raw-output gate:** `BLOCKED`. Complete raw output schema, per-call R4/R5/R6 provenance, address-level inventory and per-table axes/extent list are `UNAVAILABLE`. Implementation acceptance MUST gate on a real attributable run package.

Current contract status is therefore `SPECIFICATION`: the lineage/disposition and acceptance-test contract is complete; implementation R7 acceptance remains gated.

## 10. Unresolved/unavailable ledger

| Item | Status | Consequence |
|---|---|---|
| Raw `EVIDENCE/VERSA f501.bin` in remote `main` | `UNAVAILABLE` | No fresh raw-byte verification; inherited hashes only. |
| Global `rom_ea == file_offset` | `UNRESOLVED_GLOBAL` | Eight bounded anchors only; global normalization forbidden. |
| WO70006 raw matcher/scanner output package | `BLOCKED`/`UNAVAILABLE` | R7 implementation PASS is blocked. |
| Exact argv/runtime/output manifest for current 1.0 | `NOT FOUND`/`UNAVAILABLE` | Current XML cannot be claimed as deterministically rebuilt. |
| Exporter tool version | `NOT FOUND` | Only schema names and imported data-model version are visible. |
| Findings revision alignment | Drift explicit | 1.0 manifest pins an FND-000028-era index; current index is FND-000029/REC-000030/REC-000031. |
| RomRaider GUI import | `UNVERIFIED` | No release/import claim. |
| Donor semantic transfer | `NONE` | No donor name, unit, conversion or physical meaning transferred to EL19A. |

## 11. Findings disposition

**FINDINGS DISPOSITION: NOT REQUIRED.**  
FND: none unless a materially new target-side calibration interpretation is directly established.  
REC: none unless a current Findings interpretation is materially contradicted by new target-side evidence.  
Do not transfer donor names, units, conversions or physical meaning into EL19A. Any necessary Findings change must follow the additive ID-neutral draft and integration procedure.
