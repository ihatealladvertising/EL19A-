# ROM toolchain audit — current status

As of 2026-12-02, this is a partial but evidence-backed audit. It inventories the repository tool surface, all 1,201 Actions run metadata entries, repository ROM/reference files, and selected Actions run artifacts.

## Measured so far

| Item | Verified result |
|---|---:|
| Non-test tools/ Python files inspected | 44 |
| Current Actions workflow paths | 5 |
| Total Actions run records | 1,201 |
| Repository ROM/support-format files | 293 |
| Unique decoded ROM SHA-256 identities across inspected Actions artifacts | 169 |
| Canonical decoded-ROM union | 152 current-run + 17 additional; 0 overlap |
| With scanner/workbench result | 166 |
| Decoder-only, no structural recognition | 3 |
| WO90026 donors found in cross-ROM run #30 | 4 / 36 |
| Worker 1 local environment inventory | WO70125 pending |

## What the results mean

169 is a deduplicated identity count for the specific artifacts inspected so far—not all ROMs ever scanned, not all 11,294 family-index image records and not the local Windows corpus. The 541 FULL_GEOMETRY count is aggregated provenance, not fresh scans in family-index run #123.

Current ChatGPT access supports substantial GitHub-side source/artifact inspection and Python processing of downloaded evidence. Direct access to the user's Windows E: corpus, installed IDA/SH3B environment and local-only run outputs is not available in this session. Worker 1 is inventorying those exact dependencies and data paths under WO70125.

## Main remaining audit gaps

1. Join every historical Actions/local run input manifest to decoded SHA-256 and output hashes.
2. Complete AST-based interface/dependency/read-write audit for all tools, including root/EVIDENCE scripts.
3. Measure real-ROM regression coverage; current synthetic test groups must not be conflated with ROM scans.
4. Finish the local Windows/IDA and local data inventory, then create the execution portability matrix.

Canonical 169-row union: `EVIDENCE/TOOLCHAIN_AUDIT/UNIQUE_DECODED_ROM_EXECUTION_169_2026-12-02.tsv/json`.

Detailed plan: CONTROL/TOOLCHAIN_AUDIT_PLAN_2026-12-02.md

Actions archive cutoff: run #793 (1,201 records). Post-snapshot validator run #794 failed on the same nine metadata errors; run #795 was still in progress at the last readback.