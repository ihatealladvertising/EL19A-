# V8 Tier-B consensus promotion — throttle-flow potential reciprocal lookup family

**Date:** 2026-12-06  
**Work order:** WO90220 (existing P0 integrator assignment; remains IN_PROGRESS)  
**Target:** EL19A / VERSA f501.bin / 8CMCKRN5 / SH7058 / 1 MiB  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Disposition:** PROMOTED AS `[P]` / `[SH7058-CONSENSUS]`; **not target proof**.

## Objects promoted

| EL19A address | Donor A2L symbol | Donor object kind | EL19A target role | V8 provisional display |
|---|---|---|---|---|
| `0x10EEA` | `mTTGADNV` | `AXIS_PTS`, UWORD_BE, 32 points | reciprocal lookup data vector and paired breakpoint vector | `x*3.90625e-11` cm**2/rp |
| `0x1100A` | `mTTQH0ST` | `CURVE`, UWORD_BE, 32×1 | main lookup vector; paired with `0x10EEA` | `x*0.001525879` % |
| `0x10F2A` | `mTTGADNVH` | `AXIS_PTS`, UWORD_BE, 32 points | reciprocal lookup data vector and paired breakpoint vector | `x*6.25e-10` cm**2/rp |
| `0x1104A` | `mTTQH0STH` | `CURVE`, UWORD_BE, 32×1 | main lookup vector; paired with `0x10F2A` | `x*0.001525879` % |

The four V8 objects already existed with the exact 32×1 UWORD big-endian / 64-byte structure. No table, axis, payload or geometry was added or reordered. The paired views remain reciprocal:
- Low-flow pair: `0x10EEA` ↔ `0x1100A`.
- High-flow pair: `0x10F2A` ↔ `0x1104A`.

## Independent SH7058 donor convergence

Pinned donor sources:
- V6 SH7058 A2L: `EVIDENCE/64811000p2_m.a2l`, SHA-256 `6c1248fb0acf5e80a77ff470cf8e14cda97260b291a556f330967748a7b30a88`.
- Juke/X12C SH7058 A2L: `EVIDENCE/RFCC_2XHK19BDF1.a2l`, SHA-256 `0ad173da11676ef6504bfde507f4c172c45ca3adda1d466a6b13dd61ee5a5d9d`.
- Structured donor metadata readback: `CONTROL/WO70017_DONOR_METADATA.tsv`, blob `c7d2d1d8a42367db5adaa4e407374e367701334e`.
- Exact named target/donor payload crosswalk: `EVIDENCE/WO65324_V6_JUKE_EL19A_EXACT_NAMED_NONCONSTANT_MATCHES_2026-11-27.tsv`, blob `6322806fb203fb2491d3115fbf1f653aeb79b4bd`.

Both donors independently declare the same pair structure:
- `mTTQH0ST` / `mTTQH0STH`: UWORD, 32-point curves, same `COMP_0146`, unit `%`, with `COEFFS 0 1 0 0 0 0.001525879`.
- `mTTGADNV`: UWORD 32-point `AXIS_PTS`, unit `cm**2/rp`, coefficients `0 1 0 0 0 3.90625E-11`.
- `mTTGADNVH`: UWORD 32-point `AXIS_PTS`, unit `cm**2/rp`, coefficients `0 1 0 0 0 0.000000000625`.

The V6 and Juke donor records agree on the values of those coefficients despite different COMPU_METHOD identifiers for the two axis definitions. The two curve definitions use `COMP_0146` in both donors. The CF48D crosswalk independently supplies the candidate labels “Throttle Flow Potential Table” and “Throttle Flow Potential Table (High Flow-Quantity)” for the two curve payloads, but the CF48D objects do not declare an equivalent COMPU_METHOD / full storage typing; CF48D is used as label corroboration only, not as the scaling source.

## Conversion direction and exact display expressions

ASAM defines `RAT_FUNC` / `COEFFS` as physical-to-internal (`INT=f(PHYS)`); the calibration display therefore uses the algebraic inverse `PHYS=f⁻¹(INT)`. See the ASAM MCD-2 MC overview: https://www.asam.net/standards/detail/mcd-2-mc/wiki/ and its `COEFFS` definition.

