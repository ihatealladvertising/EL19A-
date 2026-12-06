# Closed work-order archive — batch 001

**Migration date:** 2026-12-06  
**Reports moved:** 51  
**Original content preservation:** 51/51 original Git blob IDs reused unchanged; no work-order report body or metadata was edited.  
**Selection:** canonical `WO<digits>.md` reports with structured, canonical CLOSED status, no duplicate IDs, and no inbound dependency from a non-CLOSED WO. The selected set has no links between members, so each archived report remains byte-identical.  
**Reference repair:** 27 exact path-bearing inbound references were rewritten in 15 source documents. The per-source, per-target rewrite log is `reference_rewrite_log.tsv`; ordinary prose mentions and dependency IDs remain unchanged where they are not file paths.  
**Registry behavior:** `tools/wo_registry.py` reads archived reports for dependency resolution and ID collision checks. Archived reports must remain CLOSED; any non-CLOSED archived report is surfaced and fails validation.

## Restoration

To restore one report, move its archived path back to the `original_path` recorded in `archive_manifest.tsv`, preserving the blob. Then reverse the corresponding entries in `reference_rewrite_log.tsv` so links point to the restored root path. No source evidence or calibration artifact is part of this batch.

## Batch accounting

- The CONTROL root contained 1,050 direct entries before this batch and 986 canonical root-level WO reports.
- This batch removes 51 root-level WO files, leaving 999 direct CONTROL root entries and 935 canonical root-level WOs.
- Open, IN_PROGRESS, RESERVED, blocked, malformed, duplicate, ambiguous, and protected live-control files were left in place.
- The source work-order reports were not edited; their original blob SHA-1 and byte size are recorded for exact verification.
