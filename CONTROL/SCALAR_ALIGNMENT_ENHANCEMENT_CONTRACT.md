# SCALAR_ALIGNMENT_ENHANCEMENT_CONTRACT — donor-independence and scalar-alignment safeguards

**Contract version:** `spec:sh705x-scalar-alignment-safeguards-v1.0.0` — 2026-11-29 (WO70060).  
**Projection of:** `spec:sh705x-datamodel-v1.0.0` (`CONTROL/SH705X_DATA_MODEL_SPEC.md`) and `spec:sh705x-workbench-dossier-v1.0.0` (`CONTROL/WORKBENCH_DOSSIER_CONTRACT.md`). This is a read-only evidence-handling contract, not a second canonical store and not an implementation.  
**Authority:** `CONTROL/WO70060.md` (scope and stop conditions), D4–D11 of `CONTROL/SH705X_ARCHITECTURE_RECONCILIATION.md`, and `EVIDENCE/WO70060_scalar_alignment_acceptance.tsv` (10-case machine-readable matrix).  
**Implementer:** Worker 2. This contract does not implement, register or close any work order.

---

## 1. Standing and non-authorizations

- Read-only analysis only. No ROM scan, instruction re-decode, A2L/XML/calibration/Findings/workbook/donor-index edit, no new corpus extraction and no recursive decode of `EVIDENCE/`.
- Do not repeat WO70015/WO70032 audits, WO70049 extraction or the WO70057 source inventory. Reuse pinned outputs and the current scalar-alignment/Release 1/fragment artefacts named by WO70060.
- One canonical relational A2L parser (`tools/romraider_ref_index.py`, D10) and one canonical identity rule: exact XML `romid/ecuid` → decoded ROM primary FID, plus decoded ROM SHA-256. No filename, prefix, model label, address order or shared A2L/layout alone establishes independence.
- Donor evidence is always typed `evidence_class="donor"`, `is_target_proof=false`; it cannot set target semantics or semantic confidence.
- Every source reports `PRESENT` / `UNAVAILABLE` / `STALE` / `AMBIGUOUS` with reason and both hash identities where relevant:
  - **Git blob SHA** (`git rev-parse HEAD:<path>`) identifies the committed/normalized object.
  - **Raw-byte SHA-256** identifies the worktree/manifest bytes.
  - Decoded-image SHA-256, container SHA-256, payload SHA-256 and Git blob SHA-1 are distinct namespaces; never compare or substitute one for another.
  - A disagreement is reported, not silently resolved. Empty rows are not absence proofs unless the source was validated and query-complete.
- Target-byte match, structural scanner match, donor agreement and proven target semantics are four separate fields. Donor agreement never implies target proof.

## 2. Current workflow facts to preserve

- Current input `EVIDENCE/EL19A_scalar_alignment_v2.tsv` has 2,680 data rows, 9 columns and header `symbol description v6_addr size el19a_addr el19a_value tier conversion function_group`; declared sizes are 1, 2 and 4. The legacy 11-column TSV and its XML fragment are superseded and must not be silently mixed into a new run.
- Current `EVIDENCE/EL19A_scalars_A2L_aligned_v2_fragment.xml` has 900 `<table>` elements, 900 `<scaling>` elements and 900 unique addresses; its L4 comment defines Tier A as three-donor agreement, Tier B as V6 plus one other, and names/units as donor A2L hypotheses.
- `EVIDENCE/EL19A_scalar_alignment_audit_2026-11-27.json/.tsv` records 2,660 one/two-byte `MATCH` rows, 20 `UNRESOLVED_SIZE4_TYPE_CONVERSION` rows, zero `MISMATCH`, 1,493 scanner exact-width matches, 900 exact XML address hits, 64 repeated target addresses and 165 extra rows from repetition.
- 42 rows have a scanner candidate at the address but no exact-width match; current evidence calls this `unknown_element_width`, not a typed width conflict.
- `EVIDENCE/WO70045_release1_scalar_scope_reconciliation.tsv` has 261 scope rows, 254 unique addresses, 254 `INCLUDE` and 7 `EXCLUDE` rows, and 12 alignment intersections (A7/B0/C5). Collision examples at `0x09B2E`, `0x09C2E`, `0x09DAE` and `0x0E904` are retained with `xml_address_collision_objects`; no winner is selected.
- `tools/romraider_scalar_alignment.py` is library-only: `audit_scalar_alignment(rom, alignment_tsv, *, xml_fragment=None, catalogue=None, catalogue_path=None)` accepts one alignment TSV, one optional XML fragment and one optional catalogue per invocation. `tools/nissan_sh705x_workbench.py` exposes `scalar-alignment-audit` with `--rom`, `--alignment`, optional `--xml-fragment`/`--catalogue` and required `--out-prefix`.
- The tool joins by exact integer address, compares unsigned big-endian bytes for sizes 1/2, records size 4 as `UNRESOLVED_SIZE4_TYPE_CONVERSION`, records other widths as `UNRESOLVED_UNSUPPORTED_WIDTH`, requires both `element_width_bytes == size` and `in_bounds is True` for scanner exact-width support, copies donor tier/name/unit/conversion as hypotheses, and counts repeated addresses without voting or conflict resolution.
- Stale pins are evidence, not authority: five raw `git hash-object` values disagree with HEAD blob IDs (line-ending normalization); `CONTROL/WO70032.md` L40 records a stale audit-TSV SHA; three WO65324 manifests declare stale output SHAs; `EVIDENCE/WO70045_release1_scalar_scope_reconciliation.json` L6 records a stale scope-matrix blob. Report both identities with `STALE`/`AMBIGUOUS`; never pick one silently.

