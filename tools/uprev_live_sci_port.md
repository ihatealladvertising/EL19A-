# UpRev MK-Ultra Core Parity Patcher (`tools/uprev_live_sci_port.py`)

This document describes how the SH7058 live-tuning core parity patcher works:
what it embeds in a target ROM, how the SH-2 runtime behaves, how per-page map
variants and table overrides are supplied, and what is verified before a
patched image is emitted.

The implementation lives in `tools/uprev_live_sci_port.py`; the workbench wrapper
is `tools/nissan_sh705x_workbench.py port-live-sci`. Synthetic/CLI tests are in
`tools/test_uprev_live_sci_port.py`.

---

## 1. Scope and Design Boundaries

The parser ports the UpRev MK-Ultra core live-tuning features onto compatible
1 MiB SH7058 LOADER80 MR18 ROMs:

- A resident calibration RAM mirror at a free, verified 0x840-byte RAM window
  (`0x40` header + `0x800` mirrored calibration page).
- Live calibration reads and writes through that mirror.
- A five-slot flash map switcher: five `0x800`-byte flash pages, selected over
  the diagnostic transport.
- Build-time per-page CRC-32 values used to reject corrupted flash pages.
- CAN OBD2 ISO-TP live-tuning protocol on SID `0xA2` (EL19A target transport),
  with optional SCI1/KWP SID `0xA1` support retained for other MR18 ports.

For the EL19A target the intended build is **CAN only**:

```bash
python tools/nissan_sh705x_workbench.py port-live-sci "VERSA f501.bin" \
  --transport can --can-sid 0xA2 --ram-base 0xFFFF4100
```

or directly:

```bash
python tools/uprev_live_sci_port.py port "VERSA f501.bin" \
  --transport can --can-sid 0xA2 --ram-base 0xFFFF4100
```

The default `--transport` is `sci1`; EL19A builds must explicitly pass
`--transport can`. Do **not** use `both` or SCI1 for EL19A: the K-line/SCI1 hook
is out of scope and is deliberately left untouched.

Deliberately excluded from the EL19A CAN-only core:

- No KWP2000 SID `0xA1` / SCI1 compatibility (hook A).
- No physical switch input, lamp output, countdown, or periodic task hook.
  The EM43A `0xBE5DC` wrapper and its `0xFFFF6000`/`0xFFFF3402`/`0xFFFF2199`
  state machine are **not** ported. CAN subcommand `0x04` performs map selection
  directly and safely.
- No UpRev host software protocol emulation.
- No automatic flashing or hardware write. The patcher only produces an optional
  local `.bin` when `--out-rom` is supplied.

---

## 2. What Gets Written into the ROM

All patch data is placed in the target's free erased tail. Every byte in the
target tail from the patch base through the end of the fifth map page must be
`0xFF`; otherwise the build refuses to proceed.

### 2.1 Flash layout (current EL19A stock `VERSA f501.bin`)

The values below come from the current EL19A port manifest:

| Item | Value |
|---|---|
| Patch base | `0x0C2CD0` |
| Resident patch bytes | `3,280` B (`0xCD0`), ends at `0x0C39A0` |
| Map pages base | `0x0C39A0` |
| Map page size | `0x800` B each |
| Map page count | `5` pages, `10,240` B total, ends at `0x0C61A0` |
| CRC-32 lookup table | `0x0C2D74` |
| `crc32_page` helper | `0x0C2D00` |
| `copy_page_raw` helper | `0x0C3174` |
| Build-time page CRC table (`L_MAP_PAGE_CRCS`) | `0x0C3188` |
| Init hook (`init_ram_copy_hook`) | `0x0C319C` |
| Signature/descriptor block | `0x0C3210` |
| CAN live handler | `0x0C3290` |

The patch base is aligned from the free-tail start; the map page base is aligned
after the assembled patch. These addresses are emitted into the manifest so
tooling never needs to hard-code them.

### 2.2 RAM layout

The RAM allocation is `0x840` bytes at the selected free base (EL19A:
`0xFFFF4100`):

