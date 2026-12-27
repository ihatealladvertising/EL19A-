# EL19A bounded qualification-helper and RAM-sequence trace — 2026-12-27

## Scope

Read-only continuation of the five-minute reconnaissance of ROM slice `0x78F00–0x7BF00`. This note records the helper contracts and the producer-side boundary reached so far. It does not assign a physical signal, sensor, actuator, combustion event, or DTC identity.

Target: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N. Source listing: pinned annotated V3 NEXT6_16 listing (SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`).

## Confirmed helper inputs and behavior

### `sub_79688`

- Caller supplies a candidate in `r4`.
- Reads the reference UWORD at `FFFF2D2C+0xA4`.
- Reads the four-word sequence at `FFFF2D2C+0xA4, +0xA6, +0xA8, +0xAA`.
- Uses coefficient bytes at ROM `0x8C34–0x8C35` (`0x40`, `0x0D`), corresponding to 64/256 (25%) and 13/256 (about 5.08%).
- Rejects a candidate greater than the reference.
- The four sequence entries are tested against a two-sided exclusion band: values in the middle band are rejected; values below the lower boundary or at/above the upper boundary pass the per-entry test.
- Returns a Boolean result. It does not populate or modify the source sequence.

### `sub_796F8`

- Caller supplies a candidate in `r4`.
- Reads the reference UWORD at `FFFF2D2C+0xDA` and four further UWORDs at `+0xDC, +0xDE, +0xE0, +0xE2`.
- Uses ROM coefficient bytes `0x8CDD–0x8CDE` (`0xE6`, `0x1A`), corresponding to 230/256 (about 89.84%) and 26/256 (about 10.16%).
- Rejects a candidate greater than the reference.
- Forms paired sums from the four trailing words and applies asymmetric upper/lower-bound conditions to the two sums. It is a paired-sum relationship test, not four independent threshold checks.
- Returns a Boolean result. It does not populate or modify the source sequence.

## Related consumer

`sub_79612`, reached in the same surrounding subsystem, accepts a pointer to a five-UWORD sequence and reduces it into byte-sized bounded summary values in the `FFFFA378+0x465` neighborhood. At the observed call, the pointer is `FFFF2D2C+0xA4`. This confirms that the first sequence has another consumer; it does not identify its producer or physical meaning.

The nearby `sub_7754C` initialization path initializes other fields in the same RAM structure and copies a separate five-word sequence to `FFFF2150+0x6F4`. That is not evidence that it writes either sequence examined by these helpers.

## Producer-side status

No direct writer for either `FFFF2D2C+0xA4..+0xAA` or `FFFF2D2C+0xDA..+0xE2` has been established in this bounded pass. Bulk-copy, indirect-pointer, and upstream callback paths remain open. The candidate/reference at `FFFF2150+0x246`, the independent counters `FFFF2150+0x700` and `+0x56F`, and state/mode gates in `FFFFB5E6` remain part of the surrounding qualification logic.

## Interpretation and confidence

- **High confidence:** helper input addresses, read-only behavior, coefficient bytes, Boolean return role, and the existence of the additional `sub_79612` consumer.
- **Moderate confidence:** arithmetic interpretation as fractional bounds and the middle-band / paired-sum acceptance descriptions; retain the instruction-level implementation as authority if later callers expose signedness or range constraints.
- **Open:** source producers, sample cadence, units, physical signal, diagnostic association, and whether the sequence represents samples, event history, or another staged data structure.

Do not label this as a sensor monitor, knock detector, injector/ignition event buffer, or specific DTC pathway without producer and endpoint evidence.

## Next bounded hop

Trace the upstream writer/copy path for both RAM sequences, beginning with their full-width addresses and checking direct stores, indexed stores, pointer-based stores, and block-copy helpers. Then establish the producer of the caller candidate/reference and the two counters. Keep the two sequences separate unless an actual shared writer or copy path is demonstrated.

## Change control

RECORD_ONLY. No ROM, annotated listing, XML/XDF, A2L, calibration values/scalings, scanner/tooling, zone boundaries, or work-order lifecycle changed.