## 3. Versioned multi-donor record envelope

Produce one record per **declaration** (not per winner), keyed by `record_id = sha256(source_id + source_line + declaration_index + raw_record)`. Required sections:

| # | Section | Required fields | Rule |
|---|---|---|---|
| 1 | `envelope` | `spec_id`, `output_schema_version`, `contract_version`, `run`, `source_manifest[]` | `run` = `run:<tool>#<version>#<input_sha256>`; manifest rows pin path, Git blob SHA, raw SHA-256, schema, status and reason |
| 2 | `target_anchor` | `query`, `address_domain`, `normalized_address`, `file_offset`, `rom_ea`, `ram_ea`, `target_bytes`, `width_bytes`, `extent`, `target_validation_status` | `file_offset`, `rom_ea` and `ram_ea` are disjoint; null fields explicit; bare tokens produce separate candidates or `AMBIGUOUS`; never low-bit join |
| 3 | `declarations[]` | `declaration_id`, `source_id`, `source_path`, `source_blob`, `source_line`, `donor_id`, `rom_sha256`, `fid`, `a2l_sha256`, `name`, `unit`, `scaling`, `address`, `address_domain`, `width_bytes`, `extent`, `raw_record` | every A2L/image declaration preserved verbatim; no de-duplication |
| 4 | `identity_evidence[]` | `evidence_id`, `kind`, `match_basis`, `value`, `source_anchor`, `independent` | kinds: `exact_xml_ecuid_fid`, `decoded_rom_sha256`, `payload_sha256+byte_length`, `shared_a2l`, `shared_layout`, `filename`, `address_order`; only the first two can support independence, and only with distinct decoded SHA |
| 5 | `correlation_groups[]` | `group_id`, `member_ids[]`, `basis`, `vote_weight`, `reason` | exact SHA duplicates and shared-A2L/layout images collapse to one vote group; members remain separate rows |
| 6 | `alignment_rows[]` | `row_id`, `declaration_id`, `target_byte_match`, `scanner_match`, `xml_fragment_hit`, `release1_scope_disposition`, `width_status`, `comparison_status`, `collision_flag`, `semantic_status` | each field independently populated; UNKNOWN never coerced to yes/no |
| 7 | `aggregation[]` | `tier`, `vote_members[]`, `vote_count`, `demoted`, `demotion_reason`, `selected_winner` | `selected_winner` always null; collisions/dependent images demote the tier |
| 8 | `acceptance[]` | `case_id`, `category`, `anchor`, `observed`, `required_disposition`, `vote_eligible` | one row per WO70060 acceptance matrix case |
| 9 | `unresolved[]` | `item_id`, `reason`, `handoff` | ambiguous identity, unresolved 4-byte comparison, absent/unlinked A2L → explicit unresolved; never guessed |

