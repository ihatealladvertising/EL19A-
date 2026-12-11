# EL19A Outside Workpath Audit & SH-2 `tst` Branch-Direction Errata (2026-12-11)

**Target ROM:** `VERSA f501.bin` (`EL19A`, `MR18DE` MT, `SH705822N`, FID `8CMCKRN5`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)  
**Sibling Cross-Check ROMs (`EVIDENCE/mr18bin.zip`):**
- `23710-EL13A-08-C11-MR18DE-CVT.bin` (SHA-256 prefix `50acb08f0e913a04`)
- `23710-8W83B-08-C11-MR18DE-AT.bin` (SHA-256 prefix `b515a81f80bb3299`)
- `23710-EE310-07-C11-MR18DE-MT.bin` (SHA-256 prefix `680be19d3483c0d6`)

**Status:** Additive outside audit (`RECORD_ONLY`). Does not modify `VERSA f501.bin`, `CALIBRATIONS/*.xml` baselines, `CONTROL/WO*.md`, or `FINDINGS/`.

---

## 1. Critical Technical Erratum: Systemic SH-2 `tst #imm, r0` Branch-Polarity Inversions

On SuperH SH-2, `tst #imm, r0` sets the `T` status flag to `1` iff `(r0 & #imm) == 0` (**bit CLEAR**), and `0` iff `(r0 & #imm) != 0` (**bit SET**). Consequently:
- `bt` / `bt/s` (**branch if T=1**) executes **when the masked bit is CLEAR (`== 0`)**.
- `bf` / `bf/s` (**branch if T=0**) executes **when the masked bit is SET (`!= 0`)**.

Direct opcode verification against `VERSA f501.bin` shows that several recent `WO90232` and `WO90266` reports inverted `bt`/`bf` semantics, reversing live-vs-dead path conclusions:

### 1.1 `WO90232` — `loc_862F0` (`P1715`) DTC Callsites Are ROM-Gated OFF on `EL19A` (Active on CVT/AT Twins)
- **Erratum in:** `EVIDENCE/EL19A_WO90232_P1715_CALLBACK_DTC_SINK_V1.md`
- **Claimed:** Both `loc_862F0` `P1715` callsites (`0x86572`, `0x86662`) require `ROM[0x87C8].bit7 == 0` and `ROM[0x12866].bit1 == 0` (allegedly satisfied on `EL19A`).
- **Actual target machine code:**
  - `0x86304: tst #0x80, r0` (`ROM[0x087C8]`) → `0x86306: bf 0x8630C` → `0x86308: bra 0x86582`  
    Callsite 1 (`0x86572`) requires **`ROM[0x087C8].bit7 == 1`** (`EL19A` has `0x00`, `bit7=0` → **takes `bra 0x86582`, DEAD**).
  - `0x8650E: tst #0x02, r0` (`ROM[0x12866]`) → `0x86510: bt 0x8657A`  
  - `0x865FC: tst #0x02, r0` (`ROM[0x12866]`) → `0x865FE: bt 0x8666A`  
    Both `bt` instructions **skip** `0x86572` and `0x86662` whenever **`ROM[0x12866].bit1 == 0`**. Because `EL19A` has `ROM[0x12866] = 0x20` (`bit1=0`), **both `P1715` DTC callsites are ROM-gated OFF on `VERSA f501.bin`**.
  - Inside `0x8660E..0x8662E`, `FFFF99F0.bit6/bit7` and `FFFF8600.bit7`/`FFFF861E.bit4` polarities were also inverted in the report.
- **3-Transmission Binary Proof (`EVIDENCE/mr18bin.zip`):**
  - `EL19A (MT)`: `ROM[0x12866] = 0x20` (`bit1 = 0`) → **`P1715` OFF**
  - `EL13A (CVT)`: `ROM[0x12866] = 0x22` (`bit1 = 1`) → **`P1715` callsite 2 (`0x865EC`) ACTIVE**
  - `8W83B (AT)`: `ROM[0x12842] = 0x22` (`bit1 = 1`) → **`P1715` callsite 2 (`0x85F60`) ACTIVE**

