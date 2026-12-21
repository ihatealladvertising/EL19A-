# Nissan Calibration Fingerprint Corpus — source index v1

This directory pins the existing source partitions used by WO90351. It is a
logical index over existing evidence, not a second ROM scanner or a duplicate
template library.

## Build

```bash
python tools/build_nissan_calibration_fingerprint_index.py
```

The builder verifies each source's compressed/raw byte size and SHA-256,
verifies the source manifests, then emits:

- `out/wo90351_ncfc_v1/nissan_calibration_fingerprint_index_v1.jsonl.gz`
- `out/wo90351_ncfc_v1/nissan_calibration_fingerprint_index_v1.manifest.json`

Each record retains a stable ID of the form
`<partition_id>:<source_sha256>:<1-based data row>`, the exact source path and
row reference, decoded-ROM identity where present, document/placement identity,
normalized geometry, axis metadata, payload hashes, join class and evidence fields. The original TSV row is not copied; its exact source path and one-based row reference are retained.

## Boundaries

- Source partitions and denominators remain separate. The 543-image live
  geometry export is not substituted for the frozen 541-image snapshot or the
  434-layout independent base-table set.
- The XML crosswalk distinguishes 319 total XML documents from 155
  table-bearing documents, 234 exact-FID-linked documents, and 101
  table-bearing exact-FID-linked documents.
- XML labels/scalings remain donor metadata. Every index record has
  `target_proof=false`.
- The index contains no ROM cell bytes or donor table-cell vectors. Target
  values and target axes must be read from the target ROM.
- Axis identity and geometry are independent of payload identity.
- The function-role exemplar index and the existing Nissan KB template provider
  remain separate evidence channels; v1 does not flatten their inferred roles
  into source observations.
- EM43A mirror/alias fixtures remain excluded from the Nissan expected set.

The output is a source-row index and audit substrate. It does not yet implement
near-match scoring, expected-set accounting, target placement recovery, or XML
integration. Those are subsequent WO90351 stages.

## Target-side validation controls (not donor partitions)

The source registry pins the EL19A/F501 59-vector positive reference and the
WO90360 target-local ignition map/axis proof as metadata controls. The 59-vector
set is used only for post-discovery recall accounting; it is not a discovery
seed and is not added to donor prevalence. The ignition proof is a separate
consumer-derived target binding example, not an automatic pattern-first
accepted decision. Neither control contributes rows to the 980,675-record
source index.

The registry also pins WO90368_V23_STAGING_RECONCILIATION_V1.tsv as a
32-row target-side reconciliation control (22 confirmed, 6 provisional,
1 unresolved, 3 rejected; 31 target-proof flags true and 1 false). It is not
added to the 980,675 source records and its DTC/diagnostic, negative, rejected
and audit rows must not be treated as normal calibration candidates.

Consumption order follows WO90368: target-side anchors and cached consumer
evidence first; existing MR18/MR20 cross-ROM lookup next; NCFC as a candidate
shortlist; bounded target-local residual reads last. This source index does
not authorize broad scanner or source-forward sweeps.

The companion interpretation is EVIDENCE/WO90368_V23_STAGING_RECONCILIATION_V1.md.
It reports 23/26 exact-address memberships for the selected normal-control
anchors only; this is not overall discovery recall, precision or V23 coverage.
The two provisional battery operands, unresolved pointer/base operand, DTC
controls and negative/audit controls retain their separate dispositions.

## Source pin audit

The 15 source partitions and 10 metadata files have been independently read
back from the pinned current-main snapshot. All 15 partition Git blobs, byte
sizes and SHA-256 digests match the registry; all 10 metadata Git blob IDs
match, together with every declared size and SHA-256. See
`EVIDENCE/WO90351_SOURCE_PIN_RECONCILIATION_V1.md` for the per-file results.

This verifies source identity only. The corpus has not yet been decompressed,
recounted as 980,675 records, or materialized as the deterministic JSONL index.
