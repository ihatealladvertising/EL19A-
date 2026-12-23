# EL19A knock-count surface candidate register — 2026-12-22

## Purpose and disposition

Bounded pattern-match/elimination record for the three EL19A 16×16 UBYTE surfaces at `0x0B012`, `0x0B112`, and `0x0B212`.

**Current disposition: strongest candidate family is Nissan knock-count/protection qualification (`mMKNKCPRT`), but semantic identity remains CONFLICTED with donor XDF misfire-detection-threshold labels.** Do not rename or promote the EL19A XML objects on this evidence alone. Keep the current neutral/provisional labels and raw UBYTE treatment.

This is an evidence update, not a new work order. No XML, ROM, calibration values, or existing finding records are changed.

## Target facts (reused, not re-traced)

From [FND-000025](../FINDINGS/records/FND-000025.md), [WO64830](../CONTROL/WO64830.md), [WO65824](../CONTROL/ARCHIVE/2026-12-13/WO65824.md), and [WO90234 V2](EL19A_WO90234_KNOCK_AND_CORRECTION_SINK_GRAPH_V2.md):

- `0x0B012`, `0x0B112`, `0x0B212` are contiguous 256-byte 16×16 UBYTE surfaces.
- Shared axes: row/Y `0x0E0BE`, column/X `0x0E0E2`; exact raw vectors:
  - `0x0E0BE`: `08 10 14 18 20 28 30 38 40 48 50 58 60 68 70 78`
  - `0x0E0E2`: `10 14 18 1C 20 28 30 38 40 48 50 58 60 68 70 78`
- Query coordinates are `U8[FFFF85A4]` for rows and `U16[FFFF8494] >> 8` for columns. Their physical domains are not established by this record.
- `0x0B012` and `0x0B112` are mutually exclusive alternatives selected by `FFFF35BD.bit1`; both write `FFFF2871`. `0x0B212` is unconditional and writes `FFFF2870`.
- Target output is an unsigned byte used in sentinel/threshold comparisons and internal status/counter updates. The traced path does not decode the map value into degrees, timing, dwell, or another physical retard quantity. This establishes threshold/qualification-like use, not whether the protected event class is knock or misfire.
- The three payloads differ from one another; they share their first three rows and diverge from row 3. The B012 payload has a saturating `0x80` ramp in its upper-left region.

## Donor comparison A — Nissan SH7058 A2L knock family

Repository donor crosswalk `EVIDENCE/WO70027_TABLE_MAP.tsv` identifies donor `mMKNKCPRT` at `0xAA9E` as a 16×16 `REC_UBYTE_C` map with axes `mTKNKCPN` (`0x1216C`) and `mTKNKCPI` (`0x1215C`). The donor caller is listed at `0x54264`.

The corresponding axis payload hashes in `EVIDENCE/WO70027_AXIS_MAP.tsv` are:

- `mTKNKCPN`: `683e61ed4a4f4c638c660beb64dc537b434b7c0433b943577accab1fb96e4fe6`
- `mTKNKCPI`: `b4659863dfd1e6291bda2e627ffebe6e654d610980c73c4373cfc0c019765365`

The EL19A axis hashes are different:

- `0x0E0BE`: `a1f317ba81b92fc64506c6cac43b8180f69ae2e18dd8cf545ef738380f1d5e22`
- `0x0E0E2`: `34525846900966a554698151c2c4f7f61934d90410e5aa24c374cd62fa29d4b2`

Therefore the match is geometry and donor-family naming, **not exact axis payload identity**.

### Important donor payload caveat

`EVIDENCE/WO70027_PAYLOAD_COMPARE.tsv` reports the donor `mMKNKCPRT` payload hash as `5341e6b2646979a70e57653007a1f310169421ec9bdd9f1a5648f75ade005af1`, identical across its two donor ROM comparisons. However, the same file reports the exact same 256-byte payload hash for donor `mMMBTCPRT` (MBT correction protection family). This makes the donor payload itself **non-discriminating between those two donor labels**. It is not evidence that EL19A's payload equals either donor payload.

WO65319's family summary places `mMKNKCPRT` in a broader knock-control family, but explicitly classifies the EL19A B-family correspondence as unresolved because target geometry/output differs from donor knock-retard tables. The A2L label is useful vocabulary, not target proof.

## Donor comparison B — VQ40DE SH7058 XDF misfire-threshold trio

