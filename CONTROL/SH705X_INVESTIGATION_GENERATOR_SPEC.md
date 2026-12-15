# SH705x Deterministic Investigation Generator Specification v0.1

<!-- SPEC_META_START -->
{
  "spec_id": "SH705X_INVESTIGATION_GENERATOR_SPEC",
  "version": "v0.1",
  "status": "SPECIFICATION",
  "owner": "aistudio-sh705x-worker1",
  "work_order": "WO70074",
  "created": "2026-11-29",
  "branch": "main",
  "read_only": true,
  "llm_controls_task_creation": false
}
<!-- SPEC_META_END -->

**Status:** SPECIFICATION — read-only data/algorithm contract. It does not implement a generator, create numbered work orders, claim tasks or edit the live register.

## 1. Purpose and authority

This specification defines a deterministic, evidence-driven generator that turns SH705x/EL19A source gaps into transparent draft investigation items. An LLM may later supply non-authoritative advice, but it MUST NOT create tasks, assign IDs, select owners or control ranking. All authoritative decisions come from pinned sources and the exact rules below.

The execution base is `9f02eb422267a7151699e3a7dfaa563f88fbfc3b` with first gate line `**State:** UNLOCKED`. Every source consumed by WO70074 is pinned in `CONTROL/WO70074.md` by Git blob SHA-1, byte count and raw-byte SHA-256. Git blob SHA-1 and raw-byte SHA-256 are distinct; neither may be substituted for the other.

`CONTROL/active_work_orders.md` is the sole current source of truth for lifecycle state. `CONTROL/WO_LIVE_INDEX.md` is a generated dashboard and MUST NOT be hand-edited. The generator is read-only with respect to both.

Safety boundary: no live queue/register, work-order report, Findings, ROM/LST/BIN/A2L/XML, catalogue, canonical address register, script or CI edit. No actual numbered WO, owner, claim, scope lock or dependency assignment may be created.

## 2. Source model and freshness

Required source classes and their machine-readable anchors:

| Source class | Anchor | Join purpose |
|---|---|---|
| Structural readiness | `EVIDENCE/WO70031_EL19A_STRUCTURAL_READINESS.tsv` — 469 data rows, 73 fields | target candidate vs definition-only classes, structural/semantic/export dispositions |
| Canonical register | `EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json/.tsv` — 473 records; TSV 81 fields | numeric authority, domain, unresolved fields, conflict/export status |
| Source crosswalk | `EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/EL19A_ADDRESS_SOURCE_CROSSWALK_v1.tsv` — 3,044 rows, 26 fields | source/line/address lineage and raw record preservation |
| Findings | `FINDINGS/INDEX.md` — current FND-000029 / REC-000030 / REC-000031, plus additive FND-000030 / REC-000032 ignition-family correspondence | semantic authority; no-repeat history and corrections |
| Catalogue | `CALIBRATIONS/discovered_tables_catalog.csv` — 185 rows, 14 fields | candidate/evidence-tier links |
| Dossier | `CONTROL/WORKBENCH_DOSSIER_CONTRACT.md`, `tools/nissan_sh705x_dossier.py` — 14 mandatory envelope sections | address-domain-separated evidence projection with explicit source statuses |
| Live WO corpus | `CONTROL/active_work_orders.md`, `CONTROL/WO_LIVE_INDEX.md`, `tools/wo_registry.py` | dependency readiness, existing CLOSED/DEFERRED results, no-repeat checks |
| Synthetic boundaries | `EVIDENCE/WO70066_r1_fixture_matrix.tsv`, `tests/test_sh705x_core_regression.py`, `tests/fixtures/romtool/*` | 20 fixture IDs, 13 `REGRESSION_LOCK` and 7 `AMBIGUOUS_DEFERRED` boundaries |
| Definition progress | `CONTROL/DEFINITION_PROGRESS_POLICY.md`, `CONTROL/WORKER_PROTOCOL.md`, `CONTROL/EL19A_AXIS_COMPLETION_PLAN.md`, `CONTROL/WO70078.md`, `CONTROL/WO70083.md` | keep structural/semantic/tuning status independent; do not turn semantic-only uncertainty into HOLD; preserve 1.1 candidate boundaries |
| Ignition-family allocation | `CONTROL/WO70084.md`, `CONTROL/WO70085.md`, `CONTROL/WO70086.md`, `FINDINGS/records/FND-000030.md`, `FINDINGS/reconciliations/REC-000032.md`, `EVIDENCE/EL19A_IGNITION_FAMILY/cross_rom_payload_correspondence_v1.tsv` | no-repeat boundary for caller/query/result work and broad-family candidate ranking without donor semantic transfer |

