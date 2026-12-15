# EL19A WO90278 — extended selector maps and 256-slot DAD6 bank (V9)

**Status:** ADDITIVE RECORD_ONLY correction to V3/V8 bank-extent interpretations; WO90278 remains **IN_PROGRESS** for the broader DMA/FFFF1990 work.
**Target:** `VERSA f501.bin` · SH705822N · FID `8CMCKRN5`
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Corrected RAM xref:** WO65803 corrected EA-field TSV, 22,308 rows.
**Execution:** RECORD_ONLY. No ROM/LST/A2L/XML/workbook/Findings/tool source changed.

## 1. Supersession: DAD6 is a 256-slot row bank, not a four/eight-row array

The V3/V8 descriptions of four populated early rows were not the full bank extent. They described only the first populated rows near the base.

The identified caller `sub_436F6` reads `U8[FFFF85C4]`, zero-extends it, and exits through the `sub_435EC` path when it is zero. For nonzero values it calls `sub_434C4`. The callee computes:

`row_ptr = 0x0DAD6 - 0x20 + (U8[FFFF85C4] × 0x20)`
`        = 0x0DAB6 + (selector × 0x20)`

The selector is an unsigned byte; the stride is 0x20 bytes (16 big-endian UWORDs). The callee has no additional upper-selector guard. Therefore the full byte domain 0–255 addresses exactly 256 slots:

- bank base / selector 0: `0x0DAB6`
- selector 1 / first row used by this caller: `0x0DAD6`
- selector 255 / last row start: `0x0FA96`
- last row end: `0x0FAB5`

The full bank is `0x2000` bytes (8 KiB), exactly 256 × 0x20. The active range for this caller is selectors 1–255 because selector zero bypasses the DAD6 reader.

## 2. The four nearby map bases are 256-byte lookup windows

The four relevant ROM bases are not merely five-byte tables. Each is consumed with an unsigned-byte index and has a complete 256-byte window in the contiguous ROM data region:

| Base | First five bytes | 256-byte output set |
|---|---|---|
| `0x13C14` | `0,2,4,1,3` | `0,1,2,3,4,7,8,9,10,11,14,16,20,22,24,25,46,48,50,52,54,56,57,248,255` |
| `0x13C19` | `0,1,2,3,4` | same |
| `0x13C1E` | `0,3,1,4,2` | same |
| `0x13C23` | `0,1,2,3,4` | same |

The respective 256-byte windows are:
- `0x13C14–0x13D13`
- `0x13C19–0x13D18`
- `0x13C1E–0x13D1D`
- `0x13C23–0x13D22`

All four windows have the same 25-value output set and a maximum output of 255. Their prefixes are only the first five entries, not the full mapping domain. Index 32 returns value 2 in all four windows. This matters for the ATU02 sentinel value `0x20`.

Specific high-output entries:
- `0x13C1E[18]` and `0x13C1E[26]` return selector 8.
- `0x13C23[13]` and `0x13C23[21]` return selector 8.
- The windows also contain outputs 248 and 255; for example, `0x13C23[255] = 248`.

The table reads at `0x26968`, `0x26A74), `0x268BC`, and `0x26CEE` use byte indices without a five-entry clamp. The separate ATU12 path at `0x27546` is the special bounded case: it checks `FFFF1101 < 5` before indexing `0x13C1E`, otherwise it substitutes zero.

## 3. Full bank occupancy scan

The ROM was scanned as 256 consecutive 0x20-byte slots from `0x0DAB6` through `0x0FAB5`. Every slot was examined as 16 big-endian UWORDs.

| Slot content | Count | Selector IDs |
|---|---:|---|
| All `FF` | 4 | 5, 6, 7, 8 |
| All `00` | 36 | distributed through the bank |
| Other/mixed bytes | 216 | distributed through the bank |

The first four rows after the zero-bypass slot are populated:
- selector 1: `0x0DAD6`
- selector 2: `0x0DAF6`
- selector 3: `0x0DB16`
- selector 4: `0x0DB36`

Selectors 5–8 (`0x0DB56`, `0x0DB76`, `0x0DB96`, `0x0DBB6`) are all-`FF` slots. Higher selectors are not empty as a group: the scan finds nonzero structured data at many high slots, including selectors 248 and 255. The 256-slot interpretation is therefore supported both by the pointer arithmetic and by populated high-address row content.

Do not label all slots as calibration curves. The row width and indexing are established; the physical meaning of the full bank and of individual row families remains unassigned.

## 4. Producer/consumer reconciliation and Path A closure

The three exact byte+0 writers to `FFFF85C4` remain `0x268CA`, `0x26D00`, and `0x27562`. The ATU12 producer at `0x27546–0x27562` is bounded to 0–4 because it clamps `FFFF1101` against five before using `0x13C1E`.

The ATU02 paths use the full mapping windows:
- `0x268BC → 0x268CA`: reads F2 (`FFFF1146`) and maps through `0x13C23).
- `0x26968`: maps `FFFF10F0` through `0x13C1E).
- `0x26A74): conditionally maps F2 through `0x13C1E).
- `0x26CEE → 0x26D00`: maps F2 through `0x13C14` / `0x13C19).

