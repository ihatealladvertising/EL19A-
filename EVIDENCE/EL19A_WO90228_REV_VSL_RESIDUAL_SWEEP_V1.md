# WO90228 — Rev limiter / vehicle-speed limiter residual sweep (checkpoint V1)

**Date:** 2026-12-06  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058, big-endian, 1 MiB  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Work order status:** IN_PROGRESS — bounded checkpoint; not a whole-population negative.

## 1. Result at this checkpoint

The 129-table denominator is reproducible as a V10 XML root selection. It is **not** 129 proven data maps and not 129 independent limiter candidates. The cohort contains 43 data vectors, 36 two-dimensional map roots, 25 explicit 16-point axis vectors, and 29 constant/flat vectors (four of those 29 are also axis-tagged). V7 produces 128 under the same rule; the only V10-only placement is the 16-byte vector at `0x0EDA0`.

Within the existing target reader/query evidence, eight V10 map placements have direct engine-RPM query lineage: `0x09B2E`, `0x09C2E`, `0x09DAE`, `0x0A272`, `0x0A342`, `0x0AB22`, `0x0B756`, and `0x0B956`. The reviewed first-consumer evidence classifies them as internal lookup/correction, selector staging, a correction accumulator, or feedback arithmetic—not a demonstrated engine rev-cut output. The complete `0x09C2E`/`0x09DAE` differential is neutral on the differential branch; the separate `FFFF1C79` negative-step path is **not driven by those map results**.

No target-verified vehicle-speed (VSS) query source and no VSL threshold/branch/actuator endpoint were found in the evidence reviewed. Several apparent RPM labels are contradicted by their actual input RAM (notably `FFFF85A4`, a raw/fixed/sentinel candidate, not an established RPM producer).

This is deliberately **not** a global statement that the entire 129-root population contains no limiter. The 79 data roots (43 vectors + 36 maps) are not all closed to a first meaningful consumer. Unknown query sources, readers and indirect consumers remain raw/provisional. WO90228 stays IN_PROGRESS.

## 2. Canonical denominator and source reconciliation

The selector applied to both XMLs is:
- top-level RomRaider `type="2D"`, `sizex=1`, `sizey=16`, storage `uint8`, `uint16` or `int16`; or
- top-level `type="3D"`, storage `uint8`, `uint16` or `int16`, excluding titles tagged `[CONST]` or `[FLAT]`.

| Source / class | Count | Interpretation |
|---|---:|---|
| V10 selected roots | 129 | Unique address + extent placements |
| V7 selected roots | 128 | Same selector; V10 adds only `0x0EDA0` |
| V10 one-column 16-point roots | 93 | Includes axis and constant vectors |
| Explicit `_2D_AXIS_` vectors | 25 | Axis data, not calibration data curves |
| `[CONST]` / `[FLAT]` vectors | 29 | Four overlap the 25 axis-tagged vectors |
| Non-axis, non-constant 16-point data vectors | 43 | Data-curve roots; semantics not all closed |
| Non-constant 2D-map roots | 36 | Map-data roots; 3 have `_3D_AXIS_` in the title but remain 3D map roots |
| Total data roots | 79 | 43 vectors + 36 maps |
| Duplicate address+extent placements in cohort | 0 | No duplicate root placement in this selected set |

The full V10/V7 XMLs are 346 / 321 top-level root objects respectively (child axes and scalings are not counted as roots). The 129 selector is narrower than those full root counts. It also does not replace the separate 97-row scalar/flag disposition.

**The 97 scalar/flag rows were reused, not repeated.** WO90222's `EVIDENCE/EL19A_WO90222_97_SCALAR_DISPOSITION_V1.tsv` contains 97 data rows and found no proven engine-RPM or road-speed limiter in that scalar set.

