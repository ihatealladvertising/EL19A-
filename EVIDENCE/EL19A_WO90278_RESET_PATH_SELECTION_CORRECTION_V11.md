# EL19A WO90278 — correction to V10 reset-path selection claim (V11)

**Status:** ADDITIVE CORRECTION / RECORD_ONLY. WO90278 remains **IN_PROGRESS**.
**Target:** `VERSA f501.bin` · SH705822N · FID `8CMCKRN5`
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Execution:** RECORD_ONLY. No ROM/LST/A2L/XML/workbook/Findings/tool source changed.

## 1. Correction — V10 overclaimed the reset branch

V10 stated that the stored signature at `0xFFF84` matching `0x4E4855F9` by itself selects Path B. That statement is **not supported** by the actual dispatch order in `Poweron_Reset` and is withdrawn.

The exact ROM bytes are confirmed:

- `ROM[0xFFF80..0xFFF83] = 01 FF FF FF`
- `ROM[0xFFF84..0xFFF87] = 4E 48 55 F9`

However, the reset routine at `0x264C` evaluates the computed reset-state byte first. Per V7's instruction-level reconstruction:

1. It compares the computed byte with `0xFF`; equality branches directly to `loc_26BE` / Path A.
2. It compares the byte against `0xF0`; the below-range branch also goes directly to `loc_26BE` / Path A.
3. Only when neither earlier branch is taken does it compare the signature at `0xFFF84` against `0x4E4855F9`.
4. If that signature does not match, it tests bit 0 at `0xFFF80`; the set-bit branch goes to Path A.
5. The remaining case reaches `0x26BC`, executes TRAPA #0x3E, and enters Path B.

Therefore the signature match is a **conditional discriminator evaluated after the earlier reset-state tests**, not a standalone selector. The two stored ROM values do not establish the live computed reset-state byte or prove which path is taken at runtime.

## 2. Corrected target disposition

**Path selection for the pinned ROM is unresolved** until the earlier computed reset-state byte and relevant live input/retained-state values are established.

The V7 distinction remains controlling:
- Path A bypasses TRAPA and calls `sub_2AA4 → sub_275C`.
- Path B executes TRAPA #0x3E, transfers through `alt_Poweron_Reset` at `0x21A9C`, and enters the `INT_TRAPA62` wait loop; the observed path does not return to `sub_2AA4`.

Consequently, V10's statements that Path B is the selected path for this image and that Path A initialization is definitely absent at runtime are withdrawn. The Path B ATU31/IPRF dependency remains a valid **conditional** finding: it applies if runtime evidence establishes that Path B is entered.

## 3. What the static ROM establishes

- The stored signature constant and comparison constant match.
- The stored `0xFFF80` byte is `0x01).
- The dispatch ordering and Path A/Path B branch destinations are as described in V7.
- Neither path establishes a first-use value for `FFFFB62A` in the audited target startup code (V6/V7).
- The Path B `INT_TRAPA62` setup writes IPRC/IPRD through `sub_259C4`; the published V15 direct-base IPR inventory does not establish a nonzero IPRF[15:12] assignment.

## 4. Next bounded discriminator

Do not assume Path B while investigating the loader handoff. First obtain evidence for the **computed reset-state byte before the comparisons at 0x2698/0x26A4**, or a runtime trace/register snapshot that records the branch taken.

Only if Path B is established should the next checks be:
1. whether loader/boot code writes IPRF[15:12] / `FFFFED0A` before the wait is armed;
2. whether reset mode retains IPR state or performs a power-on reset;
3. whether any computed/indirect alias writes IPRF after the direct writer census.

If no loader image or runtime state capture is available, leave path selection and the loader/retained-state dependency explicitly unresolved. Do not substitute the static ROM signature for the missing live reset-state evidence.

No selector maximum, physical units, sensor identity, actuator role, or calibration semantics are promoted. WO90278 remains **IN_PROGRESS / RECORD_ONLY**.