The pinned `19BE2A.xdf` bridge evidence maps:

| XDF donor | EL19A target | Delta | Donor label |
|---|---|---:|---|
| `0xB191` | `0x0B012` | `-0x17F` | Misfire detection threshold (A) [?] |
| `0xB291` | `0x0B112` | `-0x17F` | Misfire detection threshold (B) [?] |
| `0xB391` | `0x0B212` | `-0x17F` | Misfire detection threshold (D) [?] |

All are 16×16 UBYTE structures. The donor's own `[?]` confidence marker explicitly means the semantic role is unproven. The XDF guide's roughness-threshold/RPM/load description is donor-side only and cannot be assigned to EL19A.

The target's common geometry, contiguous 0x100-byte spacing, and shared first-row motif support a related table family. They do not distinguish knock-count qualification from misfire roughness thresholds. The donor is VQ40DE, not an EL19A engine definition; transfer remains structural only.

## Elimination and confidence

| Candidate interpretation | Assessment | Reason |
|---|---|---|
| Direct knock-retard degrees / timing correction | **Eliminated for this reader path** | Target output remains UBYTE threshold/status data; no degree conversion or timing sink in the traced consumers. |
| Knock-count / knock-protection qualification surfaces | **Strong candidate; unconfirmed** | Nissan donor A2L has a same-geometry UBYTE `mMKNKCPRT` knock-count-protection map; target behavior is threshold/counter-like. Axis vectors do not match exactly and donor payload is shared with a non-knock donor label. |
| Misfire-detection threshold surfaces | **Live competing candidate; unconfirmed** | Three-way XDF structural alignment with explicit misfire-threshold labels; XDF labels carry [?], and no target misfire endpoint has been proven. |
| Generic threshold/index maps unrelated to knock or misfire | **Not eliminated** | Target evidence establishes threshold/qualification behavior but not the event source. |

**Confidence:** HIGH in target geometry, queries, selector, and output behavior; MEDIUM-LOW in knock-count family correspondence; MEDIUM-LOW in misfire-threshold correspondence; LOW in final physical identity.

## Next bounded discriminator

Do not repeat the completed `sub_77608` reader/sink trace. The useful next step is to resolve the producer/domain and consumer meaning of the already-known target RAM fields:

1. Identify the producer and physical/event domain of `FFFF85A4` and the high byte of `FFFF8494` (the two table query coordinates).
2. Search existing target evidence for where `FFFF2870` / `FFFF2871` are consumed after this lookup, especially diagnostic misfire counters/status versus knock-event counters/protection state.
3. Reconcile `FFFF35BD.bit1` with the mode/state that selects the B012 versus B112 alternative.
4. Only if existing target evidence cannot distinguish the event class, inspect donor function membership around the Juke `mMKNKCPRT` caller and the VQ40DE XDF's A/B/D selection metadata. Do not infer target identity from a donor label alone.

A positive target-side misfire endpoint would favor the XDF interpretation; a positive knock-event counter/protection endpoint would favor `mMKNKCPRT`. Until then, preserve both hypotheses.

## Sources

- [FND-000025](../FINDINGS/records/FND-000025.md)
- [WO64830](../CONTROL/WO64830.md)
- [WO65824](../CONTROL/ARCHIVE/2026-12-13/WO65824.md)
- [WO65319](../CONTROL/WO65319.md)
- [WO70027 table map](WO70027_TABLE_MAP.tsv)
- [WO70027 axis map](WO70027_AXIS_MAP.tsv)
- [WO70027 payload comparison](WO70027_PAYLOAD_COMPARE.tsv)
- [V23 + XDF bridge evidence](EL19A_V23_XDF_BRIDGE_EVIDENCE_V1.md)
- [WO90234 V2 knock/correction sink graph](EL19A_WO90234_KNOCK_AND_CORRECTION_SINK_GRAPH_V2.md)


## Target-side discriminator check — existing RAM provenance records

A follow-up review of the existing producer/consumer records narrows the next step but does **not** resolve knock versus misfire:

