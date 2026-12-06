# M4R-to-MR18 calibration dictionary — initial investigation

**Date:** 2026-12-03  
**Status:** Initial investigation recorded; full relational A2L-to-EL19A reconciliation remains open  
**Target:** EL19A / Nissan MR18DE, Versa C11X MT, SH7058 / FID `8CMCKRN5`  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Disposition:** Research-only. No EL19A semantic, axis, conversion, unit, or XML promotion.

## 1. Why M4R is a valid donor family

Renault's 2007 registration document describes the jointly developed Renault-Nissan M1G 1.8–2.0 L gasoline family. Its table places Renault M4R in that family for Clio III/Laguna III and Nissan MR18DE in the same family for Tiida/Tiida Latio/Versa. This makes M4R a high-value engine-family donor for MR18DE calibration research. It does **not** establish that M4R and MR18DE are identical engine variants, ECU implementations, calibration values or physical conversions.

Source: [Renault 2007 Registration Document, powertrains table, p.31](https://companiesmarketcap.com/universal-registration-documents/23853.urd.en.2007.pdf#page=33).

## 2. Source assets

| Family | A2L | Paired calibration source | Git blob IDs |
|---|---|---|---|
| M4R-746 | `EVIDENCE/renault new/m4r/RD9A0200_INV.A2L` | `EVIDENCE/renault new/m4r/D9A0201653_DOSMOT.S19` | A2L `447b3b8725652fe30e028d97167a7738e257b850`; S19 `682c420bb87c3038799be2910cf43fdeeab957e7` |
| M4R-712 | `EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L` | `EVIDENCE/renault new/m4r/m4r_2/D96C002553_B_ED_BMS.ULP` | A2L `320f1a81f4f18dbe93032cd5d085a783471fd8f9`; ULP `2fe577586ef311a16acd420a4f31347d4f90254b` |

M4R-712 has additional calibration states in the repository. Each must remain a distinct image paired to the shared A2L declaration source.

## 3. Direct A2L inventory and cross-version consistency

A preliminary direct Latin-1 block scan produced:

| Declaration | M4R-746 | M4R-712 |
|---|---:|---:|
| CHARACTERISTIC VALUE | 5,947 | 4,954 |
| CHARACTERISTIC CURVE | 547 | 453 |
| CHARACTERISTIC MAP | 310 | 194 |
| AXIS_PTS | 317 | 257 |
| COMPU_METHOD | 576 | 491 |
| MEASUREMENT | 10,297 | 8,981 |
| FUNCTION | 788 | 688 |

The two A2Ls share 5,475 CHARACTERISTIC names. All 5,475 retain the same VALUE/CURVE/MAP kind; 5,440 retain the same kind and declared point-count geometry; 5,436 share the declared axis mode, input-quantity name, point count and lower/upper bounds. This is declaration-level similarity, not proof of identical axis conversion or raw axis data.

A comparison of referenced conversion definitions found 5,097 shared characteristics with identical RAT_FUNC coefficients and output units across the two versions. Conversion method identifiers often differ even when their definitions match. Conversely, at least 245 shared-name conversion signatures differ; examples include `Ctp_ajs_drag_t1_dly` (coefficient 100 vs 1000) and `Ctp_n_mat_fac` (256 vs 255). Methods are not all rational functions: M4R-746 has 494 RAT_FUNC, 73 TAB_VERB and 9 TAB_INTP methods; M4R-712 has 442 RAT_FUNC and 49 TAB_VERB methods. Referenced conversion tables must also be compared before their meaning can be treated as identical.

**Count reconciliation required:** this raw-block scan found 6,804 M4R-746 CHARACTERISTIC blocks plus 317 AXIS_PTS blocks. WO70068 reports 6,755 CHARACTERISTIC/AXIS_PTS symbol keys and 576/576 COMPU_METHOD parity. The block-count/key-count discrepancy is not yet reconciled. Do not use the raw scan as the canonical-parser denominator. WO70068 also documents a parser limitation affecting some MEASUREMENT descriptions with escaped quotes.

## 4. What the current EL19A cross-match covers

The repository's canonical A2L parser already parses the full relational declarations. WO70049 explicitly confirms that full relational object dictionaries, including scalar declarations, exist in the build-time reference-index object. The limitation is persistence: `run_nissan_rom_family_index.py` invokes `romraider_ref_index.py build --compact`, and `compact_reference_index()` deliberately removes the `a2l` object collection and large `a2l_by_addr` lookup. The committed compact index `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/workbench/rr_roms_reference_index.json` sets `compact_projection.omitted_full_a2l_objects=true`; it records omitted lookup counts instead of the full objects. WO70094 therefore encountered `omitted_lookup_counts.a2l_by_addr=48747` and could not perform the intended full relational join. The dictionaries were parsed during generation, but they are not currently available as a persistent, queryable A2L relational export.

The existing EMS3110 shape bucket remains narrower: it extracts 428 M4R-746 and 315 M4R-712 CURVE/MAP vectors. It does not turn the thousands of VALUE scalars or standalone AXIS_PTS into target candidates. The raw scan counted 857 M4R-746 and 647 M4R-712 CURVE/MAP declarations; the difference between declarations and extracted vectors remains to be itemized. Thus the key gap is not parser capability or missing A2L input; it is the lack of a separately persisted, full M4R relational export and a target join that consumes it.

Stage 3 reports 41 target rows with an EMS3110 lead; 40 distinct target addresses carry an M4R-746 or M4R-712 lead. The EMS3110 candidate set also contains a separate Kangoo 1.6 donor, so mixed EMS3110 counts are not M4R-only. Across M4R entries there are 17 exact 16-bin normalized-shape lead records at four target addresses and 57 Pearson-≥0.990 lead records across 36 target addresses.

Neither test is a raw equality test. The quant16 algorithm independently normalizes each vector to its own minimum/maximum and quantizes it to 16 bins. Pearson tests trend similarity. Neither proves equal bytes, storage, address, axis, conversion or function. The existing code correctly labels these as `cross_arch_donor`, `sh705x_compatible=False`, and `is_target_proof=False`.

## 5. Initial candidates and counter-evidence

**Best first structural candidate: EL19A `0x110DA` ↔ M4R `Ctp_sta_off_ofs`.**

- EL19A target registry: 8-point UWORD, 16-byte extent, with direct target axis pointer `0x0FC40`.
- Target axis record `AX-0FC40-2-8` is byte-verified in the target ROM; UWORD BE values are `[50, 55, 60, 65, 70, 75, 80, 90]`.
- Both M4R A2Ls define `Ctp_sta_off_ofs` as an 8-point UWORD CURVE with coolant-temperature input `Vxx_tco` and `AXIS_PTS_REF Ctb_sta_tco`.
- Stage 3 reports an exact normalized-shape lead from M4R-746.

This candidate has matching storage width and point count, unlike several byte-width-mismatched leads. But the target axis is not yet reconciled to the M4R coolant-temperature axis and conversion. Keep it as a hypothesis.

**Lower-confidence leads:** EL19A `0x0E634`, `0x0E7D0`, and `0x0EFDC` have exact quant16-shape leads to M4R-746 `Ctp_ajs_etc_coup_clos`, `Ctp_ajs_etc_coup_sli`, and `Ctp_ajs_gear_rat`. The EL19A targets are UBYTE with an implicit fixed query grid 0, 32, ..., 224; those donor curves are UWORD with named gear-ratio/gear axes. That width/query mismatch argues against copying donor labels.

Other high-Pearson matches also require negative checks. For example, EL19A `0x10FEA` is traced as an 8-point UWORD lookup over query knots 0, 0x2000, ..., 0xE000; that is not enough to identify it as an M4R coolant-temperature curve. Target reader/query registers remain authoritative.

## 6. Assessment and follow-up

M4R should be treated as a **high-value first-line engine-family donor**, not merely an incidental cross-architecture shape corpus. The two A2Ls share extensive calibration vocabulary, geometry and many conversion definitions. The canonical parser already creates the full relational dictionaries during the family-index build; the missing product is a persistent, size-managed export of those records and a target-side relational join that consumes them.

It is still not safe to populate EL19A XML with M4R names, units, axes or conversions. WO70094 was correctly RECORD_ONLY; no target-side semantic transfer was made. No calibration XML or target evidence was changed in this investigation.

Next work, in order:

1. Reconcile canonical parser output counts against the raw block scan; account for CHARACTERISTIC, AXIS_PTS, COMPU_METHOD, COMPU_TAB/COMPU_VTAB, RECORD_LAYOUT, FUNCTION and reference edges.
2. Add a bounded persistent export from the existing full in-memory A2L index before compaction. Preserve all VALUE scalars, CURVE/MAP objects, AXIS_PTS, conversion methods/tables, record layouts, FUNCTION/GROUP relationships and source hashes; prefer a deterministic JSONL/TSV plus compressed full-detail sidecar over publishing the full unbounded reference index.
3. Join those dictionaries to the complete EL19A candidate and reader registers. Treat raw-byte matches, geometry matches, normalized shape and Pearson as distinct evidence classes.
4. Trace the strongest candidates on EL19A, starting with `0x110DA` / `Ctp_sta_off_ofs`, then test axis/query/consumer compatibility and retain false friends.
5. Promote names, units, conversions, axes or XML entries only when the target-side reader/query/consumer evidence supports them.

## 7. Progress-recording assessment

Local evidence capture is generally strong: WO70049, WO70068, WO70094 and WO70082 record bounded objectives, sources, methods, results, limits and publication status. Stage 3 JSON/TSV and the axis/query registers preserve machine-readable evidence and non-promotion boundaries.

There is one important data-persistence gap: the full relational A2L objects exist during the build, but the committed compact reference index explicitly drops them. WO70094 records the resulting inability to access the large A2L address lookup. There was also no single concise M4R resume note. This report closes the navigation gap and identifies a precise export improvement; it does not claim that the missing persistent export has already been built. It is additive, does not create a new FIFO assignment and does not supersede earlier work orders.

### Subsequent relational and scalar triage (2026-12-04)

The separate relational export and first target join were subsequently published and validated. Follow-up triage is recorded in:

- `EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/M4R_EL19A_RELATIONAL_TRIAGE_V1.md` — joins each donor characteristic's own declared AXIS_PTS_REF to the target-axis crosswalk and reports the separate one-element scalar probe.
- `EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/m4r_el19a_scalar_value_probe_manifest_v1.json` — counts and three low-count scalar numeric-coincidence review candidates.
- `EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/m4r_el19a_110da_first_case_join_v1.json` — refreshed query-source and `FFFF84BE` writer boundary.

The scalar probe found numeric same-width coincidences, not byte identity or target semantics. The `FFFF84BE` field remains unresolved despite sensor-related context in adjacent `FFFF84BB` structure members. No target XML or semantic promotion resulted.
 
### Source pointers

- `CONTROL/WO70049.md` — M4R donor assets and pairing.
- `CONTROL/WO70068.md` — parser parity and known parser boundary.
- `CONTROL/WO70094.md` — previous donor crosswalk and false-friend set.
- `CONTROL/WO70082.md` — Stage 3 integration.
- `EVIDENCE/STAGE3_EL19A_UNIFIED_LEADS.json` / `.tsv` — target-ranked M4R/EMS3110 leads.
- `EVIDENCE/EL19A_AXIS_COMPLETION/curve_axis_vectors_v1.jsonl` and `curve_reader_query_register_v1.tsv` — target axis/query evidence.
- `tools/el19a_stage3_crossmatch.py` and `tools/romraider_ref_index.py` — comparison and parser implementation.


## 2026-12-04 continuation — independent work orders and first target traces

New coordinator work orders (all with `depends_on: []`; no worker FIFO or integration lock added):
- `CONTROL/ARCHIVE/2026-12-06/closed-work-orders/WO90034.md`: resolve the `FFFF84BE` writer and copied descriptor-pointer path (P1).
- `CONTROL/ARCHIVE/2026-12-06/closed-work-orders/WO90035.md`: trace target consumers of `0x14ED4` and `0x14EF4` (P1).
- `CONTROL/ARCHIVE/2026-12-06/closed-work-orders/WO90036.md`: implement evidence-weighted M4R relational ranking (P2).

First-pass evidence packages:
- `EL19A_FFFF84BE_WRITER_TRACE_V1.md` with JSON/TSV: confirms the `0x110DA / 0x0FC40` query path, resolves outward mirror-copy direction and the copied pointer slot `FFFFB6F0`; direct writer of byte offset +3 remains unresolved.
- `EL19A_SCALAR_CONSUMER_TRACE_V1.md` with JSON/TSV: `0x14ED4` is the first member of a sentinel-selected two-word fallback/output pair; `0x14EF4` is the first upper clamp limit in a paired two-channel calculation. Caller/output consumers and physical domains remain open.
- `M4R_EL19A_RELATIONAL_TRIAGE_V1.md` corrected for the donor-conversion arithmetic error and updated with these target-side roles.

No EL19A XML, calibration semantics, conversion or units were changed. M4R remains cross-architecture donor evidence only.


## 2026-12-04 verified continuation update

### Independent work orders
- `CONTROL/ARCHIVE/2026-12-06/closed-work-orders/WO90034.md` — P1, FFFF84BE writer provenance; currently IN_PROGRESS, no dependency/FIFO added.
- `CONTROL/ARCHIVE/2026-12-06/closed-work-orders/WO90035.md` — P1, scalar consumer traces; currently IN_PROGRESS, no dependency/FIFO added.
- `CONTROL/ARCHIVE/2026-12-06/closed-work-orders/WO90036.md` — P2, relational ranking implementation; pipeline completed and CI verified.

### FFFF84BE writer status
- `EL19A_FFFF84BE_WRITER_TRACE_V1.md` and JSON/TSV record direct writes to record offsets +1, +2 and +6 but no direct +3 writer.
- `sub_2245C` copies seven bytes from `FFFF84BB..FFFF84C1` outward to `FFFF84B4..FFFF84BA` and `FFFF84C2..FFFF84C8`; it is not an incoming writer.
- ROM pointer `FFFF84BB` at `0x16DA4` is copied as a longword into descriptor RAM slot `FFFFB6F0` by `sub_24EA8`; the annotated listing has no explicit code reference to that RAM alias. The only direct table-base code use at `0x020432` updates descriptor counters at +0x0E/+0x10. Dynamic/indexed consumers remain a possibility, so the writer remains unresolved.
- `0x110DA / 0x0FC40` query source is confirmed at `0x091110` and the lookup call at `0x09154A`; no physical domain is assigned to FFFF84BE.

### Scalar target roles
- `0x14ED4` is the first word of a conditional fallback pair selected when a stack argument byte is `0xFF`. `sub_562D4` returns the pair through a caller pointer at `FFFF8AA6/FFFF8AA8` in `sub_55518`. The caller reads the pair at `0x055C8A/0x055C92` into stack locals +0x50/+0x52, then a two-entry status-controlled loop at `0x055D00..0x055DC8` can read `UWORD[SP+0x50+2*R7]` at `0x055D78` and store it into `GBR+2*R7` at `0x055DB2`. Other branches choose alternate buffers. Pair's physical domain and final GBR-pair consumer remain open.
- `0x14EF4` is an upper clamp bound for the first signed intermediate in a paired two-channel calculation at `loc_56B3C`. It is reached from pointer-table entry `0x2195C -> 0x56B38 -> 0x56B3C`; this is not `sub_56AAA`, which separately initializes the `FFFF8A38` block and returns. The dispatcher of entry `0x2195C` remains unresolved. No target unit is inferred.
- Later handler-state byte readers are separately recorded for `FFFF8B70/71/72/73`; because the target is big-endian and the code reads individual bytes, these are not promoted as full-word or physical-unit consumers.
- The earlier arithmetic typo `25,600 × 4 = 6,400` has been removed. Donor `x*4` is recorded only as donor declaration evidence; it is not applied to EL19A.

### Relational ranking / CI
- Rank implementation and tests: `tools/rank_m4r_el19a_relational_candidates.py` + packed source/test payloads; test runner uses standard `unittest` discovery.
- Evidence report: `M4R_EL19A_RELATIONAL_RANK_V1.md`; manifest: `m4r_el19a_relational_rank_manifest_v1.json`.
- One rank row per target × source-scoped donor characteristic: 11,207 ranked rows. Own-axis evidence follows only the exact donor characteristic's own `AXIS_PTS_REF`; target conversion/FUNCTION mappings remain UNKNOWN where unproven. Shape-only candidates are capped at T4.
- Tier counts: T2 own-axis/value lead with donor conflict 2; T3 own-axis only 2; T4 value-shape only 217; T5 weak/unresolved 10,986.
- Workflow `.github/workflows/m4r-el19a-relational-rank.yml`, CI run `47260744155` completed SUCCESS: 10 focused tests passed; 11,207 rows rebuilt; input pins and outputs verified; ranked table artifact `15806500896` uploaded (`m4r-el19a-relational-rank-v1`, 347,582 bytes, digest `sha256:ac2b791259be62fb24afbf1fe8c5ba669a6fe447b9b11620d3e55872566ab08e`).

No EL19A RomRaider XML, table unit, conversion, axis semantics or calibration value was changed. M4R data remains cross-family donor evidence only.


## 2026-12-04 final checkpoint — work-order lifecycle and scalar pair follow-through

Work orders are standalone/manual, `depends_on: []`, and are not inserted into Worker 1/2/3 FIFOs:
- `WO90034` — IN_PROGRESS; `FFFF84BE` writer unresolved. The descriptor-table alias `FFFFB6F0` is copied from ROM data but has no explicit direct code reference in the annotated listing; this is not proof of a write-through.
- `WO90035` — IN_PROGRESS; scalar target consumer tracing. `0x14ED4` caller-side pair is now traced into a branch-selected, two-element GBR working pair at `sub_55518` PCs `0x055D78/0x055DB2`. Further GBR consumers remain open. `0x14EF4` is read in `loc_56B3C` via pointer-table entry `0x2195C`, not in `sub_56AAA`; its dispatcher remains open.
- `WO90036` — CLOSED after published ranker/report/manifest and CI readback.

The scalar report's downstream byte-reader records distinguish `FFFF8B70` high/low bytes and `FFFF8B72` high/low bytes; no full-word physical interpretation or donor unit is assigned. No XML or target calibration semantics changed.


### Scalar follow-through extension — 0x14ED4 pair

The latest scalar trace now follows the pair beyond the caller's array selection. After `sub_55518` conditionally loads each fallback UWORD into `GBR+0/+2`, it upper-caps both against `UWORD[0x9184]` (stores `GBR+0x64/+0x66`), floors both against `UWORD[0x9182]` (stores `GBR+0x68/+0x6A`), and sets per-member changed flags at `GBR+0x97/+0x98`. This establishes a two-member range-limited processing path; the numerical bounds, physical domain and later consumers remain unresolved. No M4R units are transferred.


### Scalar trace extension — ratio/state handoff (2026-12-04)

- `0x14EF4`: the callback caller is resolved (`INT_TRAPA62 -> sub_20DCE`, 122-entry table, index 56 at `0x2195C`, pointer `0x56B38`, branch to `loc_56B3C`). The selected paired clamp values at `FFFF8BCA/BCC` become divisors in `sub_21AC0` signed ratio calculations: numerator is `UWORD[SP+0x70]` / `UWORD[SP+0x74]` times `0x6400`; zero divisors select `0xFFFF`. Each quotient is min-capped against `UWORD[0x917E]`, then max-floored against `UWORD[0x9180]`, and emitted at `FFFF2118/FFFF211A`.
- In the same handler, the pair at `FFFF2134/FFFF2136` is compared with `0x917E/0x9180` under separate per-channel branches; status bytes are written at `FFFF8C14/FFFF8C15`. A separate `sub_22008` call copies the 28-byte block `FFFF2118..FFFF2133` to `FFFF2134..FFFF214F`. It is a state/snapshot relationship, but exact ordering relative to the interrupt callback sweep remains unresolved.
- `0x14ED4`: the conditional fallback pair now traces through the caller's two-entry selection into `GBR+0/+2`, then through an upper cap at `UWORD[0x9184]`, a floor at `UWORD[0x9182]`, final words at `FFFF8A9C/FFFF8A9E`, and changed flags at `FFFF8ACB/FFFF8ACC`. Further independent uses and physical domain remain unresolved.

No M4R symbol, unit or physical interpretation has been transferred; no XML/calibration change.


## 2026-12-04 — WO90034 writer resolved and closed

The FFFF84BE writer is now proven at `0x03544E` in callback #22 `loc_353EC` (GBR=`FFFF84B8`, store offset +6). It selects current AN27/F406 NTC-derived `FFFF84C1` plus normalized companion `FFFF84BF`, or restores the prior callback-pass snapshot from `FFFF84C5/FFFF84C7`. `sub_20C38` copies `FFFF84BB..C1` to `FFFF84C2..C8` after the complete 62-callback loop, proving the hold-last mapping. When `FFFF9BC0.bit0` is clear, callback #22 instead uses alternate input `FFFF9B20+0`; adjacent callback #23 uses `FFFF9B20+9` when `FFFF9BC1.bit1` is clear. The source bank's upstream producer remains an explicit external-input boundary. WO90034 is CLOSED; no target XML or 0x110DA unit/conversion was changed.


## 2026-12-04 — WO90035 bounded scalar trace closed

The 0x14ED4 and 0x14EF4 target-side consumer trace is published and closed with explicit physical-domain boundaries. For 0x14ED4, the fallback pair flows through a guarded two-entry selection and per-channel upper/lower bounds into FFFF8A9C/FFFF8A9E; FFFF8ACB/FFFF8ACC record whether those final words differ from FFFF8A34/FFFF8A36. sub_56AAA seeds the baseline pair to 0x6400, matching the first 0x14ED4 raw default numerically only. For 0x14EF4, the ratio pair at FFFF2118/211A is copied to the prior-state block FFFF2134/2136 before the 122-callback INT_TRAPA62 sweep; callback 56 then compares that pre-sweep pair with current values and writes FFFF8C14/15. FFFF8C14 is read within the handler; FFFF8C15 has no same-GBR reader in the pinned static listing. Neither scalar receives a physical unit/domain from donor coincidences. No EL19A XML change.
