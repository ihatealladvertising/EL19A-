# WO90228 V32 — 0x0ECEE knock-zone boundary donor cross-reference

Date: 2026-12-23  
Parent: `CONTROL/WO90228.md` — remains `IN_PROGRESS`  
Target: `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB  
Target ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
Pinned annotated LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## 1. Disposition

The four EL19A curves at `0x0ECEE`, `0x0ECFE`, `0x0ED0E`, and `0x0ED1E` are now provisionally labelled **Knock Zone boundaries A–D**.

The label is supported by:
- the target-side four-boundary classifier and its shared RPM-derived lookup query;
- M4R A2L declarations for knock-zone state, RPM-dependent knock-detection calibration, and knock-zone correction;
- nearby 19BE2A XDF knock-related RPM curves and knock retard/load-band definitions.

This is functional-domain corroboration, **not proof of exact donor-table equivalence**. The EL19A curves are shared-input ordered thresholds, not the M4R per-cylinder knock-detector factor/offset family. The category byte's downstream consumer and the physical meaning of its input remain unresolved.

## 2. EL19A target-side evidence (reused, not re-traced)

The four 16-point big-endian UBYTE curves use the same implicit query grid `q = 0,16,...,240`. The exact target payloads are:

| Address | Raw UBYTE values |
|---|---|
| `0x0ECEE` | `255,255,255,255,102,78,74,64,55,47,40,34,30,20,22,0` |
| `0x0ECFE` | `255,255,95,78,69,61,52,48,27,23,18,0,0,0,0,0` |
| `0x0ED0E` | `255,255,81,69,55,50,16,8,0,0,0,0,0,0,0,0` |
| `0x0ED1E` | `255,88,73,62,47,37,0,0,0,0,0,0,0,0,0,0` |

At all 16 stored knots, the boundaries are nested: `A >= B >= C >= D`. The routine evaluates each with the same query and compares the high byte of `U16[FFFF8494]` against the four returned values, assigning one of five categories:

- category 0: input `>= A`
- category 1: `A > input >= B`
- category 2: `B > input >= C`
- category 3: `C > input >= D`
- category 4: input `< D`

The proven query is:

`q = min(2 * max(U8[FFFF85A4] - 8, 0), 255)`

The RPM-derived snapshot path gives 50 RPM/count for `U8[FFFF85A4]`; on the implicit query knots this presents as 400, 800, 1200, ... 6400 RPM. The comparison input is still a raw TP-like/load-related quantity: its physical unit is not established by this trace.

The category is written to **absolute address `0x000001FA`**. The inspected path does not prove a hardware, ignition, fuel, throttle, VTC, rev-cut, or other physical sink for that byte. See the earlier bounded target trace `EVIDENCE/EL19A_WO90228_0ECEE_RPM_QUERY_THRESHOLD_BAND_V1.md`.

## 3. M4R A2L cross-reference

The two project-pinned A2L donor sources are:

- M4R-712: `EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L`, SHA-256 `46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c`.
- M4R-746: `EVIDENCE/renault new/m4r/RD9A0200_INV.A2L`, SHA-256 `bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d`.

Both define `Vbx_knk_zon` as an **Indicator of knock zone** (M4R-712 RAM address `0xD00049BC`; M4R-746 `0xD0006692`). M4R-746 additionally declares `Vbx_knk_zon_ml` and `Vbx_knk_zon_sl`, described as knock-zone indicators for the ADOC and single-zone variants. These are RAM measurement declarations, not a mapping to EL19A address `0x000001FA`.

Both A2Ls contain four per-cylinder RPM curves:
- `Ctp_n_knk_fac_cyl_0..3`: factor on cylinder knock detection depending on engine speed.
- `Ctp_n_knk_ofs_cyl_0..3`: offset on cylinder knock detection depending on engine speed.

Each family uses a shared 20-point `Ctb_n_knk` engine-speed axis. The A2L conversion is `COEFFS 0 4. 0. 0 0 1` with unit RPM (4 RPM per raw axis count). This is relevant evidence that the donor control architecture uses RPM-scheduled knock-detection calibration. It is **not** a geometry/value match to EL19A's four 16-point UBYTE boundaries: the M4R curves are explicitly per-cylinder detector factors and offsets, whereas EL19A evaluates four boundaries against one common input value.

M4R-746 also defines:
- `Cmp_n_eal_ol_knk_iga_cor`: a 20 × 16 preventive knock-correction map versus engine speed and engine air load.
- `Cmp_knk_rel_tq_cor_max`: maximum relative-torque correction to decrease load in the knock zone.

The M4R-712 A2L has a related preventive knock-correction structure using engine speed/manifold-air-temperature and an engine-air-load factor. These declarations corroborate the presence of explicit knock-zone and RPM/load-conditioned control concepts in the donor family; they do not identify the EL19A curves' exact algorithm.

## 4. 19BE2A XDF cross-reference

Source: `19BE2A.xdf`, Git blob `ec96ed721a49d6d100cf9f5fbc0f9c8273914119`. Its header identifies a VQ40DE Nissan engine ECM, SH7058, 1 MiB flash. Treat it as a same-family SH7058 donor, not an EL19A/MR18 calibration definition.

The XDF contains three nearby 16-point UBYTE entries:
- `0x0ECEB` — `Knock curve (rpm)`, provisional `[?]`, flat zero; RPM axis at `0x0E20B`, equation `(X*4)*12.5`.
- `0x0ECFB` — `Knock curve (rpm)`, provisional `[?]`, flat zero; RPM axis at `0x0ED1B`, equation `X*50`.
- `0x0ED0B` — `Knock curve (rpm)`, provisional `[?]`, flat zero; RPM axis at `0x0ED1B`, equation `X*50`.

These are close to the first three EL19A curve starts (each XDF address is three bytes before the corresponding EL19A address), which is a useful address-neighbourhood clue. They are not exact address matches; no fourth member of this XDF curve group has been established. The XDF labels themselves are explicitly provisional and their stock payloads are flat zero. Therefore, do not use the labels or proximity as proof that these are the same four boundaries.

Two additional XDF structures support the broader subsystem context but are not direct matches:
- `0x0DAAC`: 6 × 16 UWORD knock-detection threshold table by cylinder slot and RPM, with RPM labels 400–6400 in 400-RPM steps. Its six-row cylinder-slot dimension is donor-specific and is not transferred to EL19A.
- `0x0DF48` and `0x0DF51`: 3 × 3 high-octane and regular-fuel knock-retard-limit maps, indexed by coarse RPM/load bands. They are distinct from the EL19A four-curve classifier.

## 5. XML working names and caveats

Recommended working names:

| Address | Working symbol / name |
|---|---|
| `0x0ECEE` | `Knock_Zone_Boundary_A_Upper` |
| `0x0ECFE` | `Knock_Zone_Boundary_B` |
| `0x0ED0E` | `Knock_Zone_Boundary_C` |
| `0x0ED1E` | `Knock_Zone_Boundary_D_Lower` |

Suggested shared description:

> RPM-indexed UBYTE threshold curve used by the knock-zone operating-band classifier. The four curves form nested boundaries against a TP-like input and divide operation into five ordered bands. Knock-zone association is supported by M4R A2L terminology and nearby 19BE2A XDF knock-related definitions, but exact donor-table equivalence and the downstream effect of the resulting category code remain unverified.

Preserve UBYTE storage, raw identity Z scaling, the 16-point implicit query grid, and the target-derived RPM presentation. Do not import M4R's 20-point axes, per-cylinder interpretation, conversions, addresses, or XDF donor scalings into the EL19A definitions.

### Evidence grades

- **Target verified:** four 16-point UBYTE payloads; shared query formula and RPM presentation; nested ordering at all stored knots; five-way comparison and category writes to `0x000001FA`.
- **Strong working interpretation:** the family is a knock-zone boundary classifier. This semantic label is corroborated by the donor A2L/XDF, but the donors are not exact EL19A definitions.
- **Unresolved:** physical units of the compared TP-like input; the meaning of each category at later consumers; the memory role and downstream readers/sink of absolute `0x000001FA`; whether the category selects a particular knock-retard/ignition/torque strategy.

## 6. Scope and disposition

This is an additive evidence update. It does not modify the ROM, LST, A2L, XDF, XML, scanner/tooling, or any donor file. It does not close WO90228 or establish a global rev-limiter/VSL conclusion.

**Disposition:** promote the four provisional working labels to **Knock Zone Boundary A–D** for XML review, retaining the caveat above. Keep WO90228 `IN_PROGRESS`. The next target-side discriminator remains a bounded reader/consumer trace for absolute `0x000001FA`.

## Source provenance

- M4R source identities and SHA-256 pins: `EM43A_M4R_COVERAGE.md` / `EM43A_M4R_MANIFEST.json`.
- M4R A2L declarations: source files above, particularly `Ctp_n_knk_fac_cyl_0..3`, `Ctp_n_knk_ofs_cyl_0..3`, `Ctb_n_knk`, `Vbx_knk_zon`, `Cmp_n_eal_ol_knk_iga_cor`, and `Cmp_knk_rel_tq_cor_max`.
- XDF definitions: `19BE2A.xdf` entries named above.
- EL19A target-side query/classifier: `EVIDENCE/EL19A_WO90228_0ECEE_RPM_QUERY_THRESHOLD_BAND_V1.md`, plus reused WO90260/WO90261 source/query evidence.
