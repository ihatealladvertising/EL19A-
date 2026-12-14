# EL19A WO90278 — FFFFB62A descriptor-copy first-use correction (V18)

**Status:** ADDITIVE CORRECTION / RECORD_ONLY. WO90278 remains **IN_PROGRESS / P1**.
**Target:** `VERSA f501.bin` · SH705822N · FID `8CMCKRN5`
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**ROM Git blob:** `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267`
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Execution:** RECORD_ONLY. ROM/LST and existing evidence were read only; no calibration, XML, workbook, Findings, or tool source changed.

## 1. Result

The previous first-use-unknown disposition for `FFFFB62A` is superseded.

The pinned Path B entry handler calls `sub_24EA8` at `0x25066`. That helper copies a ROM descriptor block from `0x16CD0` into RAM beginning at `FFFFB61C`. The word at destination offset `+0x0E` is therefore populated from ROM offset `0x16CDE`.

A fresh byte-level read of the hash-pinned ROM confirms:

- `ROM[0x16CD0..0x16CF3]` is 36 zero bytes.
- `ROM[0x16CDE..0x16CDF] = 00 00`.
- `FFFFB62A = FFFFB61C + 0x0E`.

Therefore the startup copy writes:

`U16[FFFFB62A] = U16[0x16CDE] = 0x0000`.

This is an explicit target-ROM startup seed, not an assumption about reset-default or retained RAM.

## 2. Exact source-to-destination derivation

The existing closed WO65055 trace establishes the descriptor tuple and copy loop:

| Descriptor | Value |
|---|---:|
| ROM `0x13B20` — RAM destination start | `FFFFB61C` |
| ROM `0x13B24` — RAM destination end (exclusive) | `FFFFBA64` |
| ROM `0x13B28` — source start | `00016CD0` |

`sub_24EA8` sets GBR to `0x13B00`, loads these descriptor values, and copies big-endian longwords from source R5 to destination R6. The copy loop is at `0x24F08–0x24F22`; both pointers advance by four until destination reaches `FFFFBA64`.

The arithmetic is exact:

- `FFFFB62A - FFFFB61C = 0x0E`.
- `0x16CD0 + 0x0E = 0x16CDE`.
- The target word lies in the longword copied from source `0x16CDC..0x16CDF`.
- All four bytes of that source longword are zero; in particular, the target UWORD bytes are `00 00`.

The copy span is `0x448` bytes (274 longwords), so the target word is within the copied extent.

The byte check was made against the repository ROM object whose Git blob is the same pinned blob recorded above. The exact bytes are also recorded in the TSV ledger.

## 3. Path B execution order — seed precedes ATU31 eligibility

The relevant Path B order is:

1. `Poweron_Reset` computes `0xFE` and takes the TRAPA #`0x3E` path (V12).
2. `alt_Poweron_Reset` jumps to `INT_TRAPA62` at `0x25004` (V7).
3. `INT_TRAPA62` calls `sub_24EA8` at `0x25066`. The descriptor copy therefore writes `U16[FFFFB62A]=0`.
4. The handler then calls `sub_24E42` at `0x2506A` and `sub_24F42` at `0x2506E`.
5. Later, at `0x2508A`, it calls `sub_24D98` → `sub_246EC`. That setup includes `sub_259C4`, which writes IPRF=`0x6FFF`; ATU31/IMI3A priority is 6 (V13).
6. At `0x2508E–0x25094`, `INT_TRAPA62` lowers SR IMASK before polling `FFFF8641.bit0`. The first eligible ATU31 invocation therefore occurs after the `0x25066` descriptor copy.

