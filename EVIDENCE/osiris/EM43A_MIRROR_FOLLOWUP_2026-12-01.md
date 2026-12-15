# EM43A MirrorClient Follow-Up — OEM Mirror Objects and Support-Table Readers

**Report:** EM43A_MIRROR_FOLLOWUP_2026-12-01
**Work order:** WO70110 (CLOSED — BOUNDED COMPLETE)
**Lane:** aistudio-sh705x-worker3
**Date:** 2026-12-02

## 1. Source Pins

| Input | Path | Identity |
|-------|------|----------|
| Tuned decrypted ROMData | `EVIDENCE/osiris/EM43A.OsirisROM.romdata.bin` | 1 MiB; SHA-256 `a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca` |
| Stock decrypted ROMData | `EVIDENCE/osiris/EM43A Back To Stock.OsirisROM.romdata.bin` | 1 MiB; SHA-256 `cabefd4be7cf13cfb8c81753cee830e0713a156d39487e3ab11f2636b885692c` |
| Resident-extension report | `EVIDENCE/osiris/OSIRIS_RESIDENT_EXTENSION_2026-12-01.md` | blob `2df7e99f05556d8a3c4d01c457030676a20c43b2` |
| OEM SCI / resident protocol report | `EVIDENCE/osiris/OSIRIS_UPREV_RESIDENT_PROTOCOL_2026-12-01.md` | blob `faeabb56906f28dbed5a7ad1e9fe044340ecf9a1` |
| Low-region disassembly | `EVIDENCE/osiris/T3_low_disasm.txt` | blob `c40d68ace698f5ff29cc44a3eaa825c3b3c7e92e` |
| Patch disassembly | `EVIDENCE/osiris/T3_patch_disasm.txt` | blob `0cfc40ba8d6dd2b508f984e0ff8e1b08436ae51e` |

## 2. MirrorClient Base and Address Relation

The init hook at `0x0BE424` copies `0x800` bytes from flash `0x0C0000` to RAM `0xFFFF6040`, guarded by `0xAA5555AA` at `0xFFFF6004`. File offset == CPU address (flat SH-2 mapping). Mirror relation:

```
Flash EA [0x0C0000, 0x0C0800) -> RAM EA [0xFFFF6040, 0xFFFF6840)
Mirror-relative offset m -> RAM 0xFFFF6040 + m
```

| Mirror offset | Flash EA | RAM address |
|---------------|----------|-------------|
| `0x0000` | `0x0C0000` | `0xFFFF6040` |
| `0x0260` | `0x0C0260` | `0xFFFF62A0` |
| `0x0460` | `0x0C0460` | `0xFFFF64A0` |
| `0x0660` | `0x0C0660` | `0xFFFF66A0` |

## 3. Priority OEM Mirror Objects

All three objects are **OEM relocations** — stock-image data copied into the tuned mirror page, with OEM pointer-table slots retargeted from flash to RAM.

### 3.1 Mirror offset `0x0260` → RAM `0xFFFF62A0`

| Field | Value |
|-------|-------|
| Flash EA | `0x0C0260` |
| Stock source EA | `0x00CA9E` (512 B exact match), `0x011BC4` (512 B exact match, duplicate) |
| Partial stock matches | `0x00CABE` (33 B), `0x011BE4` (33 B) |
| Byte length | 512 bytes (32-byte pattern repeats 2× within first page) |
| Pointer slots (13) | `0x068ADC`, `0x06BA68`, `0x06BCF0`, `0x06BE98`, `0x06BFA0`, `0x06CC9C`, `0x06CF0C`, `0x06D00C`, `0x06DB68`, `0x06E078`, `0x06F500`, `0x072508`, `0x0726E8` |
| Reader PC | Not located |
| Classification | OEM relocation |

First 32 bytes (tuned): `80 F8 81 1B 81 53 81 B9 82 11 82 5A 82 ED 83 26 83 5A 83 74 83 8B 83 94 83 AB 83 B9 83 BE 83 FC`

