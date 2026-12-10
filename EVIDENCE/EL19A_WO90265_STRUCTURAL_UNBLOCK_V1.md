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


---

## Continuation V3 — 2026-12-10: stack-derived indirect callee, computed destinations, and exact axis witness

**Status remains IN_PROGRESS.** This continuation resolves the final manually reviewed indirect target identity on the sub_86D9C path, propagates the associated invocation state into its callee, records the bounded computed-store destinations, and adds one exact Population A source/Population B axis witness. The callback CFG aggregates have **not** been regenerated across all 122 roots, and the computed-destination census is still not globally complete.

### Exact origin of the stack-local indirect pointer

The call at 0x87EB6 in sub_86D9C loads its callee from [SP+0x80]. That slot is explicitly initialized on this path:

- 0x87E28: r2 = U32[0x8808C] = 0x000A6E1C.
- 0x87E3A–0x87E42: r0=0x80; the mov.l r2,@(r0,r15) at 0x87E42 is the delay-slot instruction of bt/s and executes on both outcomes. Therefore U32[SP+0x80] = 0x000A6E1C.
- 0x87EB0–0x87EB6: the function reloads that slot into r2 and executes jsr @r2.

Thus the indirect target is **0x000A6E1C = sub_A6E1C**. This supplies the final manual target-identity overlay: the former 173 unique unresolved indirect PCs / 515 callback-context encounters now have identities recorded for **173/173 PCs and 515/515 encounters**. These are manually recovered identities; the V2 aggregate CFG figures remain historical and have not been machine-regenerated. This does not claim all 122 callback CFGs or run-time branch feasibility are complete.

### Correct invocation state: I VECT1 is zero, not a sentinel

The parent at 0x86BC0 calls sub_86D9C with r4 = IVECT1; IVECT1 is the label at ROM address 0x00000000. It is **not** 0xFFFFFFFF. The callee stages r4 at [SP] (0x86DC0), then loads it into r13 at 0x87ADA. No intervening instruction changes r13 before the tst r13,r13 at 0x87E54, so r13=0. The bf/s at 0x87E90 is consequently not taken (T=1); its delay slot still executes. The path sets r4=0xB8 at 0x87E94 and calls sub_A6E1C at 0x87EB6 with **r4=0xB8**. The earlier 0xFFFFFFFF / immediate-return interpretation is withdrawn.

For r4=0xB8, sub_A6E1C avoids its special 0xFFFFFFFF/0xA3/0xA4/0xA1/0xA2 cases and follows its generic record path. Its record base is:

FFFFA074 + 3 × 0xB8 = FFFFA29C.

The only nested callee on this invocation is sub_227E4 at 0xA6E6A. It reads bit 1 of FFFFA29E, returns a predicate, has no nested calls, and performs no stores. The sub_A6E1C writes are bounded below.

### Computed effective-address stores recovered on this callback path

| PC | Effective address | Width | Derivation / condition |
|---|---:|---:|---|
| 0x87C68 | FFFF2715 | byte | r13=0; address is FFFF2150 + (0x5D4 - 0x0F); stores the sub_22FD8 result. This occurs before the later 0x87CA8 branch gate. |
| 0x87E30 | FFFFB5EC | byte | r6=FFFFB5E6, store at offset +6; ORs bit 0x20. On the branch through 0x87E28. |
| 0x87E34 | FFFF34C6 | byte | GBR=FFFF3454, displacement +0x72; ORs bit 7. |
| 0x87E5C | FFFFA702 | word | [SP+0xAC]=0; FFFFA378 + 0x38A. |
| 0x87E70 | FFFFAF5A | word | [SP+0xAC]=0; FFFFA378 + 0xBE2. |
| 0x87E92 (delay slot) | FFFFAF5E | word | [SP+0xAC]=0; FFFFA378 + 0xBE6; delay-slot store executes even though the 0x87E90 branch is not taken. |

The later stores are on the conditionally entered 0x87CA8 → 0x87E28 path (the comparison uses computed r5 against U16[0x922E]). The addresses above are exact for the traced state; this is not a proof that the branch is taken at run time.

The generic sub_A6E1C(r4=0xB8) continuation adds three record-byte stores:

| PC | Effective address | Width | Bounded effect |
|---|---:|---:|---|
| 0xA6E6C | FFFFA29E | byte | Clears bit 0; delay slot of the sub_227E4 call. |
| 0xA6E82 | FFFFA29D | byte | Conditionally sets bit 2 when the helper predicate reports bit 1 clear in FFFFA29E. |
| 0xA6EA2 (delay slot) | FFFFA29E | byte | Conditionally clears bit 6 when it was set. |

The longword store at 0x87E42 writes the local stack slot SP+0x80; it is recorded as the indirect-target origin, **not** as an external RAM sink. The six callback stores plus three callee stores above are the newly resolved path-specific destinations added to the writer ledger. They do not intersect the four checked blocker windows; this bounded result does not exclude other computed or indirect writers elsewhere in the 122 callbacks.

### Exact Population A / Population B witness from the same callback

At lookup callsite 0x87C4E, the callback supplies:

- r4 = 0x0E904: curve/data base.
- r5 = 0x0FA62: axis base.
- r6 = U16[FFFF2724]: query value (reached from FFFF2150 + 0x5D4, with the staged [SP+0xAC]=0).

sub_22FD8 calls sub_2340C using axis start offset 0x1E. The helper scans UWORD entries at offsets 0x1E, 0x1C, …, 0x00, proving a 16-element axis extent **[0x0FA62, 0x0FA81]**. The data interpolation reads are bounded to **0x0E904..0x0E914**; sub_231C8 performs endpoint interpolation.

This is an exact target-side witness corresponding to the fixed Population B row:
- table 0x0E904, existing label Barometric Pressure Correction Curve [SH7058-CONSENSUS];
- Y axis 0x0FA62, Raw_UWORD;
- reader/callsite 0x87C4E;
- census disposition OBS_READER_SOURCE+MANUAL_RESOLVED.

The Population A extent envelope therefore gains one demonstrated axis source, 0x0FA62..0x0FA81. Against the unchanged 158 B rows, the refreshed extent reconciliation is **1 exact match**: 94/95 address-backed B rows remain without a demonstrated A extent match, and 63 rows still lack explicit storage addresses and cannot be extent-joined. **157/158 rows remain residual** in this partial envelope. The earlier zero-overlap result is superseded by this one exact witness; the unrelated 0x093DA table-address coincidence remains excluded.

### Disposition and limits

- WO90265 remains **IN_PROGRESS**. This is a targeted path closure, not completion of the full computed-destination census or all callback CFGs.
- Callback slot **101** (zero-based 100; entry 0x21A0C → 0x70788) now carries the exact stack-derived 0x87EB6 → sub_A6E1C target and r4=0xB8 invocation annotation. Existing per-root CFG counts were not altered.
- The writer ledger retains its 215 original base-rooted rows and adds 9 separately labelled computed-path stores (224 rows total; 215 base-rooted + 9 derived).
- The source inventory's prior 24 rows are preserved as-is; this report adds the new axis witness as a continuation finding rather than editing WO90258-owned inventory.
- No XML, ROM, LST, A2L, tool, Findings, Population B denominator, or WO90258/WO90233 record was changed.
- Remaining discriminator: regenerate all 122 callback closures reproducibly with the recovered target overlay; continue register/stack-state destination propagation beyond this branch and its callee; expand Population A sink/source inventory and rerun the unchanged 158-row extent join.


---

## Continuation V4 — 2026-12-10: regenerated 122-root callback-local CFG

**Status remains IN_PROGRESS.** The callback-local static control-flow graph was regenerated from the pinned NEXT6_16 listing with recovered target identities applied before interprocedural traversal. V4 supersedes the V2 callback CFG counts and the V3 “identity overlay only” boundary. It does not complete the independent register-derived data-store destination census or Population A source/sink reconciliation.

### Inputs and graph semantics

- Target: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB.
- Listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst; SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.
- Roots: all 122 big-endian pointers from 0x2187C..0x21A60, rooted independently.
- CFG rules: SH-2 delay slots explicit; both conditional outcomes represented; direct BSR target and post-return continuation represented; returns and unconditional branches terminate the relevant fallthrough; named, literal and recovered computed/stack indirect targets are traversed where the listing provides executable code. Ordinary sequential fallthrough is reconstructed from the listing's next-CODE-instruction relation and is omitted from the compact transfer-edge stream. The full per-root edge expansion retains fallthrough edges.
- This is static reachability, not runtime path proof. Conditional predicates and hardware state are not solved.

### Regenerated result

| Measure | V2 baseline | V4 regenerated | Delta |
|---|---:|---:|---:|
| Callback roots | 122 | 122 | 0 |
| Per-root instruction visits, overlaps retained | 337,620 | **338,635** | +1,015 |
| Union of reachable instruction PCs | — | **198,040** | — |
| Roots with indirect transfers | 95 | **95** | 0 |
| Indirect-transfer encounters | 7,065 | **7,093** | +28 |
| Unique indirect instruction PCs | 3,271 | **3,299** | +28 |
| Resolved indirect encounters | 6,550 | **7,093** | +543 |
| Unresolved indirect encounters | 515 | **0** | −515 |
| Unique unresolved indirect PCs | 173 | **0** | −173 |
| Direct branch operands without resolved targets | 2 | **0** | −2 |

All **173/173** previously unmapped indirect instruction sites now have exact target identities. Their prior **515/515** root/site occurrences are covered; four bounded switch tables introduce 28 additional indirect encounters, also resolved. The regenerated per-root ledger reports zero unresolved indirect encounters for every one of the 122 roots.

### Target-identity recovery

The 173-site target set is resolved as follows:

| Recovery class | Sites | Evidence |
|---|---:|---|
| Backward register/stack reaching definitions | 161 | Latest reaching register value or same-frame stack-slot producer |
| Bounded local ROM switch tables | 4 | Four indexed dispatch instructions with finite table bounds |
| Exact literal target with no CODE/DATA row in pinned listing | 6 | Target EA 0x224A0; explicit terminal leaves |
| Exact literal target labelled DATA/.sdata | 1 | Target EA 0x497D8; explicit terminal leaf |
| Stack-local pointer written in a branch delay slot | 1 | 0x87EB6 → sub_A6E1C, via [SP+0x80] written at 0x87E42 |
| **Total** | **173** | **173 exact target identities; 0 unknown target EAs** |

The four bounded switch cases are:

- 0x220D6: 32 byte-offset entries at 0x220A0, target base 0x220EA, index domain 0..31.
- 0x22196: 32 byte-offset entries at 0x22160, target base 0x221AA, index domain 0..31.
- 0x2227A: 32 word-offset entries at 0x22220, target base 0x2238E, index domain 0..31.
- 0x42112: 12 word-offset entries at 0x42118, PC-relative target base 0x42116, index domain 0..11.

The stack-local final target is the corrected V3 finding: 0x87E42 always stores literal 0x000A6E1C into [SP+0x80] in the bt/s delay slot, and 0x87EB6 reloads it and calls sub_A6E1C with r4=0xB8. IVECT1 is ROM address zero. The prior 0xFFFFFFFF interpretation remains withdrawn.

**Terminal target-body boundary:** six call sites (0x44610, 0x4B64E, 0x5A73A, 0x5A876, 0x953BA, 0x953EE) resolve to 0x224A0, for which the pinned listing has no CODE/DATA instruction row. One call (0x47C50) resolves to 0x497D8, which the pinned listing labels DATA/.sdata. These seven target EAs are known and retained as terminal graph leaves; they are not traversed as function bodies. Thus zero unresolved targets means no unknown indirect destination remains; it does not claim that these seven target bodies were recovered.

### Published graph data

The compressed repository artifacts are the authoritative machine-readable V4 products:

| Artifact | Purpose | Bytes | SHA-256 |
|---|---|---:|---|
| EL19A_WO90265_CALLBACK_INDIRECT_TARGET_RESOLUTION_V1.tsv.gz | 173 unique target identities and root memberships | 5,403 | 515516fffd2fa4adc871b3b42d798d138cb6f5b03a9fbd3528d5f29da1436f3e |
| EL19A_WO90265_CALLBACK_122_CFG_PER_ROOT_V1.tsv.gz | One regenerated CFG summary row per root | 5,119 | 26a358b8a51d059591972a96da8f342fe237b43ebcf3913d9040b647196d581e |
| EL19A_WO90265_CALLBACK_122_EDGE_KINDS_V1.json.gz | 18 control-edge kind IDs | 265 | f86263873e7f0ef6296e0e77c852c2a8412100794d24db181ef08f5a71a49e95 |
| EL19A_WO90265_CALLBACK_122_CFG_SUMMARY_V1.json.gz | Aggregate counts, V2 comparison, recovery breakdown, boundaries and binary format | 3,300 | e2339096e06e2c783ce4ae3def4ba3c167723ddd87344663ddaf7aa5a3c675d2 |

The compact binary graph EL19A_WO90265_CALLBACK_122_CONTROL_EDGES_V1.bin.gz is supplied as a local attachment (94,231 bytes; SHA-256 a8a0ab68337c764d11220f4ebeacfcadbdecf131dae0555d7c457808fcb2db8e). Its gzip payload contains an EL19CFG4 stream with **65,879 unique control-transfer edges**, root-membership lists for slots 1..122, and the 18-kind mapping above. The full root-specific edge expansion is also supplied locally as EL19A_WO90265_CALLBACK_122_FULL_EDGE_EXPANSION_V1.tsv.gz (2,134,564 bytes; SHA-256 96079840bb511b2ac3a0903232fb66f02d5f25778ca3e8d00afaa8c55ca3bbd5). The full per-root JSONL expansion is EL19A_WO90265_CALLBACK_122_PER_ROOT_FULL_V1.jsonl.gz (3,056,453 bytes; SHA-256 0fda82d63908e3202c04c96c3bfe2fa00673d7b5609236fd66a2d5ef909d7229).

The existing EL19A_WO90265_CALLBACK_122_POPULATION_V1.tsv remains the V3 callback/sink ledger; its prior CFG count columns are historical. V4's per-root CFG and target-resolution artifacts supersede those count fields. The 215-row base-rooted writer census plus nine V3 path-derived rows remains a distinct data-store ledger; zero unresolved control-flow targets must not be conflated with a complete computed data-store destination census.

### Disposition

- **All 122 roots regenerated.** No callback root omitted or duplicated.
- **All 173 prior target-identity gaps closed**, including all 515 prior root/site occurrences; zero unknown indirect target EAs and zero missing direct-branch operands remain in this generated CFG.
- Seven exact target EAs remain terminal leaves because the pinned LST does not provide executable target bodies for them, as detailed above.
- Static conditional paths remain over-approximated; this is not runtime branch feasibility.
- Computed data-store destination propagation remains incomplete across the callback population. The V3 nine computed stores remain path-specific, not a global destination census.
- Population A/B remains at the V3 partial result: one exact match for axis 0x0FA62..0x0FA81, fixed Population B denominator 158, and 157 residual. This CFG regeneration does not improve that source inventory.
- No XML, ROM, LST, A2L, tool, Findings, WO90258, WO90233, physical-signal interpretation, or Population B denominator changes.

**WO90265 remains IN_PROGRESS.** Next work remains register/stack-state effective-address propagation for computed stores, expansion of the Population A source/sink envelope, and fixed-denominator 158-row A/B reconciliation.


## Continuation V5 — 2026-12-10: callback slot 57 computed-store destination closure

**Status remains IN_PROGRESS.** This is the callback-local data-store follow-through after the V4 regeneration of all 122 control-flow roots. Scope here is one-based callback slot 57: table entry 0x2195C → 0x56B38 (`loc_56B38` / `sub_56AAA`). It closes the address interpretation of the local `@(r0,r15)` population and the register-based writes in this callback; it does not claim a global data-store fixpoint for all 122 callbacks.

### Stack-frame indexed stores

The callback prologue at 0x56B3C pushes r8–r14, PR, MACL and GBR, then sets GBR=FFFF8B64 and allocates exactly 0x78 bytes at 0x56B54. Its epilogue releases the same 0x78 bytes. All **23** `mov.* reg,@(r0,r15)` stores in this callback load R0 with a fixed frame offset; the destinations are:

| PC | Frame offset | Width | PC | Frame offset | Width |
|---|---:|---|---|---:|---|
| 0x571A2 | +0x40 | long | 0x572FA | +0x24 | word |
| 0x57316 | +0x28 | word | 0x5736A | +0x2C | word |
| 0x574C6 | +0x30 | word | 0x57578 | +0x34 | byte |
| 0x575AC | +0x38 | byte | 0x5770C | +0x44 | long |
| 0x57872 | +0x3C | word | 0x578E6 | +0x50 | long |
| 0x578EE | +0x54 | word | 0x57952 | +0x50 | long |
| 0x5795E | +0x54 | word | 0x57964 | +0x58 | long |
| 0x5796A | +0x5C | long | 0x57970 | +0x4C | long |
| 0x57984 | +0x60 | word | 0x579AA | +0x64 | word |
| 0x57BAC | +0x68 | long | 0x57BC0 | +0x6C | long |
| 0x57BF2 | +0x70 | word | 0x57C06 | +0x74 | word |
| 0x57D86 | +0x48 | long |  |  |  |

All 23 fall within the allocated local frame [SP+0x00, SP+0x77]. They are stack-local field/temporary writes, not unbounded data-pointer stores. Their *absolute* addresses still depend on the run-time SP; absent an independently bounded stack high-water interval, this result does not claim an absolute stack-vs-global-RAM interval exclusion.

### Non-stack computed-address writes

The remaining indexed/direct register-base write sites resolve to fixed base-plus-offset or fixed pointer addresses. The complete per-PC trace is published in `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT57_COMPUTED_STORE_TRACE_V1.tsv` (one row per store PC; stack-local rows retained separately).

| Base | Resolved write offsets | Blocker-window result |
|---|---|---|
| FFFF1054 | +000, +002, +004, +006, +050, +090, +092, +094, +096, +0EC, +0EE, +110, +111, +196, +198, +1C4, +2E8, +302, +304, +376, +378, +38F, +390, +3EF, +420, +422, +534, +536, +62E, +630, +634, +638, +63E, +640, +642, +644, +6BA, +6BC, +6BE, +6C0, +6C2, +6C4, +6C6, +6C8 | **No** store uses +0x148..+0x14F (the FFFF119C..FFFF11A3 window). |
| FFFF1D12 | +0x30 (PCs 0x56D0C, 0x56D28) | No hit at +0x2C/+0x2D (FFFF1D3E/FFFF1D3F). |
| FFFF1D99 | +0x09 (0x57D36), +0x12 (0x56C64), +0x76 (0x56C10) | No blocker-window hit. |
| FFFF34C1 | +0x25 (0x56C34), +0x82 (0x57D64/0x57D7A) | No blocker-window hit. |
| FFFF2150 | +0x286 (0x56BDA), +0x288 (0x56BE8) | No blocker-window hit. |
| FFFF1D80 / FFFF1D7C | Direct byte stores at 0x56C54 / 0x57DB4 respectively | No blocker-window hit. |
| GBR=FFFF8B64 | +0xED + index 0; 0x56E80 and 0x56E82 are mutually exclusive alternatives | Both alternatives address FFFF8C51. |

