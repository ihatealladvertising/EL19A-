# MR Corpus A2L ↔ XML ↔ BIN Anchor Atlas (v1)

**Date:** 2026-12-11  
**Status:** Read-only, additive cross-modal research synthesis. Modifies no ROMs, `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml`, `CONTROL/WO*.md`, scanner tools, or `Findings`.  
**Artifacts:**
- `EVIDENCE/MR_CORPUS_A2L_XML_BIN_ANCHOR_ATLAS_V1.tsv` (`374` rows — every top-level table in `v22` joined across 15+ sources)
- `EVIDENCE/MR_CORPUS_A2L_XML_BIN_RAIL_BRACKETS_V1.tsv` (`80` rows — unsolved/raw `v22` tables pinned inside tight monotonic V6 A2L rail intervals `<= 0x400 B`, `1–8` same-byte-length candidates)

---

## 1. Why the Corpus Fits Together (The Rosetta Rail Discovery)

Across the repository, three distinct engineering languages describe the same Nissan/Hitachi SH705x control plant, plus one cross-architecture Renault twin (`M4R` = `MR20DE`):

1. **Hitachi Native Calibration Alphabetical Rail (`64811000p2_m.a2l` V6 + `Juke06/08` + `GT-R R35 1JF51A`):**
   - Hitachi's linker emits 2D (`mT*`) and 3D (`mM*`) calibration tables in **near-strict alphabetical order** inside calibration flash.
   - Across all `38` unique-EA positive `V6 A2L <-> EL19A` pins, **34 form a single strictly increasing Longest Increasing Subsequence (LIS)** from `0x0D856` (`mTEHOSMAP` <-> `0x0C4F2`) through `0x12D58`.
   - Adjacent pinned `mT*` tables hold nearly constant offset deltas across platforms (e.g., `EL19A - V6 = +0x16D2..+0x1712` across `0x0E700..0x0E954`; `BB13D - EL19A = +4311..+4367` in `0x0E7xx` and `+7020..+7068` in `0x10Fxx..0x110xx`).
2. **RomRaider Canonical XML Layer (`CF48D.xml`, `ZG59B.xml`, `6Z55A.xml`, `A2L.xml`):**
   - `CF48D.xml` (`197` top-level tables, `237` addressed parent+child nodes) shares `132` canonical RomRaider names with inline-4 `Sentra/ZG59B.xml` and `88` with `6Z55A.xml`.
   - Resolving child axis `<table name="...">` nodes under parent `<table name="...">` recovers **`9` exact `CF48D.xml <-> EL19A <-> V6/Juke A2L` Rosetta pins** that were previously anonymous (`UNNAMED_IN_CF48D_XML` or `None`), linking Hitachi symbols (`mTTGTVO`, `mTTQH0ST`, `mTTQH0STH`, `mTTGADNV`, `mTTGADNVH`) directly to canonical RomRaider definitions (`Target Throttle Valve Opening Table`, `Throttle Flow Potential Table`, `QH0/ Torque Conversion Map`).
3. **MR18 + MR20 Binary Cohort (`EL19A`, `EL13A`, `8W83B`, `EE310` × `Qashqai`, `BB13D`, `9AH3E`, `4ME6B`, `9SA1A`, `3HN8A`):**
   - Decoding the 5 `dat.zip` MR20 images via `sh705x_rom_loader.load_hitachi_ecm_can_dat` reveals that **both `EL19A ↔ EL13A` (MR18) and `BB13D ↔ 9AH3E` (MR20) have `0 B` code diff (`0x20000..0xC0000`)**, giving a clean 2×2 twin matrix across 1.8L/2.0L and MT/AT-CVT.
4. **Renault `M4R` (`MR20DE`) A2L + HEX (`RD96C000_INV.A2L` + `D96C002553_B_ED_2.hex`):**
   - All `5,559` `CHARACTERISTIC` records in `RD96C000_INV.A2L` resolve in `D96C002553_B_ED_2.hex` (`0xA0020000..0xA003E3FF`) across `688` English engineering `FUNCTION` modules, serving as a falsifiable physical-curve hypothesis oracle (`14` strong `>= 0.990`/exact normalized table links in `v22`).

---

## 2. Verified Corpus Coverage (`v22` = `374` Top-Level Tables)