- `FFFF85A4` (the row query) is a snapshot byte copied from `FFFF85CC` by `sub_20DCE`. WO90260 traces `FFFF85CC = min((U16[FFFF8596] >> 8), 0xFF)` through its intermediate calculation and mirror path, but explicitly leaves the physical/event meaning unresolved. WO90245 found no alternate direct writer to `FFFF85A4` in its bounded listing scan. Thus the row coordinate is a derived state byte, not a proven RPM/load axis.
- `FFFF8494` (the source of the column high byte) is rolled in from `FFFF8496` by `sub_20DCE`. WO90261 traces `FFFF8496` to `sub_28C36`'s clamped derived value and identifies an A552 caller; its physical units remain unresolved. This does not prove the B-family column is load, RPM, or roughness.
- WO64830 and WO65824 already carry the B-family values through their bounded consumers. Their outputs feed unsigned threshold comparisons, status bits and internal counter/state maintenance. The documented endpoint remains internal state; no misfire diagnostic endpoint, knock-event sensor endpoint, or physical ignition-retard sink is identified. This reinforces the earlier exclusion of direct retard-degree maps but cannot decide the event class.
- `FFFF35BD.bit1` remains an unexplained selector. No mode label is inferred from the mutually exclusive B012/B112 selection.

**Result of this discriminator pass:** neither donor hypothesis wins. The A2L `mMKNKCPRT` match remains a plausible Nissan knock-count-protection family analogue, but its donor axes do not hash-match and its payload is identical to donor `mMMBTCPRT`; the VQ40DE XDF's misfire labels remain explicitly [?] and donor-only. Target RAM provenance currently supplies no physical/event discriminator.

### Refined next action

The next useful bounded target task is not another map-reader trace. It is a focused semantic search from the already traced internal status/counter fields (including `FFFF39F0/FFFF39F1`, `FFFF2D44/FFFF2D46/FFFF2D48`, and the `FFFFA378` / `FFFF2150+0x704/+0x706/+0x708` counter slots) to any already documented diagnostic monitor or knock-control consumer. In parallel, only if the repository already contains a relevant listing/callgraph extract, reconcile the selector `FFFF35BD.bit1` with its producer. Stop if these paths terminate in generic internal state again; do not open a broad global trace or create a new WO without authorization.


### Selector producer check

Existing WO65845 records a bounded indexed negative for the selector bit: the only confirmed access at `0x77CB4` is a read of `FFFF35BD` under the `sub_77608` GBR context (`FFFF34C1`), followed by `tst #2`; no producer/set/clear row was found in the inspected indexes. The later consumer block uses a different carried GBR context (`FFFF2D2C`) for its status fields. WO65845 explicitly leaves those bases unreconciled for the selector question. Therefore the B012/B112 alternative cannot currently be named as fuel, octane, knock/misfire mode, or any other operating mode.

This closes the cheap existing-evidence check: **selector origin remains external-or-unresolved in the bounded index, not a missing fact that can safely be inferred from the donor maps.** No new selector trace is justified without a concrete new target-side reference.


## Target misfire-monitor cross-check — existing DTC evidence

A search of the current target DTC artifacts found a real, separately classified ignition/misfire monitor:

- `EVIDENCE/EL19A_DTC_SCALAR_ENDPOINTS_V1.tsv` identifies P0300 (slot 10, status bytes `FFFFA092..FFFFA094`) with a call path `sub_79776` → `sub_71F74` at `0x79A44` / `0x79A54`; the delay-slot argument is `r4=0x0A` (slot 10). The row's evidence level is `CALLSITE_ARGUMENT_VERIFIED`, not numeric-threshold proof.
- The same row records P0301–P0304 cylinder-specific slots 9..6 in the adjacent monitor family. The monitor workspace includes `FFFF3454`, `FFFFB5E6` and `FFFF859C`; the paired `sub_5F5A8` reader inspects those DTC slots and reads ATU-II timer-capture input `FFFFF4AB` (`ATUII_TIOR3A_B`).
- `INDEX/dtc_198_crosswalk.tsv` / `INDEX/dtc_198_and_writers.tsv` record additional P0300–P0304 status-slot accesses inside `sub_77608` (for example P0300 at `0x786C8/0x786D0`, `0x78B18/0x78B20`, and `0x78CB2/0x78CBA`; corresponding cylinder-slot accesses occur in the same blocks).
- The B-family reader is also called by `sub_77608`, so the two functions' work is co-located in the wider engine-state routine. **That is only a co-location / shared-scheduling observation.** The available DTC records do not show a dataflow edge from `FFFF2870/FFFF2871`, `FFFF2834..FFFF2839`, or `FFFF27CA..FFFF27CE` into P0300–P0304 status slots or into the `sub_5F5A8` misfire-monitor input path.
- Conversely, WO90240 records the B-family's eight first-consequential sinks as the derived fields `FFFF2834`, `FFFF2839`, `FFFF27CB`, `FFFF27CA`, `FFFF2876`, `FFFF27CC`, `FFFF27CD` and `FFFF27CE`; WO64830/WO65824 then trace these into unsigned threshold comparisons, state bits and counter maintenance. The P0300 monitor artifacts do not identify those fields as its numeric thresholds.
- OBD Mode $06 cannot bridge this gap: [WO65242](../CONTROL/ARCHIVE/2026-12-13/WO65242.md) records an explicit unsupported-service response (`7F 06 11`) in the bounded service dispatcher. This is not a claim that no internal monitor data exist; it means a Mode $06 result/limit record cannot be used as the missing cross-reference on that path.

