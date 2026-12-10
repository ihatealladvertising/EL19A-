# WO90265 — Unified structural unblock (checkpoint V1)

**Status:** IN_PROGRESS. This is a combined structural checkpoint, not a closure.  
**Parent:** WO90258 (remains IN_PROGRESS; its record was not edited).  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian.  
**LST:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Outcome

The first unified pass adds concrete Population A sink candidates and a complete 122-entry table inventory, plus a static base-rooted writer census. It does **not** yet prove an extent-aware 158/158 A/B join. Callback table enumeration is complete; callback-local reachability across all 122 entries is not. No per-address producer WO was created for FFFF84EA, FFFF8494 or FFFF1000.

### Callback and indexed-writer population

- The dispatch at `0x2120C–0x21218` iterates a counter `0x7A` over 4-byte BE pointers at `0x2187C–0x21A60`. The table contains **122 distinct target pointers**; mapped to nearest enclosing function labels it spans **87 parent functions**. This is an inventory/parent map, not a complete CFG reachability proof.
- Corrected RAM xref base-root rows: `FFFF1000` = **102** rows (59 reads, 43 writes); `FFFF1054` = **365** rows (193 reads, 172 writes). Therefore **215** static indexed/base-rooted writes require audit (43 + 172).
- Callback-parent function union overlaps these xref rows at `FFFF1000`: **41** (19 reads, 22 writes), and `FFFF1054`: **10** (3 reads, 7 writes). These parent-function overlaps are not callback-local proof. A write earlier in a function than its table-entry target is not attributed merely because its nearest parent is shared.
- None of the 215 base-rooted static write rows intersects `FFFF119C–FFFF11A3` or `FFFF1D3E–FFFF1D3F`. This is a bounded static-xref no-hit, **not** a computed-pointer no-hit: generic dynamic pointer, callback register and stack destinations remain separate unresolved classes.
- The DTC writer index includes 326 rows (266 helper writes, 60 direct stores), 100 functions and 167 of the 198 slots with at least one write. There are 31 slots with no writer in that index. The 3-byte/slot structure spans `FFFFA074–FFFFA2C5`; the 198 pointer entries at ROM `0x13780` are still not a proven one-to-one mapping to the separate 197 × 12-byte DTC-like ROM records.
- **One callback-local DTC writer path is proven in this pass:** slot 12 one-based / 11 zero-based, entry `0x218A8 → loc_862F0`, reaches `sub_71F74` at PCs `0x86572` and `0x86662` on separately gated branches. Both pass `r4=0x5A` to the fault-trip helper, which identifies DTC slot 90/P1715; the writer index maps slot 90 to `FFFFA182`, byte+1. This adds a callback-reachable fault-state sink without physical sensor attribution.
- The callback ledger also corrects a historical off-by-one in WO90250's prose: `0x21974` is index 62 (one-based entry 63), target `loc_4A340`; `0x21970` is index 61 (one-based entry 62), target `loc_51BF8`. Reuse the bounded negative for loc_4A340 as attached to its actual pointer entry.

### Newly enumerated Population A sink evidence

