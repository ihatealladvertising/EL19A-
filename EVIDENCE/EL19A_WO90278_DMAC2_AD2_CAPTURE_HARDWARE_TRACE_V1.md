# EL19A WO90278 — DMAC2 / A-D2 capture hardware trace (V1)

**Status:** ADDITIVE RECORD_ONLY hardware-boundary checkpoint. WO90278 remains OPEN / IN_PROGRESS.
**Target:** Nissan Versa f501.bin · 1 MiB · SH705822N · FID 8CMCKRN5
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Pinned annotated listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`
**Listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Execution mode:** RECORD_ONLY. No ROM, LST, A2L, calibration XML, workbook, tuning value, or analysis-tool source changed.

## 1. Reconciliation and scope

This checkpoint follows Gemini's WO90278 sequence and resolves the specific DMAC2/A-D2 hardware-boundary discriminator. It is additive to the existing Gemini-led trace:

- `EVIDENCE/EL19A_GEMINI_FFFF1990_DMA_CAPTURE_AND_INDEXED_STATE_TRACE_V1.md`
- `CONTROL/WO90278.md`
- `CONTROL/WO65063.md` (buffer-pointer roots)
- `CONTROL/WO65120_function_call_summary.tsv` and `EVIDENCE/WO65120_isr_dispatch_map.tsv` (interrupt dispatch)
- `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv` (corrected effective addresses and opcode validation)
- `EVIDENCE/EL19A_DMAC_AND_COMMAND34_BOUNDARY_V18.md` (earlier bounded direct-literal scan)

The intervening pushes were preserved: commit `0822c8e2b4fa09dadd44480860b3cfad28ba40c9` added loop-closure/hardware-map evidence, and `1ba2dbb3b83a3c199f793b23bd89c9b332c79ae0` added the Nissan/Renault corpus sweep. Neither changes the WO90278 source evidence or its governing scope.

WO90271 / `FFFF3348` remains separate and untouched. No calibration definition or ROM edit is part of this checkpoint.

## 2. Target-side DMAC2 programming

### 2.1 Channel register base and values

At `sub_43964` (entry `0x43964`), the firmware computes the DMAC channel-2 register base `FFFFECE0` and writes the following fields. The rearm construction at `0x43B30–0x43B4A` rebuilds the same source/destination/count/control configuration using the current bank selector.

| Register | Address | Value / expression | Meaning |
|---|---:|---|---|
| SAR2 | `FFFFECE0` | `FFFFF840` | A/D result-byte source base |
| DAR2 | `FFFFECE4` | `FFFF885C + 0x80 × U8[FFFF1A6C]` | Selected RAM bank destination |
| DMATCR2 | `FFFFECE8` | `0x80` | 128 byte-sized transfer units |
| CHCR2 | `FFFFECEC` | `0x010D110D` | A/D2 request, incrementing byte burst, source reload, interrupt, channel enabled |

The interrupt path disables the active channel before processing/rearming by writing `CHCR2=0x010D1108` (same control fields, `DE=0`). It then sets the next destination and writes `0x010D110D` again when rearming.

### 2.2 CHCR2 decode

Using the SH7058 hardware-manual CHCR2 bit definitions:

| Field | Encoded value | Decoded setting |
|---|---:|---|
| RO (bit 24) | 1 | Reload SAR2 initial source address after four transfer units |
| RS (bits 20–16) | `01101` | On-chip A/D2 request |
| SM (bits 13–12) | `01` | Increment source by one byte |
| DM (bits 9–8) | `01` | Increment destination by one byte |
| TS (bits 5–4) | `00` | Byte transfer (8-bit unit) |
| TM (bit 3) | 1 | Burst bus mode |
| IE (bit 2) | 1 | Completion interrupt enabled |
| TE (bit 1) | 0 | Transfer-end flag clear in programmed value |
| DE (bit 0) | 1 | Channel enabled |

The `RS=01101` code is the A/D2 request source. The register map in the pinned listing places `DMAOR` at `FFFFECB0` and the channel-2 register group at `FFFFECE0–FFFFECEC`.

### 2.3 Global DMAC enable is also programmed

The global enable is not inferred from the channel register:

- `sub_246EC` calls `sub_25898` at `0x24712–0x24716`.
- `sub_25898` loads the address `FFFFECB0` (`DMAOR`), loads the value `1`, and writes the word in the RTS delay slot at `0x2589E`.
- On the SH7058 DMAOR definition, bit 0 is `DME`; writing `1` sets the global DMAC enable.

This resolves the earlier V18 bounded negative correctly: V18 found no obvious direct literal reference to the FFFFECxx register addresses. The new target trace resolves the computed register-base paths in `sub_43964` and the separate global-enable setup in `sub_246EC → sub_25898`. It does not require changing or rewriting V18's historically bounded search result.

## 3. A/D2 converter configuration

At `sub_43964` (around `0x439DE–0x439E6`), the firmware programs the A/D2 registers:

| Register | Address | Firmware value | Effect |
|---|---:|---:|---|
| ADCSR2 | `FFFFF858` | `0x59` | A/D2 interrupt enable, ADM=`01`, CH=`001` |
| ADCR2_B | `FFFFF859` | `0x10`, then `0x3F` | First clears ADST while retaining continuous-scan setting; then sets ADST and starts conversion |

The SH7058 manual calls ADM=`01` the **four-channel scan mode**. The A/D2 channel-selection table for CH=`001` selects **AN24 and AN25**; do not read the mode name as proof that all four pins AN24–AN27 are selected. The target's control byte is therefore consistent with A/D2 continuously scanning the AN24/AN25 pair and requesting DMA transfers from A/D2.

The result-register mapping is:

| Input | Result register | Byte addresses used by the byte-sized DMA |
|---|---|---|
| AN24 | ADDR24 (16-bit result) | `FFFFF840–FFFFF841` |
| AN25 | ADDR25 (16-bit result) | `FFFFF842–FFFFF843` |

This identifies the on-chip ADC channels selected by the firmware. It does **not** identify the board-level vehicle sensor or signal wired to either analog input.

## 4. Transfer geometry and buffer layout

The programmed DMATCR2 value is `0x80` (128 byte transfers). With byte-sized source increment, burst mode, A/D2 on-chip request, and source reload enabled:

1. Each request burst transfers four byte units from `FFFFF840`, `FFFFF841`, `FFFFF842`, and `FFFFF843`.
2. Those four bytes are the high/low byte aliases of the two 16-bit result words ADDR24 and ADDR25.
3. SAR2 reloads to `FFFFF840` after the fourth transfer. Renesas documents that, for on-chip peripheral requests in burst mode with source reload, the next request is accepted after the fourth transfer.
4. `0x80 / 4 = 32` four-byte request groups are written sequentially into the selected `0x80`-byte RAM bank.

This is not a 128-byte linear sweep through a long sequence of A/D result registers. It is 32 repeated four-byte groups from the same two adjacent result registers, with the RAM destination advancing through the selected bank.

### 4.1 Which channel word is consumed

`sub_43964` computes the flag:

`U8[FFFF8971] = (U8[FFFF85D1] >= 0x50)`

The flag is subsequently read by `sub_425B0`:

- Flag `1`: the routine starts at byte offset `0` in each four-byte group and reads the ADDR24 word (AN24).
- Flag `0`: it starts at byte offset `2` and reads the ADDR25 word (AN25).

The loop reads 16 selected words from the first `0x40)-byte half of the selected bank and 16 from the second half beginning at `+0x40`. The two alternative word lanes are therefore selected structurally by `FFFF8971`; no physical sensor label is assigned.

