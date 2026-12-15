# EL19A WO90278 — reset-vector and dual-path startup correction (V7)

**Status:** ADDITIVE RECORD_ONLY correction; WO90278 remains **IN_PROGRESS**.
**Target:** `VERSA f501.bin` · SH705822N · FID `8CMCKRN5`
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**ROM Git blob:** `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267`
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Execution:** RECORD_ONLY. No ROM, LST, A2L, XML, workbook, Findings, or tool source changed.

## 1. Corrections to V3 and V6

This note corrects two address/control-flow statements in earlier WO90278 notes:

1. V3's alternate reset address was written as `0x1A9C`. The correct address is **`0x21A9C`**. `0x1A9C` in the pinned LST is an ordinary `mov.b r2,@(r0,r6)` inside `loc_1A94` (raw bytes `06 24`). The intended reference was the upper-bank address `0x21A9C`.
2. V6 described `sub_2AA4` as code reached after the TRAPA handler returns. That is not the control flow. `Poweron_Reset` has a conditional branch directly to `loc_26BE` (which calls `sub_2AA4`) that bypasses the TRAPA instruction. The alternate/TRAPA branch transfers to `alt_Poweron_Reset` and then `INT_TRAPA62`; the observed handler path loops and does not return to `loc_26BE`.

The V3 conclusions about selector-zero bypass, DAD6 rows 1–4, DAB6 hold, and the lack of a global selector maximum remain unchanged. V4/V5/V6 counter, wait-bit, and corrected-xref findings remain, subject to the dual-path timing qualification below.

## 2. Vector table and actual alternate reset entry

The IVT2 base recorded by the firmware metadata is `0x20004). The pinned LST and raw ROM show:

| ROM address | Contents | Interpretation |
|---:|---|---|
| `0x20004` | `00 02 1A 9C` | reset vector points to `0x21A9C` |
| `0x2000C` | `00 02 1A 9C` | alternate manual-reset vector points to `0x21A9C` |
| `0x201FC` | `00 02 1A 9C` | TRAPA #0x3E vector points to `0x21A9C` |

The address is formed from the full 32-bit big-endian pointer `0x00021A9C`; do not truncate it to `0x1A9C`.

At `alt_Poweron_Reset` (`0x21A9C)):

| PC | Operation | Effect |
|---:|---|---|
| `0x21A9C` | `mov.l off_21AA4,r4` | load `FFFF7FFC` |
| `0x21A9E` | branch to `loc_21AA8` | continue setup |
| `0x21AA8` | `mov r4,r15` | set stack pointer to `FFFF7FFC` |
| `0x21AAC–0x21AAE` | load `0x20004`, `ldc r2,vbr` | set VBR to IVT2 |
| `0x21AB0–0x21AB2` | load `0x25004`, `jmp @r2` | jump to `INT_TRAPA62` |

Raw ROM bytes at `0x21A9C–0x21AB3`:
`D4 01 A0 03 00 09 00 00 FF FF 7F FC 6F 43 00 09 D2 02 42 2E D2 02 42 2B`.

The TRAPA #0x3E vector at `0x201FC` has the same pointer, so the special branch in `Poweron_Reset` also transfers to this alternate-reset routine.

## 3. Poweron_Reset has two conditional startup paths

`Poweron_Reset` begins at `0x264C`. It configures `SYSCR1`, reads bytes at `0x8000` and `0x8080), and constructs a reset-state byte in `r6/r2). Its dispatch is:

- At `0x2698–0x269A), compare the computed byte with `0xFF`; equality branches to `loc_26BE`.
- At `0x26A4–0x26A6), compare it against `0xF0`; the below-range branch also goes to `loc_26BE`.
- Otherwise it checks the signature at `0xFFF84` against `0x4E4855F9`. If that does not match, it tests bit 0 at `0xFFF80`; the set-bit branch goes to `loc_26BE`.
- The remaining path reaches `loc_26B8`, loads VBR=`0x20004`, and executes `trapa #0x3E` at `0x26BC`.

Thus there are two distinct paths:

### Path A — normal initialization branch

The conditional branches to `loc_26BE` bypass the TRAPA. This path calls `sub_2AA4` at `0x26BE`. `sub_2AA4` calls `sub_2898` before `sub_275C`; `sub_275C` performs the documented RAM fills, including the `FFFF8500..FFFF889C` region. After `sub_2AA4` returns, `Poweron_Reset` calls `sub_3A0` at `0x26C6`.

