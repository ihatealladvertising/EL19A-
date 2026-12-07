# WO90227 — Fueling, transient, K-multiplier and injector-latency reconciliation

**Date:** 2026-12-06 (America/Montevideo)  
**Target:** Nissan EL19A / Versa f501.bin / FID `8CMCKRN5` / SH7058 big-endian  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Source definition:** V11 XML blob `37689a82dd1c1baa6024888571534abcea223b13`  
**Additive definition:** V12 XML blob `93b1e47c31a45bd3ed16e3b57872abf0c3cd8129`

## Executive result

No new K-multiplier, injector deadtime, injector latency, injector pulse-width or fuel-quantity calibration is established by the target evidence reviewed. The existing candidates resolve to other classes: transient/correction lookups with internal RAM staging, selector-dependent correction curves, voltage-dependent lookups whose results feed comparison/flag logic, or coolant/qualification lookups. The battery-voltage interpretation of the two candidate voltage pairs remains unproven.

Two stale donor-derived titles in V11 are corrected in V12 without changing data bytes, axes, dimensions or cell scaling:
- `0x0E424`: the donor name `mTA5N` is only a Juke06/Juke08 hypothesis (crosswalk TC-0032), not SH7058 consensus or target-proven post-start semantics.
- `0x0F10E`: target code uses `U8[FFFF84B8]` and the lookup result only reaches internal zero/nonzero qualification. Its `mTSTNGTM` / cranking-fuel identity is donor-only and not proven.

All V12 cell scalings remain raw. No physical °C, milliseconds, RPM, voltage, injector-latency or K-multiplier scale is promoted.

## Address-level reconciliation

### Transient response lookups: 0x0AC62 / 0x0ACA2 / 0x0ACE2 / 0x0AD22

Reused target-side evidence in WO90065 / `EVIDENCE/EL19A_FUELING_AXES/EL19A_fueling_transient_axes_evidence_v1.md` establishes four 8×8 UBYTE lookups read through `sub_22C00`:
- Runtime axes: Y = `FFFF83FA`, X = `FFFFA074`; physical domains are unresolved.
- Query 1 = `UBYTE[FFFF859C+8]`; query 2 is passed on each caller's stack.
- First result stores: `FFFF2150+0x920` for AC62/ACE2 and `FFFF2150+0x921` for ACA2/AD22.
- No traced result reaches injector pulse width, fuel quantity, AFR target or a physical actuator.
- The Juke `mMTEX1` Celsius identity remains donor-only; no target °C conversion is applied.

V12 leaves all four provisional candidate surfaces, raw cells and raw axes unchanged. No °C, milliseconds, percent or fuel-quantity conversion is justified by the target paths reviewed.

### 4×4 lookup pair: 0x0AB62 / 0x0AB72

REC-000042 / WO90221 / WO90065 show two distinct 4×4 UBYTE placements. They share raw ROM axes but have separate query-1 sources:
- `0x0AB62`: `UBYTE[FFFF33E6+8]`.
- `0x0AB72`: `UBYTE[FFFF859C+8]`.

The donor Fuel Cut, MBT flame-speed and fresh-air-rate identities are not target-proven. V10's neutral provisional titles/categories are retained; the placements, raw values and shared raw axes remain separate.

### Coolant/qualification candidates: 0x0ED64 / 0x0F426 / 0x0F10E / 0x0E424

