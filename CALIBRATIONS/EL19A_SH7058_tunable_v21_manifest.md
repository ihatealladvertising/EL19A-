# EL19A SH7058 Tunable V21 — FFFF85A4 Raw Query-Domain Correction

**Status:** V21 artifacts generated; XML audit, V20→V21 structural diff, exporter regression and registry validation pending.  
**Target:** Versa EL19A / MR18DE / SH7058 / FID `8CMCKRN5` / 1 MiB / big-endian  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Work order:** `CONTROL/WO90264.md`  
**Predecessor:** CI-validated V20; V20 remains immutable.

## Why V21 exists

The V20 XML had used an RPM×50 display for several axes queried by `U8[FFFF85A4]`. Closed WO90260 later completed the target source and mirror trace and explicitly left the final byte's physical domain unresolved. The prior RPM display is therefore not supported.

WO90260 establishes the following target arithmetic:

1. `loc_3470C` reads `U16[FFFF8596]` and shifts right three into `U16[FFFF85CE]`.
2. It then shifts the intermediate right five and clamps to `0xFF`, producing `U8[FFFF85CC] = min(U16[FFFF8596] >> 8, 255)`.
3. The byte is written in the BSR delay slot at `0x34798`, before `sub_3459C` executes.
4. `sub_20DCE/sub_21FFC` mirrors a 0x28-byte RAM window `FFFF85C4 -> FFFF859C`; source `FFFF85CC` therefore maps to destination `FFFF85A4`.

This proves the producer and mirror, **not** that the byte is RPM, load, or any other physical coordinate. V21 labels it raw UBYTE and leaves its domain unresolved. It does not call it a constant `0xFF`.

## Exact display changes

V21 makes 24 axis display demotions and no Z changes.

- **23 dynamic axis table instances** formerly displayed as RPM×50 are now `Raw_UBYTE`. The affected root→axis pairs are listed in `EVIDENCE/EL19A_V21_FFFF85A4_RAW_QUERY_DOMAIN_CORRECTION_V1.tsv`.
- **One static query axis**, root `0x0ECEE), previously displayed as 400–6400 RPM, is now a raw UWORD transformed-query axis. Its caller transform `min(max(U8[FFFF85A4]-8,0)<<1,255)` and stored UWORD grid `0,16,...,240` are preserved.

All query directions, table storage addresses, axis values, geometry and Z scalings are preserved. The distinct `0x0A452` X-axis AN27 NTC conversion from `U8[FFFF84BA]` is retained. Other RPM axes backed by independently traced RAM sources (including `FFFF85A8/FFFF85A9`) are outside this change.

## Inventory

| Measure | V20 | V21 |
|---|---:|---:|
| Calibration roots | 362 | 362 |
| Axes | 372 | 372 |
| Inline scaling elements | 734 | 734 |
| Raw-scaled roots | 333 | 333 |
| Non-raw-scaled roots | 29 | 29 |
| Raw-scaled axes | 271 | 295 |
| Non-raw axes | 101 | 77 |
| Dynamic axis instances demoted | — | 23 |
| Static axis instances demoted | — | 1 |
| Root Z-scaling changes | — | 0 |

The two target-proven unitless Q0.16 Z scalings at `0x10286` and `0x108B4` remain unchanged from V20.

## Validation state

- XML tag nesting and basic inventory checks: pass in the local integration readback.
- Real-ROM `xml-audit`: pending.
- V20→V21 exact diff validation (no Z or stored-axis value changes): pending.
- RomRaider exporter regression and work-order registry: pending.
- Main-branch fetch/readback: pending.

V21 is not considered a validated release until the V21 CI workflow passes these checks.