| Sink family | Target-side result | Population status / limitation |
|---|---|---|
| SCI1 receive | The `sci_receive_message_assembler` at `0x46D6` (called from the SCI1 handler at `0x465E` and `0x466C`) reads `SCI_RDR1` (`FFFFF00D`) at `0x46FC`, `0x472E`, `0x4782`, `0x47AC`; it appends bytes to packet RAM `FFFF7000` at `0x4706`, `0x4740`, `0x478C`, gated by parser state under GBR=`FFFF7104`, control/status at `FFFF7224`. | Protocol/command-state candidate; downstream parsed-field consumers remain to be joined. No physical calibration/actuator identity. |
| SCI1 transmit | `sub_2B758` sources a byte from indexed queue `FFFF810A[U16[FFFF8210]]`, writes `SCI_TDR1` (`FFFFF00B`), advances the queue index and updates `SCR1` completion state. Other SCI1 sends are listed in MMIO census; full queue-to-command consumer map remains partial. | Software serial output sink, not an actuator or tuning endpoint. |
| SCI2 bidirectional | `sub_5D2AC` writes `SCI_TDR2` (`FFFFF013`) at `0x5D314/35A/38E/3C2` and reads `SCI_RDR2` (`FFFFF015`) at `0x5D3EA/402`; status polling uses `SSR2` (`FFFFF014`). | Corrects the earlier V22 note that said RDR2 had no reads. Bidirectional serial path confirmed; protocol caller/consumer mapping remains incomplete. |
| Ports/PFC runtime data | In `loc_3B740` within `sub_3B2B0`, GBR=`FFFF2150`; gates include `U8[FFFF3628+0xA].bit3`. Runtime RMW writes: `PADR` `FFFFF726` at `0x3B780` (bit5 from `FFFF22F4)); `PBDR` `FFFFF738` at `0x3B78E` (mask `0x2238)); direction `PDDR` `FFFFF746` at `0x3B7A6`; `PEDR` `FFFFF754` at `0x3B7CC`; `PFDR` `FFFFF74E` under `FFFF22F4`/snapshot gates. Additional gated branch at `loc_3B84A` updates Port A/B/E/F registers. | Genuine external pin-data sink path, but the routine is **not a member** of the 122-entry `sub_20DCE` table; physical pin role remains unresolved. Init/config writes in `sub_258C/sub_258A4` are kept separate. |
| ATU-II channel 1 | `sub_25D36` has runtime compare writes including `GR1A` `FFFFF444` at `0x266EC/0x2751C/0x27522`, `GR1B` `FFFFF446` at `0x26842`, and `GR1E` `FFFFF44C` at `0x26F12`; companion timer/capture/status/enable accesses are at `FFFFF440–FFFFF462`. | Additional runtime compare candidate; event gates/vector ancestry and physical channel mapping require further qualification. |
| ATU-II channel 3 | `sub_5F5A8` writes `GR3B` `FFFFF4A4` at `0x5F618` and `0x5F7C0`, with timer status `FFFFF480`; path is gated by state and a threshold compare. | Runtime compare candidate. Those writes precede callback target `loc_5F86C` (table slot 80), so they are not attributed to that callback. |
| ATU-II channel 8 O | `sub_52B6E` writes `DCNT8O` `FFFFF65C` at `0x53652` and RMWs `DSTR` `FFFFF666` at `0x5365A`. | Additional timer path; stores precede callback target `loc_53828` (slot 89), so not attributed to that callback. |
| ATU-II channel 7 | `sub_BE2B8/sub_BE352` write `CYLR7B` `FFFFF58A` and `BFR7B` `FFFFF592` during gated setup/state establishment. | Configuration/reset-like path, not credited as a runtime compare sink. The stores precede callback target `loc_BF094` (slot100). |
| ADC trigger | Writes to `ADTRG0` (`FFFFF76E`), `ADTRGR1` (`FFFFF72E`), `ADTRGR2` (`FFFFF72F`) occur in initialization/configuration routines. | No active conversion scheduling path linked to an in-scope consumer yet. |
| DTC / freeze / diagnostic | Full 198-slot status-array writer inventory exists; callback slot12/P1715 path above is a direct fault-trip example. `sub_B89FE` Mode01 dispatch callsites for PID 0x14/15/16/18/19/1A are in `sub_B8A8C` with GBR=`FFFF33DC` at `0xB8AA0`; they pass snapshot byte/pointer values to stack slots and produce Mode01 response bytes, not demonstrated Mode02/Freeze-frame writes. | DTC state writes and diagnostic response are distinct endpoints. Full Service02 capture/storage handler remains unresolved. |

### Existing boundaries reused, not repeated