| Offset | EL19A address | Meaning |
|---|---|---|
| `+0x00` | `0xFFFF4100` | `u32 active_map` (`0` = boot/fault, `1..5` = active page) |
| `+0x04` | `0xFFFF4104` | `u32 guard magic` = `0xAA5555AA` |
| `+0x08` | `0xFFFF4108` | `u32 active page CRC-32` |
| `+0x0C` | `0xFFFF410C` | `u32 state` (`1` = CRC-verified/ready) |
| `+0x10..+0x3F` | `0xFFFF4110..0xFFFF413F` | Header padding/reserved (`0x40` bytes total header) |
| `+0x40..+0x83F` | `0xFFFF4140..0xFFFF493F` | Live `0x800`-byte calibration mirror |

`table_data_base` is `ram_base + 0x40` (`0xFFFF4140` for EL19A); the exclusive
end is `0xFFFF4940`.

Before allocation, the patcher scans the target ROM for `mov.l` literals,
sign-extended `mov.w` literals, and `ldc rN,gbr` windows to ensure the requested
window does not collide with OEM RAM usage. If no explicit `--ram-base` is
given, the probe selects a safe free window.

### 2.3 Table mirroring and literal retargeting

1. The live tables matched by the probe (or explicitly requested with `--table`)
   are packed into the default `0x800`-byte page, 4-byte aligned, in matched
   order starting at page offset 0. Unused tail bytes are filled with `0xFF`.
2. Each unique table slot gets a RAM address (`ram_data_base + offset`).
3. Every verified `mov.l` literal that referenced the original flash table is
   retargeted to that RAM mirror address. EL19A currently has 39 patched literal
   sites.
4. Each unique table slot gets a compact descriptor `(ram_address, length)`
   stored in the signature block, so the CAN descriptor query can report
   `(offset_from_ram_data_base, length)`.
5. A maximum of **16 unique table descriptors** is enforced because the
   signature block reserves 64 bytes (`16 x 4` bytes) for descriptor records.
   EL19A currently has 17 matched labels and 15 unique descriptors: two pairs
   of labels share one physical payload slot each (Warm Ignition a/b and
   throttle a/b; see Section 7).

For EL19A, the matcher appends the verified 256-byte Warm Ignition pair
(`0x09C2E` canonical + `0x09DAE` shared alias, byte-identical) immediately after
the 14-byte scalar block. It packs at page offset `0x020` (4-byte alignment
leaves `0x01E..0x01F` as `0xFF` padding), reusing the EM43A `bank_offset`
`0x01E..0x11F` hole and shifting the remaining compact tables up by `0x100`.
The dead EM43A `0xFFFF605E` / `0xFFFF6060` template slots are **not** restored
and no synthetic EM43A template payload is injected.

The live mirror is the 0x800-byte page at `table_data_base`. Immediately after
cold boot it contains a copy of flash page 1; it then accepts live edits until a
map switch or reset replaces it.

### 2.4 Hooks patched

**Init hook (both transports):** the OEM init wrapper literal at `0x024E9C`
(EL19A) normally points to the original init `0x081566`; it is redirected to
`init_ram_copy_hook`. The hook preserves callee-saved registers and tail-jumps to
the original init after handling the mirror.

**CAN hook B (CAN transport):** instead of patching code inside the OEM CAN
dispatcher, the patcher:

- Copies the OEM CAN descriptor/LUT block and appends a 24th descriptor
  (index 24) pointing at `can_live_rw_handler`, with response SID `(can_sid +
  0x40) & 0xFF` (for `0xA2`, response SID `0xE2`).
- Sets the LUT entry for `can_sid` to descriptor index 24.
- Retargets the six OEM `mov.l` pool references so the dispatcher uses the
  relocated descriptor block/LUTs and the relocated `struct+8`/`struct+12`
  pointers.

