# WO90271 — Indexed-store, bulk-copy and RAM-initialization follow-up V2

**Disposition:** RECORD_ONLY. WO90271 remains IN_PROGRESS; integration gate remains UNLOCKED. Child WOs WO90272–WO90275 remain untouched. This V2 supersedes the provisional local-pass counts in `EL19A_WO90271_INDEXED_STORE_RAM_INIT_FOLLOWUP_V1.md`; those earlier 313/308/5 figures were an incomplete heuristic sample, not the source-index candidate census.

## Pinned source identity

- Target: `VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`, raw FID `8CMCKRN5`, SH705822N.
- Listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- WO65117 unresolved EADICT blob: `6e8a565468845c4f135b2a7e7a41fdb7f0acf051`.
- WO65118 unresolved RAM-xref blob: `9561c1abb75e213815a2efaab115e1ecf945930b`.
- WO65803 corrected RAM-xref blob: `2e7771338842e6700874ca00bfafea5fe8f1ceee`.

The three service source-pair ranges relative to `FFFF2F00` remain:
- Pair A: `FFFF2FE3–FFFF2FE4` (offsets `0x0E3–0x0E4`).
- Pair B: `FFFF3029–FFFF302A` (offsets `0x129–0x12A`).
- Pair C: `FFFF30BB–FFFF30BC` (offsets `0x1BB–0x1BC`).

## 1. Reconciled indexed-store population

### WO65118 unresolved-site index

The WO65118 unresolved index contains 781 rows annotated with base `FFFF2F00`: 557 MOV.B, 211 MOV.W and 13 MOV.L indexed operations. They divide into 397 indexed stores and 384 indexed reads.

All **397 indexed store sites** have now had their local R0 index recovered from the pinned listing:
- 286 sites are shared with the first local LST pass (including its manually checked constant-load/zero-extension cases).
- 111 additional sites were not in that pass. In these, the store index is a nearby literal UWORD load or immediate-derived constant. The one delay-slot store at PC `0x0AD8C8` inherits R0=`0x224` loaded at `0x0AD89E`; the intervening branch/delay-slot sequence does not redefine R0.
- For every one of the 397 rows, the recovered index plus access width gives a byte span that misses Pair A, Pair B and Pair C. It also misses `FFFF3348` (base offset `0x448`).

This closes the **index value** for this WO65118 store subset. It is a bounded local def-use reconstruction, not a path-sensitive whole-program writer proof; the 384 indexed reads are not writer candidates and remain outside this write disposition.

### WO65117 EADICT reconciliation

The WO65117 EADICT has 505 unresolved rows annotated with base `FFFF2F00`, including 252 indexed MOV stores and two GBR-relative bit-modifying stores.

At PC level, 247 of its 252 MOV stores overlap the 397 WO65118 stores. The five EADICT-only stores were independently resolved:

| PC | Access | Recovered address derivation | Effective address |
|---|---|---|---|
| `0x29C1C` | MOV.B | `R3=FFFF2F00`, `R0=0x1D` | `FFFF2F1D` |
| `0x3732A` | MOV.W | `R12=FFFF2F00`, `R0=0x22` | `FFFF2F22` |
| `0x64FAA` | MOV.W | `R13=FFFF2F00`, `R0=0x7E` | `FFFF2F7E` |
| `0xB0E2C` | MOV.B | `R7=FFFF2F00`, `R0=0x5C` | `FFFF2F5C` |
| `0xB38A2` | MOV.B | `R5` is first set to `FFFF2F00`, then incremented by `0xCB`; `R0=0x5B` | `FFFF3026` |

The last row corrects the EADICT's coarse base annotation: the actual store base at `0xB38A2` is `FFFF2FCB`, not `FFFF2F00`. Its effective byte address is `FFFF3026`, immediately before but not overlapping Pair B.

The two EADICT-only bit-modifying operations at `0x342BA` and `0x342D2` use GBR=`FFFF2F00` and R0=`0xE7`; both modify `FFFF2FE7`, not Pair A.

**Deduplicated disposition:** 402 distinct indexed MOV store PCs (397 WO65118 + five EADICT-only), plus two GBR-relative bit-modifying PCs. None of these 404 checked store operations overlaps Pair A, Pair B or Pair C. None of the indexed MOV store spans targets `FFFF3348`.

This is a bounded negative for the reconciled indexed-store populations. It does not claim that every pointer-indirect, block-copy, DMA, or otherwise unresolved RAM write in the image has been enumerated.

## 2. Copy and block-transfer paths affecting the candidate work area

### Known byte-copy helper

The helper `memory_copy_bytes` at PC `0x53C` was checked at all four direct callsites (`0x87C`, `0x4170`, `0x42EA`, `0x433E`). The checked destinations are a local stack buffer or the HCAN1 message-buffer region; none is `FFFF2F00` or an interval containing `FFFF3348`.

### Longword copy dispatchers

The variable-length `sub_21FFC` dispatcher has four direct callsites. Its interface is R0=byte length, R1=destination, R2=source:

