# EL19A bounded qualification-helper and RAM-sequence trace — 2026-12-27

## Scope

Read-only continuation of the five-minute reconnaissance of ROM slice `0x78F00–0x7BF00`. This note records the helper contracts, corrected RAM offsets, the conditional reset writer and the producer-side boundary reached so far. It does not assign a physical signal, sensor, actuator, combustion event, or DTC identity.

Target: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N. Source listing: pinned annotated V3 NEXT6_16 listing (SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`).

**Revision note:** this version corrects the earlier in-repository offset descriptions. The exact read windows are distinguished from their reference words, and the shared `sub_79612` callsites are listed separately.

## Confirmed helper inputs and behavior

### `sub_79688`

- Caller supplies a candidate in `r4`.
- Reads the reference UWORD at `U16[FFFF2D2C+0xA4]`.
- Tests four further UWORDs at `+0xA6`, `+0xA8`, `+0xAA`, and `+0xAC`. The five-word block therefore spans `+0xA4..+0xAC`, with the reference word separate from the four tested entries.
- Uses coefficient bytes at ROM `0x8C34–0x8C35` (`0x40`, `0x0D`), corresponding to 64/256 (25%) and 13/256 (about 5.08%).
- Rejects a candidate greater than the reference.
- The four sequence entries are tested against a two-sided exclusion band: values in the middle band are rejected; values below the lower boundary or at/above the upper boundary pass the per-entry test.
- Returns a Boolean result. It does not populate or modify the source sequence.

### `sub_796F8`

- Caller supplies a candidate in `r4`.
- Reads the reference UWORD at absolute address `FFFF2DDA`, which is `FFFF2D2C+0xAE`.
- Reads the four paired-sum operands at `FFFF2DDC`, `FFFF2DDE`, `FFFF2DE0`, and `FFFF2DE2` (base offsets `+0xB0`, `+0xB2`, `+0xB4`, and `+0xB6`). The five-word block spans `+0xAE..+0xB6`.
- Uses ROM coefficient bytes `0x8CDD–0x8CDE` (`0xE6`, `0x1A`), corresponding to 230/256 (about 89.84%) and 26/256 (about 10.16%).
- Rejects a candidate greater than the reference.
- Forms paired sums `S1 = U16[+0xB0] + U16[+0xB6]` and `S2 = U16[+0xB2] + U16[+0xB4]`, then applies asymmetric upper/lower-bound conditions to the two sums. It is a paired-sum relationship test, not four independent threshold checks.
- Returns a Boolean result. It does not populate or modify the source sequence.

## Related five-word reducer: `sub_79612`

`sub_79612` accepts a source pointer in `r5` and an output pointer in `r4`. It consumes five consecutive UWORDs from the supplied source pointer and reduces them into byte-sized bounded summary values.

The observed callsites pass three distinct source bases:

| Call PC | Source pointer passed in `r5` | Role in this trace |
|---|---|---|
| `0x78550` | `FFFF2D2C+0xC2` | fifth-word group beginning at +C2 |
| `0x78800` | `FFFF2D2C+0xCC` | fifth-word group beginning at +CC |
| `0x78E68` | `FFFF2D2C+0xA4` | the same five-word block whose first word is the `sub_79688` reference |

Thus, `sub_79612` **does** consume the `+A4..+AC` block at `0x78E68`; it is also reused for the separate `+C2..+CA` and `+CC..+D4` blocks. Do not treat all three source sequences as one array.

## Conditional reset writer and producer-side status

`sub_77608` is called from the periodic task sequence at `0x707CC`. Within its guarded reset path, the loop at `0x77756–0x77786` executes five iterations and writes zero UWORDs, at a two-byte stride, to four separate five-word groups:

- `FFFF2D2C+0xA4..+0xAC`
- `FFFF2D2C+0xAE..+0xB6`
- `FFFF2D2C+0xC2..+0xCA`
- `FFFF2D2C+0xCC..+0xD4`

The zero value is established in the routine before the loop. The loop is not an unconditional per-pass initializer: entry to this block is state-gated at `0x77624–0x7763A` (ROM control byte `0x1284A.bit7` and RAM state byte `FFFF362D.bit1`). It is therefore a conditional clearing/reset writer, not evidence that the sequences are always zeroed on every periodic pass.

The later guarded branch beginning at `0x77B20` is a separate initialization block inside `sub_77608`; it does **not** constitute a second clearing of the `+A4..+B6` groups. The four groups listed above are cleared together by the earlier `0x77756` loop.

No non-zero producer or repopulating copy into these four five-word groups has been positively identified in this bounded continuation. This is an OPEN producer boundary, not proof that no indirect, computed-pointer, alias, or bulk-copy writer exists elsewhere.

The nearby `sub_7754C` path initializes other fields and copies a separate five-word sequence to `FFFF2150+0x6F4`; it does not establish a producer for any of the four `FFFF2D2C` groups.

## Interpretation and confidence

- **High confidence:** reference and entry offsets for `sub_79688` and `sub_796F8`; the three observed `sub_79612` source-pointer callsites; and the four five-word groups conditionally zeroed by `sub_77608`.
- **High confidence:** both qualification helpers are read-only with respect to their input sequences; `sub_79612` is a reader/reducer rather than a source producer.
- **Moderate confidence:** arithmetic interpretation as fractional exclusion-band and paired-sum tests; retain the instruction-level implementation as authority if later callers expose additional signedness or range constraints.
- **Open:** non-zero source producers, sample cadence, units, physical signal, diagnostic association, and whether the sequences represent samples, event history, or another staged data structure.

Do not label this as a sensor monitor, knock detector, injector/ignition event buffer, or specific DTC pathway without producer and endpoint evidence.

## Next bounded hop

Trace the non-zero writer/copy path for the four distinct five-word groups, beginning with the `sub_79612` callsites and checking direct stores, indexed stores, pointer-based stores, and block-copy helpers. Keep the groups separate unless an actual shared writer or copy path is demonstrated. Resolve the surrounding candidate/reference and counter sources only where they provide a concrete bridge to those writers.

## Change control

RECORD_ONLY. No ROM, annotated listing, XML/XDF, A2L, calibration values/scalings, scanner/tooling, zone boundaries, or work-order lifecycle changed.