| Cross-Modal Anchor Layer | Matched `v22` Tables | Share of `374` | Notes |
|---|---:|---:|---|
| **Any External Cross-Modal Pin** | **126** | 33.7% | Matched in $\ge 1$ of MR20 / V6 / Juke / CF48D / GT-R / M4R |
| **Tight V6 Rail Bracket (Non-Direct)** | **83** (`80` raw/unres) | 22.2% | Gap $\le \text{0x400 B}$, `1–8` exact same-byte-length V6 candidates |
| **Combined Direct + Tight-Rail Coverage** | **209** | **55.9%** | Immediately narrows 56% of `v22` before manual LST reading |
| **MR20 Universal Verbatim (`6/6` ROMs)** | **44** | 11.8% | Identical bytes in Qashqai, BB13D, 9AH3E, 4ME6B, 9SA1A, 3HN8A |
| **MR20 Partial Verbatim (`1–5/6` ROMs)** | **54** | 14.4% | `12` (1/6), `10` (2/6), `7` (3/6), `15` (4/6), `10` (5/6) |
| **MR18 `EL13A` Exact Equality vs MT-Delta** | `298` same / **`76` diff** | 20.3% diff | `76` candidate MT-specific / transmission-linked tables |
| **MR18 `EE310` Exact Hit** | **112** | 29.9% | Earlier SH7055 512 KiB C11 MT baseline |
| **V6 A2L (`64811000p2_m.a2l`) Exact Pin** | **38** | 10.2% | Plus `10` additional non-top-level axis/sub-table pins (`48` total) |
| **Juke 1.6 DIG-T (`06/08`) Exact Pin** | **38** | 10.2% | Shares `mTTQH0ST`, `mTTQH0STH`, `mTTGADNV`, `mTTGADNVH`, `mTFLTSP`, etc. |
| **CF48D Exact ROM / `CF48D.xml` Named** | **30** / **9** | 8.0% / 2.4% | `9` resolved `CF48D.xml` parent+child Rosetta anchors |
| **GT-R R35 `1JF51A` `.ols` Verbatim ($\ge 16\text{B}$)** | **24** | 6.4% | Confirms shared Hitachi ETC/flow/baro primitives across 4-cyl & R35 V6 |
| **M4R (`RD96C000/RD9A0200`) Strong Norm.** | **14** | 3.7% | `NORMALIZED_16_BIN_EXACT` or `Pearson >= 0.990` |

---

## 3. High-Leverage Multi-Modal Rosetta Anchors (4+ Modalities Pinned)

These tables are already locked simultaneously across **MR18 + ALL 6 MR20 ROMs + Hitachi V6/Juke A2L + RomRaider `CF48D.xml` + GT-R R35 `.ols`**:

| `EL19A` EA | Geometry | MR20 (`BB13D` EA, $\Delta$) | V6 / Juke A2L Symbol & `FUNCTION_LIST` | `CF48D.xml` Canonical Name | GT-R / M4R |
|---|---|---|---|---|---|
| `0x0FEC0` | `16x1` U16 | `6/6` (`0x112CA`, `+5130`) | — (`CF48D` `0x0C842`) | `QH0/ Torque Conversion Map :: AXIS` | GT-R `True` |
| `0x10EEA` | `32x1` U16 | `6/6` (`0x12A46`, `+7004`) | Juke `mTTGADNV` | `Throttle Flow Potential Table :: AXIS` | GT-R `True` |
| `0x10F2A` | `32x1` U16 | `6/6` (`0x12A86`, `+7004`) | Juke `mTTGADNVH` | `Throttle Flow Potential Table (High Flow-Quantity) :: AXIS` | GT-R `True` |
| `0x10F8A` | `32x1` U16 | `6/6` (`0x12AF6`, `+7020`) | V6 `mTTGTVO` / `mTTGTVO_S` (`KF7-340.*`, `KF7-350.*`, `KF7-410.*`) | `Target Throttle Valve Opening Table :: AXIS` | GT-R `True` |
| `0x1100A` | `32x1` U16 | `6/6` (`0x12BA6`, `+7068`) | V6/Juke `mTTQH0ST` / `mTQH0ST_S` (`KF7-340.*`) | `Throttle Flow Potential Table` | GT-R `True` |
| `0x1104A` | `32x1` U16 | `6/6` (`0x12BE6`, `+7068`) | V6/Juke `mTTQH0STH` / `mTQH0SH_S` (`KF7-340.*`) | `Throttle Flow Potential Table (High Flow-Quantity)` | GT-R `True` |
| `0x12B0E` | `8x1` U16 | `6/6` (`0x11A70`, `-4254`) | Juke `mTENBRTH` | — | GT-R `True` + M4R `Ctp_ajs_etc_coup_clos` |

*(Mirror instances at `0x12C7E`, `0x12CBE`, `0x12D58` match the same `mTTQH0STH`/`mTTQH0ST`/`mTTGTVO` group in the `0x65xxx–0x6Fxxx` module.)*

---

## 4. Highest-Payoff Rail-Bracket Breakthrough Leads (`1–2` V6 Candidates Only)

Using the `34`-point strictly monotonic V6 A2L rail and exact byte-length matching, **`80` currently raw/unresolved `v22` tables** fall inside `<= 0x400 B` brackets. The **1- and 2-candidate targets** below give immediate SH-2 falsification hypotheses (prioritized for `WO90271–WO90275`):

