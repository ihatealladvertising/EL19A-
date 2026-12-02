# EM43A Map-Selection Trace Report — WO70111

**Source WO:** WO70111 — Investigate EM43A UpRev map-selection inputs, configuration and five-page switching  
**Owner:** aistudio-sh705x-worker3  
**Lane:** aistudio  
**Date:** 2026-12-02  
**Conclusion:** Generic/inert five-page layout with no demonstrated selector

## Scope

Trace all map-selection inputs, configuration gates, selector state, page selection paths, and active page consumers across the full 1 MiB tuned EM43A ROMData image. Determine whether an active multi-map selection path exists across the five flash pages at 0x0C0000–0x0C27FF.

## 1. Page Layout

| Page | Range | Size | SHA-256 | Identical to page 0 |
|------|-------|------|---------|---------------------|
| 0 | 0x0C0000–0x0C07FF | 0x800 | 85595494…880dc8c | — |
| 1 | 0x0C0800–0x0C0FFF | 0x800 | 85595494…880dc8c | Yes |
| 2 | 0x0C1000–0x0C17FF | 0x800 | 85595494…880dc8c | Yes |
| 3 | 0x0C1800–0x0C1FFF | 0x800 | 85595494…880dc8c | Yes |
| 4 | 0x0C2000–0x0C27FF | 0x800 | 85595494…880dc8c | Yes |

All five pages are byte-identical. Pairwise equality confirmed for all 10 pairs.

## 2. Init Copy Path

The init hook at 0x0BE424 copies exactly 0x800 bytes (2048 bytes = one page) from flash 0x0C0000 (page 0) to RAM 0xFFFF6040, guarded by 0xAA5555AA at 0xFFFF6004. Only page 0 is loaded. No copy targets any other page.

## 3. Page Reference Scan (Whole Image, 32-bit BE)

| Page base | Reference count | Locations |
|-----------|-----------------|-----------|
| 0x0C0000 | 2 | 0xBE480, 0xBE6C0 (patch code literals) |
| 0x0C0800 | 0 | — |
| 0x0C1000 | 0 | — |
| 0x0C1800 | 0 | — |
| 0x0C2000 | 0 | — |

Only page 0 base is referenced anywhere in the image. Pages 1–4 have zero references.

Stride value 0x00000800 occurs 3 times, all in data tables (0x092B0, 0x0FAEC, 0x125E4), never in code. No code computes base + index × 0x800.

## 4. Candidate Selector Code Blocks

Three validation code blocks identified. All are unreachable — no branch (bra/bsr/bf/bt) targets them, and none appear in any function pointer table.

| Block | Range | Status |
|-------|-------|--------|
| 1 | 0x007586–0x00763E | UNREACHABLE |
| 2 | 0x007660–0x007722 | UNREACHABLE |
| 3 | 0x00779E–0x00787C | UNREACHABLE |

Each reads configuration bytes/words from flash addresses in the 0x78B8–0x7970 range, performs comparisons, and conditionally writes to flash addresses (0x78E8, 0x7964, 0x78E0, 0x7968, 0x78D0, 0x78F4, 0x7908, 0x78F8, 0x790C). No upstream input producer connects to them.

## 5. Selector State and Transitions

No selector state variable was located. No RAM variable identified as a page/bank index with writers, readers, and transition rules.

## 6. Initiating Input Trace

No initiating input located. No producer path feeds any selector state. No OEM switch-state source traced to any selector transition. No cruise-control SET/RES/CANCEL input path found. No alternative input path (serial/CAN, diagnostic command, sensor, service request) found.

## 7. Configuration Gates

| Address | Tuned value | Stock value | Role |
|---------|-------------|-------------|------|
| 0x0BE6E4 | 0xFF | 0xFF | Static byte in UPRV/OSRS signature record (not a runtime enable flag) |
| 0x0BE6E8 | 0xFFFFFFA1 | 0xFFFFFFA1 | Compared with zero-extended RAM byte; branch can never be taken as stored |

No reachable configuration field enables/disables map selection, selects a fixed page, or configures a selector source.

## 8. Active Path Determination (Chain Analysis)

| Link | Status |
|------|--------|
| Physical/OEM input | NOT FOUND |
| Decoded signal | NOT FOUND |
| Selector-state transition | NOT FOUND |
| Selected page/bank | NOT FOUND |
| Source data read/copy | NOT FOUND (only page 0 copied) |
| Active consumer | NOT FOUND |

Precise break: no selector code found that is reachable.

## 9. Bounded Negative Coverage

- Full 1 MiB tuned image scanned for 32-bit BE values in [0x0C0000, 0x0C2800) — only 0x0C0000 found (2×)
- Full 1 MiB tuned image scanned for 0x00000800 — 3 data-table occurrences, no code
- Full 1 MiB tuned image scanned for branches targeting 0x73C0, 0x7586, 0x7660, 0x779E — none found
- Full 1 MiB tuned image scanned for 32-bit values equal to 0x73C0, 0x7586, 0x7660, 0x779E — none found
- Function pointer table at 0x2F0C8–0x2F0D4: entries 0x2FB48, 0x2FB6E, 0x2FC04, 0x2FCA4 — none point to page-selection code

Every reference into 0x0C0800–0x0C27FF: zero references found.

## 10. Hypothesis Dispositions

| Hypothesis | Disposition |
|------------|-------------|
| H1 — EM43A has an active multi-map selection path | REJECTED |
| H2 — generic selector code exists but is disabled/unconfigured | PARTIAL (three unreachable validation blocks, dead code) |
| H3 — five pages are generic/inert packaging layout, no active profiles | SUPPORTED |
| H4 — selection input is cruise SET/RES/CANCEL | REJECTED |
| H5 — different input/configuration mechanism | REJECTED |

## 11. Limitations

- Unreachable code blocks at 0x7586/0x7660/0x779E contain validation logic resembling map-selection configuration checks but cannot execute. Their exact purpose remains unknown.
- Static analysis only; no dynamic execution performed.
