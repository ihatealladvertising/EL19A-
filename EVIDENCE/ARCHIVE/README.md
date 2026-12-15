# Evidence archive

This directory contains dated, nondestructive relocations of superseded evidence outputs. Files are moved as original Git blobs; no payload is regenerated, normalized or deleted.

## Archive batches

- [2026-12-05 — reader-trace diagnostic snapshots V2–V21](2026-12-05/reader-trace-diagnostics/README.md) — 20 historical directories, 80 files; active comparison baselines and later iterations remain in their original locations.

Each batch contains:
- a README describing scope, rationale, retained active evidence and restore instructions;
- a TSV manifest mapping each original path to its archive path, original Git blob SHA and byte size.

## Rules

1. Check code, workflows and active documentation for path dependencies before moving records.
2. Preserve exact Git blob SHAs.
3. Do not archive ROMs, donor inputs, source disassemblies, source code or active baseline evidence merely due to age.
4. Update the curated [evidence library index](../README.md) after each archive batch.
5. Keep Git history intact; do not squash away original paths or archive commits.