- `WO65107`: `sub_31DAA` reads a 198-slot status array at `FFFFA074+3*i`, ROM pointer table at `0x13780`, appends response bytes to `FFFF2FBB` via `sub_33E18`; does not prove final SCI transmit or status-array writes.
- `WO65174`: nine specific DTC slot monitor paths (130, 132–134, 137–140, 175) reused; no physical sensor names promoted.
- `WO65018`: reused for one bounded callback path at `loc_6A1B0`.
- `WO90250`: reused for target `loc_4A340`, but one-based/index labels corrected in this checkpoint.
- `WO90228`: reused for callback target `loc_50088`; its `FFFF1D6E` result is not the unresolved `FFFF1D3E` source.
- `WO90233 V15`: retained five reads/zero direct writes for `FFFF1D3E`; prior source-copy `FFFF1D12 → FFFF1CA8` copies `FFFF1D3E) to `FFFF1CD4`, not to an established new `FFFF1D3E` writer.

## A/B reconciliation and blockers

**The Population B denominator remains 158.** The expanded sinks above have not yet been reconciled against every B axis extent and exact consumer callsite. The old four-sink-envelope residual remains a historical comparison point, not the final expanded-sink result. This checkpoint does not count any of the 158 as matched solely because it shares a function family or RAM block.

| Blocked family | This pass result | Status |
|---|---|---|
| `FFFF84EA` | No direct static store from `FFFF1000`/ `FFFF1054` root populations is established as a writer; no callback-local writer/consumer path has yet been shown to intersect the exact byte/word extent. | Still unresolved; callback/computed-pointer sweep needed. |
| `FFFF119C–FFFF11A3` | No static base-rooted write intersected this window; WO90250's loc_4A340 path is bounded negative for these words, but its pointer-slot numbering is corrected above. | Still unresolved; do not infer absence of computed pointer alias. |
| `FFFF1D3E–FFFF1D3F` | Static base-rooted writes had no window hit; WO90233 V15 retains 5 direct reads/0 direct writes and source snapshot alias to `FFFF1CD4`. | Still unresolved; full callback target-local CFG and computed/indirect pointer branches required. |

## Required continuation

1. Finish per-callback CFG and register/base provenance for all 122 entries; table inventory alone is not sufficient.
2. Complete instruction-level trace of every 215 base-rooted write, including exact source/index/register path, then independently enumerate computed-pointer candidates whose xref form is not a fixed base-relative write.
3. Resolve SCI queue/parser sinks into caller-owned state; keep protocol paths separate from physical output.
4. Extend ATU-II channel1/channel3/channel8-O trace to vector, gating and pin/PFC endpoint, without assuming a device mapping.
5. Trace Service02/freeze-frame capture handler and any call continuation from the six Mode01 staging PID handlers.
6. Re-run the full extent-aware A/B join with Population B fixed at 158. Keep WO90265 IN_PROGRESS and WO90258 IN_PROGRESS until exact witness paths or justified exclusions exist.

## Provenance

- Corrected xref: `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv`, SHA-256 `09f870508b439a8d87fb35e66a1024993fbff4ee2a1fac8517084a4eb32aee49`.
- MMIO census: `INDEX/sh7058_mmio_census.tsv`, blob `f154ea41e160c46b2fe6e1716e2fa19dd1277493`.
- DTC writer index: `INDEX/dtc_198_and_writers.tsv`; DTC slot crosswalk: `INDEX/dtc_198_crosswalk.tsv`.
- WO90258 population reports and WO65018/WO65094/WO65103/WO65104/WO65106/WO65107/WO65174/WO90228/WO90233/WO90250 are reused by citation/reference only.
- No ROM/LST/XML/A2L/tool/index/Findings files were modified.


---

## Continuation V2 — callback-local CFG, indirect callee reachability, and 158-axis extent join

**Status remains IN_PROGRESS.** This is an additive continuation of the V1 checkpoint; no Population B entries were removed, and no physical-domain or XML promotion was made.

### Listing and CFG method

The repository archive `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip` contains the embedded entry `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, decompressed length **27,045,080 bytes** (509,428 text lines). The embedded name and length match the V1-pinned NEXT6_16 listing name/size; the embedded listing hash was not independently recomputed in this pass, so archive-entry provenance is recorded as a name/size match rather than a fresh SHA proof.

The callback-local graph is now rooted independently at each of the **122 pointer-table entries**. SH-2 delayed control transfers are modeled explicitly: branch delay slots are traversed; unconditional branches and returns do not acquire a false linear fall-through; direct BSR calls include the callee and post-return continuation; conditional branches include both possible outcomes. For indirect JSR/JMP sites, a destination is traversed only when the LST carries a named code target or the immediately preceding literal load supplies a code address present in the listing. Unknown register targets are retained as unresolved. Conditional guard feasibility is not solved.

| Measure | Result |
|---|---:|
| Callback entries | 122 |
| Callback entries with at least one indirect transfer | 95 |
| Aggregate per-entry instruction visits (overlap between entries retained) | 337,620 |
| Unique indirect instruction PCs reached across the callback set | 3,271 |
| Indirect-transfer encounters across callback closures | 7,065 |
| Encounters resolved to a named LST target or immediate literal callee | 6,550 |
| Encounters still unresolved | 515 |
| Unique unresolved indirect PCs | 173 |
| Callback entries reaching at least one of the 215 indexed/base-rooted write PCs | 18 |
| Unique indexed/base-rooted write PCs on an entry-rooted CFG candidate path | 137 / 215 |
| Direct branch operands without a resolved label target | 2 |

The callback and writer TSVs have been extended with per-entry closure counts, resolved/unresolved indirect PCs, writer-PC intersections and sink-PC intersections. The writer ledger now records exact callback-slot candidates rather than nearest-parent-function overlap. A CFG path is still a *candidate path*: branch predicates, call side effects and run-time state are not proven by this static closure.

