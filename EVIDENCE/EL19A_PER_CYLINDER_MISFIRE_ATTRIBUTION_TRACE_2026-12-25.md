# EL19A per-cylinder misfire attribution path — 2026-12-25

**Disposition:** BOUNDED PARTIAL — a candidate interval/cylinder selector and several selector-indexed UWORD series are identified. The selector's complete provenance and the handoff into the A2–A5 Mode $06 current-cycle and ten-cycle EWMA result slots remain open.

**Target:** Nissan VERSA f501.bin, 1 MiB, FID 8CMCKRN5, SH7058 / SH705822N, big-endian. Project-pinned ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f64fd6a.  
**Annotated listing:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst; project-pinned SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Executive result

The investigation has moved from the shared B-family qualification path to a candidate per-cylinder event-attribution path:

1. A byte selector at RAM FFFF3382 is written in the target region around PC 0x262E4.
2. sub_7A4D8 uses the selector as a doubled UWORD-array index into several intermediate counter/qualification series under GBR=FFFF2D2C.
3. sub_7B5B8 has separate branches for selector values 1, 3, 4 and 2, consumes captured interval state associated with FFFF17D0, and stores derived results at FFFF2D64, FFFF2D68 and FFFF2D6C.
4. These structures are plausible intermediate per-cylinder attribution state. They are not yet proven to be the A2–A5 Mode $06 result counters.

The 2026-12-26 follow-up resolved the local selector lookup-to-store chain: `FFFF85C4[0]` is read at `0x262D6`, indexes ROM table `0x13C0F` at `0x262DE`, and the table byte is stored to `FFFF3382` at `0x262E4`. The 2027-01-02 cross-ISR trace establishes at least three class writers to `FFFF85C4[0]`: IMI1E `0x27562` from `FFFF1101` through `0x13C1E`; ICI0A F2 mirror `0x268CA` through `0x13C23`; and ICI0A Path-A remap `0x26D00` through `0x13C14`. Their source-to-slot compositions differ. The first five bytes of `0x13C0F` are `00 04 03 02 01`; the counter table `0x13C1E–0x13C22` is `00 03 01 04 02`; the Path-A table `0x13C14–0x13C18` is `00 02 04 01 03`; and the F2 mirror table `0x13C23–0x13C27` is `00 01 02 03 04`. The old `00 00 00 3D` byte claim remains withdrawn as a base64 line-break decoding error. Runtime ISR ordering, shared-state writer precedence and alternate `FFFF3382` writers remain open.

## 1. Mode $06 result endpoints already established

The separate descriptor/result-source investigation identifies the following A2–A5 Mode $06 pairs. These are diagnostic outputs, not tunable calibration surfaces.

| Mode $06 group | Cylinder assignment | TID 0C current-cycle UWORD | TID 0B ten-cycle EWMA UWORD |
|---|---:|---:|---:|
| A2 | 1 | FFFFB464 | FFFFB46E |
| A3 | 2 | FFFFB466 | FFFFB470 |
| A4 | 3 | FFFFB468 | FFFFB472 |
| A5 | 4 | FFFFB46A | FFFFB474 |

All eight descriptor values use UASID 0x24 (counts, one count per bit). See EVIDENCE/EL19A_OBD_MODE06_CROSSWALK_AND_RESULT_SOURCE_MAP_2026-12-25.md for the 43-row descriptor table, source fields and cross-OEM TID evidence.

The Mode $06 formatter reads live RAM result fields and constructs the diagnostic response. It is not itself the calculation producer. The source slots are reached through descriptor indirection, so the absence of a simple literal XREF to each result slot is not evidence that no writer exists.

## 2. Candidate selector and interval-attribution path

### 2.1 FFFF3382 selector

The working target trace associates sub_25D5A and the code region around PC 0x262E4 with a byte store to FFFF3382. A nearby path in the same general region reads FFFF85C4 and uses a value as a lookup index involving ROM 0x13C0F.