For the curves:
`INT = PHYS / 0.001525879` ⇒ `PHYS = INT × 0.001525879` (%).

For the axes:
- `mTTGADNV`: `INT = PHYS / 3.90625e-11` ⇒ `PHYS = INT × 3.90625e-11` (cm**2/rp).
- `mTTGADNVH`: `INT = PHYS / 6.25e-10` ⇒ `PHYS = INT × 6.25e-10` (cm**2/rp).

The XML write-back expressions are the exact inverse multipliers/divisors so each display convention remains reversible. These are donor/consensus display transforms, not target firmware arithmetic claims.

## EL19A target-side correspondence

The exact payload crosswalk records SHA-256 equality, same UWORD/MSB_FIRST storage, 32-point extents and the same V6/Juke named object identity for all four target objects:
- `0x10EEA`: `mTTGADNV`, hash `1d234d4a0a359ae8e55e49b730c264f22f62f94a326ae461c9fe0bec90672ccc`.
- `0x1100A`: `mTTQH0ST`, hash `52a1842db29a8c540df754c3a793c3a714ba343c762c95dac1aa0118c8c1595e`.
- `0x10F2A`: `mTTGADNVH`, hash `f13ca487bdc730b9ffc52b792f59d32b56441f8608cd7074562d70c7b6c7cbe2`.
- `0x1104A`: `mTTQH0STH`, hash `0d27489a9b3e7c3a1f809778d2b1ac914751dbbe2005e9d09a2a7dc818e15563`.

The target static-flow records in `EVIDENCE/STAGE3_EL19A_UNIFIED_LEADS.json` identify `sub_22FAC` call roles:
- `0x1100A` as main vector at `0x68AA8`, `0x6B19E`, `0x6FBBE`, paired with `0x10EEA` as breakpoint.
- `0x10EEA` in reciprocal main-vector role at `0x68F46`, `0x6904A`, paired with `0x1100A`.
- `0x1104A` as main vector at `0x68ACA`, paired with `0x10F2A`.
- `0x10F2A` in reciprocal main-vector role at `0x68F54`, `0x69058`, paired with `0x1104A`.

Target trace reports:
- `EVIDENCE/EL19A_WO90209_TRACE_V1.md` (blob `c8f1e26a7ed69b9c6be0fb4f536088390d165240`) records the low-pair root `0x10EEA`, four `sub_22FAC` lookup contexts and argument-role variation. Its payload excerpt is a prefix; full 32-point geometry and hash are independently pinned by the exact payload crosswalk.
- `EVIDENCE/EL19A_WO90212_TRACE_V1.md` (blob `54798743fd0c13d50d8a3337079bfd1541f5712d`) records `0x1100A` as the main argument in three `sub_22FAC` call paths. Its payload excerpt is a prefix; the complete 32-point extent is independently verified by the crosswalk.
- The Stage-3 records cover the high pair's callsite roles; the exact payload crosswalk independently pins their full 64-byte extents. No WO report is misattributed as covering a table outside its stated scope.

The Stage-3 records mark the nodes as direct donor anchors, not as a bracketed address interpolation. No address-order extrapolation or M4R shape match is used. The target query producers, first meaningful response consumers, and actuator/physical endpoint remain unresolved. The objects are being presented as a high-confidence family correspondence with provisional display units, not as independently target-proven controls.

## Limits retained

- All four objects retain `is_target_proof=false` in the JSON manifest.
- Query-domain producers and downstream physical response / actuator endpoint are not established by these traces.
- The A2L `AXIS_PTS` classifications do not erase the target's observed reciprocal main-vector use; the two linked RomRaider views preserve both directions.
- The V6/Juke conversion factors describe the donor consensus display. They do not prove the EL19A ECU's internal control semantics or a physical flow measurement endpoint.
- No M4R EMS3110 shape-only or `id_knks_thd_add` lead is used.
