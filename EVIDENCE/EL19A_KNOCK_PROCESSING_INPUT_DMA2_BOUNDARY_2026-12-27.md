# EL19A knock-processing input / DMA2 boundary — 2026-12-27

## Scope

Bounded follow-up to the confirmed per-cylinder knock-strength pipeline. Target: identify the producer of the eight-word input used by `sub_436F6`, and test whether the DMA2 result at `FFFF895C` feeds it. This is static analysis of the pinned EL19A listing; no live RAM capture was available.

## Confirmed chain at the consumer end

- `sub_436F6` (`0x436F6)) is called in the per-cylinder processing sequence. It updates per-cylinder history and constructs an eight-element difference vector in the GBR-relative block beginning at `FFFF1AE0`; `sub_4329A` then filters/orders/aggregates those differences into `FFFF1BD8 + 4*cylinder`.
- `sub_433B4` consumes that aggregate and generates the paired lower/high representations. The established arithmetic relation remains `high = low + 0x80000000`.
- The subsequent comparator tests the high representation against the cylinder-specific threshold and updates a per-cylinder bit flag. This is consistent with the forum's vKS/vKSR description, but the source signal units and physical calibration remain unknown.

## DMA2 candidate examined

- `sub_4270A`/its helper path includes `sub_4269C), which reads source longwords from the GBR-relative data block at `FFFF1990 + 0x50 + 4*index`, applies a coefficient and writes eight interpolated UWORD results to `FFFF895C + 2*index`. A second related routine, `sub_42838`, uses a distinct source/configuration pair and likewise writes eight interpolated UWORD results to `FFFF895C`.
- The interrupt-side path around `0x43A94–0x43B02` calls `sub_42838`, then consumes the eight UWORD results at `FFFF895C) in a loop and adds them into other working buffers. The adjacent code also updates a count/state byte under the `FFFF1990` GBR block.
- This establishes that `FFFF895C` is a calculated eight-element interpolation/result buffer used by an interrupt-side accumulation path. It is not, by itself, proof of a DMA peripheral transfer or of a knock-sensor sample array. The earlier shorthand “DMA2 result” is therefore retained only as a lead, not a confirmed peripheral attribution.

## Link test result

- The reviewed interrupt-side consumer does not establish a def-use edge from `FFFF895C` into the current eight-word source block used by `sub_436F6).
- The target listing's absolute RAM data map marks `FFFF1A5E), `FFFF1A6E), and `FFFF1AE0` as RAM locations, but those labels alone do not identify their runtime producer or physical meaning.
- The exact producer of the current measurement/source words feeding the difference calculation remains unresolved. The prior claim that the DMA2 buffer at `FFFF895C` is the likely source is not promoted.

## Current interpretation and next discriminator

The knock-processing chain is strongly supported from the eight-difference vector through the per-cylinder aggregate, paired vKSR/vKS-like values, and slice-threshold comparison. The acquisition/source boundary is still open. The next useful bounded trace is to follow the actual writes into the current eight-word source block used by `sub_436F6` (not merely references to the RAM address), then check whether the ISR accumulation destination is one of those exact words. Until that join is proven, do not label `FFFF895C` as the knock sensor input or assign ADC units.

## Change control

RECORD_ONLY. No ROM, disassembly, A2L, XML/XDF, calibration values, axes/scalings, scanner/tooling, or work-order lifecycle changed.