**R10 correction:** no store instruction in `sub_56AAA` uses R10 as a memory base. The `@(r0,r10)` instructions at 0x56BF8/0x56C1C are reads. Later R10 values are arithmetic payloads; in particular, the GBR-derived sum at 0x57BBC is stored to the fixed FFFF1054+0x638 = FFFF168C destination (and copied to local SP+0x6C), not used as a write address. The 0x57BB4/0x57BC4/0x57BD4/0x57BE4 stores use R11=FFFF1054 and fixed offsets +0x634/+0x638/+0x642/+0x644.

**Pointer-base corrections:** 0x57D64 and 0x57D7A both target FFFF34C1+0x82 = FFFF3543 on alternative paths. The distinct direct store at 0x57DB4 targets FFFF1D7C. At 0x56E80/0x56E82, R6 starts at zero and R9 is set to one before the loop; only index zero executes, so the alternative stores both target FFFF8B64+0xED = FFFF8C51 (not a second byte at +0xEE).

### Indirect calls and dynamic-table distinction

The 33 slot-57 indirect call PCs left unresolved in the V2 callback row are not dynamic code-table dispatches. Backward reaching definitions show that the relevant stack slots are literal-seeded: [SP+0x08] receives sub_21BE4 at 0x56CDC or 0x56D2A (the two assignment branches), and [SP+0x20] receives sub_21AC0 at 0x571EA. The 33 sites divide into four calls through the [SP+0x08] helper pointer (0x56EEE, 0x56F18, 0x56F86, 0x56FAE) and 29 calls through the [SP+0x20] / literal-seeded sub_21AC0 pointer. V4 subsequently regenerated all 122 callback roots with zero unresolved indirect-transfer encounters; this V5 note supplies the local store-address consequence, not a new CFG count.

The four ROM switch dispatches at 0x220D6, 0x22196, 0x2227A and 0x42112 are likewise bounded control-flow dispatches, not stores through data pointers. Their selector domains and relative ROM table spans are recorded in V4: 32 byte-offset entries for the first two, 32 word-offset entries for 0x2227A, and 12 word-offset entries for 0x42112.

### Four target-window checks

| Target window | Slot-57 result |
|---|---|
| FFFF84EA | No computed/direct write found in this callback trace. |
| FFFF8494 | Read sites are present (including 0x56B60 and 0x572A8); no write destination resolves here. |
| FFFF119C–FFFF11A3 | No FFFF1054-relative store at +0x148..+0x14F. |
| FFFF1D3E–FFFF1D3F | FFFF1D12 stores resolve to +0x30 (FFFF1D42), not +0x2C/+0x2D. |

### Disposition and residual boundary

- **Callback slot 57 computed-store review: BOUNDED COMPLETE** for the recovered `sub_56AAA` path and its resolved helper calls. The 23 `@(r0,r15)` candidates are local-frame writes; every non-stack indexed/direct store in this trace resolves to a fixed target above; the 33 former unresolved call sites resolve to two fixed arithmetic helpers.
- This is **not** a global computed-data-pointer exclusion for all 122 callbacks. Stack absolute aliasing is not interval-joinable without a proven SP high-water bound; other callback roots may have distinct computed-store patterns. V4's zero unresolved control transfers does not by itself prove all register-derived data-store destinations.
- The fixed Population B denominator remains 158 and the partial Population A/B result remains one exact axis-extent match (0x0FA62..0x0FA81), with 157/158 rows residual. No XML, ROM, LST, A2L, tools, Findings, WO90258 or WO90233 changes.

**WO90265 remains IN_PROGRESS.** Next global discriminator: run the same register/stack-state effective-address procedure over the remaining callback-root store candidates, prioritizing stores whose address operand is a live register value or table-loaded pointer rather than a fixed literal displacement.

## V6 addendum — callback-reachable arithmetic helper store effects

The slot-57 backward call-target recovery identifies two arithmetic helpers, but their store side effects must be included in the callback-local destination ledger:

- `sub_21AC0`: on the `R0==0` branch at 0x21AC2–0x21AC4, loads R1=FFFF983C and R2=0x0000044E, then writes the longword at 0x21B78. Nonzero R0 follows the arithmetic paths and does not take this store.
- `sub_21BE4`: on the `R0==0` branch at 0x21BE6–0x21BE8, loads R1=FFFF983C and R2=0x0000044E, then writes the longword at 0x21C72. Nonzero R0 follows the arithmetic paths and does not take this store.

These add **two distinct callback-reachable helper write PCs** to the slot-57 ledger (103 rows total). Both target the same fixed four-byte error-marker cell `FFFF983C..FFFF983F`; neither is a dynamic pointer destination, and neither intersects FFFF84EA, FFFF8494, FFFF119C..FFFF11A3 or FFFF1D3E..FFFF1D3F. The correct statement is therefore that the helper calls are fixed arithmetic routines with a bounded conditional error-marker side effect, not that they are store-free.

The V5 slot-57 disposition is unchanged: all callback-body non-stack writes resolve to fixed addresses; the 23 stack-indexed writes resolve to offsets within the 0x78-byte frame (absolute stack alias remains bounded only by the SP limitation); the helper side effects are fixed and guarded. This does not complete the computed-store census for all 122 callback roots.


## Continuation V7 — 2026-12-10: callback slot 24 computed-store destination trace

**Disposition:** callback-local bounded result; WO90265 remains **IN_PROGRESS**. This is not a global computed-destination exclusion and does not alter the Population B denominator.

### Root and execution envelope

- Callback table slot **24** (zero-based 23), pointer-table cell 0x218D8, resolves to root 0x660CC (loc_660CC); its nearest enclosing function label is sub_65EBA. The entry's direct calls are sub_660F2, sub_661B0, sub_661D6, sub_66376, sub_664B2, sub_6664A, sub_66B0E, and sub_66B58, followed by the bounded tail at loc_66BB8.
- The V4 all-root CFG identity recovery supersedes the older V1 slot matrix's nine unresolved indirect sites for this root. The recovered identities include the two bounded ROM switch/shift dispatches at 0x220D6 and 0x22196, indirect calculation helpers such as sub_231C8, and stack-staged calls to sub_220C0. Those dispatches are internal code control flow, not external data-pointer stores.
- The indirect helper path through sub_21BE4 has one additional side effect: on its R0==0 error branch, it writes the fixed marker 0x0000044E to FFFF983C (PC 0x21C72). The other recovered indirect helpers on this root path are bounded calculation/lookup helpers with no external data store in the inspected closure.
- Conditional CFG limbs are included as static possibilities. This does not prove runtime guard feasibility. Stack-relative staging writes remain local frame writes; without a proven absolute SP value they are not assigned absolute RAM destinations.

### Store census and exact destination results

The new ledger contains **102 distinct external store instruction PCs** on the slot-24 root/helper closure. It preserves separate PCs for alternate branch stores even when they reach the same field:

- **64** fixed literal-indexed store PCs in sub_6664A: R11 is established as literal base FFFF1054; R0 is loaded from fixed word constants before each store. Arithmetic in these blocks changes payload values, not the effective destination offset. The 26 distinct literal offsets in that helper are all outside the tracked target windows.
- **20** fixed-offset stores in sub_664B2: the two mutually exclusive branches write the same bounded field set through R1/GBR rooted at FFFF1054; all offsets are literal/data-word constants.
- The remaining **18** PCs cover the direct caller/helper stores, three fixed GBR read-modify-write sites, the fixed conditional marker store from sub_21BE4, two alternate sub_66B58 stores, and the final RTS-delay-slot store. Their base/offset provenance is recorded row-by-row in the TSV.

**Target-window join:** 0/102 store instruction PCs intersect any of:
- FFFF84EA
- FFFF8494
- FFFF119C–FFFF11A3
- FFFF1D3E–FFFF1D3F

The closest direct address lead is PC 0x6613E: mov.w r0,@(0x144,GBR) with GBR=FFFF1054, giving the exact two-byte write FFFF1198–FFFF1199. This does **not** overlap FFFF119C–FFFF11A3; there are two intervening bytes, FFFF119A–FFFF119B. The later read at 0x664C8 reads the FFFF1198 word and is not a store to the blocker window. No computed/indexed store in the remaining slot-24 closure expands this write into the blocker range.

The slot-24 trace therefore removes this callback path as a demonstrated writer to the four blocker windows **within the recovered, listing-bounded closure only**. It does not exclude unmodelled runtime behavior, other callback roots, interrupt/service paths outside this CFG, or global dynamic-pointer writers.

### Reproducibility and limits

- Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.
- Readable TSV: 102 rows, 41,914 bytes; decoded TSV SHA-256 58cb378c59e3d156be8c512d89faeb68fa5040304bdf359226d4ee8a30fcc115.
- Compressed TSV SHA-256 38f5d8d8bb69bfe9e55edd5fa66e2576da1333fa3e9ed7ad71b599ef3e4f6bd3; repository stores its Base64 text mirror at EVIDENCE/EL19A_WO90265_CALLBACK_SLOT24_COMPUTED_STORE_TRACE_V1.tsv.gz.b64 (4,460 characters; mirror SHA-256 d6ae6538e89c5732f40fe7002fcbf5bf69257c1710f46739db9ea3a216b0a216).
- No XML/ROM/LST/A2L/tool/Findings changes. Population B remains **158**; the prior one exact A/B extent witness and **157/158** residual remain unchanged.

**Next discriminator:** take the next high-yield, manageable callback-root writer cluster (slot **36**), resolve its 29 existing base-rooted writer candidates against the V4 entry-rooted closure, and retain the same exact-width/blocker-window join. Slot **101** remains the larger high-fanout root cluster and is deferred until that smaller set is recorded.