Additional catalogue cross-check:
- `CALIBRATIONS/discovered_tables_catalog.csv`: 185 rows; 55/129 selected placements have an address row, 74 do not.
- V8 reader-source JSON: 146 observation records; exact root-address join matches 63/129 selected roots, including 34/36 map roots.
- V7 helper/axis/query crosswalk: 180 rows / 58 distinct map addresses overall; all 36 selected 3D map roots have at least one target query/axis register row.
- The targeted map-consumer register has only six rows overall, four of which match this cohort. A missing row in any of these indexes is **not** proof of no reader or no consumer.

The canonical 129-row file records each root's address, end-exclusive extent, byte count, type/storage/dimensions, V7 same-address+extent result, axis/constant role, inline child axes, available target reader/query rows, snapshot-domain joins, reader-source observations, discovery-catalogue row, limiter disposition and exact evidence boundary:

`EVIDENCE/EL19A_WO90228_129_TABLE_COHORT_V1.tsv`

## 3. RPM-query paths reviewed

The RPM unit is grounded only where the RAM query has a target-verified PID 0x0C / engine-speed lineage. In the `FFFF85B2` family, the raw query is 12.5 RPM/LSB; helper/axis multipliers are applied only where the target reader uses them. Do not transfer that factor to unrelated axes or raw query bytes.

