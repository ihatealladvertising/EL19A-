# EL19A WO90278 — corrected-EA read/write inventory for the two DMA banks, eight output words and requested FFFF1990 state fields (V1)

**Status:** ADDITIVE RECORD_ONLY checkpoint. WO90278 remains **IN_PROGRESS**.
**Target:** `VERSA f501.bin` · 1 MiB · SH705822N · FID 8CMCKRN5
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Pinned listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`
**Listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Corrected xref:** `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv` (generator `WO65803-RAMXREF-CORRECTED-1.0.0`)
**Execution mode:** RECORD_ONLY. No ROM, LST, A2L, calibration XML, workbook, tuning value or analysis-tool source changed.

## 1. Question

Build a corrected, opcode-validated read/write inventory for:

- the two DMA capture banks `FFFF885C..FFFF88DB` and `FFFF88DC..FFFF895B`;
- the eight output words `FFFF895C..FFFF896B`;
- the requested `FFFF1990` state fields `+0x50`, `+0x90`, `+0xDE`, `+0x12E`, `+0x130`, `+0x13E`, `+0x14C`, `+0x150`, `+0x170`, `+0x248`.

The work processes the full 22,308-row corrected xref against the pinned listing and keeps every relevant PC, opcode, width, access type and effective span.

## 2. Method

Two independent passes, then a join. Both scripts are new, read-only, and standard-library only:

| Step | Script | Input | Output |
|---|---|---|---|
| A | `tools/wo90278_corrected_ea_inventory.py` | corrected xref + pinned LST | filtered corrected-EA extract by window + per-PC LST re-verification |
| B | `tools/wo90278_listing_access_reconcile.py` | pinned LST + `VERSA f501.bin` | listing-anchored access sites with reconstructed base, displacement, index, width, direction |
| C | `tools/wo90278_build_inventory.py` | A + B outputs + xref | published `EL19A_WO90278_CORRECTED_EA_INVENTORY_V1.tsv` and the counts below |

Pass B walks the listing once and carries forward: literal register loads (`mov #imm`, `mov.w/mov.l` with an annotated literal, `mova`), `ldc rN,gbr`, `stc gbr,rN`, register moves, `add`/`sub` with an immediate or a known register, `extu.b/w` and the shift group. A memory load invalidates its destination; `@rN+` advances `rN`. A base register holding the caller argument `r4` is marked argument-derived. Register and GBR state clear at each `rts`/`rte` and at each function-entry label.

Every retained row is checked twice against the ROM: the listing's opcode bytes and the raw bytes at that PC are compared, and the corrected-xref `opcode_validation` field is carried alongside.

## 3. Result A — the corrected xref has no direct-EA row inside any requested window

| Check | Result |
|---|---:|
| Corrected-xref rows processed | 22,308 |
| `PASS_ROM_OPCODE` | 22,299 |
| `PASS_ROM_OPCODE_BRANCH_TARGET` | 9 |
| Rows whose corrected span overlaps any requested window | **0** |

This is the expected shape of the corrected export, not a defect in it. Every access in these windows is expressed as one of:

1. **a computed base register.** A literal base is loaded once, then indexed: `mov.w word_4298A, r3 ; h'FFFF895C` followed by `mov.w r6, @(r0,r3)`. The xref resolves the load, not the store.
2. **a GBR displacement.** The `FFFF1990` fields are reached as `@(h'XX,gbr)` or `@(r0,rN)` after `stc gbr,rN`, so no single effective address exists in the annotation.
3. **DMA hardware.** The 128 bytes of each capture bank are written by DMAC2, so no instruction writes them at all.

The direct-EA census therefore cannot answer this question alone. Pass B supplies the sites; pass A supplies the negative that proves the census was complete and that no literal-EA writer was missed.

## 4. Result B — listing-anchored inventory (45 rows, 43 unique PCs, 45/45 opcode MATCH)

### 4.1 Per-window counts

