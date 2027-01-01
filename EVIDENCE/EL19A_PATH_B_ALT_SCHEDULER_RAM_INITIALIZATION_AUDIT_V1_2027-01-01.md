# EL19A Path-B alternate-scheduler RAM initialization audit V1

**Date:** 2027-01-01  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058-SH705822N / 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f64fd6a  
**Listing:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst  
**Listing SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Corrected RAM xref:** `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv`, blob `2e7771338842e6700874ca00bfafea5fe8f1ceee`  
**Disposition:** RECORD_ONLY. No ROM/calibration or tooling changes.

## 1. Executive result

The selected f501 boot path **does initialize the Path-B state region**. The missing initializer is `sub_24C70`, called directly by `INT_TRAPA62` at PC `0x25062`.

In `sub_24C70`:
- GBR is set to ROM range descriptor `off_13AE8` at `0x24C7C–0x24C7E`.
- The routine first performs other range fills/copies, then loads the first range start `FFFF8000` at `0x24D2C` and end comparison `FFFF8471` at `0x24D30`.
- The loop at `0x24D38–0x24D40` writes zero longwords at four-byte increments until the pointer reaches/passes the end comparison.
- Since the start is lower than the end, it writes at `FFFF8000`, `FFFF8004`, ... through the last aligned longword `FFFF8470`. The resulting cleared byte span is `[FFFF8000, FFFF8474)` (the end comparison is `FFFF8471`; the final four-byte store begins at `FFFF8470`).

This range clears every Path-B field whose initial state had remained open after the discovery that the selected reset path bypasses `sub_2AA4` / `sub_275C`:

| Field | Offset from FFFF8000 | Startup effect in selected route |
|---|---:|---|
| `FFFF8212` | `0x212` | zero |
| `FFFF821C..FFFF821F` | `0x21C` | outer state U32 = 0 |
| `FFFF8220..FFFF8223` | `0x220` | phase U32 = 0 |
| `FFFF8224..FFFF8227` | `0x224` | progression U32 = 0 |
| `FFFF82E0..FFFF82E3` | `0x2E0` | all four bytes zero, including E0.bit6 and E3.bit3/bit0 |
| `FFFF82E5` | `0x2E5` | progression counter = 0 |

The selected route therefore starts the Path-B RAM state block in a known zeroed state before the recurring scheduler loop. The earlier caveat that E0/E1/E3 parser state was uninitialized on the selected route is withdrawn.

## 2. Boot-route ordering

The pinned ROM guard/signature selects:
`Poweron_Reset → VBR=0x20004 → TRAPA #0x3E → INT_TRAPA62`.

The relevant `INT_TRAPA62` order is:
1. Hardware/timer setup and SR IMASK 15.
2. `sub_24DA2` at `0x2505E`.
3. **`sub_24C70` at `0x25062` — Path-B RAM range zero-fill.**
4. `sub_24EA8` at `0x25066`.
5. `sub_24E42` at `0x2506A`.
6. `sub_24F42` at `0x2506E`.
7. `sub_24D98` at `0x2508A`, whose nested `sub_246EC → sub_259C4` chain writes SCI1 IPRK priority 9.
8. Recurring scheduler loop begins at `0x2508E`; it later calls `sub_20DCE` at `0x250A8`.

Thus the selected scheduler clears Path-B state before the priority-9 setup returns and before the recurring callback loop begins. No reliance on the fallback `sub_275C` routine is needed for these fields.

## 3. Exact sub_24C70 zero-fill and related ranges

The first range descriptor table is at `off_13AE8`:
- `off_13AE8+0` = `FFFF8000`;
- `off_13AE8+4` = `FFFF8471`;
- `off_13AE8+8` = `FFFF9840`;
- `off_13AE8+0x0C` = `FFFFA072`;
- `off_13AE8+0x10` = `FFFF2118`.

The relevant Path-B loop is separate and explicit:
- PC `0x24D2C`: load `FFFF8000`;
- PC `0x24D30`: load `FFFF8471`;
- PC `0x24D32`: compare start with end;
- PC `0x24D34`: skip if start already at/above end;
- PC `0x24D36`: R7=0;
- PC `0x24D38`: `mov.l R7,@R2`;
- PC `0x24D3A`: increment pointer by four;
- PC `0x24D3C–0x24D40`: compare and repeat while pointer remains below end.