## Continuation V8 — 2026-12-10: callback slot 36 fixed-store coverage correction

**Disposition:** partial coverage correction only; WO90265 remains **IN_PROGRESS**. Slot 36 is not cleared as a writer to the tracked windows because the large sub_3E67C and sub_403D8 computed-index store closures still require full reaching-definition/range analysis.

### Root identity and direct call envelope

- Callback table slot **36** (zero-based 35), pointer cell 0x21908, enters at 0x3C478 (loc_3C478), with nearest parent label sub_3C344.
- The entry makes the following direct calls in order: sub_3E2D2 (0x3C47C), sub_3D9FC (0x3C482), sub_3E30C (0x3C488), sub_3E390 (0x3C48E), sub_401F4 (0x3C494), sub_3E67C (0x3C49A), sub_3F390 (0x3C4A0), sub_3F3FC (0x3C4A6), sub_3F500 (0x3C4AC), sub_401E2 (0x3C4B2), sub_4035C (0x3C4B8), sub_403D8 (0x3C4BE), sub_4110C (0x3C4C4) and sub_4128A (0x3C4CA), then tail-jumps to loc_411E4 at 0x3C4D0.
- V4's regenerated 122-root graph is the control-flow identity source; this V8 continuation is a writer-ledger coverage correction, not a new CFG.

### Why the old 29-row subset was not exhaustive

- The earlier EL19A_WO90265_INDEXED_WRITER_AUDIT_V1.tsv contributed 29 slot-36 candidate rows. A corrected WO65803 xref rejoin by the slot-36 helper labels returns 31 matching FFFF1000/FFFF1054 base-rooted writes, including two additional sub_28C36 stores omitted from that 29-row subset:
  - 0x29150 → FFFF1082–FFFF1083 (UWORD)
  - 0x29368 → FFFF1080–FFFF1081 (UWORD)
- The xref is not a complete computed-store census. Direct LST review adds further fixed-base stores absent from that xref, so the older 29 rows must be treated as a selected screening ledger, not an exhaustive slot-36 store count.

### Newly recovered fixed destinations

The additive V1 ledger records **28 additional store PCs** with exact fixed destinations, distinct from the 29 older rows:

- sub_401F4: nine stores at 0x40268, 0x4026E, 0x40272, 0x40282, 0x402B2, 0x402E4, 0x402EC, 0x402FA and 0x4031C. R13 is reloaded as FFFF1054; literal offsets 0x260–0x265 yield destinations FFFF12B4–FFFF12B9.
- loc_401B0 reached through sub_401E2: delay-slot store 0x401DC writes a byte to FFFF12B0 (R2=FFFF1054, offset 0x25C).
- sub_4035C: 0x403B6 writes a UWORD to FFFF1408–FFFF1409 (R1=FFFF1054, offset 0x3B4).
- sub_3F52E: 0x3F60C → FFFF13DF; 0x3F64C and 0x3F652 are alternate stores to FFFF13E1; 0x3F664 → FFFF13DE; 0x3F6F4 → FFFF13E0.
- sub_3F700: 0x3F796 → FFFF141A–FFFF141B; 0x3F7DE → FFFF1428; 0x3F816 → FFFF1424; 0x3F8F0 → FFFF122C (0x76 shifted left by 2); 0x3F966 → FFFF1426–FFFF1427; 0x3F978 and 0x3F988 each → FFFF141A–FFFF141B.
- sub_403D8: 0x40460 and 0x40484 are alternate byte stores to FFFF1676; 0x404DA writes a UWORD to FFFF13F0–FFFF13F1.
- The two additional sub_28C36 stores are listed above. The ledger preserves alternate branch PCs separately.

**Result for this newly recovered fixed subset:** 0/28 intersect FFFF84EA, FFFF8494, FFFF119C–FFFF11A3 or FFFF1D3E–FFFF1D3F. This is not a slot-wide zero-hit result and must not be used to exclude slot 36.

### Open computed-store boundary and annotation correction

- sub_3E67C, called directly at 0x3C49A, sets R9 to FFFF1054 and performs a long series of indexed stores. Some use literal offsets (for example offsets 0x1E8, 0x3AA/0x3AB, 0x397–0x399, and 0x492); other index provenance and complete ranges across its control-flow branches have not yet been reconciled. This helper is the immediate next trace target because the potential FFFF1054 + 0x148..0x14F window cannot be excluded solely from the fixed-store subset.
- sub_403D8, called at 0x3C4BE, uses R11=FFFF1054 across further indexed writes. The three exact destinations above are confirmed, but other stores in its R11-rooted body need the same per-PC index-range review.
- Other called helpers also contain indexed/GBR/stack-based stores. Their complete slot-rooted writer set has not been enumerated in this continuation.
- LST annotation correction (do not edit the LST): PC 0x4057C is mov.w r0,@(0x18,r2). The preceding instruction at 0x40574/0x40576 has established r2=FFFF1000; thus effective destination is FFFF1018–FFFF1019. A historical inline comment elsewhere suggesting FFFF1030 is inconsistent with the current instruction and register setup; retain the derived address, not that comment.

### Evidence and unchanged reconciliation

- Source listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.
- Corrected xref: EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv, blob 2e7771338842e6700874ca00bfafea5fe8f1ceee.
- New ledger: EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_FIXED_STORE_ADDITIONS_V1.tsv.gz.b64; decoded TSV 28 data rows, 5,165 bytes, SHA-256 222b62ac9bdc1fa4babb5a4b85ebd771ec8498292482e6c35d75e930d528f42d; gzip SHA-256 84f7e5d2ce3b0bfeedd683e0b3fa5f03fb3d4b878bb2649a5b9cd08a48f28795.
- The new 28-row fixed subset plus the older 29-row selected ledger gives 57 known distinct store PCs, **not** the full callback store count; the unbounded computed-index and other helper paths are intentionally still open.
- Population B remains **158**; the existing one exact A/B witness and **157/158** residual are unchanged. No physical-unit assignment, XML, ROM, LST, A2L, tools, Findings, WO90258/WO90233 or denominator changes.

**Next discriminator:** complete the R9/R13/GBR indexed-store reachability and offset ranges in sub_3E67C, then the R11-rooted stores in sub_403D8; only after those paths are bounded should slot 36 receive a callback-local blocker-window disposition.


## Continuation V9 — 2026-12-10: slot-36 FFFF1054-rooted helper-store closure

**Disposition:** two helper paths are now bounded against the tracked blocker windows; callback slot 36 as a whole remains **IN_PROGRESS / CANDIDATE_ONLY** pending its other helper paths.

### sub_3E67C: 25 explicit FFFF1054-rooted stores

- Root: callback slot 36 enters at 0x3C478 and calls sub_3E67C at 0x3C49A.
- R9 is loaded with FFFF1054 at 0x3E774 and later overwritten with FFFF1D99 at 0x3EE7E. While R9 carries FFFF1054, its 11 stores are at PCs 0x3E77C, 0x3E790, 0x3E7A0, 0x3E802, 0x3E994, 0x3EABC, 0x3EAC0, 0x3EAC8, 0x3EACC, 0x3EC5A and 0x3ECC8.
- The other literal FFFF1054 bases in this helper are R14 and R3. Their 14 store PCs are 0x3ED0C, 0x3ED62, 0x3EDBC, 0x3EE06, 0x3EE58, 0x3EE72, 0x3F270, 0x3F294, 0x3F2A4, 0x3F2A8, 0x3F2D2, 0x3F2FE, 0x3F302 and 0x3F342.
- All 25 effective displacements are literal or directly literal-derived: R9 uses 0x1E8, 0x3AB, 0x3AA, 0x399, 0x492, 0x398, 0x397 and 0x39A; R3/R14 use 0x492, 0x11E, 0x39E, 0x11F and 0x250. Branch-delay-slot stores are retained as distinct PCs.

### sub_403D8: 18 explicit FFFF1054-rooted stores

- Callback slot 36 calls sub_403D8 at 0x3C4BE. R11 is loaded with FFFF1054 on the two entry branches at 0x40458 and 0x40480 and remains the base register through the R11-rooted store sequence.
- All 18 R11 stores use literal UWORD displacements: PCs 0x40460, 0x40484, 0x404DA, 0x4052A, 0x405C4, 0x405CC, 0x405D8, 0x4064E, 0x40658, 0x4065E, 0x406B4, 0x406D0, 0x406F0, 0x406F8, 0x406FE, 0x40702, 0x40720 and 0x4074E. The offsets are respectively 0x622, 0x622, 0x39C, 0x39C, 0x32D, 0x567, 0x244, 0x567, 0x244, 0x31C, 0x394, 0x394, 0x568, 0x568, 0x568, 0x394, 0x3D6 and 0x396.
- Three of these rows (0x40460, 0x40484 and 0x404DA) were already present in the V8 fixed-additions ledger. The V9 file intentionally repeats them so the two-helper 43-PC destination ledger is independently complete; it adds 40 new store PCs beyond the V8 ledger.

### Exact blocker-window result

The 43 distinct store PCs resolve to fixed effective spans. No store intersects:
- FFFF84EA
- FFFF8494
- FFFF119C–FFFF11A3
- FFFF1D3E–FFFF1D3F

The potentially sensitive FFFF119C–FFFF11A3 window is offset 0x148–0x14F from base FFFF1054. The nearest writes in these helper paths are offsets 0x11E/0x11F (FFFF1172–FFFF1173); none spans the blocker interval. The FFFF1D3E–FFFF1D3F window is at offsets 0x8EA–0x8EB, above the maximum offset 0x622 in this 43-row set.

### Recovered helper boundaries

