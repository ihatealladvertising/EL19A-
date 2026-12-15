# WORKBENCH_DOSSIER_CONTRACT — `dossier ADDRESS` interface, schema and source-join contract

**Contract version:** `spec:sh705x-workbench-dossier-v1.0.0` — 2026-11-29 (WO70057).
**Projection of:** `spec:sh705x-datamodel-v1.0.0` (`CONTROL/SH705X_DATA_MODEL_SPEC.md`). This document defines a read-only *projection* of the canonical interchange envelope, not a second canonical store and not an implementation.
**Authority:** `CONTROL/WO70057.md` (scope and stop conditions); `CONTROL/SH705X_ARCHITECTURE_RECONCILIATION.md` D4–D11; source matrix `EVIDENCE/WO70057_dossier_source_matrix.tsv` (56 pinned rows).
**Implementer:** Worker 2 under WO70059. This contract does not implement, register or close any work order.

---

## 1. Standing and non-authorizations

- The command gathers existing evidence for **one** address into a compact, reproducible dossier. It is read-only and never rebuilds an index, scans a ROM, re-decodes instructions, creates a reader trace or writes to `CALIBRATIONS/`, `FINDINGS/`, the canonical address register or any source index.
- No new A2L, XML, address-registry or reader-trace parser. One canonical relational A2L parser (`romraider_ref_index.parse_a2l_bytes_relational`, D10) and the frozen canonical register JSON (D6) are the only authorities for their domains.
- Donor evidence is always typed `evidence_class="donor"`, `is_target_proof=false`; it may never populate a target name, unit, axis or scaling (D11).
- Every source surface reports `PRESENT`, `UNAVAILABLE`, `STALE` or `AMBIGUOUS` plus reason and hash. Empty rows are **not** an absence proof unless the source was validated and query-complete (D9).
- A missing or unreproducible count stays `UNRESOLVED` and is handed to WO70059; it is never guessed or borrowed from a different cell.

## 2. Command surface (smallest CLI integration point)

Add one subparser to `tools/nissan_sh705x_workbench.py:main()` (current parser block ~L1591–1713) and a thin `cmd_dossier(args)` dispatcher:

```text
dossier ADDRESS [--domain file_offset|rom_ea|ram_ea|auto]
                [--rom PATH]                 # default EVIDENCE/VERSA f501.bin
                [--expected-rom-sha256 SHA]  # default EL19A_PINNED_SHA256
                [--register PATH]            # default canonical register JSON
                [--crosswalk PATH]           # default source crosswalk TSV
                [--reader-trace-dir PATH]    # default EVIDENCE/READER_TRACE_V0_1
                [--xml PATH ...]             # default current 1.0 + f501_ETC
                [--ref-index PATH]           # optional donor reference index
                [--index-dir PATH]           # optional hash-validated EL19A INDEX
                [--json-out PATH] [--jsonl] [--pretty]
```

- `ADDRESS` is the only required positional. Default `--domain auto`.
- Output is deterministic JSON on stdout (or `--json-out`); `--jsonl` emits one compact line per structural candidate/source section with a stable `section` key. TSV is a derived review view only and must carry `spec_id` in its header (D4).
- The implementation itself belongs in `tools/nissan_sh705x_dossier.py` (as expected by WO70059) composed from existing helpers; the workbench change is a thin command registration only.

### Reusable helpers — no duplication

