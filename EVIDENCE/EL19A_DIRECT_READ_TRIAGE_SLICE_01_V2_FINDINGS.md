# EL19A Direct-Read Triage Slice 01 — Corrected V22 Findings (V2)

**Work order:** WO90297 (historical order retained; this V2 note supersedes only its V22-relative findings)  
**Date:** 2026-12-15  
**Scope:** Original deterministic 100-candidate slice; no expansion  
**Source rows:** `EVIDENCE/EL19A_DIRECT_READ_TRIAGE_SLICE_01_V1.tsv`  
**Actual V22 membership cross-check:** `EVIDENCE/EL19A_DIRECT_READ_TRIAGE_SLICE_02_ACTUAL_V22_V1.tsv`  
**Pinned inventory:** `EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv`

## Corrected V22 membership

The slice contains 100 unique candidates in ascending address order, from `0x04000` through `0x06013`. Reconciliation against the actual V22 inventory gives:

| V22 membership result | Count |
|---|---:|
| Root-address match | 0 |
| Axis-address match | 0 |
| Alias/extent overlap | 0 |
| Not represented in V22 | 100 |
| **Total** | **100** |

This corrects the prior Release-1-based membership claim using the actual V22 release (374 roots and 384 direct child-axis elements). The 100 candidates are absent from the V22 definition by the checked root/axis/extent criteria. **That is a statement about V22 membership only.** It does not establish that the addresses are non-calibration, unused, code constants, or safe to omit from future investigation. Calibration relevance remains `UNKNOWN`.

The companion V2 TSV retains all original V1 candidate fields and ordering, changing only the V22 status/note to reflect the actual V22 check.

## Corrected candidate/access summary

| Measure | Count |
|---|---:|
| Candidates | 100 |
| `scalar_like_read` | 97 |
| `indexed_array_like_read` | 3 |
| Pure `mov.w` load-form rows | 99 |
| Mixed `mov.w` / `mov.l` load-form rows | 1 |
| 16-bit-only read-width rows | 99 |
| Mixed 16/32-bit read-width rows | 1 |
| Rows with no dereference hint | 92 |
| Rows with non-array typed hints only (`uint8` or `uint16`) | 5 |
| Rows with array-like dereference hints | 3 |

The mixed-width exception is `0x05555`: its load forms are `mov.l,mov.w` and its recorded read width is `mixed (16/32-bit)`. The earlier statement that all 100 candidates were exclusively `mov.w` / 16-bit is therefore incorrect.

The three array-like candidates remain:
1. `0x04F22` — ref_count 10; hints `uint8,uint8_array`.
2. `0x04F26` — ref_count 7; hint `uint8_array`.
3. `0x052F7` — ref_count 1; hint `uint32_array`.

These are leads for later bounded consumer/extent analysis, not confirmed arrays or calibration objects.

## Corrected reference-count ranking

The V1 note's purported top-five scalar-like ranking was not sorted numerically descending and omitted a higher-ranked candidate. The corrected top five overall are:

| Rank | Address | ref_count | Existing classification |
|---:|---|---:|---|
| 1 | `0x0600C` | 27 | scalar_like_read |
| 2 | `0x04008` | 17 | scalar_like_read |
| 3 | `0x0420B` | 14 | scalar_like_read |
| 4 | `0x04F22` | 10 | indexed_array_like_read |
| 5 | `0x04E20` | 9 | scalar_like_read |

Corrected top five **within the scalar-like subset**:

| Rank | Address | ref_count |
|---:|---|---:|
| 1 | `0x0600C` | 27 |
| 2 | `0x04008` | 17 |
| 3 | `0x0420B` | 14 |
| 4 | `0x04E20` | 9 |
| 5 | `0x04F13` | 7 |

The V1 report placed `0x04008` (17) below `0x0420B` (14), and placed `0x04F26` (7) in an overall top-five list while omitting `0x04E20` (9). The V2 ranking corrects both errors. Reference count measures the number of recorded read references in this source population; it does not measure calibration relevance or runtime importance.

## Claims withdrawn or narrowed

- Withdraw `possible_calibration_payload = 0` as a conclusion about the candidate population. The supported statement is: **0/100 have a V22 root/axis/extent match; calibration relevance is unresolved.**
- Withdraw `code_constant_reference = 0` as an inference from the fact that all addresses are at or above `0x04000`. Address range alone does not establish code-constant status or rule it out. No candidate is promoted to code-constant status here.
- Retain `alias_overlap = 0` only as the measured result of this specific V22 extent comparison, not as a general statement that the addresses have no aliases elsewhere.
- Retain the original scalar-like/indexed-array-like labels as scanner classifications, not verified data-structure identities.

## Unresolved

- Actual consumers and the purpose of each candidate remain unresolved.
- Array bounds, extents, element types, signedness, and physical units are not established by these read-site observations.
- The mixed-width access at `0x05555` needs consumer-level tracing before its role can be characterized.
- The 2,066-candidate source population referred to in WO90296 remains `UNRECOVERABLE_MISSING_ARTIFACT`; this 100-row slice and the separate 2,739-candidate population do not reconstruct it.

## Scope and disposition

This is a correction of the existing 100-row slice only. No new candidates were added, no XML was changed, and no semantic promotions were made. Original V1 TSV/findings remain preserved as historical evidence; V2 is the corrected actual-V22 interpretation.
