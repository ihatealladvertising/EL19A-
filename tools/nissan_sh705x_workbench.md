# `tools/nissan_sh705x_workbench.py`

Unified, read-only CLI combining the cross-generation Nissan SH7055/SH7058 ROM scanner, structural `LOADER`/`FID`/`RAMF`/`IVT` metadata & checksum verifier (`ck_std`, `ck_alt2`, `LOADER80` `sum16`), EL19A metadata/XML/catalog/scope-matrix audit, variant-isolation & raw scalar diffing, and structural function/payload/A2L lead matching into one tool.

It imports helper discovery and call extraction directly from `tools/sh7058_cross_rom_scanner.py` (leaving `sh7058_cross_rom_scanner.py` unmodified).

---

## Subcommands

### 1. `scan` — Single-ROM Fingerprint, Checksums & Lookup Inventory
Loads raw `.bin`, `.zip` (`.bin`/`.s19`/`.hex`/`.dat` inside), Motorola `.s19`, Intel `.hex`, or Nissan Consult `.dat`:
- **Standard ECU `.dat` (`0x80 0x15 0xFC ... 0x34 0x82`)**: validates KWP frame checksums and inverts the 2-round 16-bit Feistel cipher into a `0xFF`-bootblock-padded SH7055 image.
- **`%6` Consult `.dat` (`0x25 0x36 <idx3> <len=0x20>`, e.g. `E1BR20E.dat`)**: validates block checksums, separates `0x80xxxx` SBL blocks, and decrypts `0x820000+` 32-byte blocks into a full 512 KiB SH7055 ROM.
- **Explicit non-SH705x / non-flat diagnostics**: validates and identifies Hitachi/Nissan TCM `0x80 0x19` `.dat` (`310364EM1C.dat`, `310364EP1B.dat`), unencrypted KWP2000 partial calibration `0xB8 0x15 0xF1` `.dat` (`8201032726.dat`), UpRev `UpRev Osiris ROM File` (`.OsirisROM`, listing header/sections), WinOLS `WinOLS File` (`.ols`/`.ols.zip`), and non-ROM image/PDF binaries (e.g. PNG `url.bin`).

Prints MCU/reset fingerprints, parsed `LOADERxx` + Application `FID`/`DATABASE` + `RAMF` pointers + `IVT` handler count, verified checksums (`ck_std` full-ROM 32-bit `sumt`/`xort`, `ck_alt2` split 32-bit at `FID-8`/`FID-4`, and `LOADER80` 16-bit `cal16@0x08200` + `main16@split`), discovered SH-2 lookup helpers across layout generations (`< 0x10000` pre-cal, `~0x15xxx` SH7055 mid-ROM, `>= 0x20000` SH7058 post-cal), resolved tables, dual-used axes, and reciprocal inverse pairs.

```bash
python3 tools/nissan_sh705x_workbench.py scan "EVIDENCE/VERSA f501.bin" --tsv /tmp/el19a_scan.tsv --json /tmp/el19a_scan.json
python3 tools/nissan_sh705x_workbench.py scan "EVIDENCE/Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR.zip"
python3 tools/nissan_sh705x_workbench.py scan "EVIDENCE/unknown_EM62B_SH7055.bin.zip"
python3 tools/nissan_sh705x_workbench.py scan "EVIDENCE/237108W94B.dat"
python3 tools/nissan_sh705x_workbench.py scan "EVIDENCE/E1BR20E.dat"
python3 tools/nissan_sh705x_workbench.py scan "EVIDENCE/sentra revhang/sentra_8U92A.bin"
```

