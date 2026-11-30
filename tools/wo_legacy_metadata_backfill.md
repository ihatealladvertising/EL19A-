# Legacy work-order metadata sidecar (`wo_legacy_metadata_backfill.py`)

Read-only, deterministic index of explicit metadata in legacy `CONTROL/WO*.md` reports. It
implements `CONTROL/LEGACY_WO_STRUCTURING_CONTRACT.md` (`spec:legacy-wo-metadata-sidecar-v1.0.0`)
and never rewrites a work-order report, `CONTROL/active_work_orders.md`, `CONTROL/WO_LIVE_INDEX.md`
or `CONTROL/registry_pins.json`. The sidecar is an index, not a second lifecycle authority.

## Usage

```bash
python tools/wo_legacy_metadata_backfill.py                 # dry run: summary JSON on stdout
python tools/wo_legacy_metadata_backfill.py --write         # write the three outputs
python tools/wo_legacy_metadata_backfill.py --root . --source-commit <40-hex>
```

Options: `--root`, `--control-dir`, `--out-jsonl`, `--out-tsv`, `--out-manifest`, `--source-commit`,
`--write`. Without `--write` nothing is created; the manifest summary is printed instead.

Default outputs:

| Path | Content |
|---|---|
| `EVIDENCE/WO70063_legacy_wo_metadata_candidates.jsonl` | one record per in-scope legacy WO |
| `EVIDENCE/WO70063_legacy_wo_metadata_candidates.tsv` | one row per record: identity, hashes, flags, per-field disposition and candidate |
| `CONTROL/WO70063_backfill_manifest.json` | corpus reconciliation, disposition totals, flag counts, output hashes |

## Record schema (v1.0.0)

`schema`, `source_commit`, `record_id`, `report_path`, `report_blob` (Git blob SHA-1),
`report_raw_sha256`, `extraction_rule_version`, `fields`, `family_flags`, `duplicate_group`,
`duplicate_occurrence`, `unresolved`.

Each of the eight fields (`title`, `owner`, `priority`, `status`, `timestamp`, `dependency`,
`scope`, `report_path`) carries `raw`, `provenance` (`path`, 1-based `line`, `quote`, `blob`),
`candidate`, `disposition`, `confidence` and `reason`.

## Dispositions

| Disposition | Confidence | Meaning |
|---|---|---|
| `EXACT` | `HIGH` | source states the field in canonical form |
| `NORMALIZED_WITH_RULE` | `RULE` | named deterministic rule extracts/canonicalizes the candidate |
| `AMBIGUOUS` | `LOW` | source text exists but does not support a candidate |
| `MISSING` | `NONE` | no explicit source statement of that kind |
| `CONFLICTING` | `CONFLICT` | two or more explicit statements are incompatible; none is selected |

## Extraction rules

- `title` — first H1; canonical `WO<n> — title` is `EXACT`, a mojibake/dash-mangled separator is
  `NORMALIZED_WITH_RULE` with the raw heading retained.
- `owner` — explicit `**Owner:**` values (`Worker 1/2/3` is canonical); `**Agent:**` lines and
  banned placeholder tokens are never promoted; `**Transfer:**`/`**Handoff:**`/`**Reassignment:**`
  key lines contribute the destination Worker and set `explicit_transfer`. `Lane allocation`
  (modulo) is never owner proof.
- `priority` — standalone `P0`–`P3` is `EXACT`; one P-token in descriptive text is
  `NORMALIZED_WITH_RULE`; several tokens are `CONFLICTING`; a priority line without a token is
  `AMBIGUOUS`; no priority line at all is `MISSING`.
- `status` — explicit `**Status:**` lines normalized with `wo_registry.normalize_legacy_status`;
  different normalizations are `CONFLICTING`.
- `timestamp` — `Issued`/`Created`/`Closed`/`Date`/`Issued/closed`/`Opened`; ISO values are
  `EXACT`, one key with several distinct dates is `CONFLICTING`, a date key without ISO text is
  `AMBIGUOUS`.
- `dependency` — `Dependencies`/`Depends on`/`Dependency`; explicit `WO` IDs are
  `NORMALIZED_WITH_RULE`; `NONE` is `EXACT`; a reused-evidence statement is `AMBIGUOUS`.
- `scope` — `Scope`/`Scope note` or an authorized output/path declaration is
  `NORMALIZED_WITH_RULE`; objective/scope prose only is `AMBIGUOUS`; nothing is `MISSING`.
- `report_path` — the pinned `CONTROL/WOx.md` path, `EXACT`.

Family flags are review signals: `explicit_transfer`, `append_only_or_correction`,
`archive_reference`, `repeated_field_mentions` (same key stated more than once).

## Determinism

Records sort by numeric WO ID then path; JSON uses sorted keys, UTF-8 without BOM and no
wall-clock time; the manifest records the source commit and output SHA-256 digests. Repeated
runs over the same tree are byte-identical. A UTF-8 BOM on the first line is tolerated.