That path is now locally joined at the instruction level:

- `0x262D2` loads `R3=FFFF85C4`; `0x262D6` reads the byte into `R2`.
- `0x262D8` loads `R6=0x13C0F`.
- `0x262DA` reads a byte from `[R2+R0]` into `R0`; therefore the query byte is a second indexed RAM read using the `FFFF85C4` value and the incoming R0.
- `0x262DE` reads `ROM[0x13C0F+R0]` into R2.
- `0x262DC` supplies `R1=FFFF3370`; `0x262E0` sets `R0=0x12`; `0x262E4` stores R2 at `FFFF3370+0x12 = FFFF3382`.

The corrected ROM bytes beginning at `0x13C0F` are `00 04 03 02 01`; indices 0–4 return 0,4,3,2,1. The incoming R0 used by the first indexed read and the resulting query range remain to be traced. This is a resolved local lookup-to-store chain, not proof of a direct `U8[FFFF85C4]` table index or a complete global writer census. FFFF85C4 has multiple independent reader/writer paths in WO65062 and must not be assigned one global meaning from adjacency alone.

### 2.2 Selector-indexed intermediate word series

In the existing instruction-level trace, sub_7A4D8 establishes GBR=FFFF2D2C and doubles the selector before using it as a UWORD-array offset. The currently identified array bases and selector 1–4 element addresses are:

| Intermediate base | Selector 1 | Selector 2 | Selector 3 | Selector 4 |
|---|---:|---:|---:|---:|
| FFFF2CEE | FFFF2CF0 | FFFF2CF2 | FFFF2CF4 | FFFF2CF6 |
| FFFF2CF8 | FFFF2CFA | FFFF2CFC | FFFF2CFE | FFFF2D00 |
| FFFF2CD0 | FFFF2CD2 | FFFF2CD4 | FFFF2CD6 | FFFF2CD8 |
| FFFF2CDA | FFFF2CDC | FFFF2CDE | FFFF2CE0 | FFFF2CE2 |
| FFFF2CE4 | FFFF2CE6 | FFFF2CE8 | FFFF2CEA | FFFF2CEC |

These are selector-indexed UWORD positions in the monitor workspace. Their exact meanings are not assigned. They may represent distinct event classes, qualification accumulators or intermediate bins; the five series must not be collapsed into one generic “misfire count” without tracing their individual increments, readers, resets and consumers.

The 2*selector indexing also means selector zero addresses the base element itself. The table deliberately lists selectors 1–4 only.

### 2.3 Interval consumers and selector order

sub_7B5B8 contains explicit branches for selector values 1, 3, 4 and 2. The branches consume captured interval data in the FFFF17D0 monitor/capture state and write derived values into FFFF2D64, FFFF2D68 and FFFF2D6C.

The branch order 1 -> 3 -> 4 -> 2 matches the MR18DE physical firing order independently identified from 2008 Versa factory documentation. This remains a compatibility correlation only. The 2027-01-02 GR1E counter/class trace composes renewal-counter values 1–4 into internal event slots 2,4,1,3; it does not establish those slot IDs as physical cylinder numbers. The absolute phase-to-cylinder-1 synchronization anchor, complete writer set, and connection to final Mode $06 result producers remain open.

The separate selector-2 handling in sub_7B22E is further evidence that value 2 is a live state, but it does not close the selector's source mapping.

## 3. Paths explicitly kept separate

- **B-family threshold/history path:** 0x0B012 / 0x0B112 / 0x0B212 qualification and FFFF2D44/FFFF2D46 rolling state remain the established shared threshold/history work. No proven direct handoff from those fields to A2–A5 Mode $06 results is asserted.
- **P0300–P0304 DTC status path:** DTC status slots around FFFFA086–FFFFA094 are separately indexed by DTC ID and read by diagnostic status code. They are not the A2–A5 Mode $06 count slots.
- **Four-bit mask at FFFF3579/FFFF357A:** its observed writer/consumer chain belongs to an oxygen-sensor monitor state path, not a proven cylinder assignment.
- **ATU-II timer service:** sub_5F5A8 is the Timer/compare service routine. Its timer operation is not itself the per-cylinder phase attribution algorithm.
- **Renault SH7058RFCC donor phase-capture A2L:** the TK_X91_EUR_VC donor's vCMTMP_R#1–#4 symbols around FFFF11E9–FFFF11EC describe crank-angle-counter snapshots preserved at phase input for first-cylinder distinction. These are not EL19A addresses and are functional vocabulary only, not a transferable target layout.
- **Four-item slice/copy loops:** a four-element loop or four-word copy is not a cylinder map unless its selector, event source and indexed destinations are joined to cylinder semantics.

## 4. Confidence and unresolved boundary

| Claim | Disposition |
|---|---|
| A2–A5 Mode $06 result fields identify cylinders 1–4; TID 0C is current-cycle and TID 0B is ten-cycle EWMA | High confidence; supported in the separate Mode $06 result-source map |
| sub_7A4D8 performs selector-indexed UWORD updates in several FFFF2D2C-relative series | Target-side indexed-update path identified |
| sub_7B5B8 consumes interval state and distinguishes selector values 1, 3, 4 and 2 | Target-side consumer structure identified |
| FFFF3382 is definitively the current cylinder number | Not established; the new trace resolves an internal event-slot composition, but physical first-cylinder synchronization and slot-to-cylinder mapping remain open |
| ROM 0x13C0F is part of the FFFF3382 writer path | Confirmed; query is `FFFF85C4[0]`; at least three source writers are identified (`0x13C1E`, `0x13C14`, `0x13C23`) with distinct compositions; live precedence remains unresolved |
| Intermediate arrays map one-to-one to A2–A5 current-cycle Mode $06 counters | Not established |
| Current-cycle counters are reset/renewed at a specific engine-cycle boundary | Not established |
| Current-cycle values are folded into the ten-cycle EWMA by a specific target update | Not established |
| Any selector-indexed series directly supplies FFFFB464–FFFFB474 | No direct dataflow edge established |

## 5. Next bounded investigation

WO90377 continues the exact unresolved path:

1. Resolve live IMI1E/ICI0A ordering and last-writer precedence for `FFFF1146` / `FFFF85C4[0]`, and complete the alternate writer/initializer/copy census for `FFFF3382`.
2. Trace the complete selector provenance from the captured interval/cam/crank event, keeping FFFF85C4, FFFF17D0 and any separate phase/reference state distinct until a real dataflow edge joins them.
3. For each series at FFFF2CEE, FFFF2CF8, FFFF2CD0, FFFF2CDA and FFFF2CE4, identify increment predicates, reset/clear sites, readers and cycle cadence. Do not assign event-class names from array shape alone.
4. Trace FFFF2D64/FFFF2D68/FFFF2D6C consumers and determine whether these are intermediates, thresholds, diagnostic values or another state class.
5. Trace the producer of each Mode $06 current-cycle slot FFFFB464/466/468/46A and the ten-cycle EWMA slot FFFFB46E/470/472/474. Include descriptor-indirected pointer paths, shared-memory initialization/copies and indirect stores; do not rely only on literal direct XREFs.
6. Prove the current-to-EWMA formula and the counter renewal boundary from target code before assigning cycle timing or mathematical weights.

**Stop condition:** if an effective address, selector input or copy/pointer source cannot be proven across the available control-flow boundary, record the exact unresolved edge and stop that branch. Do not infer cylinder semantics from the 1,3,4,2 sequence alone.

## Change and release boundary

