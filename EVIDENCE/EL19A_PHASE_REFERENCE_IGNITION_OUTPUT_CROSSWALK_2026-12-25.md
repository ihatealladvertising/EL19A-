# EL19A phase-reference and physical ignition-output crosswalk — 2026-12-25

**Disposition:** ADDITIVE / RECORD_ONLY. This note records the external MR18DE physical firing/output reference and its best-fit relationship to the target's phase-derived selector. It does not close the selector's producer provenance or Mode $06 result-writer bridge.

**Target:** Nissan VERSA f501.bin, 1 MiB, FID 8CMCKRN5, SH7058 / SH705822N, big-endian.
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f64fd6a.
**Annotated listing SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## 1. Physical MR18DE firing and coil-output reference

The 2008 Versa MR18DE factory information gives firing order **1–3–4–2**. The ignition outputs and coil harness assignments are:

| Physical cylinder | ECM ignition output | Wire colour |
|---|---:|---|
| 1 | 17 | Red |
| 2 | 18 | Light green |
| 3 | 22 | Sky blue |
| 4 | 21 | Green |

The corresponding firing-output sequence is **ECM 17 → 22 → 21 → 18**. At each coil connector, terminal 1 is the ECM ignition trigger, terminal 2 is ground, and terminal 3 is ignition power.