- sub_22DF8 and sub_22E10 route through bounded byte/word table-reading code and sub_231C8 arithmetic. The inspected sub_231C8 body uses registers and stack temporaries; it contains no external RAM store.
- sub_21AC0 retains its previously recorded conditional fixed marker side effect: when R0==0, PC 0x21B78 writes U32 0x0000044E to FFFF983C. This is outside all four blocker windows.
- The sub_3E67C path also calls sub_28C36 at 0x3F30C; its two known fixed stores at FFFF1080–FFFF1083 remain separately recorded in the V8 additions ledger, not folded into the FFFF1054-base count.

### Evidence and remaining boundary

- Source listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.
- New standalone helper-destination ledger: EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_BASE1054_HELPER_DESTINATIONS_V1.tsv.gz.b64; 43 data rows, 5,845 decoded bytes, TSV SHA-256 b926c1581d498b6bfa8c5e7a863cc63f31504771a6952003256c131e38deb5dd; gzip SHA-256 75dc40fd8fa21edd12b5ede2b8b791d9be17f6452662c73cd252e3677c62706a.
- This closes only explicit FFFF1054-base roots in sub_3E67C and sub_403D8. It does not close other slot-36 helper paths, dynamic aliases established through different bases, interrupt/service paths outside the callback closure or the global computed-destination census.
- Population B remains **158** with one exact A/B extent witness and **157/158 residual**. No XML, ROM, LST, A2L, tooling, Findings, WO90258/WO90233 or denominator changes.

**Next discriminator:** enumerate and bound the remaining slot-36 stores in sub_3F500 and its lookup helpers, then reconcile sub_401F4/sub_401E2/sub_4035C and the remaining direct callees against this same exact-width window join. Do not issue a slot-wide negative until every callback-reachable writer path is accounted for.


## Continuation V10 — 2026-12-10: callback slot-36 sub_3F500 subtree store census

**Disposition:** the sub_3F500 direct-call subtree is bounded for external store destinations; callback slot 36 overall remains **IN_PROGRESS / CANDIDATE_ONLY** pending its other direct callees.

### Entry and call graph

- Callback slot 36 enters at 0x3C478 and calls sub_3F500 at 0x3C4AC.
- sub_3F500 (0x3F500) calls, in order: sub_3F52E, sub_3F700, sub_3FF2E, sub_3FF8E, sub_3F998, sub_3FAE8, sub_3FE2A, sub_3FFB2, sub_40074 and sub_400E0. It then branches to loc_4015E; this tail continuation is part of the same callback-reachable path.
- sub_400E0 calls sub_3F478 at 0x40120. The caller derives two pointer arguments before the call: R7=FFFF1054+0x3DC=FFFF13E0, and R5=FFFF1000+0x1C=FFFF101C. sub_3F478 copies them into R14 and R1 and writes exactly one byte at each pointer (PCs 0x3F4C4 and 0x3F4F2).
- Other nested helpers on the direct paths are bounded arithmetic/table readers: sub_223FC, sub_223FE, sub_228F0 and sub_22DF8's path through loc_23508/sub_231C8. The inspected helper instructions perform arithmetic or ROM/table reads and introduce no additional external RAM-store site.

### Complete external store inventory

The new standalone ledger contains **67 distinct external store instruction PCs** across this call tree:

| Helper/block | Store PCs |
|---|---:|
| sub_3F52E | 8 |
| sub_3F700 | 20 |
| sub_3F998 | 7 |
| sub_3FAE8 | 15 |
| sub_3FE2A | 1 |
| sub_3FF2E | 1 |
| sub_3FF8E | 1 |
| sub_3FFB2 | 4 |
| sub_40074 | 3 |
| sub_400E0 | 4 |
| nested sub_3F478 | 2 |
| loc_4015E tail continuation | 1 |
| **Total** | **67** |

The ledger retains each alternate-branch PC separately, exact write width, base-register provenance, literal displacement and effective byte span. It includes writes through R-register bases, GBR and caller-passed pointers. Twelve PCs already appeared in the V8 selected fixed-store addendum; they are intentionally repeated here so the sub_3F500 subtree inventory is standalone. This V10 ledger adds 55 PCs not present in that selected V8 ledger.

### Computed-looking destinations resolved

- sub_3FAE8 uses R10=FFFF1054; its 15 stores use explicit word-literal offsets 0x242, 0x258, 0x25A, 0x25E, 0x24A, 0x24C, 0x246, 0x248 and 0x3BA. These are not unbounded runtime offsets.
- sub_3F700 loads GBR=FFFF1054 and writes nine fixed bytes at offsets 0x88–0x8D (the effective fields are FFFF10DC–FFFF10E1). Its R12-rooted stores use explicit offsets 0x3C6, 0x3D4, 0x3D0, 0x1D8, 0x3D2 and 0x3C6.
- sub_3F998's R14-rooted stores use fixed offsets 0x3C4, 0x3C0, 0x3BF, 0x3BD, 0x3C9, 0x3BE and 0x3BC.
- sub_3FFB2, sub_40074, sub_400E0 and the loc_4015E tail path similarly load literal displacement values before their stores. The nested sub_3F478 writes use the two exact caller-supplied pointer values stated above.

### Exact blocker-window join

**Result: 0/67 effective store spans intersect any tracked window.**
- FFFF84EA — no intersection.
- FFFF8494 — no intersection.
- FFFF119C–FFFF11A3 — no intersection. The FFFF1054-relative target window is offset 0x148–0x14F; none of the 1054-rooted writes uses an offset in that range. The closest lower FFFF1054-relative fixed fields are in the 0x88–0x8D block; subsequent stores begin at offsets 0x1D8 and above.
- FFFF1D3E–FFFF1D3F — no intersection. Other literal RAM bases in this tree resolve to FFFF1F61, FFFF1F76, FFFF1F9A+0x53=FFFF1FED, FFFF1D99+0x55=FFFF1DEE, and FFFF1D99+0x2A=FFFF1DC3; none overlaps the two-byte blocker.

The sub_3F500 subtree therefore has a bounded zero-hit result for the four current blocker windows under the regenerated static CFG. Conditional paths are conservatively included; runtime guard feasibility is not proven.

### Evidence and remaining scope

- Source listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.
- New ledger: EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB3F500_STORE_CENSUS_V1.tsv.gz.b64; 67 data rows, 9,144 decoded TSV bytes, TSV SHA-256 74e6dc768d1e86b75661bdc0ae5a569c194ea936222cf8f252d22371f5af704c; gzip SHA-256 216508b7da824344048fb60e58c68154e819d996cc71ea5a3f7917836519f69e.
- The ledger is a direct sub_3F500 subtree store inventory, not a full slot-36 inventory. Other direct callees from slot 36—particularly sub_3F390, sub_3F3FC, sub_401F4, sub_401E2, sub_4035C, sub_4110C and sub_4128A—still require reconciliation against the same destination windows. The separate V8/V9 findings for the already traced slot-36 paths remain as previously recorded.
- Population B remains **158**, with one exact A/B extent witness and **157/158 residual**. No XML, ROM, LST, A2L, tool, Findings, WO90258/WO90233 or denominator changes.

**Next discriminator:** trace sub_3F390 and sub_3F3FC plus their callee closures, then reconcile sub_401F4/sub_401E2/sub_4035C and the 0x4110C/0x4128A tail paths. Do not issue a slot-wide negative until every callback-reachable write path is accounted for.


## Continuation V11 — 2026-12-10: slot-36 sub_3F390/sub_3F3FC helper-store trace

**Disposition:** two callback-local direct helper paths bounded for external stores; callback slot 36 overall remains **IN_PROGRESS / CANDIDATE_ONLY**.

### Entry and helper identity

- Slot 36 pointer-table entry is at 0x21908 and enters 0x3C478 / loc_3C478.
- Direct helper calls: 0x3C4A0 → sub_3F390 and 0x3C4A6 → sub_3F3FC. The callees are explicitly loaded from literal pointer cells 0x3C4F0 and 0x3C4F4.
- sub_3F390 calls sub_22E10 at 0x3F3C8; its lookup dispatch continues through loc_2350C to sub_231C8. This is a ROM-table read/interpolation path. It also reads the selected byte source at ROM 0x856F on the conditional store arm.
- sub_3F3FC calls sub_22DF8 at 0x3F408; its dispatch continues through loc_23508 to sub_231C8. It may also call sub_21AC0 at 0x3F436 after the local arithmetic and gating checks.
- sub_231C8 is arithmetic-only in this inspected path, with one stack spill/restore and no external destination. sub_22DF8/sub_22E10/loc_23508/loc_2350C have no external RAM store in their inspected lookup path.

### Exact external stores

The ledger contains four external store PCs, preserving width and exact span:

| Store PC | Path | Effective destination | Width | Condition / derivation |
|---|---|---:|---:|---|
| 0x3F3BA | sub_3F390 | FFFF1FD8 | 1 byte | R4=FFFF1F9A; R0=0x3E; store arm when T=0 after the 0x3F3AC test |
| 0x3F3D8 | sub_3F390 | FFFF1420–FFFF1421 | UWORD | R2=FFFF1054; R0=0x3CC; store is in RTS delay slot |
| 0x3F44E | sub_3F3FC | FFFF1432 | 1 byte | R2=FFFF1054; R0=0x3DE |
| 0x21B78 | sub_21AC0 | FFFF983C–FFFF983F | U32 | Reached on the helper's R0==0 branch; stores literal 0x0000044E |

**Blocker-window join:** 0/4 spans intersect any of FFFF84EA, FFFF8494, FFFF119C–FFFF11A3 or FFFF1D3E–FFFF1D3F.