| Placement | Verified RPM query / axes | Target result and first meaningful sink | Limiter disposition |
|---|---|---|---|
| `0x09B2E` | `U16[FFFF85B2]` → axis `0x0E4BC`, helper ×4 (axis breakpoints ×50 RPM); X `U8[FFFF849A]` load | Raw UBYTE ignition-family lookup/selector and internal staging. Its output is not the separate FFFF1C79 limiter feed. | RPM-indexed internal lookup; no cut sink |
| `0x09C2E` | Same `FFFF85B2` / ×4 RPM axis and `FFFF849A` load query | Paired with `0x09DAE`; same axes/queries and byte-identical 256-byte payload. Masked differential is zero on that branch. | Differential neutral; not an RPM cut |
| `0x09DAE` | Same RPM/load query as `0x09C2E` | Distinct ROM placement; output cancels with `0x09C2E` in the differential branch. | Differential neutral; not an RPM cut |
| `0x0A272` | `U16[FFFF85DA]` PID 0x0C RPM → axis `0x0E006`, helper ×4; X `U8[FFFF84A4]` load | `sub_22BC0 @ 0x37CEA`; low byte stored to `FFFF8567`. WO70088's bounded consumer scan found no direct consumer; computed/indirect access remains possible. | RPM-indexed lookup; consumer open |
| `0x0A342` | `U16[FFFF85DA]` RPM query; Y axis `0x0DFFA` helper ×4; X `U8[FFFF857A]` | `sub_22C38 @ 0x37BF8`; stages `FFFF1852` / edge latch `FFFF185A`, scales to `FFFF189C` / `FFFF18C4`, then branches into `FFFF8568`, `FFFF1960` and `FFFF18DC` internal correction/status. Paired adjacent `0x0A382` is selected by `FFFF85FB.bit7`; that companion is outside the 129 V10 root set. | RPM-indexed internal correction; no cut sink |
| `0x0AB22` | `U16[FFFF85B2]` → axis `0x0E24D), helper ×4; X query is selected UBYTE (`0xFF` or `U8[FFFF849A]`) | `sub_22C38 @ 0x4E2B8`; lookup output is offset/scaled/clamped and published at `FFFF1054+0x2AE = FFFF1302`. The existing WO90149 trace stops at that staging value; later consumer semantics remain open. | RPM-indexed operating lookup; downstream open |
| `0x0B756` | `U16[FFFF85B2]` → X axis `0x0FCFC), helper ×1 (axis display ×12.5 RPM); Y `U16[FFFF8494]` | `sub_22CF8 @ 0x39FE2`; result `FFFF86E2) enters a 32-bit correction accumulator, with saturation/folding ending at `FFFF3456`. The paired `0x0B7D6` constant-neutral contribution is a distinct placement, not a second editable map inferred from payload similarity. | RPM-indexed correction accumulator; not cut |
| `0x0B956` | `U16[FFFF85B2]` → Y axis `0x0FDAC), helper ×1 (axis display ×12.5 RPM); X `U16[FFFF8494]` | `sub_22D30 @ 0x96A08`; result `FFFF27DE` consumed in `sub_969C2) feedback/arithmetic/saturation. Physical terminal endpoint is unresolved. | RPM-indexed correction/feedback; no cut sink proven |

### Important separation: the FFFF1C79 bounded-step feed

WO90076 and `EVIDENCE/EL19A_IGNITION_FAMILY/ffff1c79_reconciliation_v1.md` establish one writer at `0x42C14` and two readers (`0x46358`, `0x46BF6`). The shared writer tail has two gated feeds:
1. Differential feed only when `FFFF1D7F.bit7=1` and `FFFF1D82.bit5=0`: `FFFF10F8 + 256*((v_9C2E & 0x7F) - (v_9DAE & 0x7F))`. Because those two table payloads and their query/axis setup match, this differential is zero.
2. Otherwise, a negative-only bounded step toward `U16[FFFF1028+0x0C]`, with floor from `U8[FFFF1C8A]` and bound `U16[ROM 0x0923A]=0x0500` (1280); positive targets write zero.

This is an internal bounded-step limiter on `FFFF10F8`. The physical identity of that word and any terminal torque/fuel/throttle actuator are unresolved. It is not proof of an engine rev limiter, and its second feed is not driven by the 0x09B2E/0x09C2E/0x09DAE map outputs.

## 4. Apparent RPM labels that do not establish RPM

- `0x0A0E2`: X query is load `U8[FFFF849A]`; Y operand is `U8[FFFF85A4]`. The source path can supply `0xFF`; treat this as raw/fixed/sentinel, not RPM. Its consumer performs a two-gain correction blend into `FFFF1207)/`FFFF1206` staging.
- `0x0AFF2`: both axis queries use `U8[FFFF85A4]`; do not apply the old snapshot label “Engine Speed Coarse.”
- `0x0B012`, `0x0B112`, `0x0B212`: Y query likewise uses `U8[FFFF85A4]); X is `U16[FFFF8494] >> 8`. RPM is not established by the axis vector name alone.
- `0x0A552`: Y axis `0x0E291` has a ×4 helper profile, but the exact caller query producer is unresolved. This is only an RPM-compatible axis hypothesis; it is not a proven RPM-indexed limiter candidate.
- `0x0AB62)/`0x0AB72`: separate 4×4 UBYTE lookup paths with differing query inputs; prior trace keeps both raw. No limiter endpoint is established.
- `0x0AC62`, `0x0ACA2`, `0x0ACE2`, `0x0AD22`: transient-throttle lookups; reader axes are `FFFF83FA` and `FFFFA074`, first query `U8[FFFF859C+8]`, second caller-stack query; outputs stage to `FFFF2150+0x920)/`+0x921`. The target trace does not identify an RPM or VSS cut endpoint.

## 5. Adjacent candidates outside the 129 denominator

| Address / object | Why outside | Bounded evidence and disposition |
|---|---|---|
| `0x0BB56` | Constant-tagged 16×16 UWORD map excluded by the cohort rule | Crosswalk associates a query with `FFFF85AC), but that word has multiple writers and its physical domain is unresolved. Keep constant/raw; do not infer a high-resolution RPM limiter. |
| `0x0D8D6` | 16×16 UWORD; absent from V10 XML, so not in the 129 root set | WO65293 traces result to `FFFF154A), then adds a speed-derived breakpoint from `0x10E6A` in `sub_5C2A4`. The later branch/arithmetic ends in another lookup (`0xEAD8)); no target VSS source or actuator endpoint is proved. |
| `0x10E6A` | 8×1 UWORD vector, not a 16×1 vector or 2D root | Reader query is `max(0,(U8[FFFF859C+0x0D] << 8) - 0x2000)`; a physical vehicle-speed producer is not proven. Do not call it VSL. |
| `0x0A382` | Companion map not present as a root in the V10 selected set | It is a distinct adjacent 8×8 placement paired to `0x0A342` under `FFFF85FB.bit7`; its result shares the same internal correction/status path. Not a separate member of the 129 denominator. |

