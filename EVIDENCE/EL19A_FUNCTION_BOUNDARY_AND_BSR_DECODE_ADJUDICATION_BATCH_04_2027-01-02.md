# EL19A function-boundary and BSR-decode adjudication — batch 04

**Date:** 2027-01-02  
**Work order:** [WO90394](../CONTROL/WO90394.md)  
**Disposition:** Bounded target-ROM byte audit. This corrects one over-wide candidate function and rejects four BSR-shaped words that are data records, not executable callsites. It does not claim a complete function census.

## 1. Pinned source identity

- Target: Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N.
- Target SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`; MD5: `46991697c502052752a2cabcb84c9e27`.
- Repository target file: `VERSA f501.bin`, Git blob `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267`, 1,048,576 bytes.
- Reused ROM region map: `EL19A_ROM_LOGIC_DATA_MAP_V1.tsv`, blob `d0ca4b67bc755f898e2c002e9f35920ad76a740c`.
- Reused function/GBR candidate map: `WO65116_function_gbr_map.tsv`, blob `907a27e201884b7df7477aeacc1beb604e8cdcf3`.
- Pre-correction inputs: `WO65120_call_graph.tsv` `edcca5e4c932ccee7f626940021838475fd47665`; unresolved register `5cdcd9a8cb9dabd924b0932d4cfa60c04c2d8fa2`; function summary `9ba8a0cb69162d0fe472296a2fe0dee6f0a36f2c`.

Instruction words and sampled target bytes were read directly from the pinned target-ROM blob. No scanner/parser/generator code was changed.

## 2. Boundary correction — `sub_5C34`

The master index copied the WO65116 candidate interval `[0x5C34,0x165E8)` (68,020 bytes). Direct target-ROM words at the local return are:

| ROM PC | Word | Interpretation |
|---:|---:|---|
| `0x5C34` | `6073` | Entry sequence begins. |
| `0x5C78` | `000B` | SH-2 `RTS`. |
| `0x5C7A` | `0029` | Executed RTS delay-slot instruction. |
| `0x5C7C` | `0000` | First word after the executed return slot. |

The locally supported extent is **`[0x5C34,0x5C7C)` (72 bytes)**, with return at `0x5C78`. It lies wholly within R02. The former candidate crossed R03–R22, including erased gaps, calibration/data areas, DTC/Mode-06 structures and mixed pointer/record payload. This is a local entry-boundary ruling; it does not assign ownership to every byte in the former range.

The two direct BSR callsites previously attributed to this over-wide candidate (`0x1659E` and `0x165B6`) lie outside the corrected function extent and are independently rejected as executable flow below.

## 3. Four BSR-shaped words are record data, not callsites

For SH-2 `BSR disp12`, the arithmetic target is `PC + 4 + sign_extend(disp12) × 2`. The four words below decode to plausible addresses, but their source words are embedded in ROM records, not executable flow. Their destinations are data or erased fill, not executable entries.

| Source PC | Word | Calculated target | Source region | Target region | Target-byte observation |
|---:|---:|---:|---|---|---|
| `0x1659E` | `B36C` | `0x16C7A` | R22 structured records | R23 Mode-06 definitions/data | Target lies inside a structured record. |
| `0x165B6` | `B4CC` | `0x16F52` | R22 structured records | R24 active data/records | Target lies in a repeated data-field pattern, not a code prologue. |
| `0x165CE` | `B69C` | `0x1730A` | R22 structured records | R25 erased/fill | Sampled 48-byte target window is all `FF`. |
| `0x16C7A` | `B474` | `0x17566` | R23 Mode-06 definitions/data | R25 erased/fill | Sampled 48-byte target window is all `FF`. |

R22 is `[0x154E0,0x16678)`, mapped as mixed structured records and pointer/opcode-like fragments. R23 is `[0x16678,0x16CD0)`, the high-confidence OBD Mode-06 monitor/test-result definition region. R24 is `[0x16CD0,0x17118)`, mapped as active data/records. R25 is `[0x17118,0x20000)`, mapped as erased `FF` fill.

The bytes around `0x16C7A` show the surrounding Mode-06 record pattern (`6748`, `A50B`, `2402`, `0001`, `FFFF` and repeated field values). Around `0x16F52`, the target bytes continue a repeated record-field pattern. Sampled 48-byte windows around `0x1730A` and `0x17566` are entirely `FF`.

The current WO65120 graph incorrectly represented two record words as direct calls:
- `0x1659E → loc_16C7A`
- `0x165B6 → loc_16F52`

The unresolved register also retained:
- `0x165CE bsr word_1730A`
- `0x16C7A bsr word_17566`

All four are removed from executable call/unresolved denominators and retained as typed, provenance-bearing non-code BSR-word observations. `loc_16C7A` and `loc_16F52` are reclassified as data-address labels, not code labels.

## 4. Similar-looking unresolved BSR retained

`0x20404` contains word `BD50`, which arithmetically targets `0x1FEA8`; the sampled target window in R25 is all `FF`. However, the source lies at the start of R28 (mapped LOGIC) immediately before the separately indexed `INT_ATU31_IMI3A` entry at `0x2040C`. This bounded audit does not establish whether `0x20404` is an orphan code fragment, embedded data, or an entry stub. It remains unresolved and is **not** removed from WO65120.

## 5. Generated-product corrections and validation

This batch:
1. Shortens master-index `sub_5C34` to `[0x5C34,0x5C7C)` and changes its physical-region membership to R02 only.
2. Removes the two data-record BSR edges at `0x1659E` and `0x165B6`.
3. Removes the two data-record/fill BSR observations at `0x165CE` and `0x16C7A` from the unresolved-call register.
4. Recomputes the per-function summary from the retained executable call graph.
5. Keeps all four BSR word classifications explicitly visible as non-call relationships.
6. Leaves all ROM/RAM access rows and shards unchanged; `FN_005C34` owns zero memory-access rows in those source shards.

| Product | Before | After |
|---|---:|---:|
| Resolved call-target edges | 6,130 | **6,128** |
| Function summary rows | 1,875 | **1,873** |
| Unresolved call observations | 228 | **226** |
| Master R-membership edges | 1,902 | **1,882** |
| Master typed relationship edges | 10,405 | **10,385** |

The unresolved `0x20404` BSR and all 224 remaining indirect `JSR @Rn` observations remain retained. This is a bounded data/code distinction and local function-boundary correction, not a complete function census.

**Change control:** target-ROM byte inspection and bounded evidence/register updates only. No ROM, calibration, A2L, XML/XDF, scanner, parser, generator, workflow, ECU state or hardware bytes changed.
