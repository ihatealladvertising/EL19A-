# EL19A WO90278 — Path-B selector-domain closure (V20)

**Status:** FINAL ADDITIVE RECORD_ONLY RECONCILIATION. WO90278 is closed as **BOUNDED COMPLETE**; residual semantic and dynamic-alias questions are explicitly retained below.  
**Target:** VERSA f501.bin · SH705822N · FID 8CMCKRN5  
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**ROM Git blob:** 3c0b1a261a13801ecd703ba05f8f4e88d8bb4267  
**Pinned LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Corrected xref:** WO65803_ram_byte_bit_xref_corrected.tsv · 22,308 rows · blob 2e7771338842e6700874ca00bfafea5fe8f1ceee  
**Execution:** RECORD_ONLY. ROM, LST, and corrected xref read-only. No calibration, XML, workbook, Findings, or tool source changed.

## 1. Completion result

V19 resolves the previously missing Path-B initialization state. This V20 reconciliation combines that state with the already established ATU02/ATU12 branch equations and all three FFFF1146 writer classes.

**The exact chronological first writer to FFFF1146 is not uniquely determined by static evidence. It is no longer a blocker to the bounded selector-domain result.** The reset value is known, and every observed writer either independently emits 0–4 or feeds back a value already established in that domain. The shared latch cannot expose the status-0B consumer before the relevant bounded-seed paths have made the F2 state safe.

The resulting evidence-bounded conclusion is:

- Path-B post-initialization FFFF1146 = 0.
- The three observed FFFF1146 writers at 0x26A9E, 0x26C9E, and 0x27560 preserve or produce values 0–4.
- The three exact FFFF85C4 writers at 0x268CA, 0x26D00, and 0x27562 therefore produce values 0–4 on their reviewed paths.
- The known sub_434C4 DAD6 caller bypasses selector zero. Its reviewed runtime producer family therefore selects rows 1–4; zero exits through the separate sub_435EC path.
- This is a bounded conclusion for the reviewed static writer/caller set, not a universal exclusion of every possible computed pointer or external runtime write.

## 2. Path-B startup values controlling the proof

V19 proves that sub_24EA8 is called from INT_TRAPA62 at 0x25066 and executes two non-empty zero-fill loops before the outer handler lowers SR IMASK:

- [FFFF8478, FFFF9840)
- [FFFF1000, FFFF2118)

The following relevant bytes are therefore zero after those loops:

| Address | Initial value | Role |
|---|---:|---|
| FFFF866D | 00 | ATU02 phase bit 7 |
| FFFF866F | 00 | ATU12 phase bit 6 |
| FFFF8682 | 00 | ATU02 status-7 seed/phase gate |
| FFFF8684 | 00 | shared latch; bit 7 clear |
| FFFF8694 | 00 | feedback-path mode bit 4 clear |
| FFFF1101 | 00 | ATU12 count/selector input |
| FFFF1132 | 00 | ATU02 phase/status byte |
| FFFF1144 | 00 | ATU02 F0 staging byte |
| FFFF1146 | 00 | F2 staging byte |
| FFFF85C4 | 00 | selector byte |

The distinct descriptor copy from ROM 0x16CD0 to [FFFFB61C, FFFFBA64) remains as recorded in V18; it supplies FFFFB62A=0 before the later ATU31 priority setup and interrupt-mask lowering.

These are explicit Path-B startup writes, not assumptions about power-on RAM, retained RAM, or loader contents.

## 3. Shared-latch provenance and first phase transitions

The corrected exact-byte xref and V19 establish two direct writers of FFFF8684.bit7:

- ATU02 at 0x25EAE, in the phase-reset branch selected when FFFF866D.bit7 is set.
- ATU12 at 0x27226, in the phase branch selected when FFFF866F.bit6 is already set.

Neither first handler branch sets the latch:

- First ATU02 invocation sees FFFF866D.bit7 clear, takes the TST/BT/S increment path, and changes FFFF1132 from 0 to 1 at 0x25EEE. It does not execute 0x25EAE.
- First ATU12 invocation sees FFFF866F.bit6 clear, takes loc_276AC, sets bit 6, and writes FFFF1101=0 then 1. It does not execute 0x27226 or 0x27560.