Verified `scan` results across `EVIDENCE/`:
- `EVIDENCE/VERSA f501.bin` (`LOADER80`, `8CMCKRN5`, `SH705822N`): `cal16` & `main16` OK; `34` helpers, `379` calls (`364` resolved → `293` tables; `14` dual-used axes, `14` reciprocal endpoints).
- `EVIDENCE/23710-EL13A-08-C11-MR18DE-CVT.bin` (`LOADER80`, `8CMCKRN5`, `SH705822N`): `cal16` & `main16` OK; `34` helpers, `379` calls (`364` resolved → `293` tables).
- `EVIDENCE/23710-8W83B-08-C11-MR18DE-AT.bin` (`LOADER80`, `8CMCDVN3`, `SH705822N`): `cal16` & `main16` OK; `34` helpers, `379` calls (`363` resolved → `293` tables).
- `EVIDENCE/Nissan Tiida_C12W_3DD9A_705828N.bin` (`LOADER80`, `0KHDCFDZ7`, `SH705828N`): `cal16` & `main16` OK; `37` helpers, `764` calls (`734` resolved → `585` tables).
- `EVIDENCE/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/9APCTDEM06.s19` (`LOADER80`, `0KHDCFDZ7`, `SH705828N`): `main16@0x20000` OK, `cal16@0x08200` BAD (`0xC277` vs `0x5319`, sparse `0x1A000..0x1FFFF` unpopulated in engineering S19); `37` helpers, `764` calls (`734` resolved → `585` tables).
- `EVIDENCE/Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR.zip` (`LOADER80`, `1TRKH1HN6`, `SH705828N`, `2 MiB`): `cal16` & `main16` OK; `37` helpers, `604` calls (`595` resolved → `483` tables).
- `EVIDENCE/side project/64810223F121200000.hex` (`7V4YHZEB2`, `SH705822N`): historical scanner baseline reproduced at `36` helpers, `413` calls (`391` resolved → `306` table bases); current strict scanner emits `36` helpers, `408` calls (`386` resolved → `302` table bases). The historical-only four candidate bases are retained separately; see the V6 donor record below.
- `EVIDENCE/CF48D.bin` (`LOADER60`, `6ZV5UN11`, `SH705823N`): `ck_std` OK (`sumt@0x08C38`, `xort@0x08C30`); `34` helpers, `376` calls (`357` resolved → `279` tables).
- `EVIDENCE/23710-EE310-07-C11-MR18DE-MT.bin` (`LOADER40`, `4CMC2LPDA`, `SH705520N`): `ck_std` OK (`sumt@0x072A0`, `xort@0x07298`); `37` helpers, `327` calls (`310` resolved → `249` tables).
- `EVIDENCE/E1BR20E.dat` (`LOADER40`, `9CMCVAPD31`, `SH705520N`): `%6` decrypted cleanly (`ck_std` OK: `sumt@0x06CEC`, `xort@0x06CE4`); `36` helpers, `351` calls (`331` resolved → `267` tables).
- `EVIDENCE/unknown_EM62B_SH7055.bin.zip` (`LOADER80`, `1CMC7QPD401`, `SH705519N`): `ck_alt2`, `cal16`, `main16` OK; `34` helpers, `339` calls (`335` resolved → `275` tables); `EVIDENCE/r4r42r24r2.bin` flags `ck_alt2=BAD` and `main16=BAD`.
- `EVIDENCE/237108W94B.dat` / `237108W95B.dat` / `23710EL58B.dat` / `23710EL59B.dat` (`4CMC7NPDF2`, `SH705519N`): `ck_alt2`, `cal16`, `main16` OK; `36` helpers, `319` calls (`313` resolved → `254` tables).
- `EVIDENCE/sentra revhang/sentra_8U92A.bin` & `NoRevHang_Sentra_8U92A.bin` (`LOADER10`, `5X61BECCNA`, `SH705513N`): `ck_std` OK (`sumt@0x06508`, `xort@0x06500`); `32` helpers, `270` calls (`256` resolved → `212` tables).

---