The zero seed is consequently established before the first eligible `INT_ATU31_IMI3A) counter read at `0x20444`. The former need for an unidentified loader/retained-RAM value to explain this counter's first-use seed is removed for the pinned Path B sequence.

## 4. First handshake consequence

The existing ISR trace remains controlling:

- `0x20444` reads `U16[FFFFB62A]`.
- `0x2044C` writes the incremented word.
- The incremented value is compared with `0x000A`.
- On equality, the handler sets `FFFF8641.bit0` (and bit 4), then performs its existing counter-reset operation at `0x20492`.

With the startup seed established as zero, and absent an intervening untraced writer, the first handler invocation observes zero, increments to one, and the handshake condition is reached on the **tenth ATU31 handler invocation**. This establishes an invocation count, not an elapsed time or event cadence.

## 5. Computed-copy and DMA writer reconciliation

### Positive computed CPU writer

`sub_24EA8` is the previously unaccounted-for base-relative/block-copy writer. A direct-EA RAM xref can list the ISR's fixed `FFFFB61C+0x0E` accesses while missing this copy loop because its store address advances through destination register R6. V6's three-row direct-access census remains valid for what it measured; its interpretation as the complete pre-first-event initializer census is superseded.

### Known DMA destination

WO90278's DMAC2 trace resolves the programmed destination as:

`FFFF885C + 0x80 × U8[FFFF1A6C]`

with the observed selector choosing `FFFF885C` or `FFFF88DC`. The 0x80-byte banks do not overlap `FFFFB61C..FFFFBA63), and this known DMAC2 capture path is not a writer to `FFFFB62A`.

The earlier V18 direct DMAC-register scan found no literal code references to the DMAC SAR/DAR/DMATCR/CHCR register addresses. The later WO90278 DMAC2 trace resolved one computed register-base path; it does not prove that every possible computed or descriptor-driven channel path is absent. No additional pre-first-event DMA destination covering `FFFFB62A` is identified in the inspected evidence.

### Other known clears

The conditional `sub_2C634` zero-fill interval ends exclusive at `FFFFB614), before the descriptor object beginning at `FFFFB61C); it does not explain this seed. The positive seed comes from the separate `sub_24EA8` descriptor copy.

## 6. Supersession and retained boundaries

This V18 correction supersedes the first-use-unknown statements in V6, V7, V13, V14, V15, and V16 insofar as they conclude that no target-side Path B seed is established. Those older records remain historically valid for their narrower direct-xref, reset-path, priority, callback, and literal-pointer checks.

Still not claimed:

- A globally exhaustive exclusion of every computed CPU alias, DTC path, or non-DMAC2 hardware writer after the `sub_24EA8` copy and before the first ISR.
- That the counter remains zero after subsequent runtime activity.
- A time interval or physical cadence for the ten ATU31 handler invocations.
- Any sensor, actuator, engineering-unit, or calibration semantics.

**Current first-use disposition:** Path B's target-side startup copy seeds `FFFFB62A` to `0x0000` before ATU31 is unmasked. The first handshake threshold is therefore the tenth handler invocation, subject only to an as-yet-unidentified intervening writer. WO90278 remains **IN_PROGRESS / RECORD_ONLY** for its remaining selector/state and output-semantic objectives.

## 7. Reused evidence

- `CONTROL/WO65055.md` — `sub_24EA8` descriptor-copy extent and callsite inventory.
- `EVIDENCE/EL19A_WO90278_ATU31_COUNTER_FIRST_USE_AND_STARTUP_ARM_V6.md` — ISR counter operations and wait-bit condition.
- `EVIDENCE/EL19A_WO90278_RESET_STATE_BYTE_AND_PATH_B_CONFIRMATION_V12.md` — pinned target selects Path B.
- `EVIDENCE/EL19A_WO90278_PATH_B_ATU31_IPRF_PRIORITY_CORRECTION_V13.md` — IPRF priority 6 and setup order.
- `EVIDENCE/EL19A_WO90278_DMAC2_AD2_CAPTURE_HARDWARE_TRACE_V1.md` — known DMAC2 destination expression.
- `EVIDENCE/EL19A_DMAC_AND_COMMAND34_BOUNDARY_V18.md` — historically bounded direct DMAC-register scan.
- Machine-readable ledger: `EL19A_WO90278_FFFFB62A_DESCRIPTOR_COPY_FIRST_USE_CORRECTION_V18.tsv`.

No calibration or ROM payload was changed.