The 0x3F44E store is FFFF1054+0x3DE=FFFF1432. The 0x3F3D8 RTS-delay-slot store is FFFF1054+0x3CC=FFFF1420–FFFF1421. The 0x3F3BA status-byte destination is FFFF1F9A+0x3E=FFFF1FD8. The helper marker at 0x21B78 is a fixed write at FFFF983C–FFFF983F, conditional on R0 being zero. None of these spans crosses or approaches the tracked FFFF119C–FFFF11A3 interval; none enters the other three windows.

### Limits and next work

- This is a bounded static helper-path result. It includes both conditional CFG limbs and the SH-2 delay-slot effects; it does not prove runtime guard feasibility.
- The 0x21B78 helper marker is an already known conditional sub_21AC0 effect, not a newly inferred physical meaning.
- No callback-slot-wide or global writer exclusion is made. Slot 36 still has other direct callees and its tail continuation to account for.
- Readable TSV: 4 rows, 1,219 bytes; SHA-256 e9588e31c95ec3547b03ec9dc5b1b0bf1706a96cfb064a4bab4f5b19bb5b3c4b.
- Compressed TSV SHA-256 ac27705b9a2410da92db5a7fc099df11d24f00e1bda5c4caf362460af818e1f7; repository stores the Base64 mirror at EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB3F390_SUB3F3FC_STORE_TRACE_V1.tsv.gz.b64.
- Source listing SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549. No XML/ROM/LST/A2L/tool/Findings or Population B denominator changes; the 158-row population and 157/158 residual remain unchanged.

**Next discriminator:** proceed in slot-36 call order through sub_3E2D2/sub_3D9FC/sub_3E30C/sub_3E390, then sub_401E2/sub_4035C and the sub_4110C/sub_4128A tail. Their caller and descendant stores must be enumerated before assigning a slot-wide disposition.


## Continuation V12 — 2026-12-10: slot-36 sub_3E30C/sub_3E390 fixed-store trace

**Disposition:** two leaf helper paths bounded for their own external stores; slot 36 remains **IN_PROGRESS / CANDIDATE_ONLY**.

- Callback slot 36 (pointer cell 0x21908, entry 0x3C478) calls sub_3E30C at 0x3C486 and sub_3E390 at 0x3C48E.
- sub_3E30C loads GBR=FFFF1E6E. Store PCs 0x3E364, 0x3E36A and 0x3E370 all update byte FFFF1E73. PC 0x3E36A is the delay-slot RMW of BRA at 0x3E368. The other two are conditional alternate arms.
- sub_3E390 loads GBR=FFFF1D7C. PC 0x3E3AE performs OR.B #0x10 at FFFF1D7C in the delay slot of BRA at 0x3E3AC; PC 0x3E3B2 performs AND.B #0xEF at that same byte on the alternate arm.
- All five sites are byte-width updates; none intersects FFFF84EA, FFFF8494, FFFF119C–FFFF11A3 or FFFF1D3E–FFFF1D3F. The FFFF1D7C destination is 0x3D bytes above the end of the FFFF1D3E–FFFF1D3F window and does not overlap it.
- Both reviewed helper bodies are leaf routines for the relevant paths; there are no deeper calls from these two function bodies. This does not resolve the separate sub_3E2D2/sub_3DB16/loc_3DD50 continuation or sub_3D9FC descendants.
- Evidence: EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB3E30C_SUB3E390_STORE_TRACE_V1.tsv.gz.b64; 5 rows, decoded TSV SHA-256 4da9a7834451a1b8da2e90e117411139cd0ea5c420b95109ebd857bec91e3d63; gzip SHA-256 7eb5e271cb85deb283535fdc852ec5db45d2abbcdcb01bb8d981454413bdf36f.
- No ROM/LST/XML/A2L/tools/Findings or protected project inputs changed. Population B remains 158 with one exact witness and 157/158 residual.

**Next discriminator:** analyze sub_3E2D2 → sub_3DB16 and the loc_3DD50 continuation through loc_3E292, followed by the sub_3D9FC → sub_3C590/sub_3D4DA descendants. Preserve all fixed and indexed stores by exact span and width; do not issue a slot-wide exclusion yet.


## Continuation V13 — 2026-12-10: slot-36 sub_3E2D2/sub_3DB16 + loc_3DD50 computed-store census

**Disposition:** the sub_3E2D2 call path and its continuation are bounded for external store destinations; callback slot 36 overall remains **IN_PROGRESS / CANDIDATE_ONLY**.

### Entry, calls and control-flow boundary

- Callback slot 36 is pointer-table cell 0x21908 → 0x3C478. Its direct call at 0x3C47C enters sub_3E2D2.
- sub_3E2D2 calls sub_3DB16 at 0x3E2D4. After return, it branches to loc_3DD50 at 0x3E2D8; the PR restore at 0x3E2DA is the branch delay slot. The continuation proceeds through loc_3E292 and returns at 0x3E2CE.
- The continuation has two indirect calls: 0x3DFB4 → sub_220C0 and 0x3DFD0 → sub_22260. Their code dispatches have finite integer-index bounds; all reachable case bodies are shifts/bit transforms. Neither helper contains an external RAM store in its selected closure. Stack save/restore effects are stack-relative, not external destinations.

### External store census

The ledger contains **62 distinct external store instruction PCs**:
- **11** in sub_3DB16.
- **51** in loc_3DD50 through the continuation's return at 0x3E2CE.
- Width distribution: **36 byte**, **10 word**, **16 long**.

For each row, the ledger records exact instruction PC/opcode text, write width/operation, destination base register and literal value, fixed offset, effective byte span, reaching-definition provenance, and blocker-window result. It retains duplicate destinations at distinct PCs, branch-exclusive writes and SH-2 delay-slot stores.

Important fixed address families include:
- GBR=FFFF1D83 in sub_3DB16, with fixed byte updates at FFFF1DED and FFFF1DEE.
- GBR=FFFF1054 in the continuation, with fixed long stores at FFFF12BC, FFFF13F4 and FFFF13F8; R11=FFFF1054 also supplies indexed byte/word writes at FFFF12A2, FFFF13AE–FFFF13B1 and FFFF15BD.
- R13/R6=FFFF1D99 supplies fixed status-byte updates at FFFF1DEE, FFFF1DF6, FFFF1DF7 and FFFF1E03.
- R12=FFFFA378 supplies fixed long/word stores at FFFFA72C and FFFFA738–FFFFA73F.
- The other literal bases resolve to FFFF1F17, FFFF1F36, FFFF351E, FFFF3557, FFFF362A, FFFF363C, FFFF37BB and FFFF1E8B.

**Blocker-window join:** 0/62 external store spans intersect any of:
- FFFF84EA
- FFFF8494
- FFFF119C–FFFF11A3
- FFFF1D3E–FFFF1D3F

All effective destination offsets in this path are fixed literals or literal-derived constants. The register-indexed encodings therefore do not leave a run-time destination interval unresolved.

### Stack and path limits

- Stack pushes, stack-local fields and helper spill slots are not included in the 62 external store rows. Their offsets remain relative to R15; the absolute SP high-water location is not proven. This ledger does not make a negative claim about any absolute RAM alias of those stack slots.
- Conditional CFG branches are explored statically; run-time guard feasibility is not proven.
- The result closes only the sub_3E2D2 call path and loc_3DD50 continuation. sub_3D9FC and the remaining direct slot-36 callees still require their own descendant/store reconciliation.
- Readable TSV SHA-256 32d1e57e4abd82c4d8cbd53eef0ed6dc18f8e13b0b0762257a60a328486c7f48; compressed TSV SHA-256 c73f1eef82f339232127d55ca1544742349b2dee9f049d1886973f324948339f; repository Base64 text mirror SHA-256 13555d156df015435f8cef7217ae7c52c8552b5d94b0c92d3072a8e6174733a3.
- Pinned listing SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549. Population B remains 158; the existing one exact A/B witness and 157/158 residual remain unchanged. No XML/ROM/LST/A2L/tool/Findings or protected project inputs changed.

**Next discriminator:** trace the next slot-36 direct callee sub_3D9FC and its sub_3C590 / sub_3D4DA descendants; preserve each direct and delay-slot store with exact base/index widths. Keep other slot-36 direct callee closures open.


## Continuation V14 — 2026-12-10: slot-36 sub_3D9FC + sub_3C590/sub_3D4DA descendant store census

**Disposition:** the direct sub_3D9FC body, its sub_3C590 and sub_3D4DA descendants, and the identified sub_3C554 side effect are bounded for external stores; callback slot 36 overall remains **IN_PROGRESS / CANDIDATE_ONLY**.

### Entry and call tree

- Callback slot 36 pointer-table entry is 0x21908 → 0x3C478. The direct call at 0x3C482 enters sub_3D9FC.
- sub_3D9FC calls sub_3C590 at 0x3DA3A and sub_3D4DA at 0x3DA3E, in addition to the ROM lookup helper sub_22DF8.
- sub_3C590's inspected call descendants include sub_3C554, sub_3C514, sub_21AC0, sub_22DF8, sub_22E10, sub_223FC and sub_228F0. The latter lookup/arithmetic helpers and sub_3C514 do not add external stores in the reviewed call paths. sub_3C554 has one fixed external byte store. The sub_21AC0 effect is guard-excluded for this particular call as described below.
- sub_3D4DA has no further calls in its bounded body.

### Exact external-store census

The ledger contains **115 distinct external store instruction PCs**, all byte-width:
- **68** direct store PCs in sub_3C590.
- **43** direct store PCs in sub_3D4DA.
- **3** direct store PCs in sub_3D9FC.
- **1** store PC in sub_3C554, invoked from four possible call sites in sub_3C590 (0x3C7BA, 0x3C804, 0x3C8C6 and 0x3C8DE). The ledger preserves this as one unique instruction PC and records all four invocation sites.