| Need | Reuse | Do not |
|---|---|---|
| Canonical numeric addresses/structure | `EVIDENCE/EL19A_CALIBRATION_ADDRESS_REGISTER/EL19A_CALIBRATION_ADDRESS_REGISTER_v1.json` (frozen, `registry_id` primary key) | re-derive addresses or edit the register |
| Source provenance | `EL19A_ADDRESS_SOURCE_CROSSWALK_v1.tsv` | parse raw source rows to override canonical facts |
| Catalogue variants/conflicts | `EVIDENCE/V6_FIRST_CLASS_DONOR_2026-11-27/el19a_current_291_catalogue.json.gz` via `tools/sh705x_discovery_v2.py` `to_per_address_catalogue()` adapter | build a new catalogue or merge variants into a winner |
| Reader/writer observations | existing `EVIDENCE/READER_TRACE_V0_1/*.json` golden/production outputs and their manifests | run `reader_trace_*` or claim a count not stated in a pinned file |
| Relational A2L leads | `tools/romraider_ref_index.py` (`parse_a2l_bytes_relational`) and the publishable reference-index projection | add a fifth parser or transfer donor semantics |
| Optional EL19A context | `load_hash_validated_el19a_context()` in the workbench (`unavailable` state implemented) | let a missing provider gate a generic command |
| Findings links | `FINDINGS/INDEX.md` exact address-lookup rows | full-text scan the Findings tree |

## 3. Query grammar — three disjoint address domains

| Token form | Domain | Normalization |
|---|---|---|
| `file:0x0848A`, `off:0848A` | `file_offset` | strip `0x`, uppercase; value is an offset in the decoded image |
| `rom:0x0848A`, `ea:0848A` | `rom_ea` | strip `0x`, uppercase; value is a ROM effective address |
| `ram:FFFF848A`, `ram:0xFFFF848A` | `ram_ea` | strip `0x`, uppercase; value is a RAM effective address |
| bare `0x0848A` | `auto` | produce separate candidates per domain; if more than one resolves, `resolution_status="AMBIGUOUS"` |

Rules:

1. Keep `query.raw` verbatim and record `query.domain`, `query.normalized_value` and `query.resolution_status`.
2. **Never** join ROM file offset `0x0848A` to RAM `FFFF848A` by low-bit coincidence, nor ROM `0x848B` to RAM `FFFF848B`. They are different objects in different address spaces (WO70050 `REC-000030`). Keep the three roles `0x848A/B`, `mDDPAPO` (`0x90EA`) and the 52.34% screenshot scalar separate (`FND-000004`/`REC-000004`).
3. An unknown prefix or malformed token yields `resolution_status="AMBIGUOUS"` with a reason; it never defaults to `rom_ea`.
4. In `auto`, each domain candidate carries its own identity and provenance. Ambiguity is reported, not resolved by picking a winner (D6/D7).
5. The canonical register is `rom_ea`-only for target rows; definition-only rows use `NOT_EXPORTED_IN_PINNED_TARGET_CANDIDATE_SET`. A `ram_ea` query therefore joins to RAM observations and donor/diagnostic leads, not to target calibration objects.

## 4. Stable dossier envelope

Field order below is mandatory; keys are sorted in serialization. `output_schema_version` remains `sh705x-datamodel-v1.0.0`; `spec_id` is `spec:sh705x-workbench-dossier-v1.0.0`.