`sub_3A0` first explicitly changes the SR interrupt mask at `0x3C0–0x3C8), after `sub_2AA4` has completed. Timer-register setup in `sub_2898` occurs before `sub_275C`, but the exact ATU31 priority/delivery relationship during that interval has not been proven. Do not assume an ATU31 or ATU02 event necessarily occurs before or after the fill on this path.

### Path B — TRAPA / alternate-reset path

The TRAPA at `0x26BC` dispatches through vector `0x201FC` to `alt_Poweron_Reset` at `0x21A9C`. That routine sets SP/VBR and jumps to `INT_TRAPA62` at `0x25004`.

`INT_TRAPA62` calls `sub_24D98 → sub_246EC`, configures the ATU-II/ATU0 path, unmasks to its wait state, and polls `FFFF8641.bit0`. Its observed steady-state tail at `0x250C8` branches back to `loc_2508E`; it does not return to `loc_26BE` in this path. Therefore `sub_2AA4 → sub_275C` is **not** executed on this TRAPA/alternate-reset path.

Raw ROM bytes supporting the dispatch:
- `0x201F8–0x201FF`: `00 02 1A 9C 00 02 1A 9C` (TRAPA #0x3E vector pointer at `0x201FC` is `0x21A9C`).
- `0x2698–0x26BF`: `32 50 8D 10 C0 00 E2 F0 66 6C 62 2C 36 23 8B 0A D5 0F D6 10 52 51 32 60 89 02 60 50 C8 01 8B 02 D2 0D 42 2E C3 3E B1 F1`.
- `0x250C8–0x250D3`: `AF E1 00 09 7F 1C 4F 17 4F 26 6E F6` (branch back to the loop precedes the epilogue).

The runtime branch choice is not established from the static ROM alone; it depends on reset-state values read from the external/status locations above.

## 4. Do not mistake metadata offsets for executable reset entries

- `0x4FB4` is the start of the ASCII string `LOADER80` in the ROM header/data block (raw bytes beginning `00 01 00 03 4C 4F 41 44 45 52 38 30`). It is not itself an executable loader entry address.
- `0x2040C` is the start of the recorded alternate checksum region and the LST function `INT_ATU31_IMI3A`; it is not the reset entry.
- The actual alternate reset routine identified by the IVT2 pointers is `alt_Poweron_Reset` at `0x21A9C`.

The loader's external/preceding initialization of the RAM state is still not identified by these metadata fields.

## 5. FFFFB62A first-use result across both paths

V6's corrected-xref census remains valid: the 22,308-row WO65803 corrected RAM xref has exactly three resolved accesses to `FFFFB62A): read at `0x20444`, increment write at `0x2044C`, and reset write at `0x20492), all in `INT_ATU31_IMI3A`. There is no separate resolved initialization write.

Neither startup path establishes an initial value for `FFFFB62A`:
- Path A runs `sub_275C`, but its fill ranges do not include `FFFFB62A`; V4's command clear also ends at `FFFFB614), before the counter.
- Path B enters `INT_TRAPA62` and the ATU31 handshake without running `sub_2AA4 → sub_275C`; the setup chain does not write `FFFFB62A).

Therefore the first-use counter value remains unknown on both paths absent loader-side initialization or retained-RAM evidence. The wait bit is set only when the incremented UWORD equals ten; do not infer a fixed interrupt count or delay.

Selector-state implications:
- Path A's `sub_275C` fill initializes the `FFFF85xx/86xx` region before `sub_3A0), but timer setup occurs earlier and the exact interrupt-priority delivery during the fill window is not proven. Do not promote a first-event selector value from this path yet.
- Path B does not run `sub_275C`; the selector/F2/latch first-use state is not established by the target-side setup examined.

The V3 DAD6 conclusions remain: selector zero bypasses the known DAD6 reader; selectors 1–4 address the four identified rows; DAB6 remains held; no global maximum is promoted.

## 6. Next discriminator and disposition

**Confirmed:** actual alternate reset address `0x21A9C); IVT2 reset/alternate-reset and TRAPA #0x3E vectors target it; it sets SP/VBR and jumps to `INT_TRAPA62`; `Poweron_Reset` has a separate branch directly to `sub_2AA4`; the two paths have different RAM-fill behavior.

**Still unresolved:** which Poweron_Reset branch is selected in the target operating condition; loader/retained-RAM initialization of `FFFFB62A); whether ATU31/ATU02 can run during Path A's pre-fill timer-setup window; first-use selector/F2/latch state; global selector maximum.

**Next discriminator:** establish the reset-state values that select Path A versus Path B, and the ATU31 interrupt priority/delivery during Path A's `sub_2898 → sub_275C` interval. Use only a concrete loader/boot trace or register-state evidence; do not broaden into SCI/parser work.

WO90278 remains **IN_PROGRESS / RECORD_ONLY**. No selector maximum, DAD6 extent, physical units, sensor identity, actuator role, or calibration semantics are promoted.