### 3.2 Mirror offset `0x0460` → RAM `0xFFFF64A0`

| Field | Value |
|-------|-------|
| Flash EA | `0x0C0460` |
| Stock source EA | `0x00D61E` (512 B exact match) |
| Partial stock match | `0x00D63E` (33 B) |
| Byte length | 512 bytes (32-byte pattern repeats 2× within first page) |
| Pointer slots (1) | `0x05F614` |
| Reader PC | Not located |
| Classification | OEM relocation |

First 32 bytes (tuned): `7E E3 7F B8 80 8D 81 53 82 0B 82 C1 83 60 83 BA 83 FC 83 FC 83 FC 83 FC 83 FC 83 FC 83 FC 83 FC`

### 3.3 Mirror offset `0x0660` → RAM `0xFFFF66A0`

| Field | Value |
|-------|-------|
| Flash EA | `0x0C0660` |
| Stock source EA | `0x00A49A` (256 B exact match) |
| Byte length | 256 bytes |
| Pointer slots (2) | `0x02CE80`, `0x03B7E8` |
| Reader PC | Not located |
| Classification | OEM relocation |

First 32 bytes (tuned): `7F 7F 7F 7E 7E 7E 80 81 82 82 83 85 8A 8A 8A 8A 7A 7A 7A 7C 7D 7E 80 81 82 83 83 83 85 85 85 85`

## 4. Low-Region Support Data

### 4.1 `0x7200–0x72BF` (192 bytes, 96 × 16-bit BE elements)

Stock: all `0xFF` (erased). Tuned: populated.

Pattern: descending 16-bit values `0x37 → 0x2F`, then `0x00, 0x0B, 0x17, 0x22, 0x2E, 0x39, 0x45, 0x50, 0x5C, 0x67, 0x73, 0x7E, 0x8A, 0x95, 0xA1, 0xAC`, then `0x32 × 8`, `0x31, 0x30, 0x30, 0x2F`, repeating.

Element width: 16 bits. Endianness: big-endian. Signedness: unresolved. Count: 96. Reader: not located.

### 4.2 `0x72C0–0x72CF` (16 bytes, 16 × 8-bit elements)

Stock: all `0xFF`. Tuned: `05 0A 0F 14 19 1E 23 28 2D 32 37 3C 41 46 4B 50`.

Element width: 8 bits. Endianness: N/A (byte values). Signedness: unsigned. Count: 16. Pattern: ascending ramp, step 5. Pointer table entries: `0x7518`, `0x7548`. Reader: not located.

### 4.3 `0x72E0–0x72EF` (16 bytes, 16 × 8-bit elements)

Stock: all `0xFF`. Tuned: `00 01 02 03 04 05 06 07 08 09 0A 0B 0C 0D 0E 0F`.

Element width: 8 bits. Endianness: N/A. Signedness: unsigned. Count: 16. Pattern: ascending ramp, step 1. Pointer table entry: `0x754C`. Reader: not located.

## 5. Pointer Table at `0x7518`

18 entries (72 bytes), mixed flash and RAM pointers. No branch instruction targets this region. No located code reader.

| Offset | Value | Domain |
|--------|-------|--------|
| `0x7518` | `0x000072C0` | FLASH |
| `0x751C` | `0x00006500` | FLASH |
| `0x7520` | `0x000BFFFD` | FLASH |
| `0x7524` | `0x00007200` | FLASH |
| `0x7528` | `0x00007220` | FLASH |
| `0x752C` | `0x00007240` | FLASH |
| `0x7530` | `0x00007260` | FLASH |
| `0x7534` | `0x00007280` | FLASH |
| `0x7538` | `0x000072A0` | FLASH |
| `0x753C` | `0xFFFF9800` | RAM |
| `0x7540` | `0xFFFF84BD` | RAM |
| `0x7544` | `0xFFFF18E1` | RAM |
| `0x7548` | `0x000072C0` | FLASH |
| `0x754C` | `0x000072E0` | FLASH |
| `0x7550` | `0x00026A50` | FLASH |
| `0x7554` | `0xFFFF10F8` | RAM |
| `0x7558` | `0xFFFF6040` | RAM |
| `0x755C` | `0xFFFF6048` | RAM |