Freshness rules:

1. Text source identity is `(original_path, git_blob_sha1, byte_count, raw_byte_sha256)`. Binary identity is `(path, byte_count, raw_byte_sha256)`.
2. Statuses are exactly `PRESENT`, `UNAVAILABLE`, `STALE`, `AMBIGUOUS`. Missing or unreadable data MUST NOT become an empty successful result.
3. A source pin differing from the current pin is `STALE`; a source with conflicting or non-unique identity is `AMBIGUOUS`; an absent source is `UNAVAILABLE`.
4. Current concrete non-`PRESENT` examples in the dossier source matrix are 4 `STALE` and 3 `AMBIGUOUS` rows (`EVIDENCE/WO70057_dossier_source_matrix.tsv`). The raw ROM, donor exact target join and optional providers remain `UNAVAILABLE`.
5. Report-era blob differences recorded in older reports are historical, not current authority; the generator MUST use the pins in the report for this execution.
6. A freshness failure produces a `G08` or `G09` gap with the exact source path and observed status; it MUST NOT suppress other gaps or invent a replacement parser.

## 3. Canonical gap classes

Nine gap classes are canonical. Order is fixed for deterministic tie-breaking.

| ID | Class | Trigger from named sources | Join keys | Required disposition |
|---|---|---|---|---|
| G01 | `missing_target_structure` | `structural_status=NO_TARGET_CANDIDATE_IN_PINNED_EXPORT` or absent target row; 178 WO70031 definition-only rows | `address_space`, `address`, `target_rom_sha256`, `source_path`, `source_line` | Preserve as definition-only/retain-for-later; do not infer absence from XML coverage |
| G02 | `unresolved_storage_geometry` | `HOLD_STRUCTURAL_CONFLICT`, conflicting width/geometry/overlap; 2 WO70031 rows at `0xD8D6`, `0xDAB6` | register address, `element_type`, widths, `dim1`, `dim2`, `byte_length`, `overlap_status`, `overlap_detail` | HOLD only for a concrete structural/integrity defect; state smallest discriminator |
| G03 | `missing_reader_query_consumer` | `runtime_status=HELPER_CALL_RECORD_PRESERVED; MECHANICS_NOT_RECONSTRUCTED`, absent query/consumer or blocked WO70006 raw-output package | call PC/helper address, `address_space`, target ROM hash, dossier section `readers_writers` | Record as enrichment; do not block raw/provisional definition inclusion |
| G04 | `address_domain_uncertainty` | ambiguous/malformed domain, `rom_ea`/`file_offset`/`ram_ea` join, global identity claim | query domain, `address_space`, `address_normalized`, translation provenance | Keep domains disjoint; unresolved global identity stays `UNRESOLVED_GLOBAL` |
| G05 | `semantic_identity_gap` | `SEMANTIC_UNRESOLVED`, unresolved FND/REC conflict, `0x08550`, `0x0924E` | `findings_record_ids`, `semantic_status`, `source_discrepancies`, canonical ID | Semantic enrichment only; no donor name/unit/conversion/physical meaning promoted |
| G06 | `donor_only_hypothesis` | donor-only lead, exact/same-geometry donor pair, `donor_crossref_hit` | donor ROM ID, donor address, target address if any, evidence class | Type as donor, non-target-proof; never populate target name/unit/axis/scaling |
| G07 | `definition_omission_hold` | definition-only row, `HOLD`, `0x0D8D6`, 185 deferred one-axis catalogue candidates | XML object ID, register/catalogue address, `export_eligibility_status` | Preserve omission/hold reason; no automatic inclusion or reopening |
| G08 | `stale_missing_source_hash` | source status `STALE`/`AMBIGUOUS`, report-era pin conflict, malformed raw row | source path, old/new blob or hash, source line | Refresh pin or retain explicit stale/ambiguous state; no field-shift repair |
| G09 | `optional_provider_unavailability` | optional provider absent, `UNAVAILABLE`, `rom_absent`, `reader_source_absent`, donor provider missing | provider ID, source path, expected hash | Explicit `UNAVAILABLE`; never empty success; no command gating on absent optional provider |