Representative effective destination families are:
- sub_3C590: FFFF1054-relative fixed offsets (0x2E7–0x629); FFFF1EBD+0xA0/+0xA1 and +0x6E/+0x6F; FFFF1D99-relative status bytes; FFFF34C1+0x72; FFFF2150+0x745; FFFF1F9A+0x3D; FFFF371E+0x1F; FFFF1C78+0x1A; and the fixed helper destination FFFF138D.
- sub_3D4DA: FFFF1DFE; FFFF1FC1/FC2/FC3/FC4/FC5/FC8; FFFF1EEF; FFFF13CE; and FFFF1C71.
- sub_3D9FC: 0x3DA20 → FFFF1F4D; 0x3DA26 → FFFF1D8A in the BRA delay slot; alternate-arm 0x3DA36 → FFFF1D8A.

**Blocker-window join:** 0/115 external store spans intersect any of:
- FFFF84EA
- FFFF8494
- FFFF119C–FFFF11A3
- FFFF1D3E–FFFF1D3F

All destinations are resolved to fixed RAM bases and literal or literal-derived offsets. The indexed SH-2 encodings in sub_3C590 do not leave an unresolved runtime destination interval in this path.

### Helper guard and stack limits

- sub_3C590 calls sub_21AC0 at 0x3CCC8 with R0=0x14. The delay slot only shifts R1; it does not alter R0. sub_21AC0 tests R0 at entry, so its R0==0 error-marker store at 0x21B78 → FFFF983C–FFFF983F is not reached by this invocation and is not counted in the 115 store rows.
- sub_3C590 calls sub_3C554 at four call sites. In each invocation the helper's fixed store at 0x3C56A uses R5=FFFF1054 and R0=0x33D, giving FFFF138D.
- sub_3C514 is a stack-saving GBR/read-only helper in this invocation. sub_22DF8/sub_22E10 perform bounded ROM lookup dispatch, sub_223FC performs arithmetic, and sub_228F0 reads through its FFFFA074 base; none adds an external RAM store in the inspected descendants.
- Stack-relative prologues, spills and local fields are not included in the 115 external-store rows. Their absolute addresses remain unresolved because no absolute SP high-water bound is proven. Conditional CFG limbs remain static possibilities; runtime guard feasibility is not asserted.
- Readable TSV SHA-256 47e4cd20f5a1216aece63723dcb99a05b2d66770ffb5b632bf43c6b8c4612654; compressed TSV SHA-256 008055973c554caf43dda9db455a922946215573c7ffe6202a39596129f33b88; repository Base64 text mirror SHA-256 b903e8fa36eeb2e0c0f2fcff12070f33d49292ac4abb0e97378072db381b3540.
- Source listing SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549. No XML/ROM/LST/A2L/tools/Findings or protected project inputs changed. Population B remains 158 with one exact witness and 157/158 residual.

**Next discriminator:** continue with slot-36 direct callee sub_401F4 at 0x3C492, trace its full helper/descendant store path and reconcile the existing FFFF1054 writer rows. Follow with sub_401E2, sub_4035C, sub_4110C and sub_4128A / loc_411E4; no slot-wide exclusion is made yet.


## Continuation V15 — 2026-12-10: callback slot-36 sub_401F4 direct-helper store trace

**Disposition:** the sub_401F4 direct helper path is bounded for external stores; callback slot 36 overall remains **IN_PROGRESS / CANDIDATE_ONLY**.

### Entry and helper closure

- Callback slot 36 pointer-table cell 0x21908 resolves to entry 0x3C478. The direct call sequence loads the literal pointer at 0x3C4E8 and invokes sub_401F4 at 0x3C494.
- sub_401F4 initializes GBR=FFFF1054, R4=FFFF1E6E and uses literal word offsets for its FFFF1054-rooted table bytes/words. It calls sub_22DF8 at 0x402D8 and 0x402F2. Both calls route to loc_23508 and then sub_231C8; that arithmetic/interpolation helper uses register/MACL arithmetic and a stack spill/restore, with no external RAM store in the selected closure.
- The two sub_22DF8 invocations therefore do not expand the external-store population. No other nested store-producing descendant is reached by sub_401F4 in this call path.

### Exact external destinations

The 13 distinct store PCs resolve to these effective spans (8 byte stores, 5 UWORD stores):

| PC | Effective span | Width | Exact base/offset provenance |
|---|---|---|---|
| 0x4021C | FFFF2057 | byte | R7=FFFF1F9A; R0=0xBD after mov #0xFFFFFFBD / extu.b |
| 0x40234 | FFFF1E76 | byte | R4=FFFF1E6E; displacement +8 |
| 0x40268 | FFFF12B8 | byte | R13=FFFF1054; literal R0=0x264 |
| 0x4026E | FFFF12B5 | byte | R13=FFFF1054; literal R0=0x261 |
| 0x40272 | FFFF12B6–FFFF12B7 | UWORD | R13=FFFF1054; literal R0=0x262 |
| 0x40278 | FFFF117A–FFFF117B | UWORD | GBR=FFFF1054; symbol displacement to absolute FFFF117A; BRA delay slot |
| 0x40282 | FFFF12B8 | byte | R13=FFFF1054; literal R0=0x264 |
| 0x402B2 | FFFF12B6–FFFF12B7 | UWORD | R13=FFFF1054; literal R0=0x262 |
| 0x402E4 | FFFF12B9 | byte | R13=FFFF1054; literal R0=0x265 |
| 0x402EC | FFFF12B6–FFFF12B7 | UWORD | R13=FFFF1054; literal R0=0x262 |
| 0x402FA | FFFF12B4 | byte | R13=FFFF1054; literal R0=0x260 |
| 0x40300 | FFFF117A–FFFF117B | UWORD | GBR=FFFF1054; literal displacement +0x126 |
| 0x4031C | FFFF12B5 | byte | R13=FFFF1054; literal R0=0x261 |

**Blocker-window join:** 0/13 spans intersect FFFF84EA, FFFF8494, FFFF119C–FFFF11A3 or FFFF1D3E–FFFF1D3F.

### Reconciliation with earlier selected ledgers

- The nine writes into FFFF12B4–FFFF12B9 (0x40268, 0x4026E, 0x40272, 0x40282, 0x402B2, 0x402E4, 0x402EC, 0x402FA, 0x4031C) were already represented in the V8 fixed-store additions artifact.
- The two writes into FFFF117A–FFFF117B (0x40278 and 0x40300) appeared in the initial indexed-writer screening ledger as FFFF1054/GBR-rooted candidates and are retained with their resolved GBR base.
- This full function trace adds two explicit stores that the earlier selected ledgers omitted: 0x4021C → FFFF2057 and 0x40234 → FFFF1E76. They are fixed literal-base/index stores, not dynamic pointers.

### Limits and next scope

- R15-relative save/restore/prologue operations are stack-local and are not assigned absolute RAM destinations; absolute SP high-water remains unproven.
- The result is limited to sub_401F4 and the two sub_22DF8/sub_231C8 lookup/arithmetic descendants. It does not exclude other slot-36 direct helpers or global computed-store writers.
- Readable TSV SHA-256 75d3c61ac051c16321c68b20ebe2f5905b90424d05b5139f227e14f09bd264e3; gzip SHA-256 d23c2852f9a12ed6d880520c84dff6967b6c36b9c756498823787f79f476dc39; Base64 mirror SHA-256 4867e1479c3af161e870a6371a91cfb1aca1a770deb2bfa6b39360da45ffe7f7.
- Source listing SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549. Population B remains 158 with one exact A/B witness and 157/158 residual. No XML/ROM/LST/A2L/tools/Findings or protected project inputs changed.

**Next discriminator:** trace sub_401E2 via loc_401B0, then sub_4035C and its descendants. Continue with sub_4110C, sub_4128A and loc_411E4 afterward; don't mark slot 36 clear until all of these are accounted for.


## Continuation V16 — 2026-12-10: callback slot-36 sub_401E2 + sub_4035C helper-store reconciliation

**Disposition:** the direct sub_401E2 and sub_4035C helper paths are bounded; callback slot 36 overall remains **IN_PROGRESS / CANDIDATE_ONLY**.

| Slot callsite | Helper path | Store PC | Effective span | Width | Exact derivation |
|---|---|---|---|---|---|
| 0x3C4B2 | sub_401E2 → loc_401B0 | 0x401DC | FFFF12B0 | byte | R2=FFFF1054; R0=0x25C |
| 0x3C4B8 | sub_4035C | 0x403B6 | FFFF1408–FFFF1409 | UWORD | R1=FFFF1054; R0=0x3B4 |

**Blocker-window join:** 0/2 spans intersect FFFF84EA, FFFF8494, FFFF119C–FFFF11A3 or FFFF1D3E–FFFF1D3F.

### Exact control-flow correction

The V8 additions ledger previously described the 0x401DC store as a delay-slot store. The pinned listing shows it is not:
- sub_401E2 at 0x401E2 branches to loc_401B0; 0x401E4 is the BRA delay-slot NOP.
- loc_401B0 executes the store at 0x401DC as a normal instruction.
- RTS at 0x401DE uses 0x401E0 (lds.l @r15+,macl) as its delay-slot instruction.

This changes no destination or width; it corrects the control-flow annotation only.

The sub_4035C body computes a result in registers from fixed input fields and has one external write, the UWORD at FFFF1408–FFFF1409. No nested calls occur in the inspected function body.

### Reconciliation and boundary