### Effect on candidate ranking

This check **weakens, but does not falsify,** the VQ40DE XDF's misfire-threshold interpretation. The target does implement P0300–P0304 monitor logic, but the currently documented monitor has its own timer-capture/status-slot path, and no bridge from the B-family outputs to that monitor has been demonstrated.

The Nissan Juke `mMKNKCPRT` knock-count-protection analogue therefore remains the leading family-name clue, while still only a donor analogy. I would now rank the live interpretations:

1. **Knock-count / knock-protection qualification — leading candidate, still unconfirmed.** Supported by the Nissan `mMKNKCPRT` 16×16 UBYTE family match and target threshold/counter-style processing. Not supported by exact axis or payload identity, nor by a target knock-event source endpoint.
2. **Misfire-detection threshold maps — secondary competing candidate.** Supported by the VQ40DE XDF's three-map structural alignment and the existence of a target P0300–P0304 monitor, but the XDF label itself is `[?]` and the target DTC path has no demonstrated dependency on the B-family results.
3. **Generic internal event/qualification thresholds — still possible.** The target-side sink trace identifies qualification and counter state, not the event class.

The distinction remains open. Do not rename the tables, convert their UBYTE values, or update V23 XML from this ranking. The immediate missing discriminator is a target-side edge from the B-derived threshold fields/counters to a verified knock-event state or a verified P030x monitor decision. Without such an edge, stop at family-level hypothesis.


## Target P0327/P0328 monitor cross-check — circuit-diagnostic path

The target DTC index also contains a P0327/P0328 pair, providing a second knock-related diagnostic reference separate from the P0300–P0304 misfire monitor:

- `INDEX/dtc_198_crosswalk.tsv` assigns P0327 to slot 127 (`FFFFA1F1..FFFFA1F3`, ROM record `0x1342C`) and P0328 to slot 128 (`FFFFA1F4..FFFFA1F6`, ROM record `0x13438`).
- `INDEX/dtc_198_and_writers.tsv` maps both through `sub_9580C`: P0327 fault-trip/pass-clear calls at `0x9587A`/`0x95886`, and P0328 at `0x958FC`/`0x9590A`. Their slot status bits are read via `sub_2270A` at `0x95932` and `0x9593E`.
- `EVIDENCE/WO65120_function_call_summary.tsv` records `sub_9580C` called from `sub_9595C`; `INDEX/function_gbr_map.tsv` records a local GBR setup to `FFFF371E` at `0x95812` and a later switch to `FFFF34B2` at `0x9592E`.
- [WO65050](../CONTROL/WO65050.md) says `sub_9595C` calls `sub_9580C`; the reviewed code uses `FFFF84D4`, `FFFF99F0`, `FFFF860B` and status/output bytes. It did not find a write/transfer into the separate `FFFF84B4` structure in that bounded predecessor group. The work order does not identify the B-family tables as inputs.

**Comparison with the B-family:** the latter's known lookup queries are `U8[FFFF85A4]` and `U16[FFFF8494] >> 8`, with table outputs then transformed into `FFFF2834..FFFF2839` and `FFFF27CA..FFFF27CE`. The indexed P0327/P0328 trace does not list any of those map outputs or derived fields as operands. The known P0327/P0328 monitor gate set is therefore distinct in the evidence currently available.