### 4.1 Normal Path A is bounded after its first status-7 seed

The V8 reset-mask result still applies: Path A runs `sub_275C` before interrupt delivery. The fill establishes:
- `FFFF85C4=0`
- `FFFF866D=0`
- `FFFF866F=0x4C`
- `FFFF8682=0x26` (bit 7 clear)
- `FFFF8684=0)

The first ATU02 event resets `FFFF1132=0) and sets `FFFF8684.bit7`. When the status counter later reaches 7, the status-7 path sees `FFFF8684.bit7` set. It then tests `FFFF8682.bit7`; because the fill left that bit clear and the corrected xref has only one writer to `FFFF8682` (`0x26D46`), the first status-7 event takes the `0x26BCC` seed branch.

That branch resets/increments `FFFF1101`, computes the finite state code, and maps it to `r14 ∈ {0,1,2,3,4}`; it writes F2 at `0x26C9E`, maps F2 through `0x13C14/0x13C19` to C4 at `0x26D00`, and only then sets `FFFF8682.bit7` at `0x26D46`. Thus the first status-7 event seeds F2/C4 before the later status-7 path can take the alternate F2-read branch at `0x26A74).

Path A also calls `sub_AE5C4` from `sub_28EE` at `0x290E2`, after `sub_275C` and before the post-`sub_2AA4` SR mask lowering. `sub_AE5C4` writes `FFFF10F0=0xFF` at `0xAE632); `0x13C1E[0xFF]=0`. This establishes the F0 sentinel before ordinary Path A interrupt delivery.

After the first status-7 seed:
- F2 is initialized to 0–4.
- The later `0x26A9E` writer either takes a mapped value from the already bounded F2/F0 path or writes the low byte `0x20` from the retained `FFFFF420` register-base value.
- All four maps return value 2 at index `0x20`.
- The ATU12 writer remains bounded to 0–4.
- The status-0B F2 consumer at `0x268BC` occurs after the status-7 seed and maps the bounded F2 value.

Therefore the normal Path A state machine is closed over selectors 0–4; selector zero bypasses the DAD6 reader, leaving rows 1–4 as the populated rows used by this normal-path sequence.

### 4.2 Path B first-use state remains unproven

The TRAPA/alternate-reset Path B does not execute `sub_2AA4 → sub_275C → sub_28EE`. Its initial `FFFF85C4`, `FFFF866D`, `FFFF866F`, `FFFF8682`, `FFFF8684`, `FFFF10F0), F2, and status-counter values remain unestablished by the target-side path examined.

Consequently Path B may enter one of the full-byte-indexed map consumers before the first bounded seed. The map windows can return any of the 25 observed selector values, including 248 and 255. The bank has corresponding slots, so the address arithmetic remains within the 256-slot bank; the actual Path B runtime selector sequence is not established.

## 5. Final static disposition

**Resolved:**
- DAD6 reader bank: 256 slots × 0x20 bytes = 0x2000 bytes, `0x0DAB6–0x0FAB5`.
- Selector zero bypasses the known DAD6 reader; selectors 1–255 are addressable.
- Four 256-byte map windows at `0x13C14`, `0x13C19`, `0x13C1E`, and `0x13C23` have the same 25-value output set, maximum 255.
- The ROM bank has 4 all-`FF` slots (selectors 5–8), 36 all-zero slots, and 216 other/mixed slots.
- Normal Path A first-use state is initialized before interrupts and its selector pipeline is closed over 0–4 after the first status-7 seed.

**Still open:**
- Which reset path (A or B) is selected on the target in the relevant operating condition.
- Path B loader/retained-RAM values and first-use F2/selector state.
- Physical semantics and calibration identity of the 256 row families.
- The broader WO90278 DMAC2 descriptor/source/destination and FFFF1990 transform-state objectives.

WO90278 remains **IN_PROGRESS / RECORD_ONLY** for those broader and runtime-specific questions. No physical units, sensor identity, actuator role, or calibration semantics are promoted.