| # | Section | Required fields | Rule |
|---|---|---|---|
| 1 | `envelope` | `spec_id`, `output_schema_version`, `dossier_contract_version`, `run` | `run` = `run:<tool>#<version>#<input_sha256>` plus `tool_source_sha256`, exact `argv`, `python_version` and `deterministic_id` |
| 2 | `query` | `raw`, `domain`, `normalized_value`, `resolution_status`, `reason` | `resolution_status` ∈ `resolved`/`unresolved`/`ambiguous` |
| 3 | `rom_identity` | `artifact_id`, `container`, `decoded_sha256`, `expected_sha256`, `hash_validated`, `availability` | expected `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`, FID `8CMCKRN5`, profile SH7058. Raw ROM is `NOT_FETCHABLE_FROM_REMOTE_MAIN_AT_BUILD`; identity/byte validation is inherited from pinned register/WO70031/FND-000028 evidence and reported as such, never as a fresh byte read |
| 4 | `address_space` | `file_offset`, `ea`, `ram_address`, `address_domain`, `translation_provenance`, `resolution_status` | null fields are explicit; no silent default of `ea` from `file_offset` (D6) |
| 5 | `source_manifest[]` | `source_id`, `path`, `blob_sha`, `content_sha256`, `schema_version`, `status`, `reason`, `cardinality`, `join_key`, `class` | one row per source touched; status vocabulary §5; sorted by `source_id` |
| 6 | `structural_candidates[]` | `candidate_id`, `identity_key`, `base`, `base_hex`, `address_space`, `ea`, `file_offset`, `geometry_variants[]`, `axis1_variants[]`, `axis2_variants[]`, `geometry_conflict`, `axis1_conflict`, `axis2_conflict`, `spans[]`, `resolution_statuses` | one record per resolved base; every call row survives in `observations[]` keyed by `call_pc`; overlapping non-identical spans stay separate (S6.1/D7) |
| 7 | `readers_writers[]` | `observation_id`, `call_pc`, `call_form`, `helper`, `arguments`, `lookup_behavior`, `consumer`, `consumer_role`, `evidence_class`, `source_path`, `source_anchor`, `observation_count`, `count_status` | count only from a pinned source field; if derived from a single cited PC, mark `count_status="derived_single_site"`; never invent a count |
| 8 | `axes_geometry_conflicts[]` | `obj_id`, `axis`, `variant_id`, `end_exclusive`, `conflict_flag`, `source_anchor` | spans half-open `[start, end_exclusive)`; inclusive end is a render-boundary conversion only (D5) |
| 9 | `xml_a2l_matches[]` | `match_id`, `source_path`, `source_blob`, `address`, `domain`, `name`, `unit`, `scaling`, `evidence_class`, `is_target_proof` | target XML (`EL19A_1.0.xml`, `f501_ETC.xml`) keyed by normalized `storageaddress`; A2L rows typed donor; donor fields may be displayed only under a donor-labelled section |
| 10 | `donor_only_leads[]` | `lead_id`, `match_basis`, `source_sha256`, `payload_match_key`, `confidence_tier`, `is_target_proof=false` | all reference-index rows, WO70017 rows and payload crosswalk rows live here (D11) |
| 11 | `findings_links[]` | `record_id`, `record_class`, `lookup_source_row`, `lookup_source_blob`, `link_state` | only records selected by exact address lookup in `FINDINGS/INDEX.md`; `link_state` ∈ `current`/`stale_register_pointer`/`absent` |
| 12 | `wo_references[]` | `wo_id`, `path`, `blob_sha`, `line`, `quoted_field`, `mention_only` | a mention is provenance only and never establishes evidence |
| 13 | `source_discrepancies[]` | `between`, `field`, `left`, `right`, `resolution` | e.g. register `pending_work_order=WO70050` vs current FND/REC links; emitted, never silently reconciled |
| 14 | `unresolved[]` | `probe_id`, `reason`, `handoff` | unreproducible counts/anchors → `WO70059` |

`deterministic_id = sha256(run_id + json.dumps(output, sort_keys=True, separators=(",", ":")))`. Repeated runs with identical inputs/arguments must be byte-identical.

## 5. Source status semantics

| Status | Meaning | Envelope behaviour |
|---|---|---|
| `PRESENT` | path exists, blob/hash matches the pin, schema/version parsed | contribute typed sections |
| `UNAVAILABLE` | path absent, provider not configured, hash mismatch, or raw ROM not fetchable | emit a section with `status`, `reason`, observed/expected hash and **no data rows**; never an empty success |
| `STALE` | path present but a recorded pin is outdated or content identity unverifiable | emit data only if independently pinned; always record both hashes and the discrepancy |
| `AMBIGUOUS` | multiple valid interpretations, non-unique join key, or conflicting pins | emit separate candidates with the ambiguity flag; do not select a winner |

Concrete current instances (from the matrix):

