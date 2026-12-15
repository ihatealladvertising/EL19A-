# V4Y713 → M4R → EL19A 74-address target-side triage — V1

**Date:** 2026-12-15  
**Disposition:** PARTIAL TARGET-SIDE TRIAGE — NO SEMANTIC PROMOTION  
**Target ROM:** `VERSA f501.bin`, FID `8CMCKRN5`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Target LST:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Donor bridge:** `EVIDENCE/V4Y713_DONOR_INGEST/v4y713_m4r_el19a_target_candidate_bridge_v1.tsv.gz`  
**Parser CI:** V4Y713 source-local ingestion run `49637286678`, run #35, success; artifact `v4y713-fcc-a2l-source-local`.

## 1. Scope and source accounting

The generated bridge contains **478 rows**, **6 V4Y713 characteristic symbols**, and **74 unique EL19A target addresses**. Every bridge row has `is_target_proof=False`. The six V4Y713 symbols are:

| V4Y713 symbol | Donor description |
|---|---|
| `mMGRTQLIM` | Gear box torque limitation value |
| `mTBFILFAP` | Filter factor for alternator power |
| `mTDGEAR` | Running vehicle index table based on engaged gear |
| `mTPAGBD` | Coolant-dependent idle-speed setpoint in Drive |
| `mTPAGBDR` | Idle-speed setpoint in drag-reduction case |
| `mTPFOBISS` | Idle-speed table used to avoid critical engine speed requested by A/C |

These are donor descriptions only. The V4Y713 FCC and M4R sources are not EL19A semantic proof.

## 2. Candidate collisions — six symbols collapse into two address sets

The six names do **not** produce six independent target families:

- `mMGRTQLIM`, `mTBFILFAP`, and `mTDGEAR` each map to the **same 38 target addresses**.
  - M4R donor symbols: `Ctp_gear_lim_tq`, `Ctp_alt_pow_fil_fac`, and `Ctd_gear_run_vh_min_is_n`.
  - The latter two are present in both M4R-712 and M4R-746; those are correlated variants, not independent confirmations.
  - Description similarities are 0.87719 for `mMGRTQLIM`, and 1.0 for the other two.
- `mTPAGBD`, `mTPAGBDR`, and `mTPFOBISS` each map to the **same 36 target addresses**.
  - M4R donor symbols: `Ctp_agb_tco_min_is_n`, `Ctp_drag_tco_min_is_n`, and `Ctp_ac_forb_is_n`.
  - M4R-712 and M4R-746 rows remain correlated. The first two V4Y names also cross-match both AGB/drag M4R symbols at 1.0 and 0.86585 similarity.
- The two address sets are disjoint and total 74.

This collision pattern makes description-level transitive matching a prioritization mechanism only. It cannot choose among the competing torque, alternator, gear, idle-speed, or A/C descriptions.

## 3. EL19A target-side structure census

The 74 addresses were checked against the pinned target LST using exact literal-comment references (not incidental instruction immediates or stack-frame offsets):

| Target evidence | Count |
|---|---:|
| Unique addresses with direct code pointer references | 68 |
| Unique addresses with payload + target reader/query metadata in the bridge | 43 |
| Of those 43, addresses with explicit ROM axis pointers | 29 |
| Of those 43, fixed query-index domain / no explicit ROM axis in the bridge | 14 |
| Geometry-only addresses | 31 |
| Geometry-only addresses with direct code references | 25 |
| Geometry-only addresses with no direct LST reference | 5 |
| Data-only literal, no code pointer reference | 1 |

The five geometry-only addresses without a direct literal reference are `0x0DAB6`, `0x0F952`, `0x1064C`, `0x1075C`, and `0x10C32`. `0x0FF70` appears as a data word, not as a code pointer load. A missing direct reference is not proof of absence of a dynamic or aliased use.