- Both rows were already represented in V8's fixed-additions artifact. The V16 ledger is an explicit slot-rooted reconciliation, not two new destination discoveries.
- Readable TSV SHA-256 8d0383290e0cdf6469790f5c263d0c89f2418abf2217cb1347b8c03d2368ee91; gzip SHA-256 366dc5bd38df3f393848378a3ea7027eba7e2d6d029c8ad9b19fc160005b5980; Base64 mirror SHA-256 064143c0459b341b9b2bdd9634946f64d556dc03d819c4b254fe23bd08b5e344.
- Pinned listing SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549. No XML/ROM/LST/A2L/tools/Findings or protected project inputs changed. Population B remains 158 with one exact A/B witness and 157/158 residual.
- Slot36's sub_4110C, sub_4128A and loc_411E4 tail remain untraced as whole paths. No slot-wide or global writer exclusion is made.

**Next discriminator:** trace sub_4110C, sub_4128A and loc_411E4, preserving call-site context, helper descendants, widths, delay slots and computed destination ranges. Keep WO90265 open.


## Continuation V17 — 2026-12-10: slot-36 sub_4110C/sub_4128A/loc_411E4 final-helper store census

**Disposition:** the three final direct call paths from slot 36 are bounded for the external stores enumerated here; callback slot 36 as a whole and WO90265 remain **IN_PROGRESS / CANDIDATE_ONLY** pending cross-ledger reconciliation and remaining global bounds.

### Callback call structure

The callback root at 0x3C478 reaches these three final helper paths in sequence:
- 0x3C4C4 → sub_4110C, which calls sub_40F18, sub_40C84 and sub_40790 before BRA to loc_41016.
- 0x3C4CA → sub_4128A, which calls sub_411FC then branches to loc_4122C.
- 0x3C4D0 → loc_411E4, which branches to loc_41180.

The sub_4128A path returns from loc_4122C at 0x41286. The separate sub_412B8 function is not a callee in this path and is not included in the V17 census.

### Exact external store inventory

The ledger contains **53 direct external store PCs**:
- **sub_4110C path: 47 stores** — 29 byte and 18 UWORD. sub_40790 contributes 29; sub_40C84 contributes 8; sub_40F18 contributes 7; loc_41016 contributes 3.
- **sub_4128A path: 5 stores** — all UWORD, one in sub_411FC and four in loc_4122C.
- **loc_411E4 path: 1 store** — UWORD at 0x411DE, effective destination FFFF2742–FFFF2743.

The ledger additionally includes one unique conditional helper-store candidate:
- 0x21B78, U32 at FFFF983C–FFFF983F, from sub_21AC0 reached by sub_40790 call 0x40AAA. The caller obtains R0 from U16[FFFF859C+0x10] = U16[FFFF85AC] and zero-extends it. The helper's marker-store branch is entered only when R0==0. The destination itself is a fixed literal address; the candidate status is solely about whether the runtime guard is satisfied.

**Total counted source PCs:** 54 (53 direct stores + 1 conditional helper-store candidate). **0/54** effective spans intersect FFFF84EA, FFFF8494, FFFF119C–FFFF11A3 or FFFF1D3E–FFFF1D3F.

### Material address/flow correction

Two inherited FFFF1028 references are incorrect for the exact opcodes:
- 0x41196 (85 2A) is mov.w @(disp,R2),R0, with R2=FFFF1000. Encoded displacement 0x0A is word-scaled to byte offset 0x14, so the read is UWORD FFFF1014.
- 0x41204 (85 5A) is the corresponding read with R5=FFFF1000; it also resolves to UWORD FFFF1014.

The LST's displayed immediate displacement is already byte-scaled. Adding 0x14 once gives FFFF1014; multiplying the displayed value by two again creates the incorrect FFFF1028 address. Retain the exact opcode-byte and register-base derivation, not the stale double-scaled annotation.

At 0x411DE, the FFFF2742–FFFF2743 UWORD store occurs before RTS at 0x411E0. The RTS delay-slot instruction is 0x411E2 (lds.l @r15+,macl); the store is not itself a delay-slot operation.

### Bounded exclusions and limitations

- sub_412B8 is not reached from sub_4128A: it is a separate function reached via another caller; no sub_412B8 store is attributed to this callback path.
- The sub_21AC0 marker store is not assumed to occur unconditionally; it is one guarded candidate tied to U16[FFFF85AC].
- Stack-relative prologues, spills, and local stores are omitted from the absolute external-store inventory. No absolute SP high-water mark is available to prove whether any stack slot aliases a tracked RAM window.
- Static conditional branch limbs are included; general runtime guard feasibility is not solved. This V17 result is limited to these three helper paths and does not close slot 36 as a whole.
- Readable TSV SHA-256 90f29adcee09c2439ba17df0ceb43f69124327a925e37874c4b5dab9d97367eb; gzip SHA-256 fea02ec4560e4e139daaf21baf4e14e5276bffbde8f9631759cb8926a2fdd9e2; Base64 mirror SHA-256 c12ba18557a48af50ced7a7b6621c50bd4c9e4bfe2f2c15a1ec5ee27d12bea51.
- Pinned listing SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549. Population B remains 158 with one exact A/B witness and 157/158 residual. No XML/ROM/LST/A2L/tools/Findings or protected project inputs changed.

**Next discriminator:** build a single exact slot-36 store-PC union across the V8/V9 fixed-store ledgers and V11–V17 callback-root ledgers, deduplicate by instruction PC but preserve alternate-PC writes, compare against the corrected global xref, and surface any remaining reachable store PCs. Do not turn helper-local 0-hit results into a slot-wide negative.


## Continuation V17 supplemental — expanded slot-36 final-helper ledger schema (2026-12-10)

The root-uploaded 54-row TSV has been published as an additive, raw TSV companion at `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB4110C_SUB4128A_TAIL_STORE_CENSUS_V1.tsv`, with a companion detail report at `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB4110C_SUB4128A_TAIL_STORE_CENSUS_V1.md`.

**Reconciliation disposition:** this expanded-schema ledger represents the same 54 unique store PCs, instruction widths and effective destination spans as the previously published compact V17 ledger. It adds explicit callback callsite and callee/block context, instruction text, base register/value, literal or derived offset, path-condition/delay-slot note, provenance note and blocker result. It is a provenance/readability enrichment, not additional store-PC coverage; no new store destination is claimed. The original compact compressed mirror remains unchanged.

The 54 counted PCs comprise 53 direct stores and the one conditional helper-side store PC 0x21B78 → FFFF983C–FFFF983F, reached at sub_40790 callsite 0x40AAA and taken only when U16[FFFF85AC] is zero. The other two examined marker-helper invocations pass nonzero fixed arguments (0x19 to sub_21AC0 at 0x40A86, and 0x0C80 to sub_21BE4 at 0x40A6A); they do not add further conditional marker PCs. The exact blocker-window result remains **0/54** for FFFF84EA, FFFF8494, FFFF119C–FFFF11A3 and FFFF1D3E–FFFF1D3F.

The expanded record preserves the V17 corrections: 0x41196 and 0x41204 read UWORD FFFF1014, not FFFF1028; the sub_4128A path returns from loc_4122C and does not reach separate sub_412B8; 0x411DE is an ordinary pre-RTS store, not a delay-slot store. Stack-relative writes remain unassigned to absolute RAM because the absolute SP high-water/alias boundary remains unproven.

WO90265 remains **IN_PROGRESS**. This supplemental publication does not close slot 36 globally or alter the global computed-destination census, Population A/B extent reconciliation or Population B denominator (158; one exact witness, 157/158 residual). No ROM/LST/A2L/XML, tool, Findings, unrelated WO or protected registry changes are included.


## Checkpoint — 2026-12-10: callback slot-36 V8–V17 store-PC union and corrected-xref reconciliation V18

Published the deduplicated slot-36 union and the companion reconciliation report:

- Union ledger: `EVIDENCE/EL19A_WO90265_SLOT36_V8_V17_STORE_PC_UNION_V18.tsv` — 374 rows, one per store instruction PC.
- Detail report: `EVIDENCE/EL19A_WO90265_SLOT36_V8_V17_STORE_PC_UNION_V18.md`.
- Source arithmetic: V8/V9 + V11–V17 = 326 rows / 311 unique PCs; V10 adds 55 unique PCs to give 366 unique V8–V17 ledger PCs. The callback-slot-36 indexed-writer audit has 29 candidates: 21 already represented and eight additional candidates. Consolidated total = 374 unique PCs from 422 source references.
- Deduplication is by instruction PC. 48 repeated references are reconciled; 192 unique destination spans remain across the 374 PCs. Alternate writes at different instruction PCs are preserved. Zero conflicting destination-width definitions.
- Corrected global xref join: 104/374 exact write rows; 270/374 have no row in that xref and remain supported by their independent path-ledger provenance. Zero span/width mismatches.
- All 29 callback audit candidates have exact corrected-xref write rows with `PASS_ROM_OPCODE`. Eight were absent from the V8–V17 path ledgers and are now included as static CFG candidates:
  - `0x3E8A0`, `0x3E944`, `0x3E954`, `0x3E96C`, `0x3E97C` → UWORD `FFFF100C–FFFF100D`.
  - `0x4057C` → UWORD `FFFF1018–FFFF1019`.
  - `0x28C4A` and `0x3F336` → UWORD `FFFF101A–FFFF101B`.
- All eight remain `ENTRY_ROOTED_CFG_PATH_CANDIDATE`, not runtime proof. Function-name matching alone is not used to infer callback reachability.
- Four blocker-window join: `0/374` spans intersect FFFF84EA, FFFF8494, FFFF119C–FFFF11A3 or FFFF1D3E–FFFF1D3F.
- WO90265 remains `IN_PROGRESS`. This pass does not close the global computed-destination census, unresolved indirect callback targets, stack-to-absolute-RAM alias bounds, hardware/state sink coverage or Population A/B extent reconciliation. Population B remains 158 (one exact witness, 157/158 residual). No XML/ROM/LST/A2L/tool/Findings/other-WO/denominator changes.
