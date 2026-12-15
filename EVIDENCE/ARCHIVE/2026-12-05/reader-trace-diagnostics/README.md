# Evidence archive — 2026-12-05

This archive preserves superseded reader-trace caller-entry diagnostic snapshots from the early V2–V21 iterations. They have been relocated, not deleted or rewritten. Each archived file retains its original Git blob SHA; the TSV manifest records the original path, archived path, blob SHA and byte size.

## Scope

- Archived directories: 20 (V2–V21 inclusive)
- Archived files: 80
- Content: byte-for-byte Git blob relocation; no regeneration or normalization
- Original commit parent: f0a7a224a0765d12c93d7247a2746286b4de8685
- Active/latest evidence intentionally left in place: V1 (current generator output location), V22–V36, READER_TRACE_BATCH, READER_TRACE_BATCH_PATH_AWARE, READER_TRACE_V0_1, and READER_TRACE_V0_2.

## Why these were moved

The V2–V21 directories are historical snapshots. A repository-wide reference search found no current tool or workflow dependency on these paths. Later reader-trace work retains its active comparison baselines (V32, V34, V35A/B/C, V36) in their original locations. WO70130's historical references to V22–V25 are also left untouched.

## Restore

To restore a file, copy its archived blob back to the exact original_path recorded in archive_manifest.tsv. Git history also retains every pre-archive path and commit.

See archive_manifest.tsv for the complete path and SHA-1 mapping.
