# EL19A V20 — WO90258 Axis/Table and WO90262 Z-Scale Integration

**Status:** CI-validated on main. V20 target XML audit passed, the RomRaider exporter regression passed 27/27, and work-order registry validation passed.

## Pinned inputs and outputs

- Target: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / 1 MiB / big-endian; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- V19 XML: `CALIBRATIONS/EL19A_SH7058_tunable_v19.xml`, blob `298ae400e65e28c5b93fc052a8fae1bfcb9b3835` (immutable).
- V19 reader-source: `CALIBRATIONS/EL19A_SH7058_tunable_v19_reader_source.json`, blob `0a043ea1c5f2a1646b8c95aff1e7c46f709fa51b` (immutable).
- V20 XML: `CALIBRATIONS/EL19A_SH7058_tunable_v20.xml`, blob `f6b1921aabe2aa1dd1e5459e9d226f7782ecf748`.
- V20 reader-source: `CALIBRATIONS/EL19A_SH7058_tunable_v20_reader_source.json`, blob `daf5945cc2e39a4d7f4b56615b4858adeaf05dac`.

## Argument-validated query-to-axis corrections

### 0x0A452

Target call `0xAEE4C` / `sub_22C00` uses row/Y in R5 and column/X in R6. Corrected X=`0x0F57E` to query `U8[FFFF84BA]` (AN27 channel 0x1B NTC output; degC=`raw-50`), and Y=`0x0F576` to query `U8[FFFF85A4]` (RPM x50). V19 had these query-to-axis associations reversed. Z remains Raw_UBYTE; map function remains [P].

### 0x0ADF2

Target call `0xAE910` / `sub_22C00`: X=`0x0F4CA` is the stack-supplied `U16[FFFF8494]>>8` query (raw), while Y=`0x0F4AE` receives `U8[FFFF85A4]` (RPM x50). V19 associated FFFF85A4 with X and FFFF8494 with Y; this is corrected. Flat/constant payload disposition is retained.

### New reachable root 0x0AF72

Added 8x8 UBYTE map. At `0xAE928`, X=`0x0F50A` uses stack-supplied `U16[FFFF8494]>>8` (raw); Y=`0x0F4AE` uses `U8[FFFF85A4]` (RPM x50). It is a distinct root from 0x0ADF2, sharing only the Y axis. Z remains Raw_UBYTE.

### Conditional flat six-vector family

Added five V19-missing roots `0x0F16E`, `0x0F17E`, `0x0F18E`, `0x0F196`, `0x0F19E`; retained and axis-corrected `0x0F176`. The selector path in `sub_5ADE8` branches on `U8[FFFF84CB]` and `FFFF1D7C.bit7`; all six target vectors contain eight `0x4D` bytes, share axis `0x0F186`, and use `U8[FFFF85A4]` (RPM x50). They are explicitly `[CONST]`, flat, conditional family members, not varying map candidates. Z remains Raw_UBYTE.

## Remaining requested input-axis dispositions

| Root | Query and displayed axis | V20 treatment | Z boundary |
|---|---|---|---|
| `0x0EBC8` | `U8[FFFF84B8]`; AN27 rescaled ECT, `0.625*x-40 °C` | Promoted its static Y grid | Result stack-local; raw Z |
| `0x0E8B0` | `U8[FFFF84B8]`; AN27 rescaled ECT, `0.625*x-40 °C` | Promoted its static Y grid | Z semantics unresolved; raw |
| `0x0E9BC` | `U8[FFFF84BF]`; AN31/IAT rescaled NTC, `0.625*x-40 °C` | Promoted its static Y grid | WO65200 records dead result stores; raw Z |
| `0x0F176` | `U8[FFFF85A4]`; `0x0F186` RPM x50 | Promoted shared family axis | Flat conditional family; raw Z |
| `0x0FC90` | `U8[FFFF84BA]<<8` against `0x111EA`; display `x/256-50 °C` | Promoted its Y axis | UWORD Z remains raw |
| `0x0E700` | caller-computed `U8[FFFF11B8]`; domain unknown | Kept fixed grid `0..224 step32` raw | Result consumed, but no physical domain; raw Z |
| `0x0E708` | `U8[FFFF11BC]`; not written in bounded caller | Kept fixed grid `0..224 step32` raw | Result never read; raw Z |
| `0x0EB30` | conditional timer-derived feedback; `U16[FFFF85B2]` and gates | Kept fixed grid `0..240 step16` raw | Do not label RPM or infer a cut endpoint; raw Z |
| `0x0E800` | no code reference found in WO90139 bounded search | Kept fixed grid `0..240 step16` raw | No physical query axis; raw Z |

