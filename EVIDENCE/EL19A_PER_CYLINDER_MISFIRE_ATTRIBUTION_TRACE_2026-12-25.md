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

A material caveat was found while checking the selector source: raw target ROM bytes at 0x13C0F–0x13C12 are 00 00 00 3D. That four-byte sequence is not a direct, obvious mapping to selector values 1–4. The previously associated FFFF85C4 / 0x13C0F lookup path therefore remains to be reconciled against the exact store at 0x262E4 and all other FFFF3382 writers. Do not promote the lookup to a proven 1–4 cylinder map.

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

That association is not yet sufficient to assert that FFFF85C4 -> ROM[0x13C0F + index] -> FFFF3382 is one proven end-to-end dataflow edge. The observed target bytes at 0x13C0F–0x13C12 are:

00 00 00 3D

This does not directly explain live selector branches for values 1–4. The next pass must verify the exact operand width, index register, selected lookup entry, store instruction and any alternate or later writers to FFFF3382. FFFF85C4 also has multiple independent reader/writer paths in the bounded WO65062 slice, so it must not be assigned one global semantic meaning from adjacency alone.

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

The branch order 1 -> 3 -> 4 -> 2 exactly matches the MR18DE physical firing order independently identified from 2008 Versa factory documentation. This supports a MEDIUM-confidence working interpretation that selector values 1–4 mean physical cylinders 1–4. The selector's absolute phase-to-cylinder-1 synchronization anchor, complete writer set, and connection to the final Mode $06 producer are still unproven; do not treat this as a closed end-to-end mapping.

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
| FFFF3382 is definitively the current cylinder number | Provisional; all writers and exact source mapping still need reconciliation |
| ROM 0x13C0F directly maps a captured value to cylinders 1–4 | Not established; observed raw bytes do not show a direct 1–4 mapping |
| Intermediate arrays map one-to-one to A2–A5 current-cycle Mode $06 counters | Not established |
| Current-cycle counters are reset/renewed at a specific engine-cycle boundary | Not established |
| Current-cycle values are folded into the ten-cycle EWMA by a specific target update | Not established |
| Any selector-indexed series directly supplies FFFFB464–FFFFB474 | No direct dataflow edge established |

## 5. Next bounded investigation

WO90377 continues the exact unresolved path:

1. Enumerate every writer to FFFF3382, including literal stores, GBR aliases, base+index writes, byte-copy helpers and block-copy paths. Establish the runtime value domain and resolve the 0x13C0F discrepancy.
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

This exact match between the target selector consumer branch sequence 1→3→4→2 and the MR18DE firing order raises the best-fit selector interpretation to MEDIUM confidence: FFFF3382 values 1–4 likely denote physical cylinders 1–4. It does not close the phase-to-cylinder-1 synchronization anchor, selector writer census, 0x13C0F table/source discrepancy, or bridge into A2–A5 Mode $06 result producers.

The TIER1A.bit4 audit identifies FFFFF462.bit4 as IME1E. Reset clears the relevant TIER1A state; resolved paths set/clear bit 0 (IME1A) and set bit 2 (IME1C), but no resolved path sets bit 4. The apparent sub_5CF44 OR #0x10 is I/O-port configuration, not TIER1A. IMI1AE handler/vector presence therefore does not prove runtime activation; the handler is present, activation unproven and likely inactive in this firmware build.

RAM label correction: FFFF1133 is incremented at 0x25F24–0x25F3E, so use [P] PHASE_EVENT_COUNTER rather than “current capture sample”. The four history bytes FFFF1113–FFFF1116 are best labelled [P] PHASE_INPUT_CRANK_COUNTER_SNAPSHOT_0..3. The A2L clue is Renault TK_X91_EUR_VC SH7058RFCC, not M4R; vCMTMP_R#1–#4 is a functional analogy only.

Conditional Mode $06 crosswalk (if the selector hypothesis is correct): 1/C1→A2 FFFFB464/FFFFB46E; 2/C2→A3 FFFFB466/FFFFB470; 3/C3→A4 FFFFB468/FFFFB472; 4/C4→A5 FFFFB46A/FFFFB474. No producer dataflow bridge is asserted. P0300–P0304 remain separate DTC slots.
