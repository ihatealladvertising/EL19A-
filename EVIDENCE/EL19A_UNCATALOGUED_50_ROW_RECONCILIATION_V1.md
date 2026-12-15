# EL19A 50-row uncatalogued-table reconciliation — V1

**Date:** 2026-12-06  
**Parent:** `CONTROL/WO90043.md`  
**Disposition:** 50/50 frozen inventory rows assigned a current evidence and V8 status. Read-only; no XML or existing owner/lifecycle changes.

## Source pins

- Target ROM `VERSA f501.bin`, FID `8CMCKRN5`, SH7058, big-endian; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Pinned LST `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`; SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Frozen inventory `INDEX/el19a_vs_el13a_unmapped_targets.tsv`, blob `347a9fd5645607e976743811513100f3496cfbb7`: 168 rows total; exactly 50 `uncatalogued_table` rows.
- V8 XML `CALIBRATIONS/EL19A_SH7058_tunable_v8.xml`, blob `1e9b9d5ba8b9d66c22bfcbbffd505921aa405047`.
- V8 JSON manifest blob `e8590ccec0bf7397816729baee4197f1510a1192`: 330 calibration roots / 352 axes / 682 inline scaling elements.
- Findings index blob `b0e38b7de860cb734bff71ef993a5a972d373930`.

Method: address-by-address search across current Findings/reconciliations and work orders; exact V8 XML tag-tree inspection; correction of inventory diff-span versus actual target-extent mistakes; separate treatment of root tables, child axes, partial spans, scalar parameters and record/control data.

## Reconciled totals

| Disposition | Rows | Detail |
|---|---:|---|
| Exact V8 table-node coverage | 18 | 17 root objects plus child axis `0x0F186` |
| Additional V8 subspan coverage | 1 | `0x0E5CE–0x0E5CF` is within child axis `0x0E5CC–0x0E5CF` under `0x0AFF2` |
| Structurally established raw/provisional candidates absent from V8 | 16 | 13 with closed target-reader evidence; 3 source-local reader contexts remain incomplete |
| Flat / control / record quarantine | 15 | Existing target evidence supports non-tunable or non-map disposition |
| **Total** | **50** | **No inventory row silently dropped** |

The 16 raw candidates are `0x091EE`, `0x09392`, `0x095A6`, `0x095B4`, `0x09660`, `0x0971A`, six separate curves at `0x0F1CA/0x0F1D2/0x0F1DA/0x0F1E2/0x0F1EA/0x0F1F2`, `0x0F316`, `0x0F322`, `0x11714`, and `0x11722`. The three still-incomplete local reader contexts are `0x095A6`, `0x095B4), and `0x0971A`; the duplicate placements `0x11714) / `0x11722` are already traced, but those traces do not replace their independent source-placement readers.

## Complete row-level matrix

