# EM43A Workbench Mirror Inventory — 2026-12-01

## Source pins
- Tuned ROMData: `EVIDENCE/osiris/EM43A.OsirisROM.romdata.bin` (1,048,576 B) SHA-256 `a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca`
- Stock ROMData: `EVIDENCE/osiris/EM43A Back To Stock.OsirisROM.romdata.bin` (1,048,576 B) SHA-256 `cabefd4be7cf13cfb8c81753cee830e0713a156d39487e3ab11f2636b885692c`
- Alias map: `EVIDENCE/osiris/EM43A_RAM_ROM_ALIAS_MAP_2026-12-01.json` (SHA-256 computed at run time, target ROM SHA pinned)

## Alias
- Source (RAM_EA): `[0xFFFF6040, 0xFFFF6840)` half-open
- Backing (ROM_EA): `[0x0C0000, 0x0C0800)` (file offset equal for flat 1 MiB)
- Length: 0x800; loader PC 0x0BE424; source 0x0C0000; destination 0xFFFF6040

## Scan denominators
| Run | Helpers | Calls total | Resolved | Unique tables | Nontrivial |
|---|---|---|---|---|---|
| Stock (no alias) | 35 | 374 | 354 | 287 | (see JSON) |
| Tuned baseline (no alias) | 35 | 374 | 334 | 279 | (see JSON) |
| Tuned alias-aware | 35 | 374 | 354 | 286 | (see JSON) |

Alias application on tuned: 22 arguments resolved; 12 RAM pointers remained unresolved (outside declared alias range).

## Diff
- Baseline (no alias): same-addr identical 279; same-addr differing 0; relocated exact 0; unmatched 8 (7 non-trivial).
- Alias-aware: same-addr identical 279; same-addr differing 0; relocated exact 8 (7 non-trivial); unmatched 0.

The 8 unmatched tuned tables (including the 7 non-trivial OEM tables) resolve exactly to stock counterparts via the RAM mirror, confirming them as relocations, not calibration edits. The separate UpRev lookup block at 0x0C0020–0x0C011F remains target-only.

## Six supplied object claims
All six verified: origin OEM bytes == mirror bytes (exact equality), alias resolves RAM EA to mirror flash ROM EA, extent fits alias. Dual origins 0x0CA9E and 0x11BC4 both preserved (both map to 0xFFFF62A0 / 0x0C0260). 0x0AA6A 64-byte item is a fragment unless scanner geometry proves otherwise (reported as supplied).

| origin | RAM | mirror | ext | status |
|---|---|---|---|---|
| 0x0FB0C | 0xFFFF6160 | 0x0C0120 | 128 | identical |
| 0x0AA6A | 0xFFFF6260 | 0x0C0220 | 64 | identical fragment |
| 0x0CA9E / 0x11BC4 | 0xFFFF62A0 | 0x0C0260 | 512 | identical, dual origin preserved |
| 0x0D61E | 0xFFFF64A0 | 0x0C0460 | 512 | identical |
| 0x0A49A | 0xFFFF66A0 | 0x0C0660 | 256 | identical |
| 0x0D59E | 0xFFFF67C0 | 0x0C0780 | 128 | identical |

## Tests
- New: `tests/test_nissan_sh705x_workbench_aliases.py` — 17 tests, all pass.
- Existing workbench tests: 17/18 pass; the single failure (`test_ref_index_cli_accepts_ems3110_pair_and_isolates_cross_arch`) is pre-existing and unrelated to this WO (verified via git stash on clean tree).

## Changed paths
- `tools/nissan_sh705x_workbench.py` (alias functions, CLI flags, scan/diff integration)
- `tools/sh7058_cross_rom_scanner.py` (address_aliases field in export)
- `tests/test_nissan_sh705x_workbench_aliases.py` (new)
- `EVIDENCE/osiris/EM43A_RAM_ROM_ALIAS_MAP_2026-12-01.json`
- Evidence scans/diffs listed in WO70112 required outputs
- `CONTROL/WO70112.md` (this report + status update)