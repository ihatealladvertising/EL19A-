# WO90228 Residual Trace V2 — vector-reader and map-consumer follow-through

**Date:** 2026-12-06  
**Work order:** WO90228 — remains `IN_PROGRESS`  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target ROM SHA-256 (project-pinned):** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Annotated listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Listing SHA-256 verified locally:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Scope and status

This is a bounded follow-through on the V1 residuals, not a cohort closeout. The canonical V10 cohort still contains 43 distinct `DATA_CURVE_16PT` roots. V3 resolver lookup rows are useful search coordinates, but their `is_target_proof=false` flags mean they are not accepted as target callsite proof until checked against the pinned listing. Existing findings/work-orders are reused where they contain target-side evidence.

No ROM/XML/calibration changes are made. Raw values and provisional names remain unchanged.

## 1. Map result at FFFF8567 — write and mirror confirmed; consumer remains open

- `sub_3723C` sets R10 to `FFFF8534`, queries 4x4 UBYTE map `0x0A272` via `sub_22BC0` at PC `0x37CEA`, and stores the low result byte at `R10+0x33 = FFFF8567` at `0x37CF2`.
- The query path uses runtime bytes including `FFFF84A4` and word `FFFF85DA`; the latter is in the same `FFFF859C+0x3E` state block. The map is therefore not a static unused table, but its full physical input domains are not assigned here.
- `sub_20DCE`, called from `INT_TRAPA62` at `0x250A8`, calls `copy_longwords_by_size` with source `FFFF8534`, destination `FFFF84D4`, and size `0x60` (delay-slot setup at `0x20EF2`). This mirrors `FFFF8567` to `FFFF84D7` before the callback-dispatch loop.
- The published resolved RAM xref contains no read at `FFFF84D7`. The unresolved xref has indexed accesses through the `FFFF84D4` base; the three locally resolvable offsets are `+0x3E`, `+0x56`, and `+0x5D`, not `+0x33`. This is a bounded static-xref negative only: callback-mediated or more general computed-pointer use is not excluded.

**Disposition:** write and mirror proven; consumer unresolved. Do not classify as dead/unused and do not close the consumer chain.

## 2. Map result at FFFF1302 — two reads and continuing correction-state use confirmed

- `sub_4E24C` queries the 8x8 UBYTE map `0x0AB22` at `0x4E2B8`. Its query path includes the PID-0C engine-speed word `FFFF85B2`, plus state inputs/axes and post-lookup correction arithmetic.
- The corrected byte is stored at `FFFF1054+0x2AE = FFFF1302` at `0x4E32E`; the alternate branch stores fallback `0x80` at `0x4E33E`.
- The same routine reads the byte at `0x4F4BC` and again at `0x4F5CE`. It is zero-extended and compared after scaling; the path updates bit `0x10` in `FFFF1DD2` at `0x4F60C` under additional status/mode gates.
- The selected intermediate is then passed into the next correction stage: it is written to `FFFF1020` in the delay slot of the `sub_4F6DE` call at `0x4F664`; that routine and the caller's following comparisons/threshold gates result in a word write to `FFFF1C78+0x24 = FFFF1C9C` at `0x4F6C4`.
- `FFFF1C9C` has additional consumers in other routines, including `sub_31DAA`, `sub_44CAE`, `sub_4B94E`, `sub_4D33C`, `sub_4DAB0`, `sub_4DDEC`, and others. The reviewed evidence establishes propagation into further correction/state logic, but not a terminal fuel, spark, throttle or rev-cut actuator.

**Disposition:** the prior “no downstream read” gap is closed: there are two reads and a continuation into `FFFF1C9C`. Physical semantics and final actuator endpoint remain open.

## 3. RPM-conditioned vector 0x0EB30 — reader, accumulator and gated status effect confirmed