### 2. `audit` — Unified EL19A Cross-Check & Enriched TSV Export
Cross-references EL19A caller-backed tables against:
- `CALIBRATIONS/EL19A_release1_conservative.xml` (`254` definitions)
- `CALIBRATIONS/discovered_tables_catalog.csv` (`179` rows)
- `CALIBRATIONS/RELEASE1_SCOPE_MATRIX_R1.csv` (`254` rows)
- Sibling MR18DE ROMs (`EL13A` CVT, `8W83B` AT, `EE310` pre-cal MT) for payload conservation vs. variant changes
- Structural function/payload/A2L matches against `64810223F121200000.hex` + `64811000p2_m.a2l` (`SH705822N`) and `9APCTDEM06.s19` + `RFCC_2XHK19BDF1.a2l` (`SH705828N`), including `COMPU_METHOD` engineering units/scaling and referenced `MEASUREMENT` RAM cells.

```bash
python3 tools/nissan_sh705x_workbench.py audit --tsv /tmp/el19a_audit.tsv
```

Verified `audit` summary on `VERSA f501.bin`:
- `293` caller-backed tables (`178` in Release 1 XML, `115` missing from XML/catalog/scope matrix; `76` XML-only entries).
- Flags the `1` helper-vs-XML geometry mismatch (`0x0FEE0`: XML `1x32` vs `sub_22E98` `2D_IMPL uint16 64x1` spanning `0x0FEE0-0x0FF5F`).
- Lists all `14` linked axis / reciprocal pairs (including `0x0DE6E` ↔ `0x0E2ED` and `0x0CD56` ↔ `0x0FEC0`).
- Exports a `294`-line enriched TSV (`293` table rows + header) with variant flags and dual-A2L lead columns.

---

### 3. `inspect` — Targeted Table / Function / Literal Drill-Down
Inspects any hex address in the target ROM:
- **Table address** (e.g. `0x0FEE0`, `0x0D856`): helper geometry, byte span, axis addresses, XML status, decoded ROM values, caller function(s), and top V6/Juke A2L matches with units/scales and RAM names.
- **Caller function address** (e.g. `0x6B168`): every table call inside the `4F22` prologue window plus top ranked V6 and Juke structural function matches.
- **RAM / scalar literal** (e.g. `0xFFFF85DA`): 32-bit literal pool occurrences, same-address A2L `MEASUREMENT` hint (if any), and nearest enclosing matched lookup function(s).

```bash
python3 tools/nissan_sh705x_workbench.py inspect 0x0FEE0
python3 tools/nissan_sh705x_workbench.py inspect 0x6B168
python3 tools/nissan_sh705x_workbench.py inspect 0x0D856
python3 tools/nissan_sh705x_workbench.py inspect 0xFFFF85DA
```

---

### 4. `diff` — Cross-ROM Table & Raw Scalar Diff
Compares helper-resolved lookup tables between any two ROMs (`.bin`/`.zip`/`.s19`/`.hex`/`.dat`), separating same-address matches, same-address differing calibrations, exact-payload relocations, and non-trivial unmatched/variant-specific tables. When both ROMs have equal size, appends a raw byte/scalar cluster diff outside already-reported table diffs (with ASCII/u8/u16/u32 formatting, checksum field tags `ck_std`/`ck_alt2`/`LOADER80 sum16`, axis proximity, and 32-bit literal pool cross-references; use `--raw-limit N` or `0` for unlimited).

```bash
python3 tools/nissan_sh705x_workbench.py diff "EVIDENCE/VERSA f501.bin" "EVIDENCE/23710-EL13A-08-C11-MR18DE-CVT.bin"
python3 tools/nissan_sh705x_workbench.py diff "EVIDENCE/VERSA f501.bin" "EVIDENCE/23710-8W83B-08-C11-MR18DE-AT.bin"
python3 tools/nissan_sh705x_workbench.py diff "EVIDENCE/sentra revhang/sentra_8U92A.bin" "EVIDENCE/sentra revhang/NoRevHang_Sentra_8U92A.bin"
python3 tools/nissan_sh705x_workbench.py diff "EVIDENCE/unknown_EM62B_SH7055.bin" "EVIDENCE/r4r42r24r2.bin"
python3 tools/nissan_sh705x_workbench.py diff "EVIDENCE/237108W94B.dat" "EVIDENCE/237108W95B.dat"
```