For EL19A the OEM CAN descriptor struct starts at `0x0163A4`, and the six pool
sites are at `0x0B4B04`, `0x0B4B08`, `0x0B4B0C`, `0x0B4B10`, `0x0B4B14`, and
`0x0B4B18`. The SCI1 NRC slot at `0x02C56C` is left completely untouched when
`--transport can` is used.

---

## 3. Init Hook Runtime Behavior

`init_ram_copy_hook` implements a cold/warm boot split using the guard magic.

### Cold boot (guard magic is not `0xAA5555AA`)

1. Clear/invalidates the header state.
2. Copy flash page 1 (`page_base + 0`) into `ram_data_base` (`0x800` bytes).
3. Compute the IEEE CRC-32 of the copied page with `crc32_page`.
4. Compare it against build-time `L_MAP_PAGE_CRCS[0]`.
5. On success: write active page CRC, `active_map = 1`, `state = 1`, and write
   the guard magic `0xAA5555AA` **last** (guard publication is the commit point).
6. On CRC mismatch: the mirror may contain the copied bytes, but the header is
   not published. Live tuning remains disabled (`active_map = 0`, guard not
   set); CAN read/write and map selection then fail the guard precondition.
7. Tail-jump to the original OEM init (`0x081566` for EL19A) with callee-saved
   registers preserved.

### Warm restart (guard magic already present)

The hook skips copying and CRC verification, preserving both the live RAM edits
and the header (active map, CRC, state), then tail-jumps to the original init.
This makes a reboot/restart retain the live-tuned mirror rather than silently
resetting it to flash page 1.

---

## 4. Map Switch Runtime Behavior (CAN Subcommand `0x04`)

A map switch is performed by `can_live_rw_handler` in response to
`[0x04, selector]`:

1. Request length must be exactly 2; otherwise NRC `0x13`.
2. Guard magic at `ram_base + 4` must match `0xAA5555AA`; otherwise NRC `0x22`.
3. Resolve the target page:
   - `selector == 0`: toggle to the next map, wrapping `N -> 1`. If the previous
     active value is `0` or `>= N`, the toggle target is `1`.
   - `selector` in `1..N`: direct select. Values greater than `N` (and zero is
     the toggle form) return NRC `0x31`.
4. Compute the flash source pointer: `page_base + (target - 1) * 0x800`.
5. Compute `crc32_page(source)` over the full `0x800` bytes.
6. Load the expected build-time CRC from `L_MAP_PAGE_CRCS[target - 1]`. If they
   differ, return NRC `0x22` **before touching RAM or the header**; the mirror
   and active map remain unchanged.
7. Save the verified CRC in `r3`, then mask interrupts around the copy:
   - Save current `SR` on the stack.
   - `SR = (SR & 0xFFFFFF0F) | 0xF0` (sets IMASK to `0xF`, preserving other SR
     bits).
   - Call `copy_page_raw` to copy 512 longwords from the flash page to
     `ram_data_base`.
   - Update header: `active_map = target`, `active page CRC = verified CRC`,
     `state = 1`.
   - Restore the saved `SR`.
8. Return positive response with the new active map, previous active map, page
   count, and CRC-verified flag.

Live edits in the mirror are volatile: selecting a map replaces the entire
`0x800` mirror with that flash page. A warm restart preserves edits only until a
map switch (or other replacement of the mirror).

---

## 5. Per-Page Map Variants and Table Overrides

By default all five slots contain the same page built from the target ROM's
matched tables. Two override layers are available.

### 5.1 Raw page variants: `--map-page IDX=PATH`

Supplies a complete raw `0x800`-byte page image for slot `IDX` (`1..5` in the
current engine); in Python:

```python
patched, manifest = port_live_sci_to_rom(
    rom,
    table_specs=None,
    transport="can",
    can_sid=0xA2,
    map_page_variants={2: Path("map2.bin"), 5: Path("map5.bin")},
)
```

Rules:

