# EL19A WO90278 — target reset-path selection and ATU31 priority dependency (V10)

**Status:** ADDITIVE RECORD_ONLY reconciliation; WO90278 remains **IN_PROGRESS**.
**Target:** `VERSA f501.bin` · SH705822N · FID `8CMCKRN5`
**ROM size:** 1,048,576 bytes
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**ROM Git blob:** `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267`
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Execution:** RECORD_ONLY. ROM/LST/A2L/XML/workbook/Findings/tool source unchanged.

## 1. Reset-path discriminator resolved for the pinned ROM

The exact bytes at the two reset-dispatch data locations were read from the hash-pinned target ROM:

| ROM offset | Bytes | Decoded value |
|---|---|---|
| `0xFFF80` | `01 FF FF FF` | `0x01FFFFFF` |
| `0xFFF84` | `4E 48 55 F9` | `0x4E4855F9` |

V7 records the `Poweron_Reset` decision at `0x2698–0x26BC`: the signature at `0xFFF84` is compared with `0x4E4855F9`; when it matches, execution takes the remaining TRAPA route at `0x26BC`. The `0xFFF80.bit0` test is reached only on the signature-mismatch branch and is therefore not the controlling predicate for this ROM image.

Because the target's stored signature exactly matches the comparison constant, the static ROM selects **Path B**:

`Poweron_Reset → TRAPA #0x3E → alt_Poweron_Reset (0x21A9C) → INT_TRAPA62 (0x25004)`

This supersedes the V7/V8/V9 statement that Path A versus Path B remains unknown for the pinned target image. The branch result is a static property of this ROM image; it does not claim that every ECU image or modified copy has the same result.

## 2. Consequence for selector initialization

Path B does not execute `sub_2AA4 → sub_275C → sub_28EE`. Therefore the Path A fill values and Path A status-7 seed closure cannot be used as first-use evidence for this target's selected path.

The initial values of `FFFF85C4`, `FFFF866D`, `FFFF866F`, `FFFF8682`, `FFFF8684`, `FFFF10F0`, `FFFF1101`, `FFFF1146`, and the ATU02 status state remain unestablished by the Path B ROM-side chain reviewed so far. V9's full-byte map windows and 256-slot DAD6 addressability remain structural facts, not proof that the runtime selector actually visits every mapped output.

## 3. Newly isolated ATU31 interrupt-priority dependency

The Path B wait loop polls `FFFF8641.bit0`. V5/V6 establish that `INT_ATU31_IMI3A` sets this bit only after its UWORD counter at `FFFFB62A` is incremented to ten, then resets that counter.

The SH7058 Hardware Manual establishes the relevant interrupt-controller facts:

- ATU31 / IMI3A is vector 120 and uses IPRF bits 15–12 (Table 7.3, printed page 109).
- IPRF bits 15–12 select ATU31's priority (Table 7.4, printed page 116).
- IPRA–IPRL initialize to `0x0000` on power-on reset; priority level zero masks the source (Sections 6.4.2 and 7.3.1, printed pages 94 and 116).

The target-side setup already traced in V6/V14/V15 has the following relevant IPR effects:

- `sub_259C4`, called by `INT_TRAPA62 → sub_24D98 → sub_246EC`, writes IPRC=`0xF7F8` and IPRD=`0xFF8A`. These configure ATU02 priority 8 and ATU12 priority 10.
- The published V15 direct-base IPR writer ledger lists the full-register clears in `sub_283E` and `sub_31070`, the IPRC/IPRD writes in `sub_259C4`, and the limited IPRD-high-nibble write in `sub_DD0`. It does not identify a nonzero IPRF/ATU31 priority write.
- Path B does not run the Path A `sub_2AA4 → sub_283E` clear. The `sub_259C4` writes do not set IPRF[15:12].

**Resulting dependency:** on a true power-on-reset state, absent a prior loader/boot-stage write or an untraced computed/alias writer, ATU31 remains at priority zero and its interrupt is masked. The currently documented Path B ROM setup therefore does not, by itself, prove that `INT_ATU31_IMI3A` can run to release the `FFFF8641.bit0` wait. This is a specific unresolved handoff dependency, not proof that the wait is impossible: loader-side IPRF setup, retained state under a non-POR reset, or an untraced writer could satisfy it.

## 4. What this does and does not settle

**Resolved:**
- The pinned target ROM's signature selects Path B under the recorded branch equations.
- Path A's `sub_275C` initialization cannot be applied to the selected Path B route.
- ATU31/IMI3A's priority field is IPRF[15:12], distinct from the IPRC/IPRD fields configured by `sub_259C4`.
- The current published IPR writer ledger does not establish a target-ROM IPRF nonzero assignment.

**Still unresolved:**
- Whether the ECU's loader/boot stage sets IPRF[15:12] before entering this ROM path.
- Whether the relevant start is a power-on reset or a reset mode that retains IPR state.
- Any computed, indirect, table-driven or alias write to IPRF not covered by the V15 direct-base ledger.
- Whether ATU31 actually reaches ten before/while ATU02/ATU12 execute, and therefore whether a bounded F2 seed precedes the unchecked status-0B F2 consumer.
- Path B first-use F2/selector values and the runtime selector subset.

## 5. Next bounded discriminator

Follow only the loader-to-ROM handoff for the reset mode selected by the pinned signature, with two explicit checks:

1. Find the actual pre-entry write (if any) to IPRF[15:12] / `FFFFED0A`, and establish whether it survives until `INT_TRAPA62` unmasks interrupts.
2. Establish whether the boot mode preserves IPR state or performs a power-on reset that initializes IPRA–IPRL to zero.

If the loader image or an entry-state capture is unavailable, record the IPRF dependency as externally unresolved and do not widen into SCI/parser work. Once ATU31 eligibility is established, return to the narrow ATU31-versus-ATU02/ATU12 first-event ordering question.

No physical units, sensor identity, actuator role, calibration identity, or selector maximum is promoted. WO90278 remains **IN_PROGRESS / RECORD_ONLY**.