Sources: [NICOclub — 2008 Versa EC factory service information](https://www.nicoclub.com/service-manual?fsm=Versa%2F2008%2Fec.pdf); [2008 Versa owner-manual specifications](https://owners.nissanusa.com/content/techpub/ManualsAndGuides/VersaHatchback/2008/2008-VersaHatchback-owner-manual.pdf#page=275).

## 2. Target phase/cylinder selector cross-reference

The target trace identifies a candidate byte selector at FFFF3382, selector-indexed UWORD series under GBR=FFFF2D2C, and downstream consumer branches for selector values 1, 3, 4 and 2. Those branches consume interval-related state associated with FFFF17D0 and write derived intermediate values at FFFF2D64, FFFF2D68 and FFFF2D6C.

The downstream branch sequence **1 → 3 → 4 → 2** exactly matches the physical MR18DE firing order. A prior best-fit physical-cylinder interpretation was explored, but is now **superseded as a promoted claim** by the 2027-01-02 GR1E counter/class/slot trace. The table below records only the conditional correlation hypothesis:

| Selector value | Best-fit physical cylinder | Firing position | ECM output |
|---:|---:|---:|---:|
| 1 | Cylinder 1 | 1st | 17 |
| 3 | Cylinder 3 | 2nd | 22 |
| 4 | Cylinder 4 | 3rd | 21 |
| 2 | Cylinder 2 | 4th | 18 |

**Disposition: CORRELATION ONLY / NOT PROMOTED.** The branch-order match is meaningful, but the newly composed selector outputs are internal event slots 2,4,1,3 for renewal-counter values 1–4. No slot-to-cylinder assignment is established without the physical cylinder-1 sync anchor.

## 3. Conditional Mode $06 diagnostic crosswalk

The separately established A2–A5 Mode $06 endpoint map is:

| Provisional selector/cylinder | Mode $06 group | TID 0C current-cycle count | TID 0B ten-cycle EWMA |
|---:|---|---|---|
| 1 / cylinder 1 | A2 | FFFFB464 | FFFFB46E |
| 2 / cylinder 2 | A3 | FFFFB466 | FFFFB470 |
| 3 / cylinder 3 | A4 | FFFFB468 | FFFFB472 |
| 4 / cylinder 4 | A5 | FFFFB46A | FFFFB474 |

These are diagnostic result fields, not calibration values. This is a cross-reference hypothesis only: no target-side dataflow from FFFF3382 or the selector-indexed intermediate series to these eight Mode $06 result locations has been proven.

## 4. Target phase-history labels

Both INT_ATU02_ICI0A and INT_ATU12_IMI1AE establish GBR=FFFF1054. Current working labels:

| Target object | Working label | Qualification |
|---|---|---|
| Vector 0x20194 | INT_ATU12_IMI1AE_VECTOR_ENTRY | Vector entry; separate TIER1A=0x0010 setup now establishes IME1E enable |
| Handler 0x26F46 | [P] ISR_ATU12_IMI1AE_CAPTURE_INTERVAL_SERVICE | Target setup enables IME1E; handler reads GR1E and performs timer-interval processing; no live event observed |
| INT_ATU02_ICI0A | [P] ISR_ATU02_ICI0A_REFERENCE_PULSE_INTERVAL_SERVICE | Channel-0 capture/interval path; best functional match is POS/crank, terminal 61 net unproven |
| FFFF1113 | [P] PHASE_HISTORY_ANALOGY_0 | Donor-derived label only; this target cross-check does not establish it as a GR1E capture output |
| FFFF1114 | [P] PHASE_HISTORY_ANALOGY_1 | Donor-derived label only; not established as a target capture sample |
| FFFF1115 | [P] PHASE_HISTORY_ANALOGY_2 | Donor-derived label only; not established as a target capture sample |
| FFFF1116 | [P] PHASE_HISTORY_ANALOGY_3 | Donor-derived label only; not established as a target capture sample |
| FFFF1132 | [P] PHASE_EVENT_SEQUENCE_COUNTER | Incremented byte; unit/rollover role unresolved |
| FFFF1133 | [P] PHASE_EVENT_COUNTER | Explicitly incremented; not established as a timer sample |
| FFFF1101 | [P] PHASE_REFERENCE_RENEWAL_COUNTER | Incremented in IMI1AE before gated history shift |
| FFFF8682.bit7 | [P] PHASE_CLASSIFICATION_HISTORY_LATCH | Gates phase history/classification behavior |
| FFFF8687.bit7 | [P] PHASE_CAPTURE_SERVICE_REARM_STATE | Exact busy/re-arm semantics unresolved |
| FFFF85C4 | [P] PHASE_CLASSIFICATION_CODE | At least three writers: IMI1E `0x27562` from `FFFF1101` via `0x13C1E`; ICI0A early F2 mirror `0x268CA` via `0x13C23`; ICI0A Path-A F2 remap `0x26D00` via `0x13C14`. The ICI0A selector path maps the current class through `0x13C0F` to `FFFF3382` under admission gates |
| FFFF3382 | [P] PHASE_DERIVED_EVENT_SLOT_SELECTOR | Internal event-slot values; source-specific class paths yield different permutations (IMI1E: 2,4,1,3; ICI0A Path A: 3,1,4,2; ICI0A early mirror: 4,3,2,1 for source values 1–4); physical cylinder mapping and cylinder-1 sync anchor remain unproven |
| FFFFF462.bit4 | TIER1A_IME1E | Target setup writes TIER1A=0x0010 at PC 0x24422; IMI1E request is enabled when IMF1E is set |

### FFFF1133 naming correction

Target code at 0x25F24–0x25F3E explicitly increments FFFF1133. The earlier chat label “current crank-phase capture sample” was too strong. Use [P] PHASE_EVENT_COUNTER until its unit and exact event semantics are established.

### TIER1A.bit4 / IME1E qualification

The hardware register TIER1A at FFFFF462 has IME1E at bit 4. Although the earlier reset/setup helper sub_2898 clears the timer interrupt enables, the later configured path sub_243AE writes 0x0010 to TIER1A at PC 0x24422, setting IME1E. This is reached via sub_246EC ← sub_24D98 (call at 0x24D9A); sub_24D98 is called at 0x2508A. The same sub_243AE writes TIOR1C=0x06 at PC 0x24400, selecting falling-edge capture into GR1E. Therefore IMI1E is enabled in the established configured path, although no live interrupt was observed.

The configured path is then serviced by INT_ATU12_IMI1AE, which reads GR1E at PCs 0x26FC4, 0x27034, 0x270D0 and 0x27112 and uses those values in timer-interval arithmetic. Thus the target configures and consumes channel-1E capture data; no live interrupt or physical terminal-65 net has been observed. See EVIDENCE/EL19A_MR18DE_PHASE_RECEIVE_PATH_CROSSCHECK_V1_2027-01-02.md.

### Donor A2L analogy

The four-byte vCMTMP_R#1–#4 family belongs to the Renault TK_X91_EUR_VC SH7058RFCC A2L, not an M4R A2L and not the Versa application. Its descriptions refer to crank-angle-counter snapshots preserved at phase input for first-cylinder distinction. This is a strong functional naming analogy for FFFF1113–FFFF1116, but donor addresses around FFFF11E9–FFFF11EC and donor implementation details must not be transferred.

## 5. Unresolved synchronization and producer boundary

1. Resolve live IMI1E/ICI0A event ordering and shared-state writer precedence for `FFFF1146` / `FFFF85C4[0]`; the static counter/class/slot composition is now established.
2. Complete the alternate writer/initializer/copy census for FFFF3382; one resolved local store is at `0x262E4`.
3. Identify the phase/cam/crank event that anchors the first selector event to physical cylinder 1; the Path-B zero-fill baseline does not supply this physical reference.
4. Keep `FFFF1113–FFFF1116` donor-derived history labels provisional; they are not established GR1E samples.
5. Trace the producer bridge from FFFF3382 / selector-indexed arrays to A2–A5 Mode $06 current-cycle and EWMA fields.

## 6. Change boundary

- Evidence and work-order documentation only.
- No ROM bytes, annotated listing, A2L, XDF, RomRaider XML, tuning values, workbook, scanner or tool code changed.
- No live-vehicle or ECU interaction.
- No formal FND/REC; disposition RECORD_ONLY.
- Follow-on work remains CONTROL/WO90377.md (IN_PROGRESS).

## 2026-12-26 follow-up — phase baseline and lookup-to-selector correction

The selected Path-B startup sequence zero-fills `FFFF85C4`, `FFFF866D`, `FFFF866F`, `FFFF8684`, `FFFF1101`, `FFFF1132`, and `FFFF1146`. The first ATU02 event advances `FFFF1132` to 1; the first ATU12 event arms bit6 and advances `FFFF1101` to 1. Neither first branch sets `FFFF8684.bit7`. This defines startup RAM state but not a physical cylinder-1 sync event.

The selector query is now resolved for the normal static path as `U8[FFFF85C4[0]]`; the GR1E/IMI1E handler can produce that class through `FFFF1101` and ROM `0x13C1E`, and ICI0A maps the class through ROM `0x13C0F` into `FFFF3382` under its admission gates. The corrected `0x13C0F–0x13C13` bytes are `00 04 03 02 01`; the counter-to-class bytes at `0x13C1E–0x13C22` are `00 03 01 04 02`. The prior `00 00 00 3D` statement is withdrawn because the original decoder did not remove base64 line breaks. Alternate writers and runtime precedence remain open.

The corrected fixed-EA xref has zero resolved access rows for the eight A2–A5 Mode $06 endpoints. This is only a bounded negative. `sub_BAE82/sub_BADE4/sub_BACF2` describe and report descriptor-selected values but do not establish the calculation writers. The per-cylinder Mode $06 producer and current-to-EWMA bridge remain unproven. See [the 2026-12-26 WO90377 follow-up](EL19A_WO90377_PHASE_SYNC_SELECTOR_MODE06_FOLLOWUP_2026-12-26.md).



## 2027-01-02 correction — IMI1E is configured and serviced

The earlier §4 statement that no target setter enables TIER1A.bit4 and that IMI1E is likely inactive is withdrawn. The target F501 disassembly establishes PD4/TIO1E muxing, falling-edge capture into GR1E, TIER1A=0x0010 (IME1E), and direct GR1E reads in the IMI1E handler. The companion report `EL19A_MR18DE_PHASE_RECEIVE_PATH_CROSSCHECK_V1_2027-01-02.md` records the instruction-level chain and the remaining terminal-65-to-PCB-net caveat. The `FFFF1113–FFFF1116` entries remain donor-derived analogies and are not promoted to measured target capture samples.


## 2027-01-02 channel-role refinement

The channel-0 ICI0A handler is retained as a reference-pulse/interval service and is a POS/crank candidate, not independently identified as the PHASE input. The distinct channel-1E PD4/TIO1E/GR1E path is the firmware-side PHASE candidate; physical ECM65-to-PD4 remains open.


## 2027-01-02 GR1E/classifier/selector crosswalk correction

The static channel-1E path now connects into the selector through `FFFF1101` → ROM `0x13C1E` → paired stores to `FFFF1146` and `FFFF85C4[0]` at `0x27560–0x27562`. The ICI0A selector consumer maps `FFFF85C4[0]` through ROM `0x13C0F` to `FFFF3382` at `0x262D6–0x262E4` when its gates pass. For counter values 1–4, class values are 3,1,4,2 and internal slots are 2,4,1,3. This is not yet a physical-cylinder mapping. See `EL19A_GR1E_PHASE_CLASS_TO_FFFF3382_EVENT_SELECTOR_TRACE_V1_2027-01-02.md`; live chronology, writer precedence and first-cylinder anchor remain open.


## 2027-01-02 query-source and slot-identity correction

The normal selector query at `0x262DA` is `FFFF85C4[0]`. The GR1E/IMI1E handler can produce it through `FFFF1101` → ROM `0x13C1E`; the ICI0A path can mirror F2 via `0x13C23`; the selector path maps it through `0x13C0F` into `FFFF3382`. Valid counter values 1–4 compose to internal slots 2,4,1,3. This replaces the earlier “query source/domain unresolved” wording. Physical slot-to-cylinder mapping remains unproven; the previous MEDIUM interpretation of FFFF3382 values 1–4 as cylinders 1–4 is withdrawn as a promoted claim until first-cylinder synchronization is anchored. See `EL19A_GR1E_PHASE_CLASS_TO_FFFF3382_EVENT_SELECTOR_TRACE_V1_2027-01-02.md`.


The conditional crosswalk above must not be used as the active `FFFF3382` definition. The 2027-01-02 GR1E-to-selector report supersedes it for internal source composition and expressly leaves physical cylinder identity open.


## 2027-01-02 three-writer class-source correction

The former two-source description is superseded. The ICI0A Path-A writer at `0x26D00` maps F2 through ROM `0x13C14` (bytes `00 02 04 01 03`) into `FFFF85C4[0]`. The earlier ICI0A writer at `0x268CA` maps F2 through `0x13C23` (identity for 0–4), while IMI1E writes through `0x13C1E`. These paths compose to different internal slot permutations through `0x13C0F`; no unique last-writer slot-to-cylinder mapping is established.