## 5. Ping-pong bank handoff

The software bank selector is `U8[FFFF1A6C]`, initialized to zero by `sub_43964` through the `FFFF1990) structure pointer. Importantly, at the initialization stores the function's GBR is `FFFF896C`; those stores are through the separate `FFFF1990) pointer, not GBR-relative accesses. This retains the correction already made in commit `ddec491173df989a017f4eda989248658bc582d7`.

The bank pointer is:

`bank_destination = FFFF885C + 0x80 × U8[FFFF1A6C]`

The two bank bases are `FFFF885C` and `FFFF88DC`.

In the `INT_DMAC2_DEI2` path:

- The interrupt stops the A/D2/DMAC request path before handing off the completed bank.
- On the eligible status path, it toggles `FFFF1A6C`.
- It passes the previously selected bank pointer to the separate buffer-conversion entry at `0x42838`.
- The rearm path at `0x43B30–0x43B4A` rebuilds SAR2, DAR2, DMATCR2 and CHCR2 for the newly selected (alternate) bank.

This is a two-bank ping-pong arrangement: one bank is handed to the conversion routine while the next acquisition is armed against the other bank. The `0x42838) entry is not the `loc_42994) paired `0x9C2E/0x9DAE) dispatcher path; those remain separate entries despite the broad IDA function extent.

## 6. FFFF1ADA is not a timer in this path

`sub_43B6C` reads the channel-2 remaining transfer count from `DMATCR2` (`FFFFECE8`) and computes:

`delta = (0x80 - DMATCR2_remaining) >> 2`

It adds `delta` to the UWORD at `FFFF1ADA` and clamps the result at `0x100`. Because the count is byte transfers and each request burst is four byte units, the delta is the completed four-byte request-group count represented by the remaining DMA count. It is a DMA-progress/index calculation here, not a measured elapsed-time value.

Separately, the `INT_DMAC2_DEI2` path advances `FFFF1ADA` by `0x20` on its bank-toggle path. The complete meaning of this accumulator across the larger selector-processing state machine remains open; this report records the two observed update paths without assigning a physical time or unit.

## 7. Eight output words: structure resolved, physical meaning remains open

The selected `0x80`-byte bank is passed to `0x42838` and consumed by `sub_425B0`. The routine stages two 16-entry U32 work arrays at:

- `FFFF1990 + 0x50 = FFFF19E0`
- `FFFF1990 + 0x90 = FFFF1A20`

Pairwise sum/difference operations and later ROM-table-weighted processing produce eight UWORD outputs at `FFFF895C..FFFF896B`. The DMA and converter configuration now explain the two input-word lanes selected from the capture groups. They do not explain a defensible vehicle-level semantic for the eight derived values.

**No physical unit, sensor identity, frequency, RPM/load interpretation, cylinder assignment, actuator meaning, or calibration semantic is asserted.** Those claims remain gated on additional target-side code/dataflow evidence.

## 8. Corrected-RAM-xref provenance and limits

The WO65803 corrected export is used with its `corrected_ea`, `access_span`, and `opcode_validation` fields. Gemini's recorded run reports:

| Metric | Result |
|---|---:|
| Corrected export rows | 22,308 |
| Effective addresses corrected | 4,692 |
| Non-byte displacement paths affected | 4,822 |
| Raw-opcode PC concordance | 306,688 / 306,688 |
| Anchor checks | 12 / 12 |
| Historical parity against WO65118 | **NOT RUN** |

The last item remains an explicit limitation. The corrected export is suitable for query-specific target access checks, but its historical parity was not run in the recorded generator session. The computed DMA destination pointer is also not a fixed literal write address; do not mistake a direct-EA xref census for proof that no computed or indirect bank writer exists.

## 9. WO90278 disposition

**Resolved in this checkpoint:**
- DMAC2 SAR2 source, DAR2 destination expression, DMATCR2 count and CHCR2 mode.
- A/D2 request source and byte/burst/reload geometry.
- Global DMAC enable write through DMAOR.
- A/D2 control byte and the CH=`001` selection of AN24/AN25.
- Two-bank pointer selection, handoff and rearm.
- `FFFF1ADA` remaining-count delta equation and non-timer correction.

**Still open under WO90278:**
- Complete corrected-EA reader/writer inventories for `FFFF885C..FFFF88FF`, `FFFF895C..FFFF8971`, and all requested `FFFF1990) state fields, including initialization/copy/clear paths.
- Full branch equations for `sub_436F6` and the selector/state transitions involving `FFFF85C4` and `FFFF1ADC`.
- Maximum valid selector and full ROM extent of the DAD6 row bank. Keep selector-0 row `0x0DAB6` on `HOLD_STRUCTURAL_CONFLICT_BANK0`.
- Physical interpretation of the eight output values.
- Any further dynamic or indirect writers not covered by the corrected direct-EA extract.

Existing `WO90271` / `FFFF3348` investigation and its children remain separate and untouched. WO90278 remains **IN_PROGRESS / RECORD_ONLY**.

## 10. Primary hardware reference

Renesas, *SH-2E SH7058 F-ZTAT Hardware Manual*, Rev. 3.00 (2004-09), official manual:

https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual

Relevant sections/pages: §10.2.4 CHCR0–3 (pp. 170–174); §10.2.5 DMAOR (p. 175); §10.3.1 DMA transfer flow (p. 177); §10.3.2 on-chip peripheral request modes (p. 179); §10.3.9 source-address reload (p. 191); §17.2.1 A/D result registers (p. 625); §17.2.4 ADCSR2 (p. 633); A/D2 channel-selection table (p. 635); §17.4.2 scan mode (p. 640); §17.5 DMA request (p. 648).

Target-side evidence takes precedence for what this ECU programs; the manual supplies the register and peripheral decoding.