`deterministic_id = sha256(run_id + json.dumps(output, sort_keys=True, separators=(",", ":")))`. Repeated runs with identical inputs/arguments are byte-identical.

## 4. Donor independence rule

1. **Independent donor** requires BOTH an exact XML `romid/ecuid` → decoded ROM primary-FID link AND a distinct decoded ROM SHA-256 from every other vote member. Record the exact source line and Git blob for each.
2. **Exact duplicate image** = same decoded ROM SHA-256 (or identical payload SHA plus byte length where the manifest defines it). Collapse to one correlation group; keep both member rows and any calibration-region difference; vote weight 1 for the group.
3. **Same-A2L / shared layout** = same A2L Git blob SHA or declared layout signature over the pre-indexed corpus. One correlation group, vote weight 1, never automatic independence.
4. **>95% near-duplicate** under a named same-length byte/code-window method is a **review trigger only**, not identity proof. Keep exact SHA identity, separate images and calibration-region differences; do not count correlated images as independent votes without independent identity evidence.
5. **Filename, prefix, model label, address order or A2L mention alone** produce `independent=false` with reason; they may be typed leads but never votes.
6. A target decoded SHA present only as a pinned target (not in `donor_roms`) cannot serve as a donor vote. All reference-index rows remain `evidence_class="donor"`, `is_target_proof=false`; M4R rows are `cross_arch_donor` with `sh705x_compatible=false`.
7. FID reuse is not target proof: FID `8CMCKRN5` also appears on EL13A donor decoded SHA `50acb08f…`; only pinned decoded SHA `bfe037e8…` marks the EL19A target. The current real corpus has `docs_linked_exact_fid=0` and `EXTRACTED=0`; the exact ECUID→FID positive path is exercised only by the synthetic test at `tools/test_romraider_ref_index.py:435`.
8. Identity ambiguity is excluded from independence voting and remains explicit in `unresolved[]`.

## 5. Scalar alignment mapping

For each current alignment row, join in this order and keep every hit:

1. **Target byte comparison** — exact normalized ROM file offset/ROM EA and raw bytes from pinned target evidence; `target_byte_match` is `MATCH` / `MISMATCH` / `UNRESOLVED`.
2. **Scanner candidates** — join by exact normalized address plus `candidate_id`/`identity_key`; structural match is a separate field. Exact-width support requires `element_width_bytes == declared_size` and `in_bounds is True`.
3. **XML fragment hits** — join by exact normalized `storageaddress`/address and declaration fields; record source line/Git blob and donor typing. Tier A/B/C and names/units/scaling remain hypotheses.
4. **Release 1 scope** — join by `row_index`, normalized `address` and `evidence_links`; preserve current blobs and flag stale pins rather than choosing one.
5. **Width/extent** — compare declared width and extent; unsupported widths and unresolved 4-byte comparisons stay `UNRESOLVED` and never become `MATCH` by truncation, padding or sign choice.
6. **Address collisions** — any two declarations sharing the same target address but different identity/layout set `collision_flag=true`; retain all rows, demote the encompassing aggregate tier and set `selected_winner=null`. Never pick by count or alphabetic order.

## 6. Bounded 0x848A / 0x848B / 0x8550 checks

Only these fields are in scope: address domain, target bytes, width/extent and directly supported structure.

| Address | Domain and target bytes | Width / extent | Directly supported structure / anchor | Boundary |
|---|---|---|---|---|
| ROM file offset `0x0848A` | `file_offset`, raw UBYTE `0x43` | 1 byte; `0x0848A`–`0x0848A` | E678 pointer load at `0x40526`, byte read at `0x4052C` (`REC-000030` L16/L24) | RAM `FFFF848A` readers are a different object; donor Drive/Neutral semantics are not target-proven |
| ROM file offset `0x0848B` | `file_offset`, raw UBYTE `0x43` | 1 byte; `0x0848B`–`0x0848B` | E688 load at `0x404D4`, byte read at `0x404DE` (`REC-000030` L17/L24) | RAM `FFFF848B` is a `.res.b 1` declaration with no cited reference |
| ROM file offset `0x8550` | `file_offset`, raw UBYTE `0x0A` | 1 byte; no multi-byte extent, axis or geometry established (`FND-000029` L12) | reader at `0x4043A`, zero-extension at `0x4043C`, compare chain `0x40422`–`0x4044A`; `observation_count=1`, `count_status=derived_single_site` (`FND-000029` L24, `CONTROL/WORKBENCH_DOSSIER_CONTRACT.md` L124) | Donor `mDSHCUT`, donor `0x84C4`, Celsius conversion and dashpot function remain donor-only |

