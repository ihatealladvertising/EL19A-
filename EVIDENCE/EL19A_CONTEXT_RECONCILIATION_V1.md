# EL19A V22 Context Reconciliation (Staging)

This report joins the pinned EL19A V22 definition inventory with target-side helper/CFG observations and the existing direct-reader, scalar, corpus, MR20/M4R, population-B, and exemplar evidence. It is a reconciliation of existing evidence, not a new scan campaign. The generated ledgers are review aids; this work does not edit calibration XML or promote donor names, units, scaling, or semantics.

## Pinned inputs

| Input | Identity |
|---|---|
| Target ROM | `VERSA f501.bin`, FID `8CMCKRN5`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` |
| V22 XML | SHA-256 `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553` |
| Canonical root/axis inventory | SHA-256 `33c5cd1a27dace7e1013024801c396ca353b66c6e4e7c33725031fef7eb5852d` |
| Exemplar index | SHA-256 `8f8f14f88d2289e52c4c47bb807876a2829402fcae3f2de8daa48af79aefff02` |

## Findings

The pinned V22 definition contains **374 roots and 384 child-axis elements**: 203 addressed dynamic-axis entries and 181 static-inline entries, representing 152 unique addressed axis locations. This establishes what is currently present in V22; it does not, by itself, prove that every semantic label or physical unit is correct.

The target helper scan produced **293 candidates**. Of these, 289 match V22 roots (44 exact geometries and 245 X/Y-swapped), two match existing V22 axis addresses, one is an overlapping extent, and one conflicts with CFG at its call site. The 589-row CFG context sweep contributes 362 table, 177 axis1, and 50 axis2 observations. The independent 425-row CFG address reconciliation classifies 289 as root matches, 134 as axis matches, one as root-absent, and one as a hold.

Two exceptions should remain unresolved rather than be promoted:

| Address | Evidence | Disposition |
|---|---|---|
| `0x0D8D6` | Target helper describes a 16×16 U16 extent that is in bounds and has a matching target payload hash, but it overlaps the CFG 16×1 U16 object at `0x0DAB6` by 32 bytes. | Keep as overlap review; not a clean new root. |
| `0x0E6F6` | Helper scan assigns call PC `0x434FE` to this address; CFG assigns the same call to `0x0DAB6`. | Hold the helper address and reconcile the call's pointer/argument path. |

The helper scan covers all 147 unique axis addresses it reports, and all are represented in V22. Five other unique addressed V22 axis locations do not appear in that helper-axis list: `0x0CD56`, `0x0F50A`, `0x1005E`, `0x12C7E`, and `0x12CBE`. The V22 inventory already contains them; absence from this one scan is not evidence that they are absent from the ROM. The earlier recommendation to rediscover `0x0F50A` and `0x1005E` is withdrawn: existing target reader records already establish their use. `0x0F50A` is passed to the `0x0AF72` reader at `0x0AE928`, with a branch-selected query derived from `U16[FFFF8494] >> 8` or `0xFF`; the physical domain remains unresolved. `0x1005E` is passed for `0x10D7A` at `0x6FC98`, queried by `U8[FFFF9860+0x8F]`; the older `FFFFA324` hint is superseded. The `0x10D7A` payload is Q12 unity, so the reader/axis is established even though this ROM's curve is flat.

The legacy curve-reader register is a more consequential population gap than the bounded helper scan. Its 286 rows include 56 marked `DEFERRED_SOURCE_ONLY_NOT_TARGET_EXPORT`: 46 unique curve addresses, nine already present in V22, and **37 absent from the pinned V22 root inventory**. Rejoining those rows to the pinned ROM found a target reader call for 36 of the 37 external addresses; 34 have both a reader observation and a recomputed payload hash matching the pinned ROM. Two rows (`0x0DAD6`, `0x0F3FE`) have payload-hash discrepancies under the register's stated element-width × point-count extent and remain held. `0x08EA0` has a verified payload hash but no direct reader located. These are review candidates, not 37 automatically confirmed calibration surfaces: some use implicit sample-index grids, and membership, use, and semantics remain separate evidence questions.

One external candidate is substantially stronger than a generic lead. Curve `0x0EBE8` is an eight-point UBYTE lookup payload (`40 40 40 40 20 00 00 00`) with a matching target-ROM hash, read by `sub_22EFC` at `0x4DB1A`. Its separately stored axis `0x0E09A` has the raw UWORD sequence `0, 32, 64, 96, 128, 160, 192, 224`; that axis is not in the current V22 inventory. The query is `UBYTE R6 = U8[FFFF849A]`, and the curve result participates in a later calculation that writes `FFFF1C8C`; the curve's physical purpose and output meaning remain unresolved. This establishes a target-readable curve/axis pair outside V22, not a transferable semantic name. M4R A2Ls have the same raw axis vector under `ldp_tco_ip_nr_mpl` in both donor variants, but target-side provenance traces `FFFF849A` to a quotient-derived byte also used in CAN PID `$43` serialization. That does not establish coolant-temperature units or the physical role of the EL19A curve. The donor match is a useful falsification guard, not a label to copy.

The Population-B axis-slot work has reconciled 42 of 91 slots; 49 remain. The five-row named-axis audit has two provisional annotations, two holds for anomalous alternating-zero patterns, and one structure with no physical axis arguments that should retain a raw `uint8` sample-index axis. These are evidence states, not automatic definition changes.

Cross-ROM evidence enriches review but does not independently establish a target definition. The 292-row corpus join has 268 exact target extent-and-payload matches, three address-only matches, and 21 rows without scanner counterparts. The MR20 matrix has 99 raw-axis rows (95 marked `el13a_same`, with 397 summed MR20 hits); it does not establish units. The exemplar index matched 278 target candidates, with 23 exact slot geometries, 12 name-consensus proposals, and three name conflicts. These remain contextual leads: names, dimensions, and scaling are not copied automatically.

The 2,072 direct-reader rows have **zero verified coordinate mappings**; their 55 root and two axis address matches are numeric-only. The separate 2,739-row scalar population is likewise not table proof. Therefore neither population should be used to claim additional confirmed tables without target-side access and extent evidence.

## Generated staging outputs

`tools/el19a_context_reconciliation.py` writes:

- `context_reconciliation.json` — pinned inputs, evidence counts, and proof boundaries.
- `target_objects.tsv` — 758 V22 root/axis rows enriched with available helper, CFG/query-sink, reader, corpus, MR20, population-B, named-axis, and exemplar context.
- `candidate_review.tsv` — 5,239 bounded leads and exceptions from the joined evidence.
- `source_only_curve_candidates.tsv` — 56 source-only reader-register rows, including target payload bytes/hash checks, V22 membership, query/axis context, and donor-axis context without semantic transfer.

The current generated files are under `out/context_reconciliation/multimodal_v2/` and are staging outputs, not release artifacts. A durable compressed bundle of the reconciliation outputs, EL19A and CD002 exemplar scans/previews, and pinned exemplar index is preserved at `EVIDENCE/EL19A_CALIBRATION_RECOGNITION_ARTIFACTS_2026-12-16.zip`. It contains 50 files (590,311,193 uncompressed bytes; 21,917,029 compressed bytes), passed ZIP CRC verification, and has SHA-256 `d50b786f7123672e7a5a87248ad47ce404b6a25c1645ba85c1ddb13d63f3313c`. The archive is a storage convenience for staging evidence, not a release artifact. Direct-reader and scalar inputs were downloaded from Actions run `49482457234`; the original run artifact must be available to reproduce those two joins. Regenerate the contextual scan and exemplar matches with the pinned index before running the reconciliation builder.

## Next bounded work

1. Keep the two payload-hash discrepancies (`0x0DAD6`, `0x0F3FE`) held until their recorded extents and target hashes reconcile; separately resolve the `0x434FE` call conflict and `0x0DAB6`/`0x0D8D6` overlap.
2. Triage the 37 source-only curve roots outside V22 into reader-backed curves, indexed payloads, and unresolved/non-reader objects. Treat `0x0EBE8`/`0x0E09A` as an evidence-backed raw curve/axis pair, but do not transfer donor units or semantics.
3. Resolve the 49 remaining Population-B axis slots and retain the anomalous named-axis holds until their stored patterns and reader expectations are explained. Promote only evidence-backed geometry or axis facts; leave donor semantics quarantined.

## Completeness boundary

The current V22 definition inventory is countable (374 roots and 384 axis children), but it is **not a complete inventory of all reader-backed EL19A curves**: `0x0EBE8` alone disproves that stronger claim, and the source-only register exposes 36 more external addresses with reader calls. The evidence supports a defensible V22 membership list plus a separately ranked external-candidate cohort; it does not yet support saying that every calibration table in the entire ROM has been found or semantically identified.


## Subsequent adjudication — 2026-12-25

The earlier `0x0E6F6` hold above is superseded by `EVIDENCE/EL19A_0E6F6_FALSE_ROOT_AND_E6F8_READER_TRACE_V1.md`: the scanner's call-PC association at `0x434FE` conflicts with the target CFG pointer calculation, which selects the `0x0DAB6` bank. Bytes at `0x0E6F6–0x0E6F7` are the tail of an eight-byte `0x05` constant run; reject `0x0E6F6` as an independent root.

The paired `0x10C32` residual is resolved by `FINDINGS/reconciliations/REC-000048.md`: it is an all-zero 8×1 UWORD reader window beginning five UWORDs into the existing `0x10C28` vector, overlapping it by six bytes. Preserve the one non-tunable `0x10C28` XML object; `0x10C32` and `0x10C42` are reader aliases/windows, not separate calibration objects.

These are object-boundary dispositions only. No physical semantic label or tunable function is assigned to either address.