| ID | Inventory span | Actual object / evidence | V8 | Disposition |
|---|---|---|---|---|
| UNM_073 | 0x091EE–0x091F1 | Two UWORD_BE thresholds 0x015E/0x02FC; distinct state-gate reader path; payload twin 0x113C4–0x113C7 (FND-000072; REC-000074) | Absent | RAW_CANDIDATE |
| UNM_077 | 0x09392–0x0939F | Five mode targets 0x64AB plus rise step 0x014A and fall step 0x0062; stages through FFFF3492 (FND-000076) | Absent | RAW_CANDIDATE |
| UNM_080 | 0x095A6–0x095A7 | UWORD 0x0FA7; exact value twin of first word at 0x11714; source-side refs sub_28C36@0x29B10 and sub_6ABAA remain untraced (FND-000062 plus frozen inventory refs) | Absent | TRACE_GAP_AND_RAW_CANDIDATE |
| UNM_081 | 0x095B4–0x095B5 | UWORD 0x0315; exact value twin of second word at 0x11714; source-side ref sub_831DC@0x8344C remains untraced (FND-000062 plus frozen inventory ref) | Absent | TRACE_GAP_AND_RAW_CANDIDATE |
| UNM_082 | diff 0x09661–0x09663; object 0x09660–0x09663 | Full object is two UWORD_BE thresholds, both 0x0038; comparisons against U32[FFFFA6DC] (FND-000079; REC-000081) | Absent | RAW_CANDIDATE |
| UNM_086 | 0x0971A–0x0971B | UWORD 0x2D42; exact value twin of 0x11722; local refs sub_6A9E8/sub_6B0EC/sub_6BFE4 remain untraced (FND-000063 plus frozen inventory refs) | Absent | TRACE_GAP_AND_RAW_CANDIDATE |
| UNM_102 | 0x0AFF2–0x0B001 | All-zero 4x4 map; child axes 0x0E5CC and 0x0E5C8 (FND-000028) | Root 0x0AFF2 plus both child axes | V8_ROOT_CONSTANT |
| UNM_103 | 0x0B002–0x0B011 | Separate all-zero 4x4 table; inline indexed read at 0x5B3B0 (FND-000028; FND-000039) | Absent | CONSTANT_CONTROL_QUARANTINE |
| UNM_110 | 0x0E5CE–0x0E5CF | Subspan of 4-entry axis 0x0E5CC–0x0E5CF, not a separate table (FND-000028) | Covered within child axis 0x0E5CC | V8_AXIS_SUBSPAN |
| UNM_111 | 0x0E5D0–0x0E5D7 | Zero UBYTE branch-selected vector; all helper alternatives return zero (FND-000064; FND-000028) | Absent | FLAT_CONSTANT_QUARANTINE |
| UNM_112 | 0x0E5D8–0x0E5DF | Zero UBYTE branch-selected vector; all helper alternatives return zero (FND-000064; FND-000028) | Absent | FLAT_CONSTANT_QUARANTINE |
| UNM_113 | 0x0E5E0–0x0E5E7 | Zero UBYTE branch-selected vector; all helper alternatives return zero (FND-000064; FND-000028) | Absent | FLAT_CONSTANT_QUARANTINE |
| UNM_114 | 0x0E5E8–0x0E5EF | Zero UBYTE branch-selected vector (FND-000064; FND-000028) | Root 0x0E5E8 | V8_ROOT_CONSTANT |
| UNM_115 | diff 0x0E5F0–0x0E5FA; windows 0x0E5F0–0x0E5F3, 0x0E5F4–0x0E5F7, 0x0E5F8–0x0E5FB | Not an 11-point curve: window payloads are 00x4, FFx4, 00x4; 0x0E5FB separately verified as 00 (FND-000048; EVIDENCE/EL19A_UNM115_BYTE_0E5FB_VERIFICATION_V1.md) | Absent | DIRECT_INDEX_CONSTANT_WINDOWS |
| UNM_116 | 0x0E658–0x0E65F | Zero vector feeding gated state threshold (FND-000049; REC-000050) | Root 0x0E658 | V8_ROOT_CONSTANT |
| UNM_117 | 0x0E848–0x0E84F | Target-read vector on raw query FFFF85A8 (FND-000045) | Root 0x0E848 | V8_ROOT_RAW |
| UNM_118 | 0x0E858–0x0E85F | Target-read vector on raw query FFFF85A8 (FND-000045) | Root 0x0E858 | V8_ROOT_RAW |
| UNM_119 | 0x0ED2E–0x0ED33 | Two 3-byte indexed sentinel records; selected bytes collapse to FFFF15B4=FF and FFFF15B2=00 (FND-000050; REC-000051) | Absent | NONCALIBRATION_RECORD |
| UNM_120 | 0x0ED8C–0x0ED9B | All-zero 16-point lookup (FND-000051; REC-000052) | Root 0x0ED8C | V8_ROOT_CONSTANT |
| UNM_121 | 0x0EE48–0x0EE57 | All-zero 16-point lookup (FND-000052; REC-000053) | Root 0x0EE48 | V8_ROOT_CONSTANT |
| UNM_122 | 0x0F0C2–0x0F0C9 | All-zero lookup on explicit raw axis 0x0E3B3 (FND-000053; REC-000054) | Root 0x0F0C2 | V8_ROOT_CONSTANT |
| UNM_123 | 0x0F136–0x0F13D | Zero vector in two-phase state machine (FND-000054; REC-000055) | Root 0x0F136 | V8_ROOT_CONSTANT |
| UNM_124 | 0x0F13E–0x0F145 | Zero vector in two-phase state machine (FND-000054; REC-000055) | Root 0x0F13E | V8_ROOT_CONSTANT |
| UNM_125 | 0x0F146–0x0F14D | Zero vector in gated bit-7 state path (FND-000055; REC-000056) | Root 0x0F146 | V8_ROOT_CONSTANT |
| UNM_126 | 0x0F16E–0x0F175 | Flat 0x4D vector in six-vector branch family (FND-000046) | Absent | FLAT_CONTROL_QUARANTINE |
| UNM_127 | 0x0F176–0x0F17D | Flat 0x4D vector in six-vector branch family (FND-000046) | Root 0x0F176 | V8_ROOT_CONSTANT |
| UNM_128 | 0x0F17E–0x0F185 | Flat 0x4D vector in six-vector branch family (FND-000046) | Absent | FLAT_CONTROL_QUARANTINE |
| UNM_129 | 0x0F186–0x0F18D | Shared raw UBYTE query axis [14,24,34,44,54,64,74,84] (FND-000046; REC-000058) | Child Y axis under root 0x0F176 | V8_AXIS_CHILD |
| UNM_130 | 0x0F18E–0x0F195 | Flat 0x4D vector in alternate branch (FND-000046) | Absent | FLAT_CONTROL_QUARANTINE |
| UNM_131 | 0x0F196–0x0F19D | Flat 0x4D vector in alternate branch (FND-000046) | Absent | FLAT_CONTROL_QUARANTINE |
| UNM_132 | 0x0F19E–0x0F1A5 | Flat 0x4D vector in alternate branch (FND-000046) | Absent | FLAT_CONTROL_QUARANTINE |
| UNM_133 | 0x0F1AA–0x0F1B1 | Flat zero vector; one alternative in two-valued output family (FND-000056; REC-000057) | Absent | FLAT_STATE_CONTROL_QUARANTINE |
| UNM_134 | 0x0F1B2–0x0F1B9 | Flat 0x1A vector; one alternative in two-valued output family (FND-000056; REC-000057) | Absent | FLAT_STATE_CONTROL_QUARANTINE |
| UNM_135 | 0x0F1BA–0x0F1C1 | Flat zero vector; one alternative in two-valued output family (FND-000056; REC-000057) | Absent | FLAT_STATE_CONTROL_QUARANTINE |
| UNM_136 | 0x0F1C2–0x0F1C9 | Flat 0x1A vector; one alternative in two-valued output family (FND-000056; REC-000057) | Absent | FLAT_STATE_CONTROL_QUARANTINE |
| UNM_137 | 0x0F1CA–0x0F1D1 | Step vector 00,85,85,85,85,85,85,85; fixed raw query grid 0,32,…,224 (FND-000057) | Absent | RAW_QUERY_CURVE_CANDIDATE |
| UNM_138 | 0x0F1D2–0x0F1D9 | Same step payload; distinct branch-selected object (FND-000057) | Absent | RAW_QUERY_CURVE_CANDIDATE |
| UNM_139 | 0x0F1DA–0x0F1E1 | Same step payload; distinct branch-selected object (FND-000057) | Absent | RAW_QUERY_CURVE_CANDIDATE |
| UNM_140 | 0x0F1E2–0x0F1E9 | Same step payload; alternate-family object (FND-000057) | Absent | RAW_QUERY_CURVE_CANDIDATE |
| UNM_141 | 0x0F1EA–0x0F1F1 | Same step payload; alternate-family object (FND-000057) | Absent | RAW_QUERY_CURVE_CANDIDATE |
| UNM_142 | 0x0F1F2–0x0F1F9 | Same step payload; alternate-family object (FND-000057) | Absent | RAW_QUERY_CURVE_CANDIDATE |
| UNM_143 | 0x0F276–0x0F27D | Zero vector with explicit raw axis 0x0E2C1 and query FFFF85A8 (FND-000058; REC-000059) | Root 0x0F276 | V8_ROOT_CONSTANT |
| UNM_144 | 0x0F316–0x0F31D | Direct-index vector; observed selector domain 0–3, full 8-byte extent retained (FND-000047) | Absent | RAW_DIRECT_INDEX_CANDIDATE |
| UNM_145 | 0x0F322–0x0F325 | Separate direct-index vector; four reachable entries (FND-000047) | Absent | RAW_DIRECT_INDEX_CANDIDATE |
| UNM_146 | 0x0F326–0x0F32D | Zero vector with explicit raw axis 0x0E2C1 and query FFFF85A8 (FND-000058; REC-000059) | Root 0x0F326 | V8_ROOT_CONSTANT |
| UNM_149 | 0x10146–0x10155 | All-FFFF threshold sentinel vector (FND-000042) | Root 0x10146 | V8_ROOT_CONSTANT |
| UNM_151 | diff 0x10BAE–0x10BB7; object 0x10BAE–0x10BBD | Eight-entry direct-index vector; frozen difference span captures only first five words (FND-000043; REC-000046) | Root 0x10BAE full 8x1 | V8_ROOT_RAW |
| UNM_152 | diff 0x10BD8–0x10BDB; object 0x10BD8–0x10BE7 | Eight-entry raw query-axis payload; not a valid monotonic physical axis (FND-000044; REC-000047) | Root 0x10BD8 full 8x1 | V8_ROOT_RAW |
| UNM_159 | 0x11714–0x11717 | Two bound/fallback values 0x0FA7/0x0315; reader path loc_69DA4 (FND-000062) | Absent | RAW_PAIR_CANDIDATE |
| UNM_160 | 0x11722–0x11723 | UWORD 0x2D42 participates in two target reader paths (FND-000063) | Absent | RAW_SCALAR_CANDIDATE |

## Actual gaps and next work

1. **WO90225 — additive V9 raw inclusion.** Include the 16 listed target objects from the exact V8 baseline using raw scaling and generic/provisional naming. Use the proven fixed raw query grid only for the six step vectors; use sample indices for discrete vectors/parameter pairs; represent the one-word values as scalars. Do not invent physical names, units or axes, and do not merge byte-identical placements.
2. **WO90224 — source-side reader enrichment.** Trace the separate local readers of `0x095A6`, `0x095B4), and `0x0971A`. This is optional enrichment and **not** a raw-inclusion prerequisite under the active definition policy.
3. The other 15 non-V8 rows have evidence-backed flat/control/record dispositions. Do not generate another address-per-WO trace batch for them.
4. FND-000046’s five non-V8 alternatives at `0x0F16E–0x0F19E` are flat `0x4D) payloads. They remain quarantined from the active tuning surface; their unresolved physical meaning does not create a tuning-map blocker.

## Guardrails and scope

No V8 XML/manifest, ROM, LST, scanner, Findings record/index, Tier-A assignment, WO90094, or protected legacy register was modified. The 36-root cross-architecture M4R semantic-transfer hold is separate and unchanged.