- Derive `address_domain` from the source token (`file:`, `off:`, `rom:`, `ea:`, `ram:`); bare tokens produce separate candidates or `AMBIGUOUS` (`CONTROL/WORKBENCH_DOSSIER_CONTRACT.md` L51–L58).
- Never join ROM `0x0848A`/`0x0848B`/`0x8550` to RAM `FFFF848A`/`FFFF848B`/`FFFF84BA` by low-bit coincidence.
- For these addresses the canonical register rows still report `registry_status=DEFINITION_ONLY_NOT_TARGET_CONFIRMED`, `pending_work_order=WO70050` and only `FND-000004`/`REC-000004` links while the current index points to `FND-000029`/`REC-000030`/`REC-000031`; emit both with `link_state="stale_register_pointer"` and do not edit either source.
- `semantic_status="NOT_TARGET_PROVEN"` for donor labels `mDDSHPTD`, `mDDSHPTN` and `mDSHCUT`; never promote them from donor agreement.

## 7. Same-A2L layout equality

- Operate only over the pre-indexed corpus named by WO70060 (reference-index manifest/outputs, family index, V6 donor bundle manifest and named alignment/reconciliation artefacts). No recursive `EVIDENCE/` decode.
- Require exact identity links (`romid/ecuid`→FID, decoded SHA, payload SHA plus byte length) before grouping. Shared A2L Git blob SHA or layout signature defines a correlation group.
- Pre-indexed strict-layout Jaccard rows (for example 1.0 with 512 or 504 common observations) are documented analogues for the >95% review trigger, not byte-similarity identity proof. `SAME_PRIMARY_FID_GROUP`, master-ROM groups, payload-only links, address-ignored shape links and candidate-family membership never independently merge groups.
- Group members stay as separate rows with `vote_weight=1` for the group. No member may contribute an additional independent vote.
- If no exact link exists, emit `UNAVAILABLE`/`AMBIGUOUS` with reason and both hash identities; do not infer from address order or name overlap.

## 8. Acceptance matrix

The machine-readable matrix `EVIDENCE/WO70060_scalar_alignment_acceptance.tsv` carries one row per case with exact anchors, supporting anchors, observed fact, required disposition, vote eligibility and implementation check. Categories: independent donor; repeated A2L; exact duplicate image; >95% near-duplicate; collision; anchor mismatch; absent/unlinked A2L; width mismatch; unresolved 4-byte comparison; shared-layout grouping.

A case is PASS only when every asserted field matches its anchor. A documented synthetic fixture is acceptable only when no named source contains the case, and the fixture's defining anchor and rule line are recorded. The exact ECUID→FID `EXTRACTED` path has no real-corpus row and is anchored to `tools/test_romraider_ref_index.py:435`; the >95% byte-similarity trigger has no real-corpus row and is anchored to `CONTROL/WO70060.md:49` with strict-layout Jaccard rows as documented analogues. `ANCHORED_NOT_INDEPENDENCE` and `ANCHORED_SIGNAL_SYNTHETIC_STRICT_GROUP` states must not be promoted to independence because a correlation signal exists.

## 9. Determinism and output

- Stable ordering by `(case_id, declaration_id, source_path, source_line)`; all duplicate rows preserved.
- Conflicts are flags/variants, never a merged winner; half-open spans; `selected_winner=null`.
- JSON is canonical; any TSV/CSV is a derived review view carrying `spec_id` in its header.
- Queries must not rebuild indexes, extract corpora or write to protected paths.

## 10. Limitations

- No implementation, ROM scan, A2L/XML/calibration/Findings/workbook/donor-index edit under WO70060.
- No corpus re-extraction, no recursive EVIDENCE decode, no new full A2L parser project.
- Identity ambiguity is excluded from independence voting and remains explicit.
- Donor labels for 0x848A/0x848B/0x8550 are not target-proven semantics.