The permanent definition-progress policy remains authoritative: structural status, semantic status and tuning status are independent. A semantic or consumer gap (`G03`, `G05`, `G06`) is enrichment and is not by itself a `HOLD` reason. `INCLUDE_RAW` or `INCLUDE_PROVISIONAL` may proceed from established target structure with raw/provisional presentation.

## 4. Deterministic joins

Join order is fixed:

1. Normalize source pins and reject non-unique identities before any gap emission.
2. Join WO70031 rows to the canonical register on `(target_rom_sha256, address_space, address_normalized)` when normalized address is proven; otherwise use `(target_rom_sha256, address_space, address)` and mark domain unresolved.
3. Join crosswalk rows by `source_path`, `source_line`, `source_record_id`, `raw_address`, `parent_raw_address` and `address_normalized`; blank normalized XML columns are preserved as blank, not back-filled.
4. Join Findings by explicit FND/REC IDs in `findings_record_ids`/`findings_index_dispositions`; never infer a semantic finding from geometry alone.
5. Join catalogue rows by address, extent, storage and evidence tier; donor rows remain typed donor evidence.
6. Join live WOs by `target_scope`, explicit WO/Findings references in source text and dependency IDs. Absence of an explicit no-repeat field in v4 metadata is `NOT FOUND`; do not invent one.
7. Join dossier sections by disjoint query domain; bare addresses stay `auto`/`AMBIGUOUS` until resolved.

Address spelling is source-literal. `EVIDENCE/WO70031_EL19A_STRUCTURAL_READINESS.tsv` stores the hold addresses as `0xD8D6` and `0xDAB6`; `CONTROL/WO70083.md` and the register README use the zero-padded forms `0x0D8D6` and `0x0DAB6`. These are the same numeric SH7058 ROM addresses, not distinct objects. A generator may zero-pad for display but MUST preserve each source's literal spelling in `source_locator` and must not use zero-padding as a new discriminator.

All conflicts remain variants with explicit conflict flags. Duplicate declarations, aliases, mirrors and overlapping non-identical spans are retained separately. Unresolved meaning does not invalidate a verified numeric address, and verified numeric structure does not promote a semantic claim.

## 5. Transparent ranking

Ranking fields are integers assigned from source facts only. No model-generated score is accepted.

- `evidence_value` ∈ {0,1,2,3,4}: 0 absent/`UNAVAILABLE`; 1 donor hypothesis only; 2 prose or inherited blob reference; 3 pinned target-backed numeric fields plus source hash; 4 verified target bytes/payload in a named source.
- `dependency_readiness` ∈ {0,1,2}: 0 missing/`BLOCKED`; 1 any dependency `WAITING_DEPS`/`RESERVED` or source stale; 2 all dependencies `CLOSED` or none.
- `expected_effort` ∈ {1,2,3}: 1 bounded read-only pin/document audit; 2 bounded synthetic fixture or dossier query; 3 new scan, live-vehicle or unavailable raw output package.
- `expected_impact` ∈ {1,2,3}: 1 note-only clarity; 2 definition provenance/candidate clarity; 3 new raw/provisional definition increment or structural-integrity clearance.
- `risk_if_unresolved` ∈ {1,2,3}: 1 no correctness impact; 2 semantic/tuning ambiguity; 3 misdefinition, stale provenance or structural/integrity defect.
- `confidence` ∈ {0,1,2}: 0 conflict/`UNAVAILABLE`; 1 single pinned source; 2 corroborated by independent pinned sources.

Exact score:

`priority_score = 3*evidence_value + 4*dependency_readiness + 3*expected_impact + 2*risk_if_unresolved + confidence - 2*expected_effort`

Deterministic sort order:

1. descending `priority_score`;
2. ascending canonical `class_order` G01–G09;
3. ascending `gap_id`;
4. ascending `source_path`;
5. ascending `join_key`;
6. ascending `fingerprint` (`sha256` of the join-key JSON encoded as UTF-8 with sorted keys and compact `,` / `:` separators).