| Window | Range | Rows | xref direct-EA | Resolved EA | Index unresolved | Argument base | read | write |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `BANK0_885C` | `FFFF885C..FFFF88DB` | 2 | 0 | 0 | 0 | 2 | 2 | 0 |
| `BANK1_88DC` | `FFFF88DC..FFFF895B` | 2 | 0 | 0 | 0 | 2 | 2 | 0 |
| `OUT_WORDS_895C` | `FFFF895C..FFFF896B` | 4 | 0 | 0 | 4 | 0 | 2 | 2 |
| `ST_+0x50` | `FFFF19E0..FFFF1A1F` | 1 | 0 | 1 | 0 | 0 | 0 | 1 |
| `ST_+0x90` | `FFFF1A20..FFFF1A5F` | 1 | 0 | 1 | 0 | 0 | 0 | 1 |
| `ST_+0xDE` | `FFFF1A6E..FFFF1A7D` | 6 | 0 | 6 | 0 | 0 | 2 | 4 |
| `ST_+0x12E` | `FFFF1ABE..FFFF1ABF` | 3 | 0 | 0 | 3 | 0 | 1 | 2 |
| `ST_+0x130` | `FFFF1AC0..FFFF1AC1` | 3 | 0 | 0 | 3 | 0 | 1 | 2 |
| `ST_+0x13E` | `FFFF1ACE..FFFF1ACF` | 8 | 0 | 5 | 3 | 0 | 5 | 3 |
| `ST_+0x14C` | `FFFF1ADC` | 8 | 0 | 8 | 0 | 0 | 6 | 2 |
| `ST_+0x150` | `FFFF1AE0..FFFF1AFF` | 2 | 0 | 2 | 0 | 0 | 0 | 2 |
| `ST_+0x170` | `FFFF1B00..FFFF1B0F` | 1 | 0 | 1 | 0 | 0 | 0 | 1 |
| `ST_+0x180` | `FFFF1B10..FFFF1B1F` | 1 | 0 | 1 | 0 | 0 | 0 | 1 |
| `ST_+0x248` | `FFFF1BD8..FFFF1BDF` | 3 | 0 | 0 | 3 | 0 | 3 | 0 |

`ST_+0x180` is not in the original request. It is added because the `+0x170` site and the `+0x180` site are the two halves of one loop (see §5.5); omitting it would have split a single structure.

### 4.2 Two DMA banks

Both banks are written only by DMAC2 (`SAR2=FFFFF840`, `DAR2=FFFF885C + 0x80*U8[FFFF1A6C]`, `DMATCR2=0x80`, `CHCR2=0x010D110D`), already recorded in `EL19A_WO90278_DMAC2_AD2_CAPTURE_HARDWARE_TRACE_V1.md`. No instruction in the ROM has a window-overlapping effective address for either bank.

The only static code reads of bank contents are in `sub_425B0`, through the selected-bank pointer passed in `r4`:

| PC | Opcode | Instruction | Access | Width | Effective span |
|---|---|---|---|---:|---|
| `000425E0` | `02DD` | `mov.w @(r0,r13), r2` | read | w | `BANK + 2*i` (first 16-word slice) |
| `000425EC` | `062D` | `mov.w @(r0,r2), r6` | read | w | `BANK + 0x40 + 2*i` (second 16-word slice) |

`r13` is loaded from the argument at `0x425C2` (`mov r4,r13`). Both rows are therefore recorded as `ARGUMENT_BASE` with a bank-relative, not absolute, span. This confirms the two-slice 0x00/0x40 layout; it does not add an absolute address beyond the two candidate bases.

### 4.3 Eight output words

| PC | Opcode | Instruction | Access | Width | Note |
|---|---|---|---|---:|---|
| `0004277A` | `0365` | `mov.w r6, @(r0,r3)` | write | w | `r3 = FFFF895C`, `r0 = 2*i`, loop `i = 0..7` |
| `000428DC` | `0365` | `mov.w r6, @(r0,r3)` | write | w | `r3 = FFFF895C`, `r0 = 2*i`, loop `i = 0..7` |
| `00043ADC` | `02BD` | `mov.w @(r0,r11), r2` | read | w | `r11 = FFFF895C`, four-entry accumulation |
| `00043AEA` | `06CD` | `mov.w @(r0,r12), r6` | read | w | `r12 = FFFF895E`, adjacent four-entry accumulation |

The two writers belong to separate routine entries: `0x426DC` (unnamed in the listing, between `sub_4269C` and `sub_42838`) and the buffer-conversion entry `0x42838`. The two readers are in `INT_DMAC2_DEI2` at `0x43ABC..0x43AEE`, the post-call accumulation.

No literal-EA row exists, and the eight store slots are never individually named in the listing. The window is written 16 times per pass (eight slots, two writer entries) at run time; the static census cannot say which entry runs in a given cycle.

### 4.4 `FFFF1990` fields