Verified `diff` metrics:
- `EL19A` vs `EL13A` (CVT): `256` identical, `37` same-address differing payloads.
- `EL19A` vs `8W83B` (AT): `1` same-addr identical, `4` same-addr differing, `258` relocated exact-payload matches (`153` non-trivial), `30` unmatched (`27` non-trivial variant-specific/changed candidates).
- `sentra_8U92A.bin` vs `NoRevHang_Sentra_8U92A.bin`: `212` identical tables, `6` non-table differing bytes in `4` clusters (`0x05AF8` u8 `44->104`, `0x05B59` u8 `10->170`, plus `ck_std xort@0x06500` and `ck_std sumt@0x06508`).
- `unknown_EM62B_SH7055.bin` vs `r4r42r24r2.bin`: `275` identical tables, `8` differing bytes (`0x10404..0x1040B` tagged as `ck_alt2 sumt/xort [OK -> BAD]`, `pool32` refs `0x14320`, `0x1431C`).
- `237108W94B.dat` vs `237108W95B.dat`: `253` identical tables, `1` same-address differing table (`0x0AFCE`), `21` non-table differing bytes in `11` clusters (`0x08200..0x08201` tagged as `LOADER80 cal16 [OK]`).

---

### 5. `scalar-alignment-audit` — Target Check for Donor-Aligned Scalars

Audits scalar-alignment TSV rows against target ROM bytes, optionally joining the workbench scalar-candidate catalogue and an aligned XML fragment by exact EL19A address. It records raw bytes, unsigned big-endian values, bounds, scanner width matches (with candidate element types retained), and XML address hits for each input row. One- and two-byte values are compared directly; four-byte rows remain unresolved because donor conversions and target storage types are not inferred. Names, tiers, conversions, units, and XML scaling remain source hypotheses.

```bash
python3 tools/nissan_sh705x_workbench.py scalar-alignment-audit \
  --rom "EVIDENCE/VERSA f501.bin" \
  --alignment EVIDENCE/EL19A_scalar_alignment_v2.tsv \
  --xml-fragment EVIDENCE/EL19A_scalars_A2L_aligned_v2_fragment.xml \
  --catalogue /tmp/el19a_catalogue.json \
  --out-prefix /tmp/el19a_scalar_alignment_audit
```

The command writes `<prefix>.json` with source and ROM hashes plus row-level joins, and `<prefix>.tsv` for review. It does not add declarations to XML or promote A2L metadata.

## Evidence Boundary

- Helper geometry, ROM byte extents, checksums, and call sites in `VERSA f501.bin` are **target-ROM structural facts**.
- Any symbol names, engineering units, scaling formulas, and `MEASUREMENT` RAM names pulled from sibling ROMs (`EL13A`, `8W83B`, `EE310`) or the V6 (`64811000p2_m.a2l`) and Juke (`RFCC_2XHK19BDF1.a2l`) A2L pairs are **structural leads / hypotheses only** — never proof on EL19A until independently verified in EL19A target code (reader + consumer trace).


## V6 first-class donor / cross-ROM preservation (2026-11-27)

The Intel HEX at `EVIDENCE/side project/64810223F121200000.hex` is now indexed as a ROM donor, not an A2L input. The current strict workbench export and the historical 306-candidate scanner output are both preserved.