The ATU02 phase bit is re-armed only under the later threshold/state predicates involving FFFF1132 and ROM threshold bytes 0x8E41/0x8E42 (0x0A/0x0E). The status-7 dispatch occurs at status value 7, before that threshold-driven phase-reset route can set the latch through 0x25EAE. At the initial status-7 opportunity, FFFF8684.bit7 and FFFF8682.bit7 are still clear.

This gives two ways the latch can later become set, without proving which interrupt arrives first:

1. **ATU02 route:** the status-7 path can execute its bounded F2 seed/update while the latch is clear; later, the threshold-driven ATU02 phase-reset branch can set FFFF8684.bit7 at 0x25EAE.
2. **ATU12 route:** after its first bit-6-clear arm event, a later bit-6-set ATU12 invocation can set FFFF8684.bit7 at 0x27226 and proceeds to the FFFF1101-to-F2 mapping/store at 0x27546–0x27560. The value is stored even when the >=5 case selects the zero-valued delay-slot result.

The status-0B consumer at 0x268BC is gated by FFFF8684.bit7. While the latch is clear it exits before reading FFFF1146. Thus the initial zero F2 byte is not used by that consumer before the latch protocol has advanced.

## 4. Reconciliation of all three FFFF1146 writers

### 4.1 ATU02 feedback writer — 0x26A9E

This writer is not an independent range clamp. Its bit-4-clear branch maps the previous FFFF1146 value through 0x13C1E; its alternative uses F0/F1 state after the applicable normalization path. V20 resolves the former first-use caveat because V19 establishes FFFF1146=0 and FFFF1144=0 at Path-B startup. The map's index-zero result is within 0–4. Subsequent feedback preserves an already valid F2 value. The F0 alternative is reached only after its normalization path, while the branch that bypasses that normalization does not reach the F0 read.

Therefore 0x26A9E can be an early writer under its branch conditions, but it does not introduce an out-of-domain value from the established Path-B state.

### 4.2 ATU02 bounded writer — 0x26C9E

The state switch selects only 0, 1, 2, 3, or 4. The helper's candidate index is clamped to 0–4 and its returned value comes from the corresponding five-entry prefix. The selected byte written at 0x26C9E is therefore in 0–4. The subsequent F2-to-C4 mapping at 0x26D00 also uses the five-entry prefix and remains in 0–4.

### 4.3 ATU12 bounded writer — 0x27560

The handler compares FFFF1101 with five. Values 0–4 index the first five bytes of ROM 0x13C1E; values >=5 select the zero-valued delay-slot result. The store at 0x27560 therefore always writes 0–4. The paired selector store at 0x27562 receives the same bounded result.

### 4.4 First-writer disposition

Static evidence does not determine whether the first nonzero-time FFFF1146 store is 0x26A9E, 0x26C9E, or 0x27560. ATU12 has priority 10 and can preempt ATU02 at priority 8 after the relevant setup, but priority alone does not establish the peripheral-event phase/cadence. The first ATU12 event is only an arm event; its later bit-6-set event is the bounded writer. ATU02's status-7 and threshold/reset phases provide a separate route.

**Do not claim an exact first-writer PC or a specific ATU02-versus-ATU12 event order.** The exact order is unnecessary for the bounded result: the initial F2 value is zero, 0x26A9E is safe from that initialized value, and the other two writers independently clamp their outputs to 0–4. The latch gate prevents the unbounded status-0B table read while the latch is clear.

## 5. Selector writer and DAD6 consumer closure

The reviewed exact-base FFFF85C4 stores are:

| PC | Writer | Bounded source |
|---|---|---|
| 0x268CA | ATU02 status-0B map | F2 in 0–4 through ROM 0x13C23 |
| 0x26D00 | ATU02 status-7 map | F2 in 0–4 through ROM 0x13C14/0x13C19 |
| 0x27562 | ATU12 map | FFFF1101 clamp and ROM 0x13C1E |

The three maps' relevant prefixes map values within 0–4. The V19 zero-fill establishes the starting selector as zero. The known caller of sub_434C4 tests FFFF85C4 and exits before the DAD6 read when it is zero; selector zero instead uses sub_435EC and its separate source. For nonzero values in the reviewed producer domain, the DAD6 reader addresses selectors 1–4.

The row formula remains:

`row_ptr = 0x0DAB6 + 0x20 × U8[FFFF85C4]`