| Call PC | Length | Source interval | Destination interval |
|---|---:|---|---|
| `0x20AAA` | `0x20` | `FFFF2CEC–FFFF2D0B` | `FFFF2D0C–FFFF2D2B` |
| `0x20B98` | `0x10` | `FFFF180C–FFFF181B` | `FFFF181C–FFFF182B` |
| `0x20F08` | `0x28` | `FFFF85C4–FFFF85EB` | `FFFF84D4–FFFF84FB` |
| `0x20F70` | `0x28` | `FFFFA34C–FFFFA373` | `FFFFA324–FFFFA34B` |

The separate `copy_longwords_by_size` call at `0x20EF0` copies `0x60` bytes from `FFFF8534–FFFF8593` to `FFFF84D4–FFFF8533`. The data-driven `sub_22008` call at `0x20F5A` copies `0x1C` bytes from `FFFF2118–FFFF2133` to `FFFF2134–FFFF214F`.

None of these copy intervals intersects `FFFF3348`, any of the three service source-pair bytes, or the `FFFF2F00` work area at the target offset.

## 3. Reset and initialization paths

The normal `Poweron_Reset` entry at `0x264C` calls `sub_2AA4` at `0x26BE`, then `sub_3A0` at `0x26C8`. `sub_2AA4` calls the BSC/SCI/peripheral setup routines `sub_281E`, `sub_2832`, `sub_283E`, `sub_2898`, `sub_258C`, `sub_2562`, `sub_275C`, `sub_28EE`, `sub_2982`, and `sub_41D6), then enters the `loc_DD0` initialization sequence. The examined setup writes target peripheral registers and separate RAM areas; no `FFFF3348` initialization write is established.

The explicit RAM fill loops in `sub_275C` initialize these discontiguous longword ranges (each loop writes while the destination is below its exclusive comparison limit):
- `FFFF7000` through last longword start `FFFF7234` (limit `FFFF7235`);
- `FFFF7238` through last start `FFFF7240` (limit `FFFF7241`);
- `FFFF7244` (limit `FFFF7248`);
- `FFFF8000` through last start `FFFF825C` (limit `FFFF825E`);
- `FFFF8260` through last start `FFFF83CC` (limit `FFFF83CD`);
- `FFFF83D0` through last start `FFFF83E0` (limit `FFFF83E1`);
- `FFFF83E4` through last start `FFFF840C` (limit `FFFF840D`).

These fill ranges do not include `FFFF3348) or the `FFFF2F00` work area. The same routine also copies a ROM table beginning at `0x4A7C` into RAM beginning at `FFFF0800`, and builds a callback/vector table at `FFFF8500`; neither destination reaches `FFFF3348`.

A separate entry block at `0x26F8` also calls `sub_2AA4`, then `sub_3E54`, `sub_3B64`, `sub_2A2C`, `sub_42DA` and `sub_3A0`. The examined `sub_3E54`/`sub_3B64` accesses are to the `FFFF8230` peripheral/control register area; `sub_2A2C` configures its GBR/peripheral state; `sub_42DA` copies an HCAN1 payload into a local stack buffer. No write or copy into `FFFF3348` is established in this separate entry path either.

## 4. First-read semantics of FFFF3348

The pinned `sub_35F38` sequence confirms:
- At `0x35F60`, it reads the current filtered byte from `U8[FFFF8591]`.
- At `0x35F6C` and `0x35F8A`, it reads the previous-sample byte at `FFFF2F00 + 0x448 = FFFF3348`.
- At `0x35FC8`, it writes the current `U8[FFFF8591]` value back to `FFFF3348`.

The earlier bit-2 first-use check at `0x35F4A–0x35F5E` calls `sub_361D0` and sets a flag in `FFFF1E52); that path concerns the separate PID 0x21 accumulator and does not initialize `FFFF3348`. Execution then continues into the `FFFF3348` reads. Therefore the code shown here does not itself prove a valid initial previous-sample value before the first comparison.

The resolved direct-address xref has no direct fixed/base/GBR writer hit for `FFFF3348`. The indexed-store audit above excludes the reconciled 402 indexed MOV sites at the corresponding base offset. The reviewed startup fills and known copy helpers also do not reach it. These are complementary bounded negatives, not a complete exclusion of pointer-indirect runtime writers or RAM-retention behavior.

## Disposition and remaining boundary

- **TARGET_PROVEN:** all 397 WO65118 indexed MOV store indices; five EADICT-only MOV stores; two EADICT-only GBR bit modifications; the explicit bulk-copy call intervals above; the reviewed normal and alternate reset-adjacent initialization paths; the `sub_35F38` read/refresh sequence.
- **BOUNDED_NEGATIVE:** none of the reconciled 404 indexed store operations overlaps the three service source pairs; none targets `FFFF3348`; reviewed bulk copies and reset fills do not initialize `FFFF3348`.
- **UNRESOLVED:** any non-indexed pointer-indirect writer whose effective destination is not represented in the checked resolved index; any unrecognized block-copy/clear path; the first valid runtime initialization of `FFFF3348`; upstream source origins and physical meaning of the three service source pairs.
- No VSS/odometer identity, distance unit, sensor source, or sample cadence is assigned.

RECORD_ONLY. No ROM, LST, A2L, XML, calibration baseline, scanner/tooling, Findings, family index, or child WO was changed.