## 6. Vehicle-speed-limiter conclusion

No reviewed query register can currently be named as a target-verified road-speed / VSS input. `FFFF85B2` and `FFFF85DA` are PID 0x0C engine-speed values; `FFFF85A4` is not a proven RPM source and has fixed/sentinel behavior; `FFFF85AC` is a multi-writer raw query whose physical source is unresolved. The `0x10E6A` derived breakpoint and `0x0D8D6` consumer show a speed-related internal term, but do not close a vehicle-speed query source. Therefore no VSL threshold, hysteresis, clamp, branch polarity or actuator action is promoted.

No donor raw band (including 6,500–7,200 RPM) was used to assign a physical conversion or identify a limiter. No value-magnitude test was used as semantic proof.

## 7. Scope boundary and continuation

Completed in this checkpoint:
- exact 129-row address/extent manifest, V7 reconciliation and category counts;
- reuse of the complete 97-row scalar disposition;
- joined the 36 V10 map roots against the target helper/axis/query crosswalk;
- identified and separated verified RPM-query lookup/correction paths from false RPM labels;
- reused existing first-consumer traces for the map paths listed above;
- preserved raw/provisional definitions (no XML edits).

Still open:
- full reader and first-consumer closure for the 43 data-vector roots (the V8 reader-source index only joins five of those 43);
- two 3D map roots without an exact V8 reader-source observation and the map roots whose query source/terminal consumer remains unresolved;
- indirect/computed-pointer consumers after `FFFF8567` and downstream readers of `FFFF1302`;
- physical source of `FFFF85AC`, `FFFF85A4`, and any VSS-related input;
- full actuator endpoint, if any, for the separate `FFFF1C79` negative-step limiter.

**Disposition:** bounded partial / continue IN_PROGRESS. V10 remains unchanged; no V13 or XML scaling change is justified. Do not mark the whole 129-root set “no limiter” until the remaining data-vector readers and unresolved map consumer paths are closed.

## 8. Pinned evidence used

| Evidence | Blob / identifier |
|---|---|
| V10 XML | `72d1b8838ec381a273323006712c11415c92ae6b` |
| V7 XML | `88ef1f4490a7ca061d822a341d8183556df34e52` |
| V10/V7 root manifests | `f14062b027e6a54addef5da0b69f9a5068d57faf` / `2f2becdcf5c0a0811c31f5cbd4e56b5b1ce9a72c` |
| 97-row scalar disposition | `0822986ec74ee209efe0d73e1d1259d97cb16e02` |
| Helper/axis/query crosswalk V7 | `ec77f6b6f890fdb24b40d6810c936829c4b5a368` |
| Snapshot/query domain map | `c93a8255f35ad2a1aea4d9d53093cb508ebcca8a` |
| Targeted map consumer TSV | `41e5a68e2391f990c5ac6ca6323b9c227121d58c` |
| V8 reader-source JSON | `3915ec189866db35479f6d4a31cd2bd8bcc829f2` |
| Discovery catalogue | `e8ee9f257e4cd114624cfc26dd08caecccdd59f7` |
| WO90076 / FFFF1C79 reconciliation | `06a0ca98cf2bfe00ac8391324df353312cb1465b` / `4695957fbfaba7f72aea8010797465a93ae9fbdb` |
| WO70088 (0x0A272) | `426ba3eaa17e6470fcd973d022872d2057f14b8b` |
| WO65191 (0x0B956) | `b21ff36cea808dab88b512a77d75a06ef7cf8850` |
| WO65293 / WO65819 (adjacent leads) | `816d8ddb426c6b902500c84119b9189d6bc92d7a` / `9eee7e7e93fcf5c731263b9e4e6ac48269c49243` |

No ROM, LST, XML, A2L, scanner, or operational queue/registry file was modified. Only this WO checkpoint and the two WO90228 evidence files are intended for publication.