### 1.2 `WO90232` — `FFFF8562` / `FFFF8570` Query Source Lineage (`0x69806`, `sub_69B24`, `sub_B3864`, `sub_B38B2`)
- **Erratum in:** `EVIDENCE/EL19A_WO90232_P1715_QUERY_SOURCE_LINEAGE_V1.md`
- **Actual target machine code (`ROM[0x08CD3] = 0x80` on `EL19A_MT`, vs `0x0C` on `EL13A_CVT`):**
  - `0x69802: tst #0x80, r0; 0x69804: bt 0x69822` and `0x69B36: tst #0x80, r0; 0x69B38: bt 0x69B70` skip only if `ROM[0x08CD3].bit7 == 0`. Because `EL19A` has `ROM[0x08CD3] = 0x80` (`bit7 = 1`), **both `0x69806` (`U16[FFFF8562]`) and `sub_69B24` (`U16[FFFF8570]`) are ACTIVE on `EL19A_MT`** (not suppressed!).
  - Conversely, `sub_B3864` (`0xB386E: bf 0xB38AE`, `0xB3876: bf 0xB38AE`, `0xB387E: bt 0xB38AE`) and `sub_B38B2` (`0xB38B6: bf 0xB38EC`, `0xB38BE: bt 0xB38EC`, `0xB38C6: bt 0xB38EC`) require **`ROM[0x08CD3].bit7 == 0`** (`bit7=1` skips!) AND `FFFF361C.bit2 == 1`, and `sub_B38B2` also requires `ROM[0x087C8].bit7 == 1`. Therefore **both `sub_B3864` and `sub_B38B2` are ROM-gated DEAD on `EL19A_MT`** and active on `EL13A_CVT` (`ROM[0x08CD3]=0x0C`).

### 1.3 `WO90232` — `loc_5BE56` & `sub_5A0BE` (`FFFF361C.bit2` Provenance)
- **Erratum in:** `EVIDENCE/EL19A_WO90232_FFFF361C_BIT2_PROVENANCE_V1.md`
- **Actual target machine code:**
  - `loc_5BE56`: `0x5BE64: bf 0x5BF5A` and `0x5BE88: bf 0x5BE92` call `sub_5A0BE` only when **`U8[FFFF8CD3].bit7 == 0`** (clear), skipping when set (opposite of report claim).
  - `sub_5A0BE`: `0x5A0D6: tst #0x80, r0; 0x5A0D8: bt/s 0x5A118 (mov #0, r6)` clears `FFFF362E.bit2` when **`FFFF99F0.bit7 == 0`** (clear), not when set.

### 1.4 `WO90266` — `loc_2C634` (`FFFF860D.bit5` Guard on `FFFF8603` Clear)
- **Erratum in:** `CONTROL/WO90266.md` (lines 104–107)
- **Actual target machine code:** `0x2C642: tst #0x20, r0; 0x2C644: bt 0x2C652` executes the `[FFFF8478, FFFFB614)` U32 zero-fill when **`FFFF860D.bit5 == 0`** (clear), and branches around the zero-fill to `sub_2C6DA` when `bit5 == 1` (set).
- *(Verification note: `0x3BAD8..0x3BADC` (`bf 0x3BAE4`) and `0xB1960..0xB1996` have correct `bt`/`bf` polarity in `WO90266.md`.)*

---

## 2. Cross-Transmission Binary Finding (`EL19A_MT` vs `EL13A_CVT`)