### Expanded sink reachability from callback roots

- **DTC_P1715:** PCs 0x86662, 0x86572; callback slots 12.
- **SCI2_TX:** PCs 0x5D314, 0x5D35A, 0x5D38E, 0x5D3C2; callback slots 30, 79, 101, 114.
- **SCI2_RX:** PCs 0x5D3EA, 0x5D402; callback slots 30, 79, 101, 114.

The P1715 route remains the two separately gated calls at `0x86572` and `0x86662` from one-based callback slot 12 (`0x218A8 → 0x862F0`), passing `r4=0x5A` to `sub_71F74`. The new SCI2 route is a callback-reachable bidirectional serial endpoint through `sub_5D2AC`; it does not make SCI2 a physical actuator or a calibration source. The enumerated SCI1, port/PFC, ATU-I, ATU-III, ATU8-O and Mode01 sink PCs do not appear in this callback-rooted sink set. Their separately identified parent/runtime paths remain separate and are not excluded by this result.

### Computed-pointer boundary

The closure traverses **6,550** callback-context indirect transfers with named or literal-resolved code targets. **515** callback-context indirect transfers remain unresolved. The four-window check over all 215 statically enumerated base-rooted writes found **0** extent intersections with `FFFF84EA`, `FFFF8494`, `FFFF119C–FFFF11A3` or `FFFF1D3E–FFFF1D3F`; none of the 137 callback-reached writer candidates changes that result.

This does **not** exclude register-derived data-pointer stores. The current pass resolves indirect *control-flow* targets where the listing provides a concrete callee, but does not yet prove the effective address for every computed data store, stack-relative store, or unresolved register target. Therefore all three blocker families remain **UNRESOLVED**; no computed-pointer negative is claimed.

### Extent-aware Population A/B join

Rejoined the unchanged Population B census (`EVIDENCE/EL19A_WO90258_V19_AXIS_CALLSITE_CENSUS_V1.tsv`, **158 rows**) against explicit axis storage extents in `CALIBRATIONS/EL19A_SH7058_tunable_v19.xml` and the current 24-row Population A ROM-source inventory.

| Extent class | Count | Result |
|---|---:|---|
| Population B axis rows | 158 | Denominator preserved |
| B axis rows with an address-backed XML extent | 95 | All 95 mapped to an XML length × element-width interval |
| B rows without an explicit axis storage address in V19 XML | 63 | Not address-joinable on current metadata; retained as unresolved |
| Distinct address-backed axis storage addresses | 75 | Shared/reused axis references retained as separate B rows |
| Population A source rows | 24 | Existing source inventory only |
| Bounded, address-bearing A source extents | 17 | Used for strict interval overlap |
| Open/indexed/stream/address-only A references | 4 | Start-point check only; full extent unresolved |
| Inline literal-pool values | 3 | Excluded as data-address intervals |
| Strict A-source/B-axis extent intersections | 0 | None |
| Open-source start points inside a B-axis extent | 0 | None |

The previous apparent `0x093DA` collision is not a valid axis match: the B row is table `0x093DA` with `axis_address=None` (a static parameter index), while A source `PA-ROM-0002` is an 8-byte coefficient block read by `sub_543CC`. It is a table-address coincidence, not an A-source-to-B-axis extent overlap.

**Disposition:** no A-source extent in the current 24-row source inventory matches any address-backed B axis extent. This is not a finding that all 158 axes lack consumers: 63 B rows have no explicit storage address in the V19 XML, and the expanded SCI/timer/port sink families do not yet have a complete upstream ROM-source inventory. All 158 B rows stay in the denominator and remain unresolved until exact consumer/source paths or defensible exclusions are supplied.

### Remaining discriminator

1. Resolve the 173 unique indirect instruction sites still lacking a concrete code target, prioritizing sites on paths that could form data pointers or invoke indexed writers.
2. Add register-state provenance for computed effective addresses across callback-reachable stores, including stack-relative and base-plus-index forms; test exact byte/word spans against `FFFF84EA`, `FFFF8494`, `FFFF119C–FFFF11A3` and `FFFF1D3E–FFFF1D3F`.
3. Trace the remaining upstream inputs for the newly enumerated SCI2 and hardware sink families before claiming the A-side source inventory is exhaustive.
4. Retain the 158-axis denominator and leave WO90265 / WO90258 **IN_PROGRESS**.

No XML, ROM, LST, A2L, reader-source, calibration manifest, tooling, Findings or Population B source files were changed.