| `EL19A` EA | Size (`v22`) | `EL13A` Same? | `MR20` Hits | Pinned V6 Bracket `[Left .. Right]` | Exact-Size V6 A2L Rail Candidate(s) |
|---|---|---|---|---|---|
| `0x0E7D8` | `8x1` (8B) | `True` | **4/6** | `mTFLTSP` (`0x0E7D0`) .. `mTFPON` (`0x0E7E0`) | **`mTFLTW`** — Coolant temperature compensation table (**1 cand**) |
| `0x0E984`, `0x0E98C` | `8x1` (8B) | `True` | `0/6` | `mTHSTF2` (`0x0E954`) .. `mTINWFT` (`0x0E9BC`) | **`mTINJTRT`** — Full-increase TITM table (**1 cand**) |
| `0x0E974`, `0x0E9AC` | `16x1` (16B) | **`False`** (`0x0E974`), `True` | `0/6` | `mTHSTF2` (`0x0E954`) .. `mTINWFT` (`0x0E9BC`) | `mTIDELAY` (CLOSE control switchover), `mTINLDTE` (start CLOSE prohibit time) (**2 cands**) |
| `0x0F01C` | `16x1` (16B) | `True` | `0/6` | `mTPDNSLIM` (`0x0EEDE`) .. `mTRPAMB` (`0x0F062`) | `mTQENST` (decel air comp), `mTREC` (BOSCH cut recover rotation) (**2 cands**) |
| `0x0F2C2`, `0x0F316`, `0x0F326` | `8x1` (8B) | `True`, **`False`**, **`False`** | `0/6` | `mTTMHOS` (`0x0F2A6`) .. `mTTVBHOS` (`0x0F39E`) | **`mTTQGBPWM`** — Gain for torque consumed by AGB (**1 cand**) |
| `0x0F3A6`, `0x0F3EE` | `16x1` (16B) | `True` | `0/6` | `mTTVBHOS` (`0x0F39E`) .. `mTTWN` (`0x0F406`) | **`mTTWISC`** — Coolant temperature compensation table / ISC (**1 cand**) |
| `0x10CC2`, `0x10CE2` | `16x1` (32B) | **`False`**, **`False`** | `0/6` | `mTROUTE` (`0x10BE8`) .. `mTSTPTRN` (`0x10D12`) | **`mTRTFDMAX`, `mTRTFDMIN`** — Max/Min force -> powertrain setpoint conversion (**2 cands, MT-delta!**) |
| `0x10D1A` | `4x1` (8B) | `True` | **6/6** | `mTSTPTRN` (`0x10D12`) .. `mTTALPHA` (`0x10D6A`) | **`mTSTPTRNL`** — Low-speed PTD ON/off switchover step table (**1 cand, 6/6 MR20 invariant!**) |
| `0x10D42` | `16x1` (32B) | `True` | `0/6` | `mTSTPTRN` (`0x10D12`) .. `mTTALPHA` (`0x10D6A`) | **`mTSTSTFS`** — Control throttle open-degree table (APOFS shaft conversion) (**1 cand**) |
| `0x10FEA`, `0x10FFA` | `8x1` (16B) | `True` | `0/6` | `mTTGTVO` (`0x10F8A`) .. `mTTQH0ST` (`0x1100A`) | `mTTPINT` (TP initial value), `mTTQATH` (TOQATH) (**2 cands**) |

---

## 5. Immediate Action Pathways Not Overlapping Active `WO90271–WO90277`

1. **Test the 10 single/pair rail brackets directly in SH-2 (`WO90273` Fuel / `WO90275` ETC-Torque):** Checking whether `0x10CC2`/`0x10CE2` (`EL13A=False`) implement `mTRTFDMAX`/`mTRTFDMIN` clamps and `0x10D42` feeds `APOFS` throttle shaft conversion closes key `0x65xxx–0x6Fxxx` raw torque tables without hunting blindly.
2. **Project `CF48D.xml` (`197` names) ↔ `ZG59B.xml` (`147` names) across `BB13D` / `Qashqai`:** `BB13D` has `+4311..+4367` (mid-rail) and `+7020..+7068` (`0x1100A`/`0x10F8A`) offset stability relative to `EL19A`, and `76` `v22` tables (`>= 8 B`) match verbatim in `BB13D` — mapping `BB13D`’s own calibration rail directly exposes MR20-specific displacement constants (`2.0L / 1.8L ≈ 1.111×`) next to invariant neighbors.
3. **Rule of Evidence:** All V6/Juke/CF48D/M4R/rail assignments in this atlas remain **cross-modal structural hypotheses (`DONOR_HYPOTHESIS_ONLY`)** until closed by target `EL19A` SH-2 reader, query-RAM, arithmetic, and consumer verification.