Across the direct target pointer loads, the pinned LST yields **95 nearby helper callsites**: `sub_22F54` (29), `sub_22F80` (25), `sub_22E7C` (13), `sub_22E60` (12), `sub_22D68` (8), `sub_23128` (3), `sub_23170` (3), `sub_23144` (1), plus one call whose helper comment is absent. These are callsite/reader-structure evidence, not physical-domain labels.

## 4. Target-side examples that constrain donor interpretation

### 4.1 `0x1003E / 0x0FBA8`

The target query is:

`q = abs(clamp(s8(FFFF1992) - s8(FFFF974D_previous), -128, 127))`

with the signed `-128` edge mapped to zero. `FFFF974D` is refreshed from `U8[FFFF97C4]` after the lookup; the upstream writer/source of `FFFF97C4` remains unresolved within the bounded direct/resolvable scope. M4R-712 has four affine-normalized shape matches to `0x0FBA8`, but that does not transfer the donor RPM conversion to EL19A. The target axis remains physically unassigned.

### 4.2 `0x110DA / 0x0FC40`

The target query is `U8[FFFF84BE]`. The active callback path sources AN27 / ADC channel 0x1B through NTC curve `0x0F406`; a previous-cycle hold and an alternate `FFFF9B20+0` bank also exist, and the alternate bank's upstream domain remains unresolved. Under the call guards, the interpolated UWORD is multiplied by 64 and compared against `U32[FFFF976C]`; the result selects internal status flags. This is a conditional threshold lookup, not proof of battery voltage, injector latency, or a universal temperature axis.

### 4.3 `0x10206 / 0x10CC2` and `0x12A4E / 0x12D18`

Existing target traces place these in selector-dependent correction families queried by `U16[FFFF9878]` and selected by `FFFF1E13.bit3`. The first family uses axis `0x109B4`; the second uses `0x12C3E`. Their outputs enter internal weighted correction logic. They are not established as battery-voltage vectors, injector endpoints, or coolant-dependent idle-speed tables.

### 4.4 `0x1040C / 0x1046C`

Target bytes establish separate 8-point UWORD BE vectors: value vector `[500,500,700,800,930,1070,1200,1550]` and axis `[0,2624,5235,7859,8730,9600,10483,12800]`. The reader uses `U16[FFFF2486]`; the result feeds internal staging at `FFFF2C06` / `FFFF240A`. Physical quantity and axis units remain unresolved.

### 4.5 `0x1501C`

The reader uses `U16[FFFF33E6+0x06] << 7`, clamped to `0xFFFF`, and stores the result at `FFFF269E`. The callsite's static reachability remains unproven because its enclosing 41-word function-pointer table at `0x219C0` has no identified code reference. No donor semantics are transferred.

### 4.6 `0x104EC / 0x12B0E`

The target trace retains these as an 8-point UWORD data-curve pair; `0x12B0E` is the byte-identical redundant copy, not an axis. The query is `U16[FFFF84EA]`; its producer chain does not establish a physical domain. Both remain quarantined from donor percentage or idle-speed scaling.

## 5. Disposition and next work

- The six-symbol bridge is useful for **prioritizing** target addresses, but its 478 rows collapse to two competing address families.
- The 43 payload-backed addresses have target reader/query structure; 29 also have explicit ROM axes. Their query/output engineering units are still not generally established.
- The 25 code-referenced geometry-only addresses need targeted reader/extent/axis reconstruction. The five no-reference addresses and one data-only literal need alias/overlap checks before any exclusion.
- Start with the collision-heavy roots that already have target evidence, then resolve the remaining geometry-only addresses by target reader and sink. Do not re-run public catalogue research or regenerate donor inventories.
- Keep all donor rows `is_target_proof=False`; no EL19A XML, units, titles, axes, or calibration values are changed by this triage.

**Stop boundary:** this report is a bounded target-side evidence census and selected existing-trace reconciliation. It does not close WO90316 and does not claim a semantic assignment for any of the six V4Y713 symbols.
