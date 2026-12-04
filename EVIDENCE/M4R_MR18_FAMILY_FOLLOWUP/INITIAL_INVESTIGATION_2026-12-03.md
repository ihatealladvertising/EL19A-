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
- `CONTROL/WO90034.md`: resolve the `FFFF84BE` writer and copied descriptor-pointer path (P1).
- `CONTROL/WO90035.md`: trace target consumers of `0x14ED4` and `0x14EF4` (P1).
- `CONTROL/WO90036.md`: implement evidence-weighted M4R relational ranking (P2).

First-pass evidence packages:
- `EL19A_FFFF84BE_WRITER_TRACE_V1.md` with JSON/TSV: confirms the `0x110DA / 0x0FC40` query path, resolves outward mirror-copy direction and the copied pointer slot `FFFFB6F0`; direct writer of byte offset +3 remains unresolved.
- `EL19A_SCALAR_CONSUMER_TRACE_V1.md` with JSON/TSV: `0x14ED4` is the first member of a sentinel-selected two-word fallback/output pair; `0x14EF4` is the first upper clamp limit in a paired two-channel calculation. Caller/output consumers and physical domains remain open.
- `M4R_EL19A_RELATIONAL_TRIAGE_V1.md` corrected for the donor-conversion arithmetic error and updated with these target-side roles.

No EL19A XML, calibration semantics, conversion or units were changed. M4R remains cross-architecture donor evidence only.