Ties MUST NOT be resolved by narrative order, model output or file mtime. The gap-model TSV stores every factor and the computed score so the sort can be reproduced.

## 6. Deduplication, supersession and no-repeat

Canonical dedup key:

`(gap_class, evidence_class, address_space, address_normalized_or_source_key, target_rom_sha256, findings_ids, source_blob_sha1, source_line_or_record_id)`

Rules:

1. Same key collapses to one canonical row; all contributing source paths/lines remain in `alternate_refs`.
2. Different gap classes at the same address remain separate rows (structure vs semantics vs definition omission).
3. `CLOSED` and `DEFERRED` results MUST NOT be reopened automatically. A candidate draft is suppressed when an existing WO/Finding has the same target scope and either an explicit `supersedes`/`no-repeat` note or the same disposed evidence key.
4. A new target-side discriminator, a corrected source hash or a material contradiction can create a new candidate, but the draft MUST state the prior CLOSED/DEFERRED reference and request human review. It MUST NOT edit the prior lifecycle or Finding.
5. Findings history is additive; superseded interpretations are retained. REC-000030/REC-000031 remain corrections, not deletions.
6. Structured v4 metadata has `NOT FOUND` no-repeat/supersession fields; the generator relies on explicit `target_scope`, report text and FND/REC notes rather than inventing metadata.

## 7. Draft work-order contract

A generated draft is a non-numbered, unassigned record with fields:

- `draft_id` (`DRAFT-...`, never a WO number), `generated_from_pins`, `gap_class`, `gap_id`;
- bounded objective (one sentence derived from the gap class and exact source);
- `inputs[]` with path, blob SHA-1 or binary hash, byte count and status;
- `target_scope[]` limited to named evidence paths; no protected target edit unless a human later authorizes it;
- `dependencies[]` with observed lifecycle status and blocked reason;
- `acceptance[]` testable checks tied to named sources;
- `stop_boundary` including unavailable states and no-inference rules;
- `findings_disposition` (`NOT REQUIRED` unless new target-side interpretation or contradiction is directly established);
- `repeat_policy` naming prior CLOSED/DEFERRED items and the discriminator required for review;
- `ranking_factors` and `priority_score`;
- `non_mutating=true`, `owner=null`, `claimed_at=null`, `branch=main` as informational only.

Drafts MUST NOT allocate IDs, claim ownership, change lifecycle, edit the register/dashboard, create FND/REC records or modify protected files.

## 8. Fixtures and acceptance tests

| ID | Test | Required result |
|---|---|---|
| A01 | Pin integrity | 56 named sources `PRESENT` at `9f02eb422267a7151699e3a7dfaa563f88fbfc3b`; blob SHA-1, byte count and raw-byte SHA-256 match the report. |
| A02 | Gap taxonomy | All nine G01–G09 classes present with trigger fields, join keys and dispositions; class order fixed. |
| A03 | Structural join | 469 WO70031 rows; 287 `READY_RAW_PROVISIONAL`, 2 `READY_ESTABLISHED_INPUTS`, 2 `HOLD_STRUCTURAL_CONFLICT`, 178 `XML_ONLY_NOT_TARGET_CONFIRMED`; 473 register records retained. |
| A04 | Conflict preservation | `0xD8D6`, `0xDAB6`, `0x0848A`, `0x0848B`, `0x08550`, `0x0924E` and malformed R1 line 71 remain explicit; no winner invented or field shifted. |
| A05 | Domain separation | `rom_ea`, `file_offset`, `ram_ea` stay disjoint; global identity remains `UNRESOLVED_GLOBAL`; no low-bit join. |
| A06 | Ranking determinism | Identical pins produce byte-identical gap model and identical `priority_score`/sort order; tie-break rule exercised. |
| A07 | Source staleness | `STALE`/`AMBIGUOUS`/`UNAVAILABLE` rows emit G08/G09 with explicit source path and status; no empty success. |
| A08 | Dependency readiness | All six WO70074 dependencies are `CLOSED`; a synthetic dependency set with `WAITING_DEPS` yields `dependency_readiness=1`, missing/`BLOCKED` yields 0. |
| A09 | No-repeat | A prior CLOSED/DEFERRED item with the same evidence key suppresses automatic draft creation; a new discriminator creates a review-only draft citing the prior item. |
| A10 | Donor boundary | Donor-only leads are `G06` with `evidence_class=donor`; FND-000030 / REC-000032 remain broad-family candidates only; no donor name, unit, conversion or physical meaning enters a target field. |
| A11 | Optional provider | Absent optional provider yields `UNAVAILABLE` and does not gate unrelated ranking or drafting. |
| A12 | Draft contract | Draft has bounded objective, inputs, scope, dependencies, acceptance, stop boundary, Findings disposition and repeat policy; `owner=null`, no number. |
| A13 | Non-mutation | Register, dashboard, work-order reports, Findings, catalogue, register, ROM/LST/A2L/XML, scripts and CI remain byte-identical. |
| A14 | Runtime floor | Python 3.10+ syntax and CI Python 3.11 compatibility; stdlib `unittest` only; no new dependency. |