Byte-for-byte comparison between `VERSA f501.bin` (`EL19A`, MT, `1,048,576` B) and `23710-EL13A-08-C11-MR18DE-CVT.bin` (`EL13A`, CVT, `1,048,576` B) establishes:
- **1,044,868 / 1,048,576 bytes (`99.65%`) are bit-for-bit identical.**
- **`0x00000..0x07FFF`, `0x18000..0xBFFFF`, and `0xC0000..0xFFFFF` have `0` differing bytes (`100.00%` identical code and vectors).**
- All differences reside exclusively in the **`0x08000..0x17FFF` calibration window**: **3,708 differing bytes across 201 contiguous clusters** (`88` clusters overlapping `v21` table payloads; `113` clusters outside `v21`, including master option/variant switches like `ROM[0x08CD3]` `0x80` vs `0x0C` and `ROM[0x12866]` `0x20` vs `0x22`).

---

## 3. Calibration Progress & Blockers (`v21` → `v22`)

- **Current `EL19A_SH7058_tunable_v21.xml` inventory:** `362` top-level tables (`173` active non-`[CONST]` `Raw/uint` child axis slots across `81` unique axis EAs; `WO90258` Pop B tracks `91` remaining raw explicit axes + `4` resolved `0x0F226` + `63` `None`/implicit 2D curves = `158`).
- **Immediate unmerged unlock already proven on disk:** `EVIDENCE/EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.tsv` already solves **`42` of the `91`** remaining explicit Pop-B raw axis slots in `v21.xml` (covering `33+` tables already in `v21`), plus **`12` active ETC/pedal tables absent from `v21.xml`** (`0x10226`, `0x10CE2`, `0x12A6E`, `0x12D38`, `0x10246`, `0x12A8E`, `0x12BDE`, `0x12B9E`, `0x10D7A`, `0x10D1A`, `0x0FF60`, `0x12B3E`).
- *(Fixed in this pass: corrected stale `"VSS"` text for `FFFF85A4` on `0x0AB62`/`0x0AB72` in `EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.{md,tsv}` to `U8[FFFF85A4]` `400 RPM/bin` per `WO90260` / `v21`.)*

---

## 4. Repo & Tooling Audit

- **Fixed in this pass:** `tools/sh705x_investigation_generator.py` (`load_active_wos` & `analyze_gaps`) normalized dict-shaped queue entries (`{"wo_id": "WO90081", ...}`) in `CONTROL/active_work_orders.md`, resolving all 7 `TypeError: unhashable type: 'dict'` errors in `tools/test_sh705x_investigation_generator.py`.
- **Remaining non-CI test gaps (legacy snapshot drift):**
  1. `tools/test_sh705x_investigation_generator.py`: 3 remaining failures (`StructuralJoinTests` / `ConflictPreservationTests`) because `EVIDENCE/WO70031_EL19A_STRUCTURAL_READINESS.tsv` is absent in the workspace snapshot.
  2. `tests/test_romraider_xml_export.py` (6.8 KB legacy test) collides by module name with active `tools/test_romraider_xml_export.py` (109 KB CI test), breaking `unittest discover -s tests`.
  3. 5 stale `tests/` files fail individually: `test_wo90081_scanner_rules.py` (passes `56` int instead of `HelperCallPolicy`), `test_build_el19a_m4r_master_tree.py` (`0x09F7E` overlay mismatch), `test_calibration_recognition.py` (pinned hash mismatch), `test_reader_trace_batch.py` (missing `EVIDENCE/V6_FIRST_CLASS_DONOR_2026-11-27/...`), `test_wo70136_donor_axis_qa.py` (hardcoded Windows path `E:\Nissan Consult\_staging_profiles`).
- **Root clutter flagged for user cleanup (unmodified):** `WO90265_V17_CHECKPOINT_DRAFT.txt`, `WO90265_V17_SLOT36_TAIL_PUBLICATION_DRAFT.md`, duplicate root `EL19A_WO90265_CALLBACK_SLOT36_SUB4110C_SUB4128A_TAIL_STORE_CENSUS_V1.tsv`, stray `rom_access_indexer.py` (divergent from `tools/rom_access_indexer.py`), `EVIDENCE/osiris structural reference`, and legacy `.gz.b64` duplicates.
