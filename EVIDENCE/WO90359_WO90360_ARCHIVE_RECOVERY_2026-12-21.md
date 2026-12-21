# WO90359 / WO90360 Local Run-Archive Recovery — 2026-12-21

## Scope and evidence boundary

This record captures the local recovery result reported on 2026-12-21. The recovered Windows files remain in the user's local workspace; their bytes were not uploaded into this repository by this commit. The file counts, manifest checks and archive digest below are therefore recorded as reported by the recovery worker, not independently re-hashed in the GitHub environment.

Target identity reported for both WO90360 runs:

- ROM: VERSA f501.bin
- FID: 8CMCKRN5
- ECU/CPU: SH705822N
- SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a

## WO90360 — existing run bundles recovered

Both original run directories were recovered from the known local benchmark workspace:

| Directory | Files | Strategy | Mode | Exit | Result |
|---|---:|---|---|---:|---|
| el19a_helper_bounded | 7 | helper-first | bounded helper-call-flow | 0 | success |
| el19a_pattern_first | 10 | pattern-first | bounded helper-call-flow | 0 | success; compared against helper-bounded baseline |

The recovery report states that all 17 file SHA-256 values were verified against their respective manifest records.

Local deliverables reported:

- Recovery report: C:\Users\Vivian\AppData\Local\Temp\kilo\WO90359_WO90360_ARCHIVE_RECOVERY_REPORT.md
- Archive: C:\Users\Vivian\AppData\Local\Temp\kilo\WO90360_EXISTING_RUN_BUNDLES.zip
- Archive SHA-256: 36634DB94BA06BDF7B41C77FF2E46B485B151A33CDF81171CA8CB2745D30C828
- Recovery copies: C:\Users\Vivian\AppData\Local\Temp\kilo\wo90359_wo90360_recovery\

**Provenance limitation:** Neither WO90360 manifest records a starting_commit field. This is an absent field, not a null-valued field. No source commit is inferred or assigned. The archive recovery clears the missing-bundle blocker, but does not establish the exact source commit for those historical runs.

## WO90359 — not recoverable from the known path

The recovery search found no WO90359 diagnostic artifacts anywhere under:

C:\Users\Vivian\AppData\Local\Temp\wo90360_bench\

Neither recovered WO90360 manifest references WO90359. No WO90359 output was reconstructed from WO90360 or WO90344 results.

Disposition: **NOT_RECOVERABLE_FROM_KNOWN_PATH**. The WO90359-specific fresh reproduction manifest, stage counts, trace and complete run bundle remain absent. Do not describe WO90360/WO90344 artifacts as WO90359 evidence and do not fabricate a starting commit.

## Focused regression status

GitHub Actions run 50730063829, run #1007, on commit 7e535a14be3d54b0b00589845aa560fc4936218d, completed successfully on 2026-12-21. The dedicated step **Run table-binding pipeline and adjudication tests** completed with conclusion success. This closes the previously pending focused-CI gate. No test count is asserted here because the retrieved job metadata did not expose one.

## Change boundary

This recovery record does not change ROM bytes, source code, thresholds, scanner behavior, XML definitions or V23 staging outputs. It records only the local archive recovery and the current CI result.