- **Historical scanner** `1f302841b3ec5add5b3beb0644211b1375084c3d`: 36 helpers, 413 calls, 391 resolved calls, 306 table bases.
- **Current strict scanner**: 36 helpers, 408 calls, 386 resolved calls, 302 table bases.
- **Address reconciliation**: all 302 current bases are in the historical set; four historical-only bases remain explicitly labelled as such: `0x0CE32`, `0x0DACE`, `0x0E57A`, `0x10528`. Five historical call PCs are not re-emitted by the current scanner: `0x44946`, `0x45F04`, `0x4C93A`, `0x4EBBA`, `0x7D52C`.
- **Expanded cross-ROM index**: 151 ROMs, 7 XML documents and one candidate A2L association; the V6 catalogue contains all 306 candidates, with 302 also emitted by the current strict scanner.
- **EL19A comparison across the 306-candidate union**: 832 exact-payload candidate pairs (110 EL19A addresses / 102 V6 addresses); 15,290 same-geometry differing-payload pairs (290 EL19A addresses / 305 V6 addresses); 124 EL19A candidate addresses with V6 cross-reference hits. Geometry means element type, dimensions and byte length; identical variants emitted by both scanner revisions are deduplicated.
- **A2L boundary**: `64811000p2_m.a2l` remains `PROVISIONAL_UNVERIFIED` against the V6 HEX, pending independent pairing evidence (WO65212). Its same-address symbols are association leads only, not proof or semantic truth for V6 or EL19A.
- **Evidence bundle**: `EVIDENCE/V6_FIRST_CLASS_DONOR_2026-11-27/` contains the full merged compressed index, historical and current per-call exports, per-address catalogues, reconciliation, EL19A comparison matrices, provisional cross-reference, README and SHA-256 manifest.

All V6 matches remain donor-side structural evidence. Do not transfer names, units, scaling or calibration semantics to EL19A without target-side reader and consumer evidence.


## Nissan master-ROM and structural-family index

The workbench exposes a relational ROM-reference index. It keeps four identities separate: UpRev catalogue ROM code, Nissan binary FID/ECUID, decoded-image SHA-256, and an inferred structural-family candidate.

Build an index from existing scanner outputs:

```powershell
python tools/nissan_sh705x_workbench.py rom-index build --rom-id-crosswalk EVIDENCE/NISSAN_ROM_ID_CROSSWALK_2026-11-27.tsv --vehicle-catalog EVIDENCE/NISSAN_ROM_VEHICLE_CATALOG_2026-11-27.tsv --ecu-fid-catalog EVIDENCE/NISSAN_ECU_FID_CATALOG_2026-11-27.tsv --scan-inventory EVIDENCE/NISSAN_ROM_FAMILY_INDEX/workbench/scan_inventory.tsv --catalogue-dir EVIDENCE/NISSAN_ROM_FAMILY_INDEX/workbench/scans --dat-scan-index EVIDENCE/NISSAN_DAT_DETAILED_SCAN_INDEX_2026-11-27.tsv --base-table-objects EVIDENCE/NISSAN_BASE_TABLE_SET_2026-11-27/NISSAN_BASE_TABLE_OBJECTS_2026-11-27.tsv.gz --reference-index EVIDENCE/NISSAN_ROM_FAMILY_INDEX/workbench/rr_roms_reference_index.json --out-dir EVIDENCE/NISSAN_ROM_FAMILY_INDEX
```

Query a ROM code, binary FID or decoded image hash:

```powershell
python tools/nissan_sh705x_workbench.py rom-index query --index EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_family_index.json --rom-code CD008
python tools/nissan_sh705x_workbench.py rom-index query --index EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_family_index.json --fid 2XHK19BDF1
```

For a fresh corpus scan followed by index generation, use `python tools/run_nissan_rom_family_index.py`. That orchestration uses the current workbench scan path, rebuilds the existing ROM/RomRaider reference index, and joins the current folder scan with the 431-DAT detailed scan index and 434-layout base-table set. See `tools/nissan_rom_family_index.md` for output schemas and relationship/evidence policy.

The identifier join also follows an exact primary-FID → ECU/FID inventory record → ECUID → ROM-code crosswalk when available. The binary FID and UpRev ROM code are retained as separate identifiers with separate link provenance; the bridge does not make the two namespaces equivalent.

---

## Read-only XML audit (`xml-audit`)

`xml-audit` audits an existing RomRaider definition without editing it. It reuses `validate_romraider_xml()` from `tools/romraider_xml_export.py` (there is no second validator) and adds optional target-ROM payload checks and hash-pinned evidence. Output is one deterministic, sorted JSON document plus a one-line console summary on stderr.

