# EL19A curated V23 — RomRaider XML to TunerPro XDF export (2026-12-23)


> **Current-artifact pointer update — 2026-12-27:** This report preserves the original 2026-12-23 conversion snapshot. Its byte counts, hashes and 431-item / 446-axis totals below are historical and must not be used as the current V23 file pins. The currently checked-in pair is `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml` (657,222 bytes; SHA-256 `b4651b7787f11d70450c632a15416846feb16ac56e4659befa4a55c847dce3cf`; 472 roots / 462 nested axes) and `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xdf` (737,290 bytes; SHA-256 `77e9729db09d977450d87169a27d6d6449897e870c12e9a96d4804b952256f6a`; 472 items / 462 axes). Use `EVIDENCE/EL19A_8CMCKRN5_curated_v23_xdf_export_manifest.json` as the current machine-readable export manifest. This is a documentation pointer only; no regeneration or final release validation is claimed. The V24 release-integration gate recorded in WO90381 remains in force.


## Scope

- Added a workbench subcommand `xml-to-xdf` (`tools/nissan_sh705x_workbench.py`, converter module `lib/romtool/romraider_xml_to_xdf.py`) that converts a RomRaider XML calibration definition to a TunerPro XDF 1.60 definition.
- Generated the EL19A XDF from the current curated V23 XML. No ROM, XML, A2L or work-order file was changed. No calibrations were written to a vehicle.

## Pinned inputs and output

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml` (source) | 531,744 | `c2f19196de163e68b426c7eeba2ab97564dfafd3fe4752e107270b89448a9880` |
| `VERSA f501.bin` (bounds check only) | 1,048,576 | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` |
| `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xdf` (output) | 646,076 | `f1ca8ccd311bb982a65d53922fbda70e94c967e22330e5ae4c62f35173fb622f` |
| `EVIDENCE/EL19A_8CMCKRN5_curated_v23_xdf_export_manifest.json` | — | deterministic conversion summary |

Regenerate with:

```bash
python tools/nissan_sh705x_workbench.py xml-to-xdf \
  --xml CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml \
  --out CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xdf \
  --rom "VERSA f501.bin" \
  --json-out EVIDENCE/EL19A_8CMCKRN5_curated_v23_xdf_export_manifest.json
```

## Conversion result

- XDF format: `<XDFFORMAT version="1.60">`, header `flags=0x1`, `BASEOFFSET offset=0`, `DEFAULTS lsbfirst=0 signed=0 float=0`, `REGION 0x0..0x100000`.
- 431 items: 384 `XDFTABLE` (322 2D curves, 62 3D maps) + 47 `XDFCONSTANT` (source 1D scalars).
- 446 axes: 214 address-backed `EMBEDDEDDATA` axes + 232 static label-only axes. Static axis labels are computed from the raw `<data>` values with the inline axis scaling (for example `0x0A8A2` Y axis labels `-40..100` in 20 °C steps).
- 33 categories derived from the source `A//B//C` paths joined with ` / `; `CATEGORYMEM category` uses TunerPro's 1-based category numbering (verified against `19BE2A.xdf` and its header categories).
- Scaling expressions are emitted unchanged except variable case (`x` -> `X`); all 30 source expressions are plain arithmetic. `to_byte` is not needed because TunerPro inverts the equation.
- Signed sources (`int8`/`int16`, 5 items) carry `mmedtypeflags="0x1"`; all sources are big-endian or 8-bit `not_applicable`, so no lsbfirst flag is emitted.
- 2D root Y axes map to the XDF x axis with a one-row Z embed; 3D roots keep X and Y axes with `mmedrowcount=sizey`, `mmedcolcount=sizex`.
- `min`/`max` (tables) and `rangelow`/`rangehigh` (constants) are computed from the storage-type raw limits through the scaling equation.

## Validation performed

- ROM bounds check through the converter: 645 root/axis extents within the 1,048,576-byte image; no out-of-range extent.
- Independent XDF structure check: unique item IDs, every `CATEGORYMEM` in 1..33, every table has x/y/z axes, x `indexcount == colcount`, y `indexcount == rowcount`, label counts equal `indexcount`.
- Round-trip/parity tests in `tests/test_romraider_xml_to_xdf.py`: synthetic XML fixture (signed scalar, static-axis curve, address-axis 3D map, expression guards, bounds rejection, CLI) plus the full curated EL19A conversion (all 431 root addresses, titles, widths, geometry and equations match the source XML; output bytes equal the checked-in XDF).
- `python -m unittest tests.test_romraider_xml_to_xdf tests.test_nissan_sh705x_workbench_aliases -v`: 30 tests OK.

## Not verified

- TunerPro itself was not launched in this environment, so the file was not opened in the TunerPro UI. The format mirrors the pinned `19BE2A.xdf` v1.60 structure (`XDFTABLE`/`XDFCONSTANT`, axis `EMBEDDEDDATA`, label axes, `MATH`), but UI load and checksum editing behavior remain unverified here.
- The converter supports the RomRaider forms present in the curated EL19A XML (1D/2D/3D root tables with inline scalings). XML forms outside this subset raise an explicit error.
- `tests/test_xdf_el19a_bridge.py::CuratedV23BaseBridgeTests::test_curated_base_pin_validator_and_v22_coverage` fails on a stale pinned hash for `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml` (`aaf21889...` expected, `c2f19196...` actual). This is pre-existing on current `main` from the recent curated-XML updates and was not changed by this work.