The byte selector makes 256 row addresses mathematically addressable, and V9's full 256-slot occupancy scan found structured/mixed content at high selector slots as well as all-FF and all-zero slots. This establishes the 256-slot addressable ROM bank, not that all 256 rows are valid runtime calibration choices. The reviewed runtime producer family is bounded to 0–4; the known DAD6 caller uses 1–4.

Selector-zero row 0x0DAB6 remains **HOLD_STRUCTURAL_CONFLICT_BANK0** for standalone object promotion. Its role in the zero-selector bypass is not reclassified as a DAD6 row read.

## 6. Completion matrix

| WO90278 requirement | Final disposition |
|---|---|
| DMAC2 hardware transfer source/destination | Resolved at configuration boundary: SAR2=FFFFF840; DAR2=FFFF885C + 0x80×U8[FFFF1A6C]; DMATCR2=0x80; A/D2 request and transfer mode documented. |
| Buffer/output/state access inventory | Corrected-EA and listing-side opcode-validated bounded inventory published; computed/indexed accesses and hardware writes distinguished from fixed-EA xref rows. |
| FFFF1990 transform/ranking equations | Selector-zero/state-zero/state-nonzero branches, indexed +0x248 writer, eight candidate differences, signed top-three aggregation, and downstream result/flag effects documented. |
| Path-B first-use initialization | Descriptor-driven zero-fill spans and FFFFB61C descriptor copy reconciled; relevant selector, phase, latch, count, F2 and F0 bytes initialized. |
| FFFF8684.bit7 / FFFF1146 provenance | Both latch writers and all three F2 writer classes reconciled; exact chronological first writer remains unresolved but no longer blocks the bounded domain. |
| DAD6 bank | 256-slot addressable extent and occupancy scan established; runtime producer domain 0–4 for reviewed paths; known reader uses rows 1–4; selector-zero route bypasses reader. |
| Separate 0x42838 / loc_42994 paths | Preserved as distinct entry paths; no conflation. |
| Physical semantics | Deliberately unassigned; not required for this static structural work order. |

## 7. Explicit residual boundaries

WO90278 is closed as **BOUNDED COMPLETE**, not as a claim that all runtime behavior or physical semantics are known.

Retained limitations:

1. The exact first chronological FFFF1146 writer and ATU02/ATU12 event cadence are not proven from static ROM evidence.
2. The direct corrected-xref and reviewed listing inventories do not mathematically exclude every arbitrary computed-pointer, external loader, or runtime alias write to FFFF85C4 / FFFF1990 structures.
3. The 256-slot bank is an addressable ROM structure; the semantic validity of every slot is not asserted.
4. No sensor identity, actuator role, RPM/load/temperature meaning, engineering units, cylinder assignment, or calibration semantics are promoted.
5. 0x0DAB6 remains on HOLD_STRUCTURAL_CONFLICT_BANK0 for standalone object promotion.
6. The 0x42838 buffer-conversion entry remains separate from loc_42994's paired 0x9C2E/0x9DAE path. WO90271 / FFFF3348 remains separate and untouched.

These are explicit boundaries, not unfinished required steps. Any later runtime capture, computed-alias census, or physical-semantic project should be a new bounded work order rather than reopening this completed static trace.

## 8. Reproduction and controlling evidence

- V19: `EL19A_WO90278_PATH_B_MULTI_SPAN_ZERO_FILL_AND_FIRST_ATU_PHASE_V19.md/.tsv`
- V18: `EL19A_WO90278_FFFFB62A_DESCRIPTOR_COPY_FIRST_USE_CORRECTION_V18.md`
- V17: `EL19A_WO90278_ATU02_STATUS0B_PHASE_AND_SHARED_LATCH_PROVENANCE_V17.md`
- V2: `EL19A_WO90278_SELECTOR_WRITER_AND_DAD6_BANK_RECONCILIATION_V2.md`
- V9: `EL19A_WO90278_EXTENDED_SELECTOR_MAP_AND_DAD6_256_SLOT_BANK_V9.md`
- V1: `EL19A_WO90278_DMAC2_AD2_CAPTURE_HARDWARE_TRACE_V1.md`
- V1: `EL19A_WO90278_CORRECTED_EA_INVENTORY_V1.md/.tsv`
- `CONTROL/WO90278.md` and `CONTROL/INTEGRATION_STATUS.md`

*Final bounded closure record for WO90278. No protected ROM/calibration payload changed.*