```bash
python tools/nissan_sh705x_workbench.py xml-audit --xml CALIBRATIONS/EL19A_1.0.xml
python tools/nissan_sh705x_workbench.py xml-audit --xml CALIBRATIONS/EL19A_1.0.xml --rom "EVIDENCE/VERSA f501.bin" --json-out /tmp/el19a_xml_audit.json
python tools/nissan_sh705x_workbench.py xml-audit --xml def.xml --rom target.bin \
  --reader-source reader_observations.json --known-bad known_bad.json --swapxy auto
```

Structural states (always computed): parse errors, missing `<romid>/<ecuid>`, missing scaling references, unsupported storage widths, non-positive dimensions, invalid hex addresses, table and nested-axis ROM bounds, duplicate table/axis names, partially overlapping table and axis extents, and axis length versus parent dimension. Overlaps are preserved as explicit diagnostics; they are never auto-resolved.

Payload states (only with `--rom`): decoded element count, distinct values, flat-payload warning, heuristic pointer-like warning (unsigned element in `[0x1000, rom_size)`, 4-byte aligned, at least 75% of at least four elements), and per-axis length/monotonicity. Unsupported or absent raw representation is reported as `UNVERIFIED`/`unavailable_no_rom`, never as a pass.

Evidence pinning: `--known-bad` and `--reader-source` JSON inputs only apply when their `target_rom_sha256` equals the SHA-256 of the supplied ROM. A mismatch is recorded in `unavailable_evidence` and the rule is not applied; no global or EL19A-specific blacklist is built in. The audit records the SHA-256 of the XML, ROM, reader source and known-bad file it actually consumed.

Axis orientation: `--swapxy auto|keep|swap` only changes the *reported* orientation relative to reader argument order. `auto` reports `consistent`, `swapped` or `unresolved`; `keep` asserts the source XML order; `swap` reports the transposed interpretation and emits a `swapxy_override_applied` warning. The source XML is never rewritten or transposed, and `xml_modified` is always `false`.

Exit status: `0` when no structural error is present (warnings and unavailable evidence do not fail), `1` when structural errors are found, so the command can gate a later definition build without repairing it.

---

## RomRaider XML to TunerPro XDF (`xml-to-xdf`)

`xml-to-xdf` converts a RomRaider XML definition to a TunerPro XDF 1.60 definition without reading or changing a ROM. Root `1D` scalar tables become `XDFCONSTANT` items; `2D` curves become one-row `XDFTABLE` items with the source Y axis mapped to the XDF x axis; `3D` maps keep their X and Y axes. Address-backed axes become `EMBEDDEDDATA` axes; static axes become label-only axes whose labels are computed from the raw `<data>` values with the inline axis scaling. Scaling expressions must be plain arithmetic; `x` is emitted as TunerPro `X`. Signedness comes from the source `storagetype`; big-endian sources use the XDF defaults (`lsbfirst="0"`). Categories use the 1-based `CATEGORYMEM` numbering that TunerPro writes. Every emitted root and address-backed axis is bounds-checked when `--rom` is supplied.

```bash
python tools/nissan_sh705x_workbench.py xml-to-xdf \
  --xml CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml \
  --out CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xdf \
  --rom "VERSA f501.bin"
```

Optional `--json` prints the full conversion summary and `--json-out PATH` writes the same deterministic summary JSON.

---

## Span semantics (half-open byte extents)

Every table and axis extent in workbench, scanner and catalogue output is a half-open byte range
`[start, end_exclusive)`, where `end_exclusive = start + element_count × element_width`. The final
included byte is therefore `end_exclusive - 1`; an extent whose `end_exclusive` exceeds the ROM size
is out of bounds and is reported, not truncated.

Workbench table records now carry both fields:

- `end_exclusive` — canonical machine field, identical to the scanner span and the per-address
  catalogue geometry variant.