**Interpretation limit:** this is a diagnostic-path comparison only. The DTC index proves slot associations and helper calls; WO65050 provides a bounded group-level description, not a complete instruction-by-instruction semantic trace of `sub_9580C`. Do not infer a complete knock-sensor circuit monitor specification from the abbreviated DTC row, and do not equate a circuit-diagnostic P-code with combustion-knock event counting. No target-side edge from P0327/P0328 logic to B-family outputs, or vice versa, is established.

### Updated candidate ranking

1. **Knock-count / knock-protection qualification — leading candidate, unconfirmed.** The Juke `mMKNKCPRT` remains the closest Nissan family-name/geometry analogue, and the target's B-family processing is threshold/counter-like. No target knock-event source endpoint has been joined.
2. **Misfire-detection threshold surfaces — secondary competing candidate.** VQ40DE XDF alignment remains structural-only and its labels are explicitly `[?]`; the target P0300–P0304 monitor has a distinct recorded timer-capture/status path without a demonstrated B-family dependency.
3. **Generic internal event/qualification thresholds — still possible.** Current target evidence establishes qualification-state use, not the event class.

The P0327/P0328 path adds useful separation from generic misfire diagnostics, but it does not establish that the B-family maps are knock-count tables. Keep the current provisional symbols/raw values; no V23 XML promotion.


## Instruction-level check inside `sub_77608` — B-family vs P0300–P0304 status writes

This check resolves the co-location caveat using the pinned annotated LST directly (the exact `sub_77608` GBR base, `FFFF34C1`, is established in FND-000025):

### B-family numeric path

- B212/B012/B112 outputs are stored at `FFFF2150+0x720` / `+0x721` (`FFFF2870/FFFF2871`) at PCs `0x77CB2`, `0x77CD2`, and `0x77CEA`.
- Their in-function numeric consumers are in the early block: `0x77CEC` reads `FFFF2870`, then coefficient `0x8880` and `sub_223FC` produce `FFFF2834`; `0x77E90` onwards reads `FFFF2871` and uses coefficients `0x887C/0x887D/0x887E` plus `sub_223FC` to form `FFFF27CC/FFFF27CD/FFFF27CE`. Further `FFFF2870` coefficient consumers at `0x77E24`, `0x77E44`, `0x77E6A`, `0x77EF4`, and `0x77F16` remain within this early block.
- A bounded exact-displacement check in the same function found only the two reads of `GBR+0x41` at `0x785CA` and `0x786A8`; no write to that selector/status byte occurs in `sub_77608`. `GBR+0x1E`, `+0x2F`, `+0x42`, and `+0x45` also appear in the P030x block as gates, not as B-map result destinations.

### P0300–P0304 status path

- At `0x786A8`–`0x786C2`, the P030x update block tests `GBR+0x41.bit5` (`FFFF3502.bit5`), requires `U8[FFFFA378+0x474] >= 1`, and tests `GBR+0x1E.bit1` (`FFFF34DF.bit1`). It then ORs `0x04` into the `+1` status byte of DTC slots 10 through 6: `FFFFA093` (P0300), `FFFFA090` (P0301), `FFFFA08D` (P0302), `FFFFA08A` (P0303), and `FFFFA087` (P0304).
- The other indexed P030x status-update blocks at `0x78AF6`–`0x78B40` and `0x78C8A`–`0x78CDA` are also gated by separate `GBR+0x42`, `GBR+0x2F`, `GBR+0x1E`, or `GBR+0x45` bits, ROM UWORD `0x9220`, and the independent `FFFFA378+0x476` counter.
- These status-update instruction windows do not load `FFFF2870/FFFF2871`, `FFFF2834..FFFF2839`, or `FFFF27CA..FFFF27CE`; they use their separate flag/counter/threshold inputs. The B-family derived-value block and P030x status-bit block are therefore co-located within `sub_77608`, but no direct local dataflow edge from the maps into those P030x DTC status writes is present in the inspected instructions.

### Revised interpretation

This is a meaningful discriminator against the XDF's misfire-threshold label: the target's P0300–P0304 status handling has a separate local gate/counter/threshold structure, whereas the B-family has its own early coefficient-derived threshold fields and later generic qualification/counter consumers. It **lowers** the misfire-threshold hypothesis; it does not strictly falsify it, because this bounded pass does not prove that no indirect/shared state relationship exists outside the inspected local paths.

The leading candidate remains **knock-count / knock-protection qualification**, but still without a target knock-event source endpoint or target-side semantic label. Keep the three tables provisional and raw.