- Evidence/reporting only.
- No XML, XDF, calibration, ROM, LST, A2L, workbook, script or scanner changes.
- No promotion of intermediate RAM state into calibration definitions.
- Findings disposition: RECORD_ONLY pending completion of the Mode $06 writer/EWMA bridge.


## 6. 2026-12-25 follow-up — interrupt eligibility and physical ignition crosswalk

The 2008 MR18DE reference gives firing order 1–3–4–2 and coil ECM terminals C1=17/red, C2=18/light green, C3=22/sky blue, C4=21/green. Coil-side terminal 1 is ignition trigger, terminal 2 ground and terminal 3 ignition power. The firing-output sequence is therefore ECM 17→22→21→18. See the companion EL19A phase-reference/physical ignition-output crosswalk.

The target selector consumer branch sequence 1→3→4→2 matches the MR18DE firing order, but this remains an external correlation, not a proven mapping of `FFFF3382` slot values to physical cylinders. The 2027-01-02 counter/class composition resolves internal slots 2,4,1,3 for renewal-counter values 1–4. It does not close live ISR ordering, the physical phase-to-cylinder-1 anchor, alternate selector writers, or the bridge into A2–A5 Mode $06 result producers.

The TIER1A.bit4 audit identifies FFFFF462.bit4 as IME1E. Reset clears the relevant TIER1A state; resolved paths set/clear bit 0 (IME1A) and set bit 2 (IME1C), but no resolved path sets bit 4. The apparent sub_5CF44 OR #0x10 is I/O-port configuration, not TIER1A. IMI1AE handler/vector presence therefore does not prove runtime activation; the handler is present, activation unproven and likely inactive in this firmware build.

RAM label correction: FFFF1133 is incremented at 0x25F24–0x25F3E, so use [P] PHASE_EVENT_COUNTER rather than “current capture sample”. The four history bytes FFFF1113–FFFF1116 are best labelled [P] PHASE_INPUT_CRANK_COUNTER_SNAPSHOT_0..3. The A2L clue is Renault TK_X91_EUR_VC SH7058RFCC, not M4R; vCMTMP_R#1–#4 is a functional analogy only.

Conditional Mode $06 crosswalk (if the selector hypothesis is correct): 1/C1→A2 FFFFB464/FFFFB46E; 2/C2→A3 FFFFB466/FFFFB470; 3/C3→A4 FFFFB468/FFFFB472; 4/C4→A5 FFFFB46A/FFFFB474. No producer dataflow bridge is asserted. P0300–P0304 remain separate DTC slots.

## 2026-12-26 follow-up — startup baseline and corrected selector chain

See [WO90377 phase-sync, selector lookup, and Mode $06 producer bridge](EL19A_WO90377_PHASE_SYNC_SELECTOR_MODE06_FOLLOWUP_2026-12-26.md).

- Path-B startup through `sub_24EA8` zero-fills `FFFF85C4=0`, `FFFF866D=0`, `FFFF866F=0`, `FFFF8684=0`, `FFFF1101=0`, `FFFF1132=0`, and `FFFF1146=0`. The first ATU02 branch increments `FFFF1132` to 1; the first ATU12 branch arms bit6 and increments `FFFF1101` to 1. Neither sets `FFFF8684.bit7`. This is the software startup baseline, not a physical cylinder-1 synchronization point.
- Corrected target table bytes `ROM[0x13C0F..0x13C13] = 00 04 03 02 01`. The former `00 00 00 3D` claim is withdrawn as a base64 offset-decoding error.
- The normal `FFFF3382` selector consumer reads `U8[FFFF85C4[0]]` at `0x262D6`, maps it through `0x13C0F` at `0x262DE`, and stores the slot at `0x262E4`. At least three class writers are identified: IMI1E `0x27562` (`FFFF1101` through `0x13C1E`), ICI0A F2 mirror `0x268CA` (through `0x13C23`), and ICI0A Path-A remap `0x26D00` (through `0x13C14`). Source values 1–4 therefore produce source-specific internal slot permutations: IMI1E 2,4,1,3; ICI0A Path A 3,1,4,2; ICI0A mirror 4,3,2,1. The IMI1E counter's 5+ sentinel route is `0x4E`; do not generalize it to the F2 sources. The complete alternate `FFFF3382` writer census, live ISR chronology and physical slot-to-cylinder mapping remain open.
- A2–A5 endpoint addresses remain descriptor-identified. The corrected fixed-EA xref has zero resolved rows at all eight exact endpoint addresses. The formatter/descriptor parser is not the result producer, and no edge to the intermediate selector arrays or current-to-EWMA writer has been proven.



