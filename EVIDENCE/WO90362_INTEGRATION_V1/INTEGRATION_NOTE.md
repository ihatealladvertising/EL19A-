# WO90362 Integration Note — Axis-binding decision consumption

## Chosen seam

Context-aware scan output (`table_binding_decisions.json`,
`sh705x-table-binding-decisions-v1`) is consumed as an authoritative input to the
existing resolver/export seam:

1. `tools/auto_define_rom.py` loads the artifact from `--table-binding-decisions`
   (or discovers sibling `table_binding_decisions.json` next to
   `--axis-isolation-jsonl`), indexes it with
   `lib.romtool.axis_isolation.index_table_binding_decisions`, summarizes
   candidate-role status via `resolve_binding_for_candidate_dim`, and passes the
   index/path into `resolve_candidate_evidence`.
2. `tools/romraider_xml_export.py` accepts the same artifact in
   `resolve_candidate_evidence(...)` and via CLI `--table-binding-decisions`
   (with the same sibling discovery). It calls
   `resolve_binding_for_candidate_dim(indexed, candidate_id=..., base_hex=...,
   role="axis1"|"axis2")` for every table candidate role.
3. Binding decisions are authoritative for axis assignment when an artifact is
   supplied. A role produces a binding-derived axis only when its effective
   status is `selected` (`accepted`, or `provisional` with non-`none`
   target-local `address_or_extent_link`). Legacy explicit/implicit heuristic
   axes are not used as fallback for `ambiguous`, `abstained`, `rejected`,
   `not_evaluated`, or `provisional_without_linkage` roles.
4. Unresolved bindings keep `RAW_*` table naming, `Raw_*` inline scaling, no
   forced explicit axis, and unresolved static sample-index fallback axes only
   for RomRaider XML completeness. Binding status, per-role effective status,
   reason codes, selected decision ID, competing/alternative decisions, and
   evidence references are written to provenance JSON and XML comments
   (`AXIS_BINDING ...` and `BINDING_DECISION ...`).
5. Object identity, axis identity, physical domain, units/scaling, and
   tunability remain separate. Selected binding decisions supply only the axis
   assignment; they never promote physical units/scaling. `pre-dec5-conservative`
   remains isolated from exploratory/blue-sky output.

## Rejected alternative

Running a second binding/adjudication engine inside `auto_define_rom.py` (or
re-deriving winners from legacy `axis_links` in the XML exporter) was rejected:
it would duplicate `lib/romtool/axis_isolation.py`, risk divergent decisions,
and could silently substitute heuristic winners for ambiguous/abstained
decisions. A summary-only sidecar was also rejected because it would not change
axis assignment (explicitly disallowed by WO90362).

## Real ROM validation runs

Two pinned read-only preview runs were executed against `VERSA f501.bin`
(SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`,
1,048,576 bytes) with `--protocol-profile pre-dec5-conservative`:

- `el19a_pattern_first` decisions: 293 tables, validation valid; binding table
  statuses: `selected` 3, `ambiguous` 21, `not_evaluated` 269.
- `el19a_hybrid_cfg` decisions: 293 tables, validation valid; binding table
  statuses: `selected` 49, `ambiguous` 226, `abstained` 3, `rejected` 2,
  `not_evaluated` 13.

Selected examples include `0x0AB22` (hybrid_cfg) and `0x0B756` (pattern_first)
with both X/Y axes emitted from selected decision records. Unresolved examples
include `0x0A8A2` (abstained) and `0x0A0E2` (ambiguous) emitted as
`Raw_UBYTE` with no forced explicit axis. Full run manifest and hashes are in
`EVIDENCE/WO90362_INTEGRATION_V1/run_manifest.json`; excerpts and source
decision links are in `selected_examples.json`, `unresolved_examples.json`,
`xml_excerpt_1.txt`, and `xml_excerpt_2.txt`.

## Tests run

Command (real Python 3.12 interpreter because the `python3` Git Bash alias is a
broken WindowsApps stub):

`/c/Users/Vivian/AppData/Local/Programs/Python/Python312/python.exe -m unittest
tests.test_table_binding_pipeline tests.test_axis_isolation
tests.test_axis_isolation_benchmark_gate tests.test_auto_define_rom
tests.test_romraider_xml_export tests.test_context_aware_scantool`

Result: `Ran 48 tests in 9.193s — OK` (exit status 0). New tests cover contract
schema/fixture validation, selected binding axis emission, ambiguous/abstained/
rejected/provisional-without-linkage/not-evaluated suppression, raw fallback,
XML/provenance metadata, CLI flags, and auto_define_rom artifact/sibling loading.
