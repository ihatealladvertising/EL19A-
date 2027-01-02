# WO90377 — phase synchronization, selector lookup, and Mode $06 producer bridge (2026-12-26)

**Disposition:** ADDITIVE / RECORD_ONLY. WO90377 remains **IN_PROGRESS**. This follow-up corrects a bad ROM-offset decode, resolves the local selector lookup-to-store chain, establishes the selected Path-B startup state for the relevant phase bytes, and records a bounded negative result for the eight Mode $06 result fields.

**Target:** Nissan VERSA `f501.bin`, 1 MiB, FID `8CMCKRN5`, SH7058 / SH705822N, big-endian.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f64fd6a`.  
**ROM Git blob:** `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267`.  
**Pinned annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.  
**Corrected RAM xref:** `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv`, blob `2e7771338842e6700874ca00bfafea5fe8f1ceee`, 22,333 rows.

## 1. Path-B startup supplies a known initial phase state

The selected Path-B startup invokes `sub_24EA8` from `INT_TRAPA62`. Its two non-empty zero-fill spans are:

- `[FFFF8478, FFFF9840)`
- `[FFFF1000, FFFF2118)`

This establishes the initial state of the following objects after the fill:

| RAM object | Post-fill value | Established role in this investigation |
|---|---:|---|
| `FFFF85C4` | `00` | Phase-derived byte read by the selector lookup path |
| `FFFF866D` | `00` | ATU02 phase branch bit 7 |
| `FFFF866F` | `00` | ATU12 arm/phase bit 6 |
| `FFFF8684` | `00` | Shared latch byte; bit 7 initially clear |
| `FFFF1101` | `00` | ATU12/phase reference renewal counter state |
| `FFFF1132` | `00` | ATU02 phase/event sequence byte |
| `FFFF1146` | `00` | F2 lookup state used by the ATU02 phase path |

The earlier “first ATU12 invocation arms `FFFF866F.bit6` and advances `FFFF1101` to 1” statement is superseded by the 2027-01-02 branch-level chronology reconciliation. The `FFFF1E64.bit0==0` ATU12 path can increment `FFFF1101` at `0x27022` but exits before the class writer; the `FFFF1E64.bit0==1` main path, when `FFFF866F.bit6` is clear, arms bit6 at `0x276AC–0x276B2`, seeds `FFFF1101` with `IVECT1` at `0x276B6`, then increments the sentinel at `0x276B8–0x276D2` before exit. A later main-path visit with bit6 already set may reach `0x27560–0x27562`. ICI0A Path A/Path B can also reset `FFFF1101` at `0x26C32` / `0x26AA2`. Neither startup path establishes a physical cylinder-1 anchor.

**Synchronization boundary:** this is a concrete firmware-initialized phase-state baseline, not a crank/cam-to-cylinder-one anchor. It does not establish interrupt arrival order, the first later event that sets the shared latch, or which selector value corresponds to the first firing after synchronization. The prior `IME1E` concern is superseded by the 2027-01-02 bounded receiver-path audit: `sub_243AE` writes `TIER1A=0x0010` (IME1E) and `TIOR1C=0x06` (falling-edge capture into GR1E), and `INT_ATU12_IMI1AE` reads GR1E and processes its timer intervals. This establishes the configured capture/ISR path, but still does not establish a live event, the physical ECM65-to-PD4 board net, or the first physical cylinder synchronization anchor.

## 2. Corrected `0x13C0F` table and the `FFFF3382` writer

### 2.1 The former byte discrepancy was a decoding error

The previous note that bytes at `0x13C0F–0x13C12` were `00 00 00 3D` is withdrawn. The ROM was fetched as base64 with line breaks; the first offset decoder did not remove whitespace before calculating byte positions. Re-decoding the pinned `f501.bin` after stripping base64 whitespace gives:

| ROM address | Byte |
|---:|---:|
| `0x13C0F` | `00` |
| `0x13C10` | `04` |
| `0x13C11` | `03` |
| `0x13C12` | `02` |
| `0x13C13` | `01` |

Thus the first five bytes at `0x13C0F` are `00 04 03 02 01`. For lookup indices 0–4, this yields 0, 4, 3, 2, 1 respectively. The earlier `00 00 00 3D` statement must not be reused.

### 2.2 Instruction-level path into the selector store

The corrected RAM xref has one statically resolved writer row for `FFFF3382`: PC `0x262E4`, `mov.b r2,@(r0,r1)`, with `R1=FFFF3370` and `R0=0x12`. Therefore the effective destination is `FFFF3370+0x12 = FFFF3382`. The xref also records the downstream reads in `sub_7A4D8`, `sub_7B22E`, and `sub_7B5B8`.

The local instruction chain preceding that write is now reconciled:

1. PC `0x262D2` loads the `FFFF85C4` base into `R3`; PC `0x262D6` reads `U8[FFFF85C4]` into `R2`.
2. PC `0x262D8` loads ROM address `0x13C0F` into `R6`.
3. PC `0x262DA` obtains a byte through indexed read `mov.b @(r0,r2),r0`. This uses the previously read `FFFF85C4` byte as part of the effective address and the incoming `R0` value as the other index component.
4. PC `0x262DE` reads `U8[0x13C0F + R0]` into `R2`.
5. PC `0x262DC` supplies `R1=FFFF3370`; PC `0x262E0` sets `R0=0x12`; PC `0x262E4` writes the table result to `FFFF3382`.

**Important distinction:** this is not a simple direct lookup `ROM[0x13C0F + U8[FFFF85C4]]`. The `FFFF85C4` value participates in a prior indexed RAM read at `0x262DA`; the byte returned by that read becomes the `0x13C0F` lookup index. The exact provenance and valid range of the incoming `R0` at `0x262DA`, and therefore the selected table index on each phase event, remain to be proven.

The earlier “lookup and writer not reconciled” statement is now superseded by this local dataflow chain. The chain identifies a target lookup feeding the resolved `FFFF3382` store, but does **not** prove that all other possible writers/initializers have been found, or that the output is already a physical-cylinder number.

### 2.3 Selector interpretation

The first five table bytes implement the reverse mapping `0→0, 1→4, 2→3, 3→2, 4→1`. That is compatible with a phase/class remapping operation, but it does not independently prove the physical-cylinder assignment. The downstream branch order `1→3→4→2` still matches the MR18DE firing order and supports the MEDIUM-confidence working interpretation that selector values 1–4 are physical cylinder numbers. The table's dynamic query and phase alignment must be resolved before raising confidence or claiming the first event is cylinder 1.

## 3. Bounded result-source check for A2–A5 Mode $06

The high-confidence descriptor mapping remains:

| Mode $06 | Cylinder | TID 0C current-cycle UWORD | TID 0B ten-cycle EWMA UWORD |
|---|---:|---:|---:|
| A2 | 1 | `FFFFB464` | `FFFFB46E` |
| A3 | 2 | `FFFFB466` | `FFFFB470` |
| A4 | 3 | `FFFFB468` | `FFFFB472` |
| A5 | 4 | `FFFFB46A` | `FFFFB474` |

All eight exact addresses have **zero rows** in the current 22,333-row corrected fixed-effective-address RAM xref. This is a bounded negative for that xref's resolved static accesses only; it is not proof that no producer exists. Computed pointers, descriptor-derived register addresses, block copies, shared structure updates, and helper-mediated stores still need tracing.

The reporting path is kept separate from the calculation producer:

- Descriptor rows at ROM `0x16750–0x16CAF` supply typed/scaled memory-source definitions.
- `sub_BAE82` walks the descriptor records; `sub_BADE4` parses a source descriptor.
- `sub_BACF2` constructs the Mode $06 response/result records at RAM base `FFFFA058`.

These routines explain how the live values are described and reported; they do not yet identify who calculates or stores the per-cylinder counts. No producer edge has been established from `FFFF3382`, the five `FFFF2D2C`-relative UWORD series, or `FFFF2D64/68/6C` into the eight result fields. No current-cycle-to-EWMA update formula or reset/cycle boundary is proven.

P0300–P0304 DTC status bytes remain a separate reporting/state path and are not substituted for A2–A5 Mode $06 counts.

## 4. Current disposition and next discriminators

| Question | Current disposition |
|---|---|
| Is there a known initial phase RAM state? | Yes: Path-B explicitly zero-fills the listed state bytes |
| Is the `0x13C0F` lookup locally connected to the `FFFF3382` writer? | Yes: the indexed ROM lookup result feeds the resolved store at `0x262E4` |
| Is the `0x13C0F` query index fully explained? | No: incoming `R0` at `0x262DA` and its valid range remain open |
| Is physical cylinder 1 synchronized to the first post-startup selector? | No |
| Are all `FFFF3382` writers globally enumerated? | No: one static resolved writer row is present; indirect/copy/alternate paths remain bounded caveats |
| Are the eight A2–A5 result endpoints mapped? | Yes, high confidence from descriptors |
| Are their target-side producers or EWMA update proven? | No |

Next work should therefore focus on (1) tracing incoming `R0` to `0x262DA` and bounding its query domain; (2) identifying the phase/cam/crank event that anchors selector output to physical cylinder 1; (3) closing alternate `FFFF3382` write/copy paths; and (4) following descriptor-derived result pointers backward to the actual current-cycle and EWMA stores.

**Change boundary:** read-only ROM, listing, and xref analysis. No ROM, LST, A2L, XDF, XML, calibration, workbook, scanner/tool, or live-ECU changes. No Finding/Recommendation record created. WO90377 remains **IN_PROGRESS / RECORD_ONLY**.


## 2027-01-02 IMI1E enable correction

The earlier statement that no setter for `TIER1A.bit4` was found is withdrawn. See `EL19A_MR18DE_PHASE_RECEIVE_PATH_CROSSCHECK_V1_2027-01-02.md` for the active PD4/TIO1E setup, capture mode, interrupt enable, handler reads and unresolved terminal-to-board mapping. The broader first-cylinder synchronization and Mode $06 writer questions remain open.


## 2027-01-02 GR1E-to-selector source closure

See [the dedicated GR1E phase-class to `FFFF3382` selector trace](../EVIDENCE/EL19A_GR1E_PHASE_CLASS_TO_FFFF3382_EVENT_SELECTOR_TRACE_V1_2027-01-02.md). The prior unresolved statement about the `FFFF3382` query input is superseded for the normal static path: the query is `FFFF85C4[0]`, and the GR1E/IMI1E handler can produce it through `FFFF1101` and ROM `0x13C1E`. What remains unresolved is dynamic ordering between the two ISR writers, the PHASE terminal-to-PD4 board net, and the physical cylinder-1 sync anchor. The 1–4 slot composition remains an internal mapping only.


## 2027-01-02 ATU12 first-eligible event chronology correction

The earlier first-ATU12 statement in §1 conflated two distinct control-flow branches. The detailed static path shows: (a) `FFFF1E64.bit0==0` can enter `0x26FAC`, increment `FFFF1101` at `0x27022` under timer/re-arm gates, then exit without the class write; (b) `FFFF1E64.bit0==1` enters `0x270D0`, and if `FFFF866F.bit6` is clear, the arm path `0x276AC–0x276D2` sets the bit, seeds/increments `FFFF1101` through the `0x4E` sentinel, then exits; (c) only a later main-path visit with bit6 already set can reach the class store at `0x27560–0x27562`. ICI0A Path A/Path B can reset `FFFF1101` at `0x26C32` / `0x26AA2`. Therefore neither the first counter increment nor the first arm pass determines the first valid class/slot or physical cylinder. See the 2027-01-02 GR1E selector report §10.