- `end` — inclusive last byte, retained for display and legacy consumers and always derived as
  `end_exclusive - 1`. It is never used for arithmetic that decides inclusion.

The `scan` TSV keeps its original columns unchanged (`end` is inclusive) and appends a trailing
`end_exclusive` column; the enriched `audit` TSV does the same. `inspect` prints the half-open range
and names the inclusive last byte explicitly. `diff` uses half-open ranges for byte coverage and for
enclosing-table annotation, so an adjacency (`A.end_exclusive == B.start`) is not treated as an
overlap while a true boundary overlap (`B.start < A.end_exclusive`) is.

Scanner-side span semantics are unchanged: `sh7058_cross_rom_scanner` and `sh705x_discovery_v2`
already emit `end_exclusive`, and `tools/test_nissan_sh705x_workbench.py` asserts workbench, scanner,
catalogue, JSON and TSV agree on the final byte for a synthetic table.

---

### 6. `dossier` — Read-Only Address Evidence Dossier

One address is joined against pinned, existing sources into a deterministic, source-attributed
dossier. The contract is `CONTROL/WORKBENCH_DOSSIER_CONTRACT.md`
(`spec:sh705x-workbench-dossier-v1.0.0`); the implementation is `tools/nissan_sh705x_dossier.py`
and the workbench registration is a thin `cmd_dossier` wrapper.

```bash
python3 tools/nissan_sh705x_workbench.py dossier file:0x8550
python3 tools/nissan_sh705x_workbench.py dossier file:0x848A --pretty
python3 tools/nissan_sh705x_workbench.py dossier ram:FFFF848A --jsonl
python3 tools/nissan_sh705x_workbench.py dossier 0x0848A --tsv
python3 tools/nissan_sh705x_workbench.py dossier file:0x848A --ref-index EVIDENCE/donor_ref_index.json
```

Address grammar — three disjoint domains, never joined by numeric suffix or low bits:

| Token | Domain |
|---|---|
| `file:0x0848A`, `off:0848A` | `file_offset` |
| `rom:0x0848A`, `ea:0848A` | `rom_ea` |
| `ram:FFFF848A`, `ram:0xFFFF848A` | `ram_ea` |
| bare `0x0848A` | `auto` — one independent candidate per domain, `resolution_status="ambiguous"` |

An unknown prefix or malformed token is `ambiguous` with a reason; it never defaults to `rom_ea`.

Sections, in fixed order: `envelope` (spec id, run id, tool and input hashes, argv, python version,
`deterministic_id`), `query`, `rom_identity`, `address_space`, `source_manifest`,
`structural_candidates`, `readers_writers`, `axes_geometry_conflicts`, `xml_a2l_matches`,
`donor_only_leads`, `findings_links`, `wo_references`, `source_discrepancies`, `unresolved`.

Behavioural guarantees:

- **Read-only.** No ROM scan, no instruction re-decode, no index rebuild, no write to
  `CALIBRATIONS/`, `FINDINGS/`, the canonical address register or any source index.
- **Every source carries a status.** `PRESENT`, `UNAVAILABLE`, `STALE` or `AMBIGUOUS` with a reason
  and the observed/expected hash. An empty section is never an absence proof.
- **Raw ROM is unavailable.** `rom_identity.availability` is `UNAVAILABLE` with inherited identity
  (`8CMCKRN5`, SH7058, pinned `bfe037e8…`); no byte read is claimed.
- **Duplicates and conflicts survive.** Overlapping spans stay separate, variant geometry and axes
  keep conflict flags, and half-open `[start, end_exclusive)` spans are canonical.
- **Counts are never invented.** A single cited PC is `count_status="derived_single_site"`; the
  explicitly non-authoritative `~120–126` at `FFFF84BA` stays `observation_count=null`.
- **Findings pointers are exact-address lookups only** (`FINDINGS/INDEX.md` table rows). Register
  pointers that disagree with the current index are emitted as `stale_register_pointer` and a
  `source_discrepancies` row; neither source is edited.