- `STALE` — `EVIDENCE/WO65324_2026-11-27_catalogue_raw.json.gz`: compressed SHA/size match no pin and broad decompression is forbidden; exclude.
- `STALE` — `CALIBRATIONS/EL19A_1.0_manifest.md` findings revision `FND-000028` vs current index `FND-000029`/`REC-000030`/`REC-000031`.
- `STALE` — reference-index manifest byte pin (`45,014,846` B / `2a7c3abb…`) vs current file (`46,279,699` B / `b7585bd7…`) while the blob SHA matches.
- `AMBIGUOUS` — `CONTROL/WO70031.md`: current blob `2dee3d18…` vs stale §12 self-report `794fb110…`.
- `AMBIGUOUS` — `RELEASE1_SCOPE_MATRIX_R1.csv`: current blob `62770725…` vs stale pins in `WO70045` (`52fe30fd…`) and the Release 1 manifest (`352156f5…`).
- `UNAVAILABLE` — raw `EVIDENCE/VERSA f501.bin` from remote `main`; report inherited identity, not a byte read.
- `UNAVAILABLE` — donor reference-index exact target join: all 319 XML documents `UNLINKED_XML_IDENTITY`, 7,926 payload rows with zero `EXTRACTED`, no target decoded SHA in `donor_roms`, no ECUID `8CMCKRN5`/`1EL19A` binding.

## 6. Join rules

1. **Target numeric backbone** — join register rows on `registry_id` (`rom_ea:0xNNNNNNNN`) or `address_normalized`; keep alias/overlap/shared-payload duplicates as separate records. `DEFINITION_ONLY_REFERENCE` rows are not target-byte claims.
2. **Reader/writer** — join by `(domain, normalized address)` to pinned reader-trace graph/static-flow outputs. Counts are only authoritative if the source states them; a single cited PC is `derived_single_site`, not a census. Never borrow the explicitly non-authoritative `~120–126` at `FFFF84BA` (`FND-000029` line 26) for another cell.
3. **Catalogue/geometry** — join by `candidate_id`/`identity_key`/`base_hex`; retain all geometry and axis variants plus conflict flags; `file_offset:null` stays null.
4. **XML/A2L** — target joins use normalized `storageaddress` from `EL19A_1.0.xml` and `f501_ETC.xml`; relational A2L joins use `source_sha256 + address_hex` and are always donor-typed. XML table payload crosswalk rows are donor evidence only.
5. **Findings** — exact address-lookup rows only. For `0x848A`/`0x848B`/`0x8550` the register still carries `registry_status=DEFINITION_ONLY_NOT_TARGET_CONFIRMED`, `pending_work_order=WO70050` and only `FND-000004`/`REC-000004` links, while the current index points to `FND-000029`/`REC-000030`/`REC-000031`. Emit both with `link_state="stale_register_pointer"`; do not edit either source (WO70057 forbids register and Findings edits).
6. **WO mentions** — pin by exact path + blob + line + quoted field; `mention_only=true`. Mention is not evidence.

## 7. Evaluator probes — exact anchors and domains