| Address | Target evidence | Current disposition |
|---|---|---|
| `0x0ED64` | FND-000018 / REC-000022: `U8[FFFF84B8]` feeds the strict coolant-temperature plausibility threshold; result contributes to internal status/enum logic, not a fuel-cut actuator. | Raw UBYTE and raw query grid. Not an RPM or fuel-cut map. |
| `0x0F426` | FND-000081 / REC-000083: `U8[FFFF84B8]` enters `sub_22E10`; result reaches internal qualification state only. | Raw UBYTE. Juke mTTXNEL/RPM/fuel-cut display not transferred. |
| `0x0F10E` | FND-000026 / WO70013 / WO70043: `sub_85AF4` calls `sub_22E10` at `0x85B2E`, query `U8[FFFF84B8]`; result staged at `FFFF29F6` and `FFFF37AE`, with first use in internal zero/nonzero qualification. | Raw UBYTE. V12 removes the unsupported “Cranking Fuel Value vs Coolant mTSTNGTM” title/category. No fuel/cranking/injector endpoint or °C cell scale. |
| `0x0E424` | Donor crosswalk TC-0032 associates Juke06/Juke08 `mTA5N` with exact payload/same geometry, but explicitly labels it `DONOR_HYPOTHESIS_ONLY`; no EL19A target-side function contract establishes post-start meaning. | Raw UBYTE. V12 removes the inherited mTA5N / SH7058-consensus title/category and retains a neutral provisional raw lookup candidate. Existing placeholder index grid is unchanged. |

The title/category corrections are not cell-scaling changes. V12 preserves the extents and all data cells.

### Battery-voltage candidates and selector-dependent curves

The earlier work-order grouping conflated the battery-voltage candidate pairs with selector-dependent correction curves. The existing target records distinguish them:

| Pair | Target evidence | Decision |
|---|---|---|
| `0x0FB32 / 0x10A74` | WO90130: callsites at `0x911C4` and `0x91720`, helper `sub_22F54`; result is extended/compared and branches set GBR bytes. WO64902 records `FFFF84BE` as a query candidate. | Battery voltage, 14-V identity, deadtime, latency and injector endpoint remain unproven; raw values retained. |
| `0x0FC40 / 0x110DA` | WO90129: `sub_22F54` at `0x9154A`, R4=`0x110DA`, R5=`0x0FC40`; result is compared and selects internal flag bytes. WO64902 records `FFFF84BE` as a query candidate. | Same bounded negative: no battery-voltage identity, latency scale or injector/fuel-quantity sink established; raw values retained. |
| `0x10206 / 0x10CC2` | WO64921 / WO65305: Family A 16×1 UWORD curves, axis `0x109B4`, query `U16[FFFF9878]`, selected by `FFFF1E13.bit3`; results feed an internal weighted correction cascade. | Not a battery-voltage pair and not an injector endpoint. Raw UWORD retained. |
| `0x12A4E / 0x12D18` | WO64921 / FND-000068 / REC-000069: Family A 16×1 UWORD curves, axis `0x12C3E`, query `U16[FFFF9878]`, selector `FFFF1E13.bit3`; same Family A payload. | Not battery-voltage vectors; no K multiplier/deadtime endpoint. Raw UWORD retained. |

The proposed voltage-pair interpretations therefore remain candidates, not established physical meanings. The two selector-dependent curve pairs must not be grouped as battery-voltage axes.

### Other no-repeat fuel-family outcomes

- `0x10286` remains a raw blend-weight lookup for the D456/D656 corrections (WO65278), not K multiplier or injector deadtime.
- `0x0C0D6` to `FFFF2936` remains a separate completed indexed/GBR investigation (WO90132 / WO111 / WO65338); no repeat was performed.
- WO90094's `FFFF1C7A` writer/feeder remains with its active owner; it was not modified.
- WO90221's fuel residual work, WO90222's 97-row scalar census, and WO90223's VTC/MAF review were reused as closed evidence, not repeated.

## V12 release correction

- Root count remains 346; axes 364; inline scaling declarations 710.
- Two root labels/categories neutralized: `0x0E424`, `0x0F10E`.
- No root/axis added or removed; no geometry, data bytes or cell scaling changed.
- Raw roots remain 328; non-raw roots remain 18.
- All V8–V11 artifacts are preserved; V12 is additive.

**Conclusion:** No new physical K-multiplier, injector latency/deadtime, fuel quantity or transient fuel-unit conversion is justified. The safe increment removes two donor-only semantic overclaims while preserving the raw/provisional calibration surfaces for later target-side work.