The function also clears additional, distinct RAM intervals:
- `[FFFF9840, FFFFA072)` through `0x24CAC–0x24CC0`;
- `[FFFF2118, FFFF3B86)` through `0x24CC2–0x24CD6`;
- `[FFFF3B88, FFFF3DF4)` through `0x24CD8–0x24CE8`;
- `[FFFF3DF4, FFFF3F5D)` through `0x24CEA–0x24CFA).

These ranges are kept distinct; only `[FFFF8000, FFFF8474)` is the Path-B state initializer discussed here.

## 4. Distinguishing sub_24C70 from the fallback sub_275C

The fallback initializer remains separately understood:
- VBR=0, TRAPA#3E resolves to vector slot `0xF8`,  which points to `loc_26F8`.
- `loc_26F8` calls `sub_2AA4` at `0x270A`; `sub_2AA4` calls `sub_275C` at `0x2AC2`. 
- `sub_275C` clears `[FFFF8260, FFFF83CD)`, which also contains E0/E1/E3/E5.

That is not the same path as the pinned f501 boot:
- The pinned boot predicate selects VBR `0x20004` and enters `INT_TRAPA62`.
- Its direct caller `sub_24C70` clears a larger block beginning at `FFFF8000`,  including the complete Path-B message/state region.
- VBR-zero TRAPA#3E may still enter the fallback `loc_26F8` context later; the two initialization routines and vector contexts must not be conflated.

## 5. Selected alternate scheduler: copy/helper and callback boundary

The startup prelude and first recurring updater were checked to distinguish fixed range initialization from a generic or opaque copy.

### 5.1 INT_TRAPA62 / sub_20DCE setup

`INT_TRAPA62` calls `sub_24DA2`, `sub_24C70`, `sub_24EA8`, `sub_24E42`,  and `sub_24F42` before `sub_24D98` installs priority 9 and the recurring loop starts.

Within `sub_20DCE` (called at `0x250A8`):
- GBR is set to `FFFF85EC`.
- The resolved copy/fill operations use explicit bases in `FFFF8478/847C/848A/8494`, `FFFF84CD`, `FFFF8534/84D4`,  `FFFF8594/8596/8598/859C`,  `FFFF9840/9844/984C/9850/9854/9858/9860/9916`,  `FFFF99CC/99D2`,  `FFFF1000/102A`,  `FFFF1C6C/1C72`,  `FFFF2118/2134`,  `FFFF33CC/33D0`,  `FFFFA324/A34C/A375/A374`,  and other `84xx/85xx/86xx/98xx/99xx` state blocks.
- The data-driven `sub_22008` call at `0x20F5A` is passed source `FFFF2118`, destination `FFFF2134`, and length `0x1C`; this is not a Path-B state destination.
- The post-copy callback group is called through the table at `off_2187C`; there are 122 four-byte entries, iterated from `0x2120C–0x21218`.

These operations may initialize/update substantial application state, but their resolved destinations do not supersede or contradict the explicit Path-B clear performed earlier by `sub_24C70`.

### 5.2 Relevant callback-table entries

The table includes several nearby Path-B/scheduler-related entries:
- cell `0x21998` → `loc_31864`, which branches to `loc_314E0` and operates on status/control fields around `FFFF3454`, `FFFF34C1`,  `FFFF3628`,  `FFFFB4A8`,  and related records.
- cell `0x219B4` → `loc_2B31E`, which checks `FFFF1F9A`, `FFFF34C1), `FFFF33D8`,  and `FFFF2150`,  and may call `sub_BE352`; it does not directly initialize the Path-B state fields.
- cell `0x21A44` → `loc_30F48`, which uses `FFFF845A`, `FFFF99E7`,  `FFFF860B`,  and `FFFF2150) status/record structures.
- cell `0x21A58` → `loc_2131C`, a CAN/status event path.
- cell `0x21A60` → `0x24910`, which writes the `FFFF8630` status destination.

The 122-entry table is not asserted to be exhaustively semantically understood. The targeted resolved writer review below bounds the Path-B field question.

### 5.3 Corrected direct-writer cross-check

The corrected global RAM xref was filtered for byte/word/longword write spans intersecting:
- `FFFF8212`;
- `FFFF821C..FFFF8227`;
- `FFFF82E0..FFFF82E3`.

This produced 94 resolved direct-write records across the known Path-B parser, state, phase, ISR, and service routines. None of those 94 records is in the selected startup prefix functions (`INT_TRAPA62`, `sub_24C70`, `sub_24EA8`, `sub_24D98`, `sub_246EC`, `sub_259C4`), nor in the five specifically inspected nearby callback targets above. The Path-B writes therefore begin in the later Path-B state/ISR/protocol routines, after the state block has been cleared by `sub_24C70`.

This is a bounded result for resolved effective-address writers and the reviewed callback targets. It does not exclude every arbitrary computed pointer, unreviewed indirect callback target, DMA/peripheral side effect, or external write. It does establish that the selected reset route itself performs the explicit zeroing operation over all the relevant Path-B bytes.

## 6. Corrected disposition and next boundary

**Closed statically**
- Selected f501 reset enters `INT_TRAPA62` through VBR=`0x20004`.
- `INT_TRAPA62` calls `sub_24C70` before priority setup and the recurring scheduler loop.
- `sub_24C70` zero-fills `[FFFF8000, FFFF8474)`, which includes all listed Path-B fields, E0.bit6, and the E3 parser gates.
- The fallback `sub_275C` fill is distinct; it is not the selected boot initializer.
- The later scheduler copy/fill operations and reviewed callback targets do not change that initialization finding.

**Still open**
- Whether a later VBR switch invokes the fallback initializer during a particular ECU session.
- Actual timing of the first SCI1 ERI/RXI event and first `loc_2B380` callback.
- Actual FER, PCDR_W.bit1, E0.bit6 set/consume, progression, parser receive, or accepted Path-B packet on a live ECU.
- Any successful micro-ROM staging, `FFFF85FC` handler installation, or dynamic `0x4B34` flash handoff.

**Next useful discriminator:** trace the first Path-B state-machine call after the startup zero-fill and priority setup, distinguishing the earliest `loc_2B380` callback from the independent `sub_31070` service calls. Do not repeat the completed field writer or copy-helper censuses.

No live ECU transaction, hardware operation, ROM edit, calibration edit, or toolchain change was performed.