| Probe | Query | Source / anchor | State | Required assertion |
|---|---|---|---|---|
| A | `ram:FFFF85DF`, two reader observations | **No in-scope anchor.** Zero matches in `EVIDENCE/READER_TRACE_V0_1/` and `FINDINGS/`. The only nearby cell is `FFFF85A4` in `EL19A_F501_0AFF2_2AXIS.reader_trace.json` (a different 2-axis query) | `UNRESOLVED` — hand to WO70059 | Emit `readers_writers.status=UNAVAILABLE`, `reason=no_in_scope_anchor`, `observation_count=null`, `unresolved[]` row. Do **not** synthesize a trace or borrow `FFFF84BA`'s count |
| B | `file:0x8550`, one reader observation | `FINDINGS/records/FND-000029.md` lines 12 and 24; `FINDINGS/reconciliations/REC-000031.md` line 14; `CONTROL/WO70050.md` §B | `PRESENT` (probe-specific) | Raw UBYTE `0x0A`; reader site `0x4043A` zero-extended at `0x4043C`; compare `0x40422`–`0x4044A`; `observation_count=1`, `count_status="derived_single_site"` (source has no explicit count field). No Celsius, donor `mDSHCUT`, `FFFF1DB4` consumer or `FFFF1018` gate |
| C1 | `file:0x848A`, `file:0x848B` | `FINDINGS/reconciliations/REC-000030.md` lines 16–19; `CONTROL/WO70050.md` §A | `PRESENT` | ROM E678 load/read `0x40526`/`0x4052C`, E688 `0x404D4`/`0x404DE`, raw `0x43`, store `FFFF12EA` at `0x40530`; RAM `FFFF848A`/`FFFF848B` are separate objects; D/N donor assignment UNSUPPORTED |
| C2 | `file:0x8550` scalar anchor | `FND-000029` lines 1–16/36–38; `REC-000031` lines 1–17; `CONTROL/WO70050.md` §B | `PRESENT` | Findings links `FND-000029`/`REC-000031` via current index; register pointer flagged stale; true `0x4044A` destination unresolved |

## 8. Determinism, conflicts and output

- Numeric ordering for addresses and PCs; `sorted_keys` JSON; stable `source_id`/`observation_id` order; duplicate rows preserved verbatim.
- Conflicts are flags plus variants, never a merged winner (D7). Half-open spans (D5). Derived TSV/CSV carry `spec_id` (D4).
- JSON is canonical; JSONL is a line-per-section projection with a `section` discriminator. No index rebuild or cache write during a query.

## 9. Bounded test matrix (for WO70059)

| Case | Setup | Expected |
|---|---|---|
| T01 | `dossier 0x0848A` with no domain | `AMBIGUOUS`; separate `file_offset` and `ram_ea` candidates; no low-bit join |
| T02 | `dossier file:0x0848A` | single `rom_ea`-domain target/definition row; REC-000030 link; RAM `FFFF848A` excluded from target object |
| T03 | `dossier ram:FFFF848A` | RAM-domain readers from REC-000030; no ROM pair merge; no target calibration promotion |
| T04 | `dossier file:0x8550` | probe B/C2 assertions; `FND-000029` + `REC-000031`; no donor name/unit |
| T05 | `dossier ram:FFFF85DF` | probe A `UNAVAILABLE`/`UNRESOLVED`; explicit hand-off; no borrowed count |
| T06 | `--ref-index` with donor-only match | donor section typed `is_target_proof=false`; target name/unit/scaling unchanged |
| T07 | missing/stale optional provider | `UNAVAILABLE` or `STALE` with reason + hashes; query still succeeds |
| T08 | register JSON with duplicate/overlapping rows | one record per variant; conflict flags true; no winner |
| T09 | half-open span fixture | `end_exclusive` preserved; render-boundary inclusive conversion only |
| T10 | repeated identical run | byte-identical JSON and same `deterministic_id` |
| T11 | malformed token / unknown prefix | `AMBIGUOUS` with reason; no `rom_ea` default |
| T12 | WO70031 stale pin / reference-index byte pin | `AMBIGUOUS`/`STALE` discrepancies emitted with both hashes |

## 10. Limitations

- No implementation, no reader trace, no ROM scan, no instruction re-decode, no calibration interpretation and no index regeneration under WO70057.
- Probe A (`FFFF85DF`) is unresolved from named sources and is handed to WO70059; no count is asserted.
- Raw target ROM is not fetchable from remote `main`; ROM identity is inherited from pinned register evidence.
- No reference-index exact target join exists (donor-only, all unlinked); no donor field may become a target fact.
- Register Findings pointers for the scalar anchors are stale relative to WO70050; the dossier surfaces this without editing either authority.
