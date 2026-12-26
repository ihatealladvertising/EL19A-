# EL19A f501 ROM — first-pass logic/data region cartography (V1)

**Disposition:** RECORD_ONLY / broad first-pass classification; no calibration definitions or ROM bytes changed.

**Target:** `VERSA f501.bin` · 1,048,576 bytes · FID `8CMCKRN5` · SH705822N · SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` · MD5 `46991697c502052752a2cabcb84c9e27`.

**Listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst` · SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`. Both input hashes were re-read and matched during this pass.

## What this map is

This is a top-down partition of the complete 1 MiB image. It combines the byte-exact disassembly address labels (`CODE`, `DATA`, `UNDEFINED`), raw `0xFF`/`0xEE` patterns, known vector/reset targets, the per-ROM layout audit, and already-published target-side table/diagnostic records. It deliberately labels regions more broadly than individual objects. Confidence applies to the broad region class, not every byte or the proposed subsystem meaning.

It is **not** a fresh instruction decoder, a claim that the disassembler got every code/data boundary right, a complete inventory of calibration objects, or proof that all active bytes are understood.

## Whole-image byte classification

| Measure | Bytes | Share |
|---|---:|---:|
| Listing `CODE` tags | 613,376 | 58.50% |
| Listing `DATA` tags | 435,118 | 41.50% |
| Listing `UNDEFINED` tags | 82 | 0.01% |
| Raw bytes equal to `0xFF` | 314,385 | 29.98% |
| Raw bytes not equal to `0xFF` | 734,191 | 70.02% |

Of the 435,118 bytes tagged `DATA`, 311,265 are actually `0xFF` fill, leaving 123,853 non-`0xFF` bytes. Conversely, 3,117 bytes tagged `CODE` are `0xFF`. Therefore the listing’s CODE/DATA distinction is a useful first layer, not ground truth by itself.

The parser found 334,938 in-image address-bearing listing rows plus 64,843 out-of-ROM/RAM address rows, with no in-image overlaps or gaps: the in-image row extents partition exactly `[0x000000,0x100000)`. This only validates coverage/accounting, not semantics.

## First-pass region map

| Region | Range `[start,end)` | First-pass category | Confidence |
|---|---|---|---|
| R01 | `0x000000–0x0003A0` | Primary reset / exception vector table | HIGH |
| R02 | `0x0003A0–0x005C94` | Low-address startup / boot-support executable block with embedded literals | HIGH |
| R03 | `0x005C94–0x005FE0` | 0xFF erased / unpopulated gap | HIGH |
| R04 | `0x005FE0–0x006000` | Small active data island | LOW |
| R05 | `0x006000–0x006EFE` | 0xFF erased / unpopulated gap | HIGH |
| R06 | `0x006EFE–0x006F2E` | Compact identity / metadata record | HIGH |
| R07 | `0x006F2E–0x008000` | 0xFF erased / unpopulated gap | HIGH |
| R08 | `0x008000–0x008080` | Short 0xFF fill block | HIGH |
| R09 | `0x008080–0x008100` | Repeated 0xEE patterned block | HIGH |
| R10 | `0x008100–0x008200` | 0xFF fill before calibration/header area | HIGH |
| R11 | `0x008200–0x009B00` | Calibration/header metadata, configuration and scalar/threshold candidates | MEDIUM |
| R12 | `0x009B00–0x01135A` | Table/curve/axis-heavy calibration and operational lookup data | HIGH |
| R13 | `0x01135A–0x0119C4` | Pointer-referenced DTC descriptor payload pool | MEDIUM |
| R14 | `0x0119C4–0x012E38` | Unclassified active data / record region | LOW |
| R15 | `0x012E38–0x012E44` | 12-byte diagnostic record prefix / disputed first-record address | MEDIUM |
| R16 | `0x012E44–0x013780` | DTC code / status record array (197 × 12 bytes) | HIGH |
| R17 | `0x013780–0x013A98` | 198-entry DTC descriptor pointer table | HIGH |
| R18 | `0x013A98–0x013E94` | FID / database / CPU identity plus static RAM and ROM descriptor pointers | HIGH |
| R19 | `0x013E94–0x0144B0` | Consult / Mode $22 CID descriptor array | HIGH |
| R20 | `0x0144B0–0x0150A0` | Additional protocol / diagnostic lookup and mapping data | LOW |
| R21 | `0x0150A0–0x0154E0` | Static RAM-address and descriptor pointer structures | MEDIUM |
| R22 | `0x0154E0–0x016678` | Structured records, lookup vectors and mixed pointer/opcode-like fragments | LOW |
| R23 | `0x016678–0x016CD0` | OBD Mode $06 monitor / test-result definition records and adjacent index data | HIGH |
| R24 | `0x016CD0–0x017118` | Static copy-source / initialization-descriptor block | MEDIUM |
| R25 | `0x017118–0x020000` | 0xFF erased gap before alternate vector table | HIGH |
| R26 | `0x020000–0x0203A4` | Alternate VBR / exception and interrupt vector table | HIGH |
| R27 | `0x0203A4–0x020404` | Probable continuation of alternate vector table: 24 repeated alt_Poweron_Reset pointers | MEDIUM_HIGH |
| R28 | `0x020404–0x021A9C` | Early interrupt/service routines and embedded constants | MEDIUM |
| R29 | `0x021A9C–0x0C2CC8` | Main runtime/application executable region with embedded literal pools and tables | HIGH |
| R30 | `0x0C2CC8–0x0FFF80` | Large erased / unpopulated upper ROM tail | HIGH |
| R31 | `0x0FFF80–0x100000` | Small ROM trailer / programming metadata candidate | LOW |

The companion TSV gives the exact start/end/length, broad class and confidence for each of the 31 regions. The report records the whole-image byte totals, boundary evidence and uncertainty. The regions are an exhaustive, non-overlapping 31-row partition of the 1 MiB image.

## Important structural conclusions

### 1. Low address space: vectors and early code are distinct

- `0x000000–0x0003A0` is the primary reset/exception vector area. The reset vector at zero points to `Poweron_Reset` at `0x00264C`; the adjacent initial stack value is `FFFF7FFC`.
- `0x0003A0–0x005C94` is code-dominant but mixed with literal data. It includes the early startup/boot-support portion and the LOADER80 metadata anchor at `0x004FB4`; the exact loader/startup functional subdivision remains open.
- `0x006EFE–0x006F2E` is a 48-byte metadata island containing a second `8CMCKRN5` FID string at `0x006F09`, separated from the main active areas by large `0xFF` runs.

### 2. Calibration checksum span is wider than occupied calibration/data

- The cal16 checksum is stored at `0x08200–0x08201` and covers `[0x08202,0x20000)`.
- The observed active data area ends at `0x17118`; `[0x17118,0x20000)` is entirely `0xFF` (36,584 bytes). This is a useful hard boundary for the populated region, but it does not prove that all objects below `0x17118` are calibration.
- The `0x08200–0x17118` field contains header/ID material, scalar/configuration candidates, maps/curves/axes, unsized pointer-referenced DTC descriptors, DTC records and pointers, firmware identity/metadata, Consult Mode $22 descriptors, service/protocol arrays, Mode $06 definitions and a bulk-copy source block.
- Thus the familiar `0x08200–0x20000` checksum interval should not be called one contiguous calibration table region.

### 3. Second vector table and the true main application start are separable

- The alternate vector table begins at `0x20000`. The named `alt_Poweron_Reset` routine at `0x21A9C` sets VBR to `0x20004` and points the reset dispatch to the alternate table.
- The 96-byte sequence `[0x203A4,0x20404)` consists of 24 consecutive 4-byte words equal to `0x00021A9C`, the address of `alt_Poweron_Reset`. The listing calls these words instructions, but their repeated pointer value strongly suggests default-handler vector slots. This is explicitly recorded as a medium-high confidence override candidate, not silently reclassified as proven.
- Executable code begins at `0x20404` in the listing. The main application body after `0x21A9C` is strongly code-dominant, but carries many embedded data/literal islands.
- The old profile’s `code_start=0x20000` is only a heuristic and should not be used as the actual code boundary: `0x20000` begins the alternate vector table.

### 4. Upper image contains a large erased tail

- `[0xC2CC8,0xFFF80)` is entirely `0xFF` (250,552 bytes).
- `[0xFFF80,0x100000)` is a 128-byte trailer with only five non-FF bytes; no function or checksum interpretation is assigned.

## Known internal data families and confidence

| Range / anchor | Best-supported category | Evidence / limitation |
|---|---|---|
| `0x08200` | Header / identity preface and cal16 checksum storage | Identity bytes begin at `0x08204`; checksum coverage starts at `0x08202`.
| `0x07800–0x09B00` | Scalar / threshold / configuration candidate pool | Existing scalar/limiter sweep; individual size/roles vary.
| `0x09B00–0x1135A` | Calibration tables, curves and axes | Helper-backed and direct-indexed candidate sets; many traced objects, not complete.
| `0x1135A–0x119C4` | DTC descriptor payload pool | All 198 pointer targets from `dword_13780` land in this area; target extents remain unsized.
| `0x12E44–0x13780` | 197 × 12-byte DTC record array | Existing reader/writer and DTC structure evidence.
| `0x13780–0x13A98` | 198-entry DTC pointer table | Pointers target the descriptor pool above.
| `0x13A98–0x13E94` | Firmware identity / database / RAM-pointer metadata | Contains FID, DATABASE, SH705822N and numerous FFFFxxxx references.
| `0x13E94–0x144B0` | Consult Mode $22 CID descriptors | 4-byte stride, 259 mapped CID rows; table address span is 391 slots with unmapped gaps.
| `0x150A0–0x154E0` | Static RAM-pointer / descriptor structures | Many FFFFxxxx pointer literals; record schema only partly mapped.
| `0x16678–0x16CD0` | OBD Mode $06 monitor/test-result definitions and adjacent index data | 0x16750 family is traced as 32-byte result definitions.
| `0x16CD0–0x17118` | Static bulk-copy / initialization-source block | Existing target trace identifies `dword_16CD0` as a copy source into `FFFFB61C`.

## What remains unresolved

1. The low startup block still needs a boundary trace from reset through loader/service entry and the first normal application handoff.
2. The large `0x20404–0xC2CC8` code area needs higher-level subsystem zoning. Current map treats it as one code-dominant body because functions and embedded data are interwoven throughout.
3. Several active data islands in `0x08200–0x17118` remain unclassified or only pointer-referenced; in particular `0x119C4–0x12E38`, `0x144B0–0x150A0`, and `0x154E0–0x16678`.
4. The repeated alternate-reset pointer sequence at `0x203A4–0x20404` should be checked against every alternate vector reader/consumer.
5. No global ROM-EA-to-file-offset transform is newly claimed. The raw BIN offset is identity-mapped to decoded ROM offset by exact image hash/size, but ROM-EA observations remain local reference points under WO90283.

## Methods and sources

- Freshly re-read the exact 1 MiB target BIN and exact Stage-16 annotated LST; SHA-256 pins listed above match repository pins.
- Parsed all in-ROM listing rows with their declared byte lengths and CODE/DATA/UNDEFINED labels; confirmed all in-image intervals are non-overlapping and cover the full address domain once. Out-of-ROM RAM-address rows were excluded from ROM byte totals.
- Counted raw `0xFF` bytes independently of listing tags; the exact `0xEE` block at `0x08080–0x08100` was also observed.
- Reused `CONTROL/WO90283.md` and `EVIDENCE/SH7058_PER_ROM_LAYOUT_AUDIT_V1.md` for fill runs, reset/loader anchors and checksum coverage.
- Reused archived `CONTROL/ARCHIVE/2026-12-13/WO65177.md` for prior `[0x08000,0x18000)` interval accounting; reused `INDEX/consult_mode22_pid_map.tsv`, `INDEX/dtc_198_crosswalk.tsv`, the Mode $06 investigation, and existing DTC / copy-source traces for exact internal records.

## Limitations / decision rule

The region categories are best-first-pass guesses backed by specific structural evidence. `HIGH` means the broad structure (vector table, erased fill, known record table, known copy-source interval) is strongly anchored; it does not mean every field is decoded. `MEDIUM` is a defensible broad area hypothesis with a known structural lead. `LOW` means active bytes are known but the region subtype remains open. No data is promoted to a physical calibration label or unit solely from location, shape or donor similarity.

**Disposition:** RECORD_ONLY. No ROM, LST, A2L, XDF, XML, calibration values, scanner/tool source, Findings, or workbooks modified. No formal FND/REC required by this cartography pass.