## 2027-01-02 selector source and physical-identity correction

The incoming selector query is no longer unknown in the normal static path: it is `FFFF85C4[0]`, produced by the IMI1E renewal-counter lookup (`FFFF1101` → ROM `0x13C1E`) and also refreshed by the ICI0A F2 mirror through ROM `0x13C23`. The ICI0A selector maps that class through `0x13C0F` into `FFFF3382`. For counter 1–4, the composed internal slots are 2,4,1,3. The earlier physical-cylinder interpretation is downgraded: the matching 1–3–4–2 consumer branch order is not enough to establish the first-cylinder anchor or assign the internal slots to actual cylinders. See `EL19A_GR1E_PHASE_CLASS_TO_FFFF3382_EVENT_SELECTOR_TRACE_V1_2027-01-02.md`.


## 2027-01-02 internal-slot interpretation correction

The old MEDIUM-confidence physical-cylinder interpretation based on branch-order coincidence is withdrawn as a promoted claim. The newly resolved counter-to-class-to-selector composition defines internal event slots only. No slot is assigned to cylinder 1–4 until a target phase event is tied to physical crank/cam synchronization. See `EL19A_GR1E_PHASE_CLASS_TO_FFFF3382_EVENT_SELECTOR_TRACE_V1_2027-01-02.md`.


## 2027-01-02 selector query and slot-domain supersession

The prior `incoming R0 source and valid domain remain open` wording is superseded for the normal static path: query at `0x262DA` is `U8[FFFF85C4[0]]`. That byte has three identified source paths: IMI1E `FFFF1101` → `0x13C1E`; ICI0A F2 mirror → `0x13C23`; and ICI0A Path-A F2 remap → `0x13C14`. The resulting source values 1–4 compose to slots 2,4,1,3; 3,1,4,2; and 4,3,2,1 respectively through `0x13C0F`. For the IMI1E branch only, counter 0 maps to null and 5+ takes the `0x4E` sentinel path. The remaining open questions concern dynamic ISR ordering, alternate `FFFF3382` writers and physical cylinder synchronization. The 1→3→4→2 branch-order correlation is not promoted to a slot-to-cylinder assignment.


## 2027-01-02 three-writer and same-handler ordering correction

The selector path is pipelined through shared state. The ICI0A consumer reads `FFFF85C4[0]` and writes `FFFF3382` at PCs `0x262D6–0x262E4`. The ICI0A F2-mirror class write at `0x268CA` and Path-A remap at `0x26D00` occur later in the same handler's code flow; no backward branch to `0x262D0` was found. Those ICI0A writes therefore prepare class state for a subsequent selector pass, not the earlier selector read in that same invocation. The IMI1E class write at `0x27562` is in a separate ISR and may populate the shared class before a subsequent ICI0A selector pass, depending on live interrupt chronology. All three mappings are now recorded in [the GR1E phase-class to FFFF3382 trace](EL19A_GR1E_PHASE_CLASS_TO_FFFF3382_EVENT_SELECTOR_TRACE_V1_2027-01-02.md).

The old physical-cylinder proposal based on the downstream branch order matching the MR18DE 1–3–4–2 firing sequence remains a correlation only. No internal slot is assigned to a physical cylinder until the first-cylinder phase anchor is proven.
