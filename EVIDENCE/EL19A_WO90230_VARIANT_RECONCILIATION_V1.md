# WO90230 — Variant-matrix consolidation and dead-surface disposition (V1)

**Disposition: BOUNDED COMPLETE — 2026-12-07.** The 129-root V10 population, 168-row EL19A/EL13A variant index, frozen 97-row scalar register, and canonical four-ROM run-30 comparison evidence have been reconciled. The output is an additive disposition proposal, not a deletion pass. No ROM, XML, tool, LST, A2L, Findings record, or protected work-order register was modified.

**Target:** EL19A / `VERSA f501.bin` / FID `8CMCKRN5` / SH705822N / big-endian / 1 MiB.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## 1. Pinned inputs and independent denominators

| Population | Source | Rows / objects | Pinned identity |
|---|---|---:|---|
| V10 table-root selector | `EVIDENCE/EL19A_WO90228_129_TABLE_COHORT_V1.tsv` | 129 | Git blob `064186e2299dc65a5bd3be1f24ce98beb2a0c281` |
| EL19A/EL13A unmapped-target index | `INDEX/el19a_vs_el13a_unmapped_targets.tsv` | 168 | Git blob `347a9fd5645607e976743811513100f3496cfbb7` |
| Completed scalar/flag dispositions | `EVIDENCE/EL19A_WO90222_97_SCALAR_DISPOSITION_V1.tsv` | 97 | Git blob `0822986ec74ee209efe0d73e1d1259d97cb16e02` |
| Four-ROM canonical comparison | `EVIDENCE/EL19A_MT_AT_CVT_VARIANT_RECONCILIATION_V2.json` | 4 ROM inputs | Git blob `6fa793cfe047c83993a6ba6ed3073d7c3e426e81` |

These are deliberately separate populations. The 129 selector is not the 168-row diff/variant index, the 97 scalar register, the 291 scanner-table-base census, or the 441-row M4R coverage inventory. The 97-row WO90222 register is consumed as a completed immutable input; its scalar traces were not repeated.

### 129-root source reconciliation

The 129 roots are unique by **address + end-exclusive extent + byte count** (129/129; zero duplicate placements). The same V10 selector yields 128 address+extent matches in V7 and one V10-only placement, `0x0EDA0`.

| V10 root class | Count | Treatment |
|---|---:|---|
| 3D map data | 36 | Distinct map placements |
| 16-point data curves | 43 | Distinct curve placements |
| Explicit axis vectors | 21 | Retain as axis objects, not data curves |
| Constant/flat curves | 25 | Constant/non-tunable candidates; retain address evidence |
| Axis + constant/flat overlap | 4 | Counted once as roots; dual role retained |
| **Total** | **129** | **Unique address+extent roots** |

The cohort contains 79 non-axis, non-constant data roots (43 curves + 36 maps). The four axis/constant overlaps are counted in both role summaries but only once in the 129-root denominator. The canonical four-column projection of this roster (address, end-exclusive extent, byte count, root class) has Git blob SHA `c5d68cb7884c1b0288aa6f42509d2fd4b64b1222`.

## 2. The 34-versus-36 zero-pattern discrepancy

The current 168-row index reports:

| `variant_pattern` | Rows |
|---|---:|
| `calibrated_diff` | 107 |
| `el19a_zeroed` | 36 |
| `el19a_ff_disabled` | 5 |
| `el13a_zeroed` | 9 |
| `el13a_ff_disabled` | 4 |
| `calid_string` | 4 |
| `checksum` | 2 |
| `bitflag_flip` | 1 |
| **Total** | **168** |

The older 34-zero summary predates two address-level classification corrections. Comparing the previous index blob `f18c1f62bd1cfaebb6ea320278e043c72906aad1` with the current blob shows exactly two changed `variant_pattern` fields and no row additions/removals:

- **UNM_155 / `0x11370`:** prior `el13a_zeroed`, now `el19a_zeroed`. The target byte itself is `FF`, not literal zero. The bounded reader path reads companion `0x11384=00), forcing the numerator/result to zero under its qY/state gates.
- **UNM_156 / `0x113C4–0x113C7`:** prior `el13a_zeroed`, now `el19a_zeroed`. Target thresholds are `0x015E` and `0x02FC), not zero. The first threshold path has qY already gated to zero by UNM_161; the second comparison is unreachable in that reader path. Its exact-value twin at `0x091EE` is a separate placement.

Thus **36 is the current reconciled pattern count**, not 36 newly discovered all-zero tables. The labels identify target-vs-donor pattern/effective behavior; they do not, by themselves, establish dead code.

Across the 54 special zero/FF-pattern rows (36 + 5 + 9 + 4), the index contains 34 scalar/flag runs, 19 uncatalogued-table rows, and one Cat179 axis row. The 34 scalar/flag rows are joined to the frozen WO90222 per-row dispositions in the new disposition TSV; none is re-traced or blanket-pruned.

### Intersection with the 129 roots