- `sub_480A4` calls the 16-point UBYTE vector `0x0EB30` at `0x48120` through `sub_22E10`.
- Query input is U16 `FFFF859C+0x16 = FFFF85B2`, the OBD PID-0C engine-speed word. The caller subtracts `0x60`, arithmetic-shifts right once, and bounds the resulting query before the lookup. This is a target-side RPM-conditioned path, not a donor-only inference.
- Lookup result is offset by `0x80`, accumulated with the existing UWORD at `FFFF1054+0x32E = FFFF1382`, bounded, and stored at `0x48150`.
- The accumulator is compared with ROM UWORD `0x9318` at `0x48156–0x48162`. Under additional state conditions, including `FFFF84B4+6` compared with ROM `0x8EE2` and bit `0x10` of `FFFF860B+0x0A`, the routine sets or clears bit `0x10` in `FFFF1DC0` at `0x481D4`.
- `sub_447D4` reads `FFFF1DC0` at `0x447F6`. This state participates in branch/threshold selection and affects the update of `FFFF105C` at `0x44988` (with alternate writes at `0x449AC)); further state/correction logic follows. No engine-cut actuator is proven by this chain.

**Disposition:** a real RPM-conditioned software correction/feedback path is proven. It does not, on current evidence, prove an engine rev limiter or cut endpoint.

## 4. Additional 16-point roots checked against target listing

### 0x0E974 — V1 negative overturned; WO90141 reopened

Three target calls are present at `0x3BB1A`, `0x3C042`, and `0x4130E`, all to `sub_22E10`. They read U16 query words `FFFF85D6` (first two) and `FFFF85AE` (third), store to separate result bytes `FFFF1F0C`, `FFFF1F0D`, and `FFFF1F0E`, and each result is consumed in a same-routine state gate. The old WO90141 V1 “no code reference” conclusion was false. Correction report and TSV are published; `CONTROL/WO90141.md` has been reopened to `IN_PROGRESS`. Physical source domains and later terminal state effects remain unresolved.

### 0x0F062 — pressure-domain candidate, not RPM/VSS

- `sub_AAAE0` loads U16 `FFFFA324+0x14 = FFFFA338`, takes its high byte, and calls `sub_22F28` with table base `0x0F062` at `0xAAAF0`.
- The return is stored at `FFFF2150+0x848 = FFFF2998` in the `RTS` delay slot at `0xAAAFE`.
- The V3 RAM/OBD join maps `FFFFA338` through snapshot alias `FFFFA360` to Mode 01 PID `0x32` (“Evap system vapor pressure”, SAE `s16(A,B)/4`, Pa). The target listing proves the source address and lookup; the diagnostic PID name/alias is cross-reference evidence, not a direct instruction-level label.
- A downstream terminal consumer of `FFFF2998` has not been established.

### 0x0F072 and 0x0F082 — separate lookups and a combined downstream value

- Both calls occur in `sub_4BCEE`. The `0x0F072` call at `0x4BE08` uses a query derived from U16 `FFFF8494` and additional runtime scaling/intermediates; the physical domain of `FFFF8494` is unresolved.
- The `0x0F082` call at `0x4BE1C` uses UBYTE `FFFF859C+0x0D = FFFF85A9`; that byte's physical domain is also unresolved.
- Delay-slot accounting matters here: the `0x4BE0A` store to `FFFF1054+0x0DD = FFFF1131` runs before `sub_22E10` executes and therefore saves the query-side value, not the lookup result. The actual `0x0F072` result is stored to `FFFF1054+0x414 = FFFF1468` at `0x4BE14`; the `0x0F082` result is stored to `FFFF1469` at `0x4BE26`.
- The routine adds those result bytes, clamps the sum to UBYTE, stores it at `FFFF1467` at `0x4BE56), scales it using another runtime byte, and stores a UWORD intermediate at `FFFF2150+0x7A4 = FFFF28F4` at `0x4BE72`. The result is further transformed in the same routine; its physical purpose/terminal consumer remain unresolved.
- The routine has an independent entry gate on `FFFF1D99+0x3A` bit `0x10`. Neither vector is thereby established as an RPM or VSS limiter surface.

## Evidence sources and limits

- Annotated target listing SHA-256 is pinned above; all newly listed PCs are from that listing.
- `EVIDENCE/WO65118_ram_byte_bit_xref.tsv` (SHA `2665ee62669ddcc141c1f659c0a1d4ac2cdaf423`) and `EVIDENCE/WO65118_ram_byte_bit_xref_unresolved.tsv` (SHA `9561c1abb75e213815a2efaab115e1ecf945930b`) support the bounded RAM-access statements for the `FFFF84D4` mirror.
- `EVIDENCE/EL19A_SEMANTIC_CONTEXT_V3_AXIS_JOIN_V1.json` supplies lookup candidate coordinates and some OBD/snapshot alias joins. Rows marked `is_target_proof=false` are not substituted for the target-listing trace.
- Existing `FND-000018` remains the target-side evidence for the `0x0ED64/0x0EDA0` coolant-query family; the lack of a 0x0EDA0 resolver row is not treated as a missing reader.
- Existing `FND-000001`, `FND-000019`, `FND-000026`, `FND-000038`, `FND-000036`, `FND-000041`, `FND-000051`, `FND-000052`, and `FND-000081` remain no-repeat evidence inputs where applicable; their remaining consumer boundaries are not silently promoted to complete.

## Remaining work

1. Complete the consumer search for `FFFF8567` / mirror `FFFF84D7`, including callback-dispatched and computed-pointer paths; the current result is only a bounded static-xref negative.
2. Continue from `FFFF1C9C` and the downstream status/state fields to the first consequential engine-control endpoint for the `0x0AB22` chain.
3. Finish each of the 43 `DATA_CURVE_16PT` roots with a per-callsite query-source, transform, branch, result-store, and first-consumer record. Reconcile existing V1 findings/closed WOs against the pinned listing; the `0x0E974` correction shows why an old negative cannot be accepted without fresh listing coverage.
4. Resolve the physical sources and downstream consumers for `0x0F062`, `0x0F072`, and `0x0F082`; also continue other unclosed roots, including roots whose resolver rows have no target-source joins.
5. Keep the separate open map/source paths `FFFF85AC` and `FFFF85A4`, and the lack of a target-proven VSS query, explicitly unresolved.

**Conclusion:** this checkpoint closes specific downstream-read gaps and adds several target-verified vector traces, including one RPM-conditioned feedback path. It does **not** close the 43-vector cohort, does **not** establish a global negative for engine rev limiting or vehicle-speed limiting, and does **not** authorize WO90228 closure.