| Field | Absolute | Sites | Direction | Resolution |
|---|---|---|---|---|
| `+0x50` | `FFFF19E0` | `0x42602` | write | resolved 4-byte (`sub_425B0`, `r14 = FFFF1990 + 0x50`) |
| `+0x90` | `FFFF1A20` | `0x42606` | write | resolved 4-byte (`sub_425B0`, `r7 = FFFF1990 + 0x90`) |
| `+0xDE` | `FFFF1A6E` | `0x4317A`, `0x43764` (word at `+0x00`); `0x43180`, `0x4376A` (word at `+0x02`); reads `0x43280`, `0x4379E` | write/read | resolved, 2-byte |
| `+0x12E` | `FFFF1ABE` | `0x43AD8` read, `0x43AE6` write (`INT_DMAC2_DEI2`); `0x43BF8` write (`sub_43B6C`) | read/write | index unresolved (`2*i`, four iterations) |
| `+0x130` | `FFFF1AC0` | `0x43AE8` read, `0x43AF0` write (`INT_DMAC2_DEI2`); `0x43BF4` write (`sub_43B6C`) | read/write | index unresolved (`2*i`, four iterations) |
| `+0x13E` | `FFFF1ACE` | `0x42ADA`, `0x42B3A`; `0x43514`, `0x4354E`, `0x435CA`; `0x437DC`, `0x43830`, `0x4384A` | read/write | 5 resolved byte sites; 3 selector-indexed word sites unresolved |
| `+0x14C` | `FFFF1ADC` | `0x4313E`, `0x43724`, `0x4399E`, `0x43A6E`, `0x43AFA`, `0x43B02`, `0x43BB0`, `0x43C0E` | read/write | all resolved, 1-byte |
| `+0x150` | `FFFF1AE0` | `0x4328C`, `0x437AA` | write | resolved 4-byte, stride 4, eight slots |
| `+0x170` | `FFFF1B00` | `0x43624` | write | resolved, in an eight-iteration loop |
| `+0x180` | `FFFF1B10` | `0x43628` | write | resolved, same loop (`@(h'10,r2)`) |
| `+0x248` | `FFFF1BD8` | `0x433E2`, `0x433F4`, `0x43422` | read | selector-indexed, unresolved (`4*selector`) |

Notes that matter for later work:

- `+0x50` and `+0x90` are written by `sub_425B0` in one loop at a four-byte stride. They are the two 16-entry U32 work arrays.
- `+0x12E` and `+0x130` are **not** independent channels. Both are four-entry sliding accumulators written at `base + 2*i`; `+0x130` is the second half of the same construct opened at `+0x12E` (bases `0x1ABE` and `0x1AC0`). Treat them as one overlapping window unless stronger evidence separates them.
- `+0x14C` is the fully resolved byte. It is initialized at `0x4399E` (through the structure pointer, GBR=`FFFF896C` at that site) and advanced at `0x43B02`.
- `+0x170` and `+0x180` are one 32-byte selector block written eight words at a time: `mov.w r5,@r2` and `mov.w r0,@(h'10,r2)`, `r2 += 2`.
- `+0x248` holds 4-byte entries read at `FFFF1BD8 + 4*selector`. Only reads are present in the static census; no direct writer was found.

## 5. Corrections and boundaries

1. **Direct-EA census is not sufficient here.** The corrected xref is accurate and complete for literal effective addresses, but returns zero rows for all 14 windows. A future reader must not conclude that these cells are unused. The xref result and the listing-anchored result must be read together.
2. **Bank writes have no instruction.** Any claim that an instruction writes `FFFF885C..FFFF895B` contradicts the DMA configuration.
3. **Bank reads are argument-relative.** `sub_425B0` receives the selected bank in `r4`; the absolute base is whichever of `FFFF885C`/`FFFF88DC` the handler passed. No static row can pick one.
4. **No path was found for `FFFF1990+0xDE` as a simple GBR displacement.** The writes are built by immediate arithmetic on a register that holds `FFFF1990` (`mov #0xEE`, `add #-0x10`, `extu.b`), which is why the annotated listing shows `@r6`/`@(2,r6)` rather than `@(h'DE,gbr)`.
5. **Overlapping windows preserved.** `+0x12E`/`+0x130` are reported at their separate bases with unresolved indexes, not merged.
6. **Function attribution.** The `function` column is the nearest preceding function-entry label. The output writer `0x4277A` therefore carries `sub_4269C` although its true entry is the unnamed `0x426DC` (the sibling of the `0x42838` entry). This does not change the PC or the span.
7. **Not established:** any physical sensor, unit, frequency, RPM/load meaning, cylinder assignment, actuator role or calibration semantic for either bank or any state field. The `0x42838` entry and the `loc_42994` `0x9C2E/0x9DAE` path remain separate; nothing here merges them.

## 6. Reproduction

```bash
python tools/wo90278_corrected_ea_inventory.py --lst "<pinned lst path>"
python tools/wo90278_listing_access_reconcile.py --lst "<pinned lst path>" --rom "VERSA f501.bin"
python tools/wo90278_build_inventory.py
```

Observed output: `xref_rows=22308`, `xref_rows_in_windows=0`, `inventory_rows=45`, `unique_pcs=43`, `opcode_match={'MATCH': 45}`.

## 7. Deliverables

- `EVIDENCE/EL19A_WO90278_CORRECTED_EA_INVENTORY_V1.tsv` — 45 rows, 23 columns, one row per retained site and window.
- `EVIDENCE/EL19A_WO90278_LISTING_ACCESS_RECONCILE_V1.tsv` — intermediate listing pass (kept for audit).
- `tools/wo90278_corrected_ea_inventory.py`, `tools/wo90278_listing_access_reconcile.py`, `tools/wo90278_build_inventory.py`.

*Generated for WO90278. RECORD_ONLY.*
