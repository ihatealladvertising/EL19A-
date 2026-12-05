# EL19A Axis-Domain Reconciliation V1

**Work order:** WO90088  
**Target ROM:** `VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Baseline:** `CALIBRATIONS/EL19A_SH7058_tunable_v6.xml`, blob `5470bf392901276e337e0410f0a22c673866bed4`  
**Repository snapshot:** `main` at `56b7c473ece65ee33770660e4c34fccd13a96a11`  
**Disposition:** READ-ONLY EVIDENCE RECONCILIATION. No XML, ROM, LST, A2L, tool or donor definition modified.

## 1. Result

The missing link is **dimension-specific query provenance**, not the existence of snapshot alias detection. The 180-row map-reader register records the query operand per map × dimension × reader variant. The RAM producer crosswalk is a source/alias index, but its `consumer_maps` field is map-level and contains multiple roles/transforms; it cannot be joined to every axis of a map as if all queries shared one domain.

This matters in v6:
- `0x0A0E2` and `0x0A272` share ROM axes `0x0E002` and `0x0E006`, but their query operands differ. For `0x0A272`, Y is `U16[FFFF85DA]`; the ×4 breakpoint comparison plus PID 0x0C encoding supports RPM. For `0x0A0E2`, Y is `U8[FFFF85A4]`; its producer is unresolved. The v6 shared-axis presentation labels both Y axes RPM ×50. RPM scaling must be scoped to the `0x0A272` axis view, not inherited merely because the ROM vector address is shared.
- `0x0B012`, `0x0B112`, and `0x0B212` Y all query `U8[FFFF85A4]`. v6 labels these axes RPM ×50, but the exact query register identifies an unresolved producer. These Y axes should be raw pending direct writer/producer reconciliation.
- `0x0B756` X and `0x0B956` Y directly consume `U16[FFFF85B2]`. The exact copy from `FFFF85DA` and PID 0x0C serializer support ×12.5 RPM for these views. Complementary `FFFF8494` axes remain raw.
- `0x0A552` has a target reader ×4 comparison on its Y breakpoint vector. This supports **four-times raw query counts**, but not RPM/load/temperature. Its X query source remains unresolved.
- `0x0A8A2` and `0x0A412` consume `U8[FFFF84B8]` on an implicit 0,32,…,224 grid. The query is ADC/NTC-derived and approximately `-40 + 0.625*q °C`; no specific ECT/IAT sensor identity should be assigned.
- `0x0A452` X/Y query sources remain unresolved and raw.

## 2. Method and source pins

Join order:
1. map-reader register by map address + dimension + callsite/helper;
2. axis register by exact map placement + X/Y dimension + ROM axis address;
3. v6 XML root and child axis by exact storage address and axis role;
4. RAM producer crosswalk by the **exact query RAM operand** only, as corroboration—not a substitute for callsite binding.

No PID label was propagated unless the target reader consumes that same source cell and the query transform was accounted for. Explicit selected vectors are strictly ascending where recorded.

| Source | Git blob SHA-1 |
|---|---|
| map axis register | `130715f65b523a1d507d0c1c037d1de2b39b637d` |
| map reader/query register | `1830cf391e0757a5686b7fe1185c7827dccfed57` |
| RAM producer crosswalk | `c5fde8042e54268c18cab552a6006b69d9cc6c6d` |
| tunable v6 XML | `5470bf392901276e337e0410f0a22c673866bed4` |
| snapshot/query domain map | `712363683f4676b680b9a9f932a5be349fca7670` |
| fuel sink-first trace | `c4f9d1a5959db326fbcffe4354750374e48f0ca8` |
| ignition sink-first trace | `7350dece1d3e1e7db5e8ad385dab29763cb4e3e3` |
| ETC/torque trace | `f0098b70670c92c44fde412e4a1b531f42bc0afd` |
| FND-000041 | `b5f9dddf5ebbebd35bb3460b85163290507fdee8` |
| WO90042 | `654e463ee0191d4d8e0daefed9bf6b01691fd352` |
| WO90062 | `e7c063c08ce693457f8838f2de102071b4d3e363` |
| WO65245 | `30c7c18c06718a4892dba709e1e4a68341685853` |
| WO65305 | `5ea179f6e66cfd87b1edebc0cb3dff14511a24b8` |

## 3. Map-by-dimension decisions

The three ignition-family placements are included as a positive control: all three use the same target reader family and the same proven PID-derived display axes. The RAM crosswalk's older generic note that RPM is not promoted is superseded for these specific reader/caller paths by the direct PID serializer arithmetic and the target ×4 breakpoint comparison documented in WO65245, WO90062 and FND-000041.

| Map | Dimension | Exact query | Current v6 | Reconciliation |
|---|---|---|---|---|
| 0x09B2E/0x09C2E/0x09DAE | X | U8[FFFF849A] | Load % ×200/255 | Retain target-supported PID-0x43 display; exact snapshot copy and raw reader use. |\n| 0x09B2E/0x09C2E/0x09DAE | Y | U16[FFFF85B2] | RPM ×50 | Retain target-supported PID-0x0C display; exact snapshot copy and ×4 reader comparison. |\n| 0x0A0E2 | X | U8[FFFF849A] | Load % ×200/255 | Retain provisional PID-0x43-derived display; FFFF849A is snapshot copy of FFFF84A4. |
| 0x0A0E2 | Y | U8[FFFF85A4] | RPM ×50 | **Correct to raw.** Producer unresolved; do not transfer A272 RPM scaling across a shared ROM axis address. |
| 0x0A272 | X | U8[FFFF84A4] | Load % ×200/255 | Retain provisional PID-0x43-derived display; direct source byte. |
| 0x0A272 | Y | U16[FFFF85DA] | RPM ×50 | Retain. PID 0x0C encoding gives 12.5 RPM/count; target reader compares stored breakpoints ×4, net x50 RPM. |
| 0x0A552 | X | caller source unresolved | Raw | Retain raw. |
| 0x0A552 | Y | caller source unresolved; helper ×4 | Raw | Promote to ×4 **raw query coordinate** only; no physical unit. |
| 0x0A452 | X/Y | caller source unresolved | Raw | Retain raw. |
| 0x0A8A2 | X | U8[FFFF851A] | Raw | Retain raw. |
| 0x0A8A2 | Y | U8[FFFF84B8] | provisional °C | Retain `-40 + 0.625*q °C [P]`; no sensor identity. |
| 0x0A412 | X | U8[FFFF851A] | Raw | Retain raw. |
| 0x0A412 | Y | U8[FFFF84B8] | provisional °C | Retain `-40 + 0.625*q °C [P]`; no sensor identity. |
| 0x0B012/0x0B112/0x0B212 | X | U16[FFFF8494] >> 8 | Raw | Retain raw high-byte query coordinate. |
| 0x0B012/0x0B112/0x0B212 | Y | U8[FFFF85A4] | RPM ×50 | **Correct to raw.** Producer unresolved; current RPM display is not justified by this query row. |
| 0x0B756 | X | U16[FFFF85B2] | RPM ×12.5 | Retain; PID 0x0C encoding + exact snapshot mirror support this axis view. |
| 0x0B756 | Y | U16[FFFF8494] | Raw | Retain raw. |
| 0x0B956 | X | U16[FFFF8494] | Raw | Retain raw. |
| 0x0B956 | Y | U16[FFFF85B2] | RPM ×12.5 | Retain; PID 0x0C encoding + exact snapshot mirror support this axis view. |

The TSV preserves distinct reader callsites and branch alternatives instead of collapsing them to one inferred query.

## 4. Shared axis storage does not imply shared physical domain

A RomRaider axis vector can be reused by multiple maps, but its display interpretation is only valid when the corresponding query domain and reader transform are compatible. v6 uses the same `0x0E006` vector for `0x0A0E2` and `0x0A272`; their Y query cells differ (`FFFF85A4` versus `FFFF85DA`). One RPM scaling is therefore not defensible for both views.

The knock-slice Y vector `0x0E0BE` is shared across three placements, but the exact query is `U8[FFFF85A4]`; v6's RPM ×50 display should not be retained until its writer and physical domain are resolved.

## 5. Priority actions for WO90043 / v7

1. Correct `0x0A0E2` Y and `0x0B012/0x0B112/0x0B212` Y from RPM ×50 to raw UBYTE.
2. Add reusable inline `Axis_Query_x4_Raw` to `0x0A552` Y, with label/units explicitly stating raw query counts; preserve raw X.
3. Retain `0x0A272` Y RPM ×50, `0x0A272` X and `0x0A0E2` X load display, `0x0B756/0x0B956` RPM ×12.5 axes, and provisional temperature axes on `0x0A8A2/0x0A412`.
4. Do not promote `0x0A452`, knock X, or `FFFF8494` query axes from donor names or shape alone.
5. Add regression tests asserting **per-map/per-dimension** scaling, especially shared `0x0E006` and the three knock Y axes.

## 6. Limitations and next discriminator

The `FFFF85A4` writer/producer conflict remains open. The snapshot summary contains a 50-RPM/count candidate chain, while the producer crosswalk records no verified writer in its bounded direct/transport neighborhoods. This WO does not resolve that contradiction by choosing one source. A bounded target-side writer/CFG reconciliation is required before any physical RPM promotion for axes queried through FFFF85A4.

The `0x0A552` query sources remain unresolved even though its reader's ×4 axis arithmetic is known. The proposed scaling is query-coordinate display only.

No desktop RomRaider GUI import was performed. This is evidence input for v7 integration, not GUI validation.


## 7. Addendum — correction from WO65638 (2026-12-05)

The first publication of this reconciliation treated `FFFF85A4` as producer-unresolved because the query crosswalk and WO65329/WO65341 bounded searches did not cover the later-discovered callback writer. That was incomplete. The exact target-side chain is now:

1. WO65626 resolves `0x34798 C0 38` under `GBR=FFFF8594` to `U8[FFFF85CC]`.
2. WO65638 proves `0x34792 mov r5,r6` is the delay slot of `0x34790 bf loc_34794`; it executes regardless of branch outcome. The target is the immediately following instruction. Both paths therefore reach `0x34794` with `r6=0xFF`, and `0x34798` stores constant `0xFF`. The preceding `U16[FFFF85CE] >> 5` candidate does not survive.
3. WO65103 proves `sub_20DCE` copies 40 bytes from `FFFF85C4` to `FFFF859C` at `0x20F08`. Source offset +8 (`FFFF85CC`) maps to destination offset +8 (`FFFF85A4`).

Accordingly, the V1 snapshot JSON statement that `FFFF85CC` is `raw*50 RPM` from `FFFF85DA >> 2` is superseded for this writer path. The map reader's raw query `FFFF85A4` must not be presented as RPM. The four v6 axis views identified above should retain raw ROM breakpoints with a fixed-query note, not an RPM scaling.

**Boundary:** WO65638 explicitly does not claim global writer completeness. The callback's execution conditions, possible alternate writers, and ordering/freshness relative to the snapshot copy remain to be reconciled. This addendum does not claim that every runtime read of FFFF85A4 must always equal 0xFF; it establishes the known writer's constant value and its known mirror path.