- **Donor material is typed donor.** Reference-index rows are `evidence_class="donor"` with
  `is_target_proof=false` and never populate a target name, unit or scaling.
- **Deterministic.** Sorted keys and stable row order; `--json-out` and two identical runs are
  byte-identical, and `deterministic_id` is reproducible from `run_id` plus the sorted dossier.

Output modes: canonical JSON on stdout (UTF-8 bytes, locale-independent), `--jsonl` for one compact
line per section and row with a `section` discriminator, `--tsv` for a derived review view whose
header carries `spec_id`, and `--json-out PATH` for a file. Output is a review projection only: the
frozen register, crosswalk and Findings records remain the authorities.

---

### 7. `multi-donor-alignment` — Donor-Independence and Duplicate Safeguards

Implements `spec:sh705x-scalar-alignment-safeguards-v1.0.0`
(`CONTROL/SCALAR_ALIGNMENT_ENHANCEMENT_CONTRACT.md`) over already-published artefacts. The
implementation is `tools/romraider_scalar_alignment.py`; the workbench registration is a thin
`cmd_multi_donor_alignment` wrapper.

```bash
python3 tools/nissan_sh705x_workbench.py multi-donor-alignment \
  --out-prefix EVIDENCE/WO70061_multi_donor_scalar_alignment
```

Nine sections: `envelope` (spec id, run id, input hash, `deterministic_id`, `source_manifest[]`),
`target_anchor` (with the bounded `0x0848A`/`0x0848B`/`0x08550`/`FFFF85DF` anchor checks),
`declarations[]`, `identity_evidence[]`, `correlation_groups[]`, `alignment_rows[]`,
`aggregation[]`, `acceptance[]` and `unresolved[]`.

Guarantees:

- **Every declaration is preserved** — 2,680 rows at the current corpus, one record per row, with
  the raw record and source line; nothing is collapsed.
- **Independence needs both an exact XML ECUID→primary-FID link and a distinct decoded SHA-256.**
  The current corpus has zero exact links, so no donor is marked independent and every tier keeps
  one collapsed vote (`demoted=true`).
- **Correlation is not identity.** Exact container duplicates and shared-A2L images form groups with
  `vote_weight=1`; the >95% same-length window similarity is a review trigger only.
- **Collisions keep every row.** Repeated target addresses set `collision_flag=true`, demote the
  aggregate tier and leave `selected_winner=null`.
- **Widths stay honest.** 1/2-byte unsigned comparisons are evaluated; 4-byte rows remain
  `UNRESOLVED_SIZE4_TYPE_CONVERSION` and no width is ever coerced into a match.
- **Anchors use target bytes only.** `0x0848A`/`0x0848B` raw `0x43` and `0x08550` raw `0x0A` come
  from the pinned audit; `ram:FFFF85DF` stays `UNRESOLVED` with no borrowed count.
- **Deterministic output.** Sorted JSON with a reproducible `deterministic_id`, plus a derived TSV
  whose header carries `spec_id`; repeated runs are byte-identical.

## Address aliases (RAM mirror -> ROM backing)

Aliases are opt-in and ROM-hash-bound. With no `--address-map`, behavior is unchanged.

CLI:
- `scan <rom> --address-map <json>`
- `diff <rom_a> <rom_b> --address-map-a <json> --address-map-b <json>`

Schema: `sh705x-address-alias-map-v1`. Required fields: `schema`, `alias_id`, `target_rom_sha256`, `aliases` (non-empty). Each alias: `id`, `source_start`, `source_end_exclusive`, `backing_start`, `length`, `rom_ea_to_file_offset_delta` (default 0). Validation is fail-closed on SHA mismatch, overlap, out-of-bounds backing range, length mismatch. A candidate whose byte extent crosses the alias end is rejected, never truncated. Raw `raw_r4/raw_r5/raw_r6` are preserved; resolved backing ROM EA/file offset, alias id and offset are added under `address_aliases`.
