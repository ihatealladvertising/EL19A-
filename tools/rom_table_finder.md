# Simple ROM table finder

`tools/rom_table_finder.py` is a small command-line front door to the repository's existing SH7055/SH7058 lookup-helper scanner. It is intentionally not an auto-definition engine and does not replace `context_aware_scantool.py` or `auto_define_rom.py`.

## Run one ROM

From the repository root:

```bash
python tools/rom_table_finder.py "VERSA f501.bin"
```

Specify the output directory:

```bash
python tools/rom_table_finder.py target.bin --out-dir out/target_tables
```

Optionally compare candidate addresses and geometry against a RomRaider XML:

```bash
python tools/rom_table_finder.py target.bin --xml CALIBRATIONS/EL19A_SH7058_tunable_v22.xml
```

The existing ROM loader is used for BIN, DAT, S-record, Intel HEX, ZIP and supported Osiris inputs. The first version is limited to the SH7055/SH7058-style helper families already recognized by the existing scanner.

## Output

- `tables.tsv` — one row per discovered table base and geometry variant, with dimensions, element type, extent, bounds status, payload hash, call sites and axis references.
- `axes.tsv` — unique axis vectors referenced by those table candidates, with element type, point count, byte end and SHA-256.
- `unresolved_calls.tsv` — lookup-helper calls whose table pointer could not be resolved.
- `scan.json` — full machine-readable output from the established scanner backend.
- `summary.json` — image identity and concise counts, plus the tool's limitations.

## Interpretation boundary

The tool discovers **call-backed lookup-table candidates** for helper signatures that the SH705x backend knows how to recognize. It is not a raw-byte sweep that can guarantee every calibration object in every ECU. It may miss unreferenced data arrays, unknown reader/helper families, nonstandard layouts, and tables outside the inferred calibration window.

Addresses are decoded-image file offsets. A geometry or payload match is structural evidence only. The tool does not assign names, engineering units, scaling equations, control-function roles, or tuning authority. An optional XML is used for address/geometry comparison only; donor XML labels are not treated as target proof.

The ROM is read-only. Outputs are written separately. No ROM patching, checksum editing, flashing, or ECU communication is implemented.