The FFFF84B8/FFFF84BF temperature labels refer to rescaled NTC query bytes, not the raw PID reporting cells. They are not donor A2L Z-value conversions. WO65200 specifically disallows importing the donor Celsius Z scale to 0x0E9BC.

## Cleared WO90262 Z-value conversions

| Root | Target arithmetic | V20 Z display | Exclusion boundary |
|---|---|---|---|
| `0x10286` | `((A*(65536-w))+(B*w))>>16` | `raw/65536`, dimensionless fraction | Do not transfer donor percent symbol or throttle/load/torque semantics |
| `0x108B4` | `(a*x+(65536-a)*y_prev)>>16` | `raw/65536`, dimensionless fraction | Preserve existing RPM query axis; no physical meaning assigned to filtered signal |
| `0x10954` | `raw-32768` centered result reported; ×0.1/Nm not target-proven | Kept Raw_UWORD | Row remains NOT_RECHECKED; no Nm scaling |

Only 0x10286 and 0x108B4 changed root Z scaling. Query transforms were not reused as Z formulas. Remaining eight WO90262 NOT_RECHECKED candidates and all other un-cleared candidates remain raw.

## Structural counts

| Metric | V19 | V20 |
|---|---:|---:|
| Calibration roots | 356 | 362 |
| Child axes | 365 | 372 |
| Inline scaling elements | 721 | 734 |
| Raw-scaled roots | 329 | 333 |
| Non-raw-scaled roots | 27 | 29 |
| Raw-scaled axes (Raw_UBYTE/Raw_UWORD/Axis_Raw) | 275 | 271 |
| Non-raw axes | 90 | 101 |

Delta: six roots added (0x0AF72 plus five conditional family members); seven child axes added; five existing input axes promoted from raw to a target-supported physical display; two Z scalings promoted to dimensionless Q0.16 fractions. V19 remains unchanged.

## Validation and limits

- V20 XML parsed with a balanced tag-stack check; no duplicate root storage addresses.
- Counts and root presence checked against the requested inventory; V20 XML and reader-source were fetched back from `main` and matched their generated content.
- V20 target `xml-audit` workflow run `48433917174`: `valid=True`, `errors=0`, `swapped=0`, `unresolved=0`, `duplicate_axis_name=0`; 362 tables, 372 axes; 140 axis orientations consistent and 222 unverified because they are static/no-storage or otherwise lack a direct ROM-address observation. Warnings are diagnostics: 144 flat table payloads, 18 pointer-like payloads, and one overlapping extent; none are audit errors.
- RomRaider exporter regression suite: **27/27 PASS**. Work-order registry: **VALIDATION PASS**.
- Workflow head commit: `c54feeeb6a1dccdf4c1772d44bf4066afbe98c93`. V20 audit artifact: `el19a-v20-xml-audit`.
- Physical meanings not promoted: 0x0E700/0x0E708/0x0EB30/0x0E800 raw domains, all flat family Z values, and all uncleared WO90262 candidate Z values.
- No change was made to the target ROM, LST, A2L, V19 XML or V19 reader-source.

## Evidence anchors

- WO90258: `EVIDENCE/EL19A_WO90258_V19_QUERY_CANDIDATE_VALIDATION_V1.md` and its TSV.
- NTC query producers: `CONTROL/WO65056.md`, `CONTROL/WO65724.md`, `CONTROL/WO65239.md`.
- 0x0E9BC dead-store boundary: `CONTROL/WO65200.md`.
- 0x0E700/0x0E708 separate-path boundary: `CONTROL/WO65203.md` and `CONTROL/WO65290.md`.
- 0x0EB30 conditional feedback boundary: `CONTROL/WO90170.md`.
- 0x0EBC8 query provenance and false 0x0EBD8 proximity association: `CONTROL/WO90173.md` and WO90258 candidate audit.
- 0x0E800 no-reader boundary: `CONTROL/WO90139.md`.
- Conditional flat family: `FINDINGS/records/FND-000046.md` / `CONTROL/WO90043.md`.
- Z-value formulas: `EVIDENCE/EL19A_V20_COMPU_AUDIT/v20_candidate_callsite_dispositions_remaining73_v1.tsv` plus WO65278 and WO90198.