Exactly **three** of the 129 roots have one of the four special zero/FF variant patterns in the 168-row index:

- `0x0AFF2` — EL19A-zeroed 4×4 UBYTE map.
- `0x0ED8C` — EL19A-zeroed 16×1 UBYTE curve.
- `0x0EE48` — EL19A-zeroed 16×1 UBYTE curve.

All other special rows are separate scalar/flag, uncatalogued-table, or axis placements outside this 129-root selector. Conversely, the six variant-index rows within the cohort that carry an index pattern are not all disabled: `0x10CC2`, `0x12A4E`, and `0x12D18` are calibrated-diff axis vectors, not zero/FF surfaces.

## 3. Four-ROM status matrix and source-pinned method

The canonical scanner evidence is the WO90145 run-30 Actions artifact:

- Workflow run: `46814085758`; artifact: `15573005881`.
- Artifact ZIP SHA-256: `393427570d48484681a1cf1a69301fdb7757919235af6b1fe3a1b838a5be035f`.
- Scanner commit: `7155a4ca9baf9389b0d153625a64fcb75f1c9daa`.
- All 25 export-manifest outputs were independently checked in WO90145 V2; this execution also re-hashed the downloaded ZIP to the manifest digest above. It does not claim the scanner itself was re-executed.

| ROM role | Identity / MCU | Bytes | Run-30 calls / resolved / helpers / unique table bases | Fresh input SHA-256 |
|---|---|---:|---:|---|
| EL19A target MT | FID 8CMCKRN5 / SH705822N | 1,048,576 | 377 / 362 / 34 / 291 | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` |
| EL13A CVT | FID 8CMCKRN5 / SH705822N | 1,048,576 | 377 / 362 / 34 / 291 | `50acb08f0e913a048d96846b0a87da633e787627b33dfea29110bd8b5d1af54a` |
| 8W83B AT | FID 8CMCDVN3 / SH705822N | 1,048,576 | 376 / 360 / 34 / 290 | `b515a81f80bb32993b3ccf7376792f612fc19fec2421ac462a3eceb89ef23606` |
| EE310 MT | FID 4CMC2LPDA / SH705520N | 524,288 | 325 / 308 / 37 / 248 | `680be19d3483c0d6b338ee7c2f7f9ee176f75469a1393721c74142ab4daa110f` |

EL19A and EL13A are same-FID/same-MCU comparison inputs; their byte differences are candidate generators, not proof of CVT causation. 8W83B is the same SH705822N family but has a different FID and relocated table layout. EE310 is a 512-KiB SH705520N image; its payload relations are cross-architecture structural context only, not direct SH705822N semantic corroboration.

The canonical run-30 8W83B reconciliation resolves the historical count collision:

- 250 unique 8W83B donor table bases have an exact payload+length hit; 155 of those are the **non-trivial exact subset**, not a differing-payload class.
- 249 are relocated exact donor bases; one is same-address exact.
- 14 bases have same-address + shared-helper-kind relations (one identical, 13 differing payload).
- On the target-base denominator, 260 EL19A bases have an exact hit and 31 do not. There are 1,050 exact target/donor relation pairs because relations are not one-to-one.
- The prior `250 exact / 155 same-geometry differing / 101 no-match` line is not a valid disjoint partition. The source-pinned evidence supports 31 target bases without an exact hit, not 101.

### Address-level 129-root crosswalk

The new compressed TSV crosswalk uses the exact 129-root roster and the four per-ROM run-30 table exports. For each scanned target root it retains separate donor-address lists for exact payload+length, non-trivial exact payload, same-address+shared-helper, same-address identical/differing, and same-geometry+helper+type+extent differing candidates. It does not select a “best” donor or transfer names/units.

| Donor | Roots with run-30 target table row | Exact-payload roots | Non-trivial exact roots | Same-address + shared-helper roots (identical / differing) | Same-geometry differing candidate roots | No exact-payload roots |
|---|---:|---:|---:|---:|---:|---:|
| EL13A CVT | 123 | 103 | 71 | 123 (100 / 23) | 123 | 20 |
| 8W83B AT | 123 | 101 | 69 | 5 (1 / 4) | 123 | 22 |
| EE310 MT | 123 | 73 | 49 | 0 (0 / 0) | 123 | 50 |

These are **target-root cardinalities within the 123 roots that have a run-30 target table row**, not donor-base totals and not disjoint semantic classes. “Same geometry differing” means a structural candidate relation only. The crosswalk preserves the donor addresses; its 123-root same-geometry hit count is not evidence that all 123 roots have the same function.

Six V10 roots have no target table-base row in the pinned run-30 scanner export: `0x09DAE`, `0x0EDA0`, `0x0C956`, `0x119C4`, `0x0D656`, and `0x123C4`. They remain in the 129-root roster and are marked `NO_TARGET_SCAN_ROW`; this is not a no-reader result or a no-match statement. The separate WO90228 V10 query/reader evidence remains authoritative for its mapped candidates. In particular, do not silently count a missing scanner-base row as a no-match donor result.

## 4. Variant disposition and pruning proposal

The machine-readable `EL19A_WO90230_VARIANT_PATTERN_DISPOSITION_V1.tsv` has all 54 current zero/FF-pattern records, exact target/donor bytes, reader PCs, the matching WO90222 scalar disposition where applicable, a target-evidence synopsis, and one of the following dispositions:

- **REUSE_WO90222_SCALAR_DISPOSITION_NO_REPEAT (34 rows):** retain each exact scalar/flag role and its completed disposition. No additional scalar census, blanket zero/FF deletion, or repeated reader trace.
- **QUARANTINE_CONSTANT_NON_TUNABLE_KEEP_PLACEMENT (5 rows):** `0x0AFF2`, `0x0B002`, `0x0E658`, `0x0ED8C`, `0x0EE48`. Preserve each address/extent and reader evidence; the lookup results are constant in this target, though some outputs feed subsequent calculations/state predicates.
- **QUARANTINE_ZERO_BRANCH_VECTOR_KEEP_PLACEMENT (4 rows):** `0x0E5D0`, `0x0E5D8`, `0x0E5E0`, `0x0E5E8`. Preserve all four placements and their RAM selector alternatives. Do not claim a branch unreachable: the selector is `U8[FFFF99FE].bit0`, not ROM byte `0x99FE`; its producer/freshness remains unresolved.
- **KEEP_RAW_STATE_CONTROL_NON_TUNABLE (5 rows):** `0x0F136`, `0x0F13E`, `0x0F146`, `0x0F276`, `0x0F326`. Their zero lookups feed state/flag or downstream difference paths. They are not deletable as dead code.
- **KEEP_RAW_BRANCH_SELECTOR_NON_TUNABLE (2 rows):** `0x0F1AA`, `0x0F1BA`, the two zero-valued alternatives in a branch-selected 0 / `0x1A` output family.
- **KEEP_RAW_CONTROL_NON_TUNABLE (1 row):** `0x0F0C2` yields signed `-128` and suppresses a positive predicate; retain its control effect.
- **QUARANTINE_THRESHOLD_SENTINEL_KEEP_PLACEMENT (1 row):** `0x10146`, all-FFFF UWORD sentinel. This is an active bounded threshold behavior, not a tunable 8-point calibration curve.
- **KEEP_ACTIVE_TARGET_THRESHOLD_PAIR (1 row):** `0x091EE`; it is EL13A-zeroed, while EL19A has non-zero threshold words `0x015E/0x02FC).
- **PRESERVE_TARGET_AXIS_EL13A_ZEROED_ONLY (1 row):** `0x1072C`; target axis breakpoints are present and used by `0x10286.axis1`. The EL13A-zeroed pattern does not apply to EL19A.

The 17 EL19A-zeroed uncatalogued table rows are therefore not one uniform “dead table” class: five are constant/non-tunable candidates with bounded zero results; four are conditional branch alternatives; the remainder feed state/control or remain raw because their physical effect is unresolved. The 4x4 `0x0AFF2` and four 8-point `0x0E5D0–0x0E5E8` vectors have confirmed readers and zero outputs; that supports non-tunable/constant presentation, **not deletion of the storage placement or reader code**. The donor declarations that resemble `0x0AFF2`/the selector group do not establish their physical identity because target axes/query differ and no target function identity is proved.

For the four EL19A-FF scalar rows, the per-row sentinel-like/other disposition remains the closed WO90222 register. For the EL13A-zeroed/FF-disabled scalar rows, the pattern belongs to the donor comparison and is not a reason to prune the EL19A target record. The EL13A-zeroed axis `0x1072C` is likewise preserved because the target axis is populated and reader-linked.

**MT/CVT/AT-exclusive conclusions:** none are asserted without a target-specific selector and first consequential consumer. Same-address difference, relocated exact payload, same geometry, and zero/FF content remain separate evidence classes. No M4R EMS3110 shape-only semantic transfer is used.

## 5. Final disposition and limits

- The 129-root, 168-row, 97-row, and four-ROM populations are separately reconciled and machine-readable.
- The 34-vs-36 change is resolved to UNM_155 and UNM_156; no count is substituted across denominators.
- Exact target-side branch/query/first-consumer evidence is retained where published; unresolved producer/freshness and physical semantics remain explicit rather than filled by donor assumptions.
- The new prune register is additive. It proposes constant/non-tunable and state-control categories without deleting ROM placements or XML objects.
- No XML, ROM, LST, A2L, tool source, Findings record, or protected active-work-order register was changed. No claim is made that the whole 129-root cohort is a semantic-negative population.

**Next parent objective:** WO90043 remains `IN_PROGRESS`. The remaining WO90228 reader/consumer cohort and the independent active micro-work orders retain their own status and ownership; WO90230's bounded closure does not close the parent roadmap or those assignments.