WO70066/WO70067 boundaries MUST also be preserved: 13 `REGRESSION_LOCK` and 7 `AMBIGUOUS_DEFERRED` dispositions, including F04 global offset→EA, F09, F10 endian scope, F14 candidate evidence propagation, F16 failure-path manifest, F17, F19 six-field axis key and F20. The generator MUST NOT convert an `AMBIGUOUS_DEFERRED` fixture into a resolved fact.

## 9. Current status and unresolved ledger

All six dependencies (`WO70031`, `WO70051`, `WO70055`, `WO70059`, `WO70066`, `WO70067`) are `CLOSED`; WO70074 is effectively `READY`. Adjacent `WO70075` and `WO70077` are `WAITING_DEPS`, while `WO70076` is `READY`. No other lane assignment is changed by this specification.

The current definition-progress rule is also authoritative: `CONTROL/DEFINITION_PROGRESS_POLICY.md` and `CONTROL/WORKER_PROTOCOL.md` keep structural, semantic and tuning status independent. `WO70078` supplies 128 map × X/Y rows and 59 axis vectors; `WO70083` preserves the 1.0 object set in a 1.1 candidate with 53 maps / 110 axes and two `UNAVAILABLE` audit reasons (`rom_absent`, `reader_source_absent`). The generator treats these as enrichment and explicit availability states, not as permission to reopen a hold or promote a donor semantic claim.

`WO70084` → `WO70085` → `WO70086` are a user-directed Worker 2 caller/query/result sequence for the 0x09B2E / 0x09C2E / 0x09DAE ignition-family maps. FND-000030 / REC-000032 and the 11 comparison rows (P01–P09, S01–S02) plus one method note in `EVIDENCE/EL19A_IGNITION_FAMILY/cross_rom_payload_correspondence_v1.tsv` establish a broad 16×16 UBYTE family candidate with explicit target payload hashes; they do not establish Cold Octane, High Octane, High Detonation, physical ignition or knock-window semantics. WO70074 therefore emits a no-repeat `G03`/`G06` boundary instead of a new numbered investigation.

Unavailable/unresolved states to preserve:

- raw `EVIDENCE/VERSA f501.bin` — `UNAVAILABLE`; inherited hashes only;
- global `rom_ea == file_offset` — `UNRESOLVED_GLOBAL` / R5 blocker;
- WO70006 raw matcher/scanner output package — `BLOCKED`/`UNAVAILABLE`;
- donor exact target join and donor providers — `UNAVAILABLE`;
- `ram:FFFF85DF` probe — `UNRESOLVED`;
- structured v4 no-repeat/supersession fields — `NOT FOUND`;
- WO70031 in the recent-closed dashboard table — `NOT FOUND` (closure exists in lifecycle narrative, not that table);
- report-era blob conflicts — historical only; current pins govern.

## 10. Findings disposition

**FINDINGS DISPOSITION: NOT REQUIRED.**
FND: none unless a materially new target-side calibration interpretation is directly established.
REC: none unless a current Findings interpretation is materially contradicted by new target-side evidence.
Do not transfer donor names, units, conversions or physical meaning into EL19A. Any necessary Findings change must follow the additive ID-neutral draft and integration procedure.