- File/bytes must be exactly `0x800` bytes.
- Indices are 1-based and must be within `1..map_page_count`.
- Supplying slot 1 replaces the cold-boot page 1; unspecified slots still use
  the default target-table page (not page 1's overridden contents).
- Raw page bytes may differ anywhere, including outside matched table offsets.
  The manifest reports `changed_tables` separately from total bytes changed.
- Page CRC-32s are computed from the final page bytes and embedded in the
  build-time CRC table.

### 5.2 Table-level overrides: `--map-table IDX=SELECTOR=PATH`

Supplies a raw payload for one live table slot in one page. In Python:

```python
patched, manifest = port_live_sci_to_rom(
    rom,
    transport="can",
    can_sid=0xA2,
    map_table_overrides=[
        (2, "throttle_map_16x16_u16_a", Path("map2_throttle.bin")),
        (3, "0x0D8D6", engine_map_bytes),
        (4, "@0x3E0", engine_map_bytes),
    ],
)
```

`SELECTOR` can be any of:

| Selector form | Meaning |
|---|---|
| table label, case-insensitive | Matched live table label from the manifest (e.g. `throttle_map_16x16_u16_a`) |
| `0xADDR` | Original table flash address (e.g. `0x0D8D6`) |
| `@0xOFFSET` or `@OFFSET` | Offset within the `0x800`-byte page (e.g. `@0x3E0` or `@992`) |

Rules and precedence:

- Each payload must be **exactly** the table's `byte_length`; no padding or
  truncation is performed.
- If both a raw page variant and table overrides are supplied for a slot, the
  raw page is loaded first and then the table override bytes are written at
  their canonical offsets (table overrides win).
- Table overrides apply only to the named table's existing offset; they cannot
  add new tables or change the descriptor layout.
- Duplicate table overrides for the same `(page, canonical table slot)` are
  rejected even if different selectors are used (for example, label `A`, its
  `0xADDR`, `@0xOFFSET`, or a shared alias all resolve to the same slot).
- Shared-slot aliases resolve to the canonical slot. On EL19A,
  `throttle_map_16x16_u16_b` is an alias of `throttle_map_16x16_u16_a` at page
  offset `0x1E0`, and `warm_ignition_map_16x16_u8_b` is an alias of
  `warm_ignition_map_16x16_u8_a` at page offset `0x020`; overriding an alias
  changes the shared payload and is reported under the canonical table label.
- Unknown selectors, nonexistent files, malformed specs, wrong lengths, and
  out-of-range page indices are hard errors before any ROM is written.
- Paths may contain `=`; only the first two `=` characters are treated as
  separators.

### 5.3 CLI examples

```bash
# Raw page 2 and page 5; slots 1, 3, 4 remain the default target-table page.
python tools/nissan_sh705x_workbench.py port-live-sci "VERSA f501.bin" \
  --transport can --can-sid 0xA2 --ram-base 0xFFFF4100 \
  --map-page 2=map2.bin --map-page 5=map5.bin \
  --out-rom work/el19a_can.bin --json-out work/el19a_can.json

# Table-level override on page 2; all other pages default.
python tools/nissan_sh705x_workbench.py port-live-sci "VERSA f501.bin" \
  --transport can --can-sid 0xA2 --ram-base 0xFFFF4100 \
  --map-table 2=throttle_map_16x16_u16_a=map2_throttle.bin
```

`--out-rom` is optional. Without it the port runs in memory and reports the
manifest; no ROM artifact is written. When supplied, protected output paths are
rejected and the write is atomic (temp file + fsync + `os.replace`).

### 5.4 Variant metadata in the manifest

`map_switcher` includes:

- `page_count`, `page_size_bytes`, `base_page_crc32_hex`
- `variant_pages`: sorted slots that received `--map-page`
- `table_override_pages`: sorted slots that received `--map-table`
- `all_pages_identical`
- `pages[]`, one entry per slot, with:
  - `flash_addr_hex`, `flash_end_hex`, `bytes`
  - `crc32_hex`, `sha256` (computed from final page bytes)
  - `variant`, `raw_page_variant`, `has_table_overrides`
  - `source` (`matched_target_tables`, a raw page file path, or `inline_bytes`)
  - `table_overrides[]` with canonical `table`, supplied `selector`, page offset,
    length, and source path/`inline_bytes`
  - `bytes_different_from_base_page`, `changed_tables`
  - `identical_to_page1`, `identical_to_base_page`

The runtime CRC table always matches the final flash bytes described by these
entries; CAN subcommand `0x06` returns those same CRCs.

---

## 6. CAN OBD2 Protocol

Framing is ISO 15765-4 CAN 11-bit 500 kbps (for example ELM327 settings
`ATSP6`, `ATSH7E0`, `ATCRA7E8`, `ATCAF1`; TX ID `0x7E0`, RX ID `0x7E8`).

- Request SID: `0xA2` (configurable with `--can-sid`).
- Positive response SID: `(SID + 0x40) & 0xFF`, i.e. `0xE2` for `0xA2`.
- A positive response consists of the response SID followed by six payload
  bytes (`B1`, status/data, etc.).
- `B1 = (width << 4) | subcmd`, where width `0` = 1 byte, `1` = 2 bytes,
  `2` = 4 bytes, and subcmd is the low nibble.
- Read/write addresses are 24-bit big-endian offsets relative to
  `table_data_base` (EL19A `0xFFFF4140`), valid for offsets `0..0x7FF`
  inclusive plus access width. Reads/writes must stay within the `0x800` page;
  2-byte accesses must be even-aligned and 4-byte accesses 4-byte aligned.

### 6.1 Subcommands

| Subcmd | Request (after SID) | Response payload (after response SID) | Notes |
|---|---|---|---|
| `0x1` read | `B1 OFF2 OFF1 OFF0` | `B1 00 <1/2/4-byte BE value padded right to 4 B>` | Width in high nibble: `01`, `11`, `21` for 1/2/4 bytes |
| `0x2` write | `B1 OFF2 OFF1 OFF0 DATA` | `B1 00 <readback value padded>` | Width in high nibble: `02`, `12`, `22`; request length `4 + access_bytes` |
| `0x3` status | `03` | `03 <guard_ok> <ram_data_base 4B BE>` | Index 0 / no index: guard state and mirror data base |
| `0x3` layout | `03 01` | `03 <table_count> <page_size_hi> <page_size_lo> 01 03` | Index 1: table descriptor count and page size (`0x0800`) |
| `0x4` map | `04 00` toggle or `04 <01..05>` select | `04 00 <active> <prev> <page_count> 01` | Guard + target page CRC-32 required; see NRCs |
| `0x5` extended status | `05` | `05 <guard_ok> <active> <page_count> <crc_state> 01` | `crc_state` is header state (`1` ready) |
| `0x6` page CRC | `06 <01..05>` | `06 <idx> <crc32 4B BE>` | Returns build-time expected CRC for flash page `idx` |
| `0x7` table descriptor | `07 <idx 0-based>` | `07 <idx> <off_hi> <off_lo> <len_hi> <len_lo>` | Offset is relative to `table_data_base`, same space as read/write |

Example EL19A status with guard published and 15 unique table descriptors:

```text
TX: A2 03
RX: E2 03 01 FF FF 41 40      # guard_ok=1, ram_data_base=0xFFFF4140
TX: A2 03 01
RX: E2 03 0F 08 00 01 03      # 15 descriptors, page size 0x0800
```

### 6.2 Negative response codes

| NRC | When |
|---|---|
| `0x12` | Unsupported subcommand, or read/write width nibble > 2 |
| `0x13` | Wrong request length for the subcommand, or unaligned 2/4-byte read/write offset |
| `0x22` | Guard magic missing/mismatch, or map switch target page CRC-32 mismatch |
| `0x31` | Offset + width outside the `0x800` page, map index/page index out of range, or table descriptor index out of range |

The handler preserves `r10`-`r14` and `PR` with a full prologue/epilogue. Read and
write operations require the guard magic but do not verify the whole mirror CRC
on every access; map switching verifies the target flash page before copying.

---

## 7. Current EL19A Live Table Map

With the default matched tables on stock `VERSA f501.bin`, the base page
contains 15 unique payloads (17 matched labels) using 1,924 bytes (`0x784`) of
the `0x800` page, with 124 bytes (`0x7C`) free. `table_data_base` is
`0xFFFF4140`.

| Label | Original flash | Page offset | Bytes | Notes |
|---|---:|---:|---:|---|
| `uprev_scalar_blk_16b` | `0x095D6` | `0x000` | 16 | |
| `uprev_scalar_blk_14b` | `0x09746` | `0x010` | 14 | |
| `warm_ignition_map_16x16_u8_a` | `0x09C2E` | `0x020` | 256 | canonical slot; reuses `0x01E..0x11F` hole |
| `warm_ignition_map_16x16_u8_b` | `0x09DAE` | `0x020` | 256 | shared alias of `warm_ignition_map_16x16_u8_a` (identical payload) |
| `engine_op_curve_64x1_u16` | `0x0FEE0` | `0x120` | 128 | |
| `op_corr_map_8x8_u8` | `0x0AB22` | `0x1A0` | 64 | |
| `throttle_map_16x16_u16_a` | `0x0CD56` | `0x1E0` | 512 | canonical slot |
| `throttle_map_16x16_u16_b` | `0x11FC4` | `0x1E0` | 512 | shared alias of `throttle_map_16x16_u16_a` |
| `engine_op_map_16x16_u16` | `0x0D8D6` | `0x3E0` | 512 | |
| `fuel_comp_map_16x16_u8` | `0x0A552` | `0x5E0` | 256 | |
| `uprev_scalar_u16_a` | `0x097F4` | `0x6E0` | 2 | |
| `uprev_scalar_u16_b` | `0x094EE` | `0x6E4` | 2 | |
| `uprev_scalar_u16_mid` | `0x09700` | `0x6E8` | 2 | |
| `uprev_scalar_u16_c` | `0x09796` | `0x6EC` | 2 | |
| `uprev_scalar_blk_4b` | `0x0F050` | `0x6F0` | 4 | |
| `engine_op_curve_16x1_u8` | `0x0EDF0` | `0x6F4` | 16 | |
| `engine_op_map_8x8_u16` | `0x0D856` | `0x704` | 128 | |

The Warm Ignition 16x16 U8 payloads at `0x09C2E` and `0x09DAE` are byte-identical
(SHA-256 `f3fe03f015ea7f764c711ea37c1552bea7731bdf19d6d879c0ff06c2d7b7d0f6`),
so they share one 256-byte slot at page offset `0x020`. That slot reuses the
EM43A `bank_offset` `0x01E..0x11F` hole. The dead EM43A `0xFFFF605E` (2-byte
template slot at `0x01E`) and `0xFFFF6060` (256-byte template object) slots are
**not** restored; page bytes `0x01E..0x01F` remain `0xFF` padding. Every table
after the 256-byte Warm Ignition slot is shifted up by `0x100` relative to the
earlier 14-descriptor layout (`0x684` used -> `0x784` used).

Because two pairs of tables share one physical slot each (Warm Ignition a/b and
throttle a/b), only 15 unique descriptors are exposed to CAN subcommand `0x07`
(indices `0..14`). Descriptor index 2 is Warm Ignition at offset `0x020`,
length 256. A table override using either label of a shared pair addresses the
same canonical slot; using both on one page is rejected as a duplicate.

---

## 8. Manifest Reference (`uprev-live-sci-port-manifest-v1`)

`port_live_sci_to_rom` returns `(patched_bytes, manifest)` and the CLIs emit the
manifest as JSON with `--json` / `--json-out`.

Key sections:

- `schema`, `transport`, `source_rom_sha256`, `patched_rom_sha256`,
  `target_meta`, `out_rom_path`
- `patch_layout`: patch bytes, init/NRC/CAN handler addresses, signature block,
  map page flash base/size/count, CRC helper/table addresses, map-page CRC table
  address
- `hooks_patched`: init hook slot/original function, optional SCI1 NRC hook,
  CAN hook relocation details and patched pool sites
- `ram_layout`: RAM base/end, guard/active/CRC/state addresses, data base,
  table count, unique descriptor count, mirror payload bytes used/free,
  patched `mov.l` literal count
- `map_switcher`: page count/size, base page CRC, variant/table-override page
  lists, all-identical flag, per-page metadata, mirror header layout, init and
  switch policies
- `live_tables`: per matched label, original flash address, page offset, RAM
  address, flash copy addresses across pages, length, shared-slot flag, and
  `mov.l` sites
- `checksums_updated`, `checksums_verified`: Nissan checksum update records
  (`ck_style1`/`ck_std`, `ck_alt2`, `cal16`, `main16` as applicable)
- `kwp_sci1_protocol` (only for `sci1`/`both`): SID, RX layout, examples
- `can_obd2_protocol` (only for `can`/`both`): framing, SID/response SID,
  subcommand examples, descriptor/CAN protocol details, NRC table

---

## 9. Safety and Integrity Checks

The patcher refuses unsafe operations instead of silently continuing:

- Output path validation rejects protected directories (`CALIBRATIONS/`,
  `FINDINGS/`, `EVIDENCE/`, `CONTROL/`, case-insensitive), the canonical
  `VERSA f501.bin` source ROM, and in-place overwrite of `source_rom_path`.
- Writes are atomic: bytes go to a sibling `*.tmp-<pid>` file, are flushed and
  fsynced, then `os.replace`d. Failed writes remove the temp file.
- The target tail must be erased `0xFF` for the full patch + page span.
- Every `mov.l`/CAN pool literal patch is verified against the expected original
  value before replacement.
- RAM allocation is checked against scanned literals/GBR windows.
- All active Nissan checksums are recomputed and re-verified after patching;
  any non-`OK` result raises an error and prevents output.
- Raw page and table override inputs are validated completely before assembly
  (size, index, selector, duplicates, missing files).
- The original target ROM is never modified in memory or on disk by the patcher
  unless explicitly passed as an output path, which is refused when it matches
  the source/protected files.

---

## 10. Verification and Current Limits

Tested and passing in the repository:

```bash
python -m pytest tools/test_uprev_live_sci_port.py -q
# 13 passed

python -m pytest tools/test_nissan_sh705x_workbench.py -q
# 19 passed, 7 subtests passed
```

Coverage includes synthetic ROM porting, five-page switcher and CAN manifest,
raw page variants, table-level overrides and selector precedence, CLI
`--map-page` / `--map-table`, safety path checks, checksum recalculation, and
the pinned-EL19A Warm Ignition hole-reuse / shared-alias layout check.

In-memory SH-2 emulator validation (temporary harness, not a hardware test) has
also exercised the actual EL19A image for:

- cold init copy/CRC/guard publication, warm init preserving live edits,
- CAN read/write/status/layout and subcommands `0x04`-`0x07`,
- map toggle/select/wrap and rejected invalid indices,
- CRC-fault rejection with NRC `0x22` leaving the mirror and header unchanged,
- SR restoration around the IRQ-masked mirror copy,
- raw per-page variants and table-level overrides, including the shared
  `throttle_map_16x16_u16_b` and `warm_ignition_map_16x16_u8_b` aliases and a
  composed raw-page + table override,
- Warm Ignition descriptor query (index 2 -> offset `0x020`, length 256) and
  live write/warm-restart persistence at page offset `0x020`.

Limits that remain intentionally open:

- Hardware bench validation is still required, especially the real-time
  acceptability of the 512-longword copy with interrupts masked at IMASK `0xF`.
- EL19A output remains CAN-only and is not committed/flashed by this work.
- K-line/SCI1 hooking and the EM43A physical-switch/periodic-task wrapper are
  explicitly out of scope for EL19A core parity.
- Only raw `0x800` page images and table-sized raw payload overrides are
  supported; no workbook/XML/table-editor import layer is implemented here.