## 6. Five Appended Pages

All five `0x800`-byte pages at `0x0C0000–0x0C27FF` are byte-identical (SHA-256 `8559549461a59752f0f83524b4960f630f7be84f44f573283bbe1d0ca880dc8c`).

Loader copies page 0 only (flash `0x0C0000` → RAM `0xFFFF6040`, 0x800 bytes). No references into pages 1–4 found in whole-image scan.

Disposition: pages 1–4 are byte-identical duplicate data with no demonstrated active use. Not calibration alternatives.

## 7. Lookup Routine at `0x0073C0`

Located routine `0x0073C0–0x0074D8`. Reads from pointer-table literals, calls helper at flash `0x0002676C`, writes result to RAM `0xFFFF1916`. Reads mirror-adjacent offsets `0x0000`, `0x0008`, `0x001E`, and `0x0020` (the latter is WO70116's UpRev-added object — excluded from this WO).

No caller of `0x0073C0` located. Helper `0x0002676C` not disassembled.

| Literal | Value | Domain | Role |
|---------|-------|--------|------|
| `0x7558` | `0xFFFF6040` | RAM | mirror page base |
| `0x755C` | `0xFFFF6048` | RAM | mirror offset `0x0008` |
| `0x7568` | `0xFFFF605E` | RAM | mirror offset `0x001E` |
| `0x756C` | `0xFFFF85D6` | RAM | outside loader window |
| `0x7560` | `0xFFFF1916` | RAM | result destination |
| `0x7578` | `0x000BFF90` | FLASH | tail block ramp |
| `0x757C` | `0x000BFFA0` | FLASH | tail block ramp duplicate |
| `0x7580` | `0xFFFF6060` | RAM | mirror offset `0x0020` (WO70116 object) |
| `0x7584` | `0x0002676C` | FLASH | helper entry PC |

## 8. Donor Comparison

Marked **UNAVAILABLE**. Donor image/application identity and definition provenance not verified within this bounded work order. Not a blocker.

## 9. Hypothesis Dispositions

| Hypothesis | Disposition | Evidence anchor |
|------------|-------------|-----------------|
| H1 — mirror offsets `0x0260`, `0x0460`, `0x0660` are relocated OEM objects with identifiable source EAs | **SUPPORTED** | Exact stock matches: `0x00CA9E`/`0x011BC4` (512 B), `0x00D61E` (512 B), `0x00A49A` (256 B). Pointer slots retargeted. |
| H2 — `0x7200–0x72EF` arrays are active patch support data | **WEAKENED** | Bytes enumerated; pointer table references them; no code reader located. |
| H3 — pages 1–4 are active bank/alternative pages | **REJECTED** | All pages byte-identical; only page 0 loaded; no references into pages 1–4. |
| H4 — pages 1–4 are active bank/alternative pages | **REJECTED** | Duplicate of H3. |

## 10. Unresolved Limits

1. No reader PC located for any of the three priority mirror objects (16 pointer slots reference their RAM addresses; no dereferencing code found).
2. No reader PC located for low-region tables or pointer table `0x7518`.
3. Lookup routine `0x0073C0` located but helper `0x0002676C` not disassembled; no caller found.
4. Donor comparison UNAVAILABLE.

## 11. Outputs

- `EVIDENCE/osiris/EM43A_MIRROR_OBJECTS_2026-12-01.tsv` — machine-readable object matrix (13 rows)
- `CONTROL/WO70110.md` — execution report (CLOSED — BOUNDED COMPLETE)
