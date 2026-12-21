# WO90368 — Cross-ROM Functional Fast Path Sufficiency Report

**Work Order:** `WO90368` (`BOUNDED_EL19A_CROSS_ROM_FUNCTIONAL_TRIANGULATION_FAST_PATH_SUFFICIENCY_BENCHMARK`)  
**Execution Mode:** Read-only bounded benchmark (`RECORD_ONLY` — zero edits to ROM, LST, A2L, V22/V23 XML, Workbook, Findings, or scanner source code)  
**Final Disposition:** **Disposition B — FAST PATH PLUS TARGETED ESCALATION**

---

## 1. Executive Summary & Decision

A fast path composed of **relocated SH7058 helper/table matching (Technique E)**, **verified cross-ROM reference triangulation across MR18/MR20 siblings (Technique A)**, and **bounded consumer backward slicing (Technique B)** recovers the vast majority of trustworthy EL19A calibration structure within **seconds** on already-prepared reference corpora:

- **Technique E (`tools/sh7058_cross_rom_scanner.py`)** executes a warm single-ROM scan of `VERSA f501.bin` in **1.5444 s**, recovering **34/34** lookup helpers and **293** tables (**289 / 374 = 77.3%** of V22 root tables plus 4 non-V22-root table/axis candidates), and matches **34/34** helper signatures in relocated `8W83B`, **33/34** in `CF48D`, and **36/37** in `Qashqai`/`Tiida 3DD9A` (MR20DE).
- **Technique A (`EVIDENCE/MR18_MR20_V22_LINKED_CFG_CONTEXT_V1.tsv` + SH7058 scans)** loads warm in **0.0918 s** and relocates **245 / 374 (65.5%)** V22 root tables to >=1 SH7058 sibling ROM, including **166** tables relocated across generation/engine boundaries into **MR20DE** (`BB13D`: 90 tables / 80 axes; `9AH3E`: 92 tables / 84 axes; `Qashqai`: 90 tables / 80 axes).
- **Technique B (`WO90366` + `WO90355–WO90357`)** is essential for proving actual consumer linkage and recovering **indirect/conditional objects invisible to helper literal-pool scans**, uniquely discovering unlisted `16x1` table **`0x10AA4`** (`32 B`, `sub_3723C`/`sub_76736` `< 0x3C00` branch), resolving indirect ignition map **`0x09DAE`** (`sub_472DC` `r14` default branch), and exposing **5** unindexed consumer scalars (`0x087C6`, `0x08811`, `0x088CE`, `0x08578`, `0x08E64`).
- **Technique C (`WO90364` windowed literal/constant census)** executes in **0.0092 s**, confirms PC-level literal-pool sites for **11** calibration-ROM addresses (`14` rows), but produces **157 / 202 (77.7%) non-calibration noise** (`0xFFFF*`/negative literals, `GBR+` RAM reads, shifts, code pointers, multiplies) and yielded **0 brand-new calibration-ROM addresses** beyond V22, `WO90355–357`, and `WO90366`.
- **Technique D (`WO90344` / `WO90363` `pattern-first` & `hybrid_cfg`)** achieves **59/59 (100%)** on curated `ROM_AXIS` vectors and **91 exact + 24 partial / 139** on `curve_axis_vectors_v1.jsonl` (`0/46` negative promotions), **but is unsuitable as a warm first-pass gate**: `context_aware_scantool.py` **timed out past 900 s (>15 min)** in this execution environment against the **~5-minute** target, and its unfiltered binding engine emits **45,289–65,765** decisions with **94.6% abstention/ambiguity** (`0` safe `accepted` edges post-guard).

**Conclusion (Disposition B):** Run **E + A + lightweight B + filtered C** as the **warm first-pass fast path** (completing in seconds once corpora exist), and invoke **D (`hybrid_cfg` / `pattern-first` with `no_address_or_extent_linkage` guard)** or **deep manual consumer slicing** strictly as **targeted escalations** for unresolved axis bindings, indirect pointer selection (`0x10AA4`, `0x09DAE`), physical-unit calibration, and ADC/hardware endpoint gaps.

---

## 2. Target, Cohort & Artifact Provenance

### 2.1 Immutable Target & Baseline Reference
- **Target ROM:** `VERSA f501.bin` (`EL19A` MR18DE MT, FID `8CMCKRN5`, CPU `SH7058 / SH705822N` big-endian, `1,048,576` bytes)  
  - **SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
  - **MD5:** `46991697c502052752a2cabcb84c9e27`
- **V22 Baseline XML (Reference Only, Immutable):** `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml`  
  - **SHA-256:** `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553`  
  - **Population B counts (`EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv`):** `758` rows (`374` roots: `50` 3D, `284` 2D, `40` 1D; `384` axes: `203` `file_offset` across `152` unique ROM addresses + `181` `static_inline`).

### 2.2 2×2 + Relocated SH7058 Comparison Cohort (`MR18_MR20_CROSS_ROM_CFG_SUMMARY_V1.tsv`)
| ROM ID | Role / Engine | CPU | Decoded SHA-256 | CFG Calls | Helpers | V22 Tables Matched | V22 Axes Matched |
|---|---|---|---|---:|---:|---:|---:|
| `EL19A` | MR18DE MT (Target) | `SH705822N` | `bfe037e8...9f64fd6a` | 1,074 | 34 | 224 | 131 |
| `EL13A` | MR18DE CVT (Same FW build `>=0x20000`) | `SH705822N` | `50acb08f...5d1af54a` | 1,074 | 34 | 191 | 123 |
| `8W83B` | MR18DE AT (Relocated `-0x0C`..`-0x20`) | `SH705822N` | `b515a81f...ef23606` | 1,085 | 34 | 186 | 121 |
| `EM43A` | 07 Versa MR18DE (Relocated) | `SH705822N` | `cabefd4b...885692c` | 1,082 | 35 | 200 | 116 |
| `BB13D` | MR20DE MT (Relocated MR20) | `SH705828N` | `bdddc14b...8a1f1c16` | 1,299 | 37 | 90 | 80 |
| `9AH3E` | MR20DE CVT (Relocated MR20) | `SH705828N` | `c10df3d2...00296aa7` | 1,299 | 37 | 92 | 84 |
| `Qashqai` | 2006 MR20DE 2 MiB (Relocated MR20) | `SH705828N` | `6c807348...1f8448d2` | 1,286 | 37 | 90 | 80 |
| `4ME6B` | MR20DE DAT (Relocated MR20) | `SH705828N` | `866c401f...dac09fa` | 1,442 | 38 | 76 | 83 |
| `9SA1A` | MR20DE DAT (Relocated MR20) | `SH705828N` | `e17fe464...c138d7` | 1,389 | 38 | 97 | 77 |
| `3HN8A` | HR12DE (separate engine family; excluded from MR20 cohort) | `SH705828N` | `4bdc3fbd...9eace57` | 1,369 | 37 | 69 | 73 |
| `EE310` | MR18DE MT SH7055 (512 KiB control) | `SH705520N` | `680be19d...4daa110f` | 0 (CFG skipped) | 34 (in raw TSV) | — | — |

### 2.3 Unavailable / Snapshot Environment Boundaries Recorded
Per `CONTROL/WO90368.md` §3 and §8:
1. `EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md`, `WO90366_NEW_CALIBRATION_INPUTS.tsv`, and `WO90366_BACKSLICE_MANIFEST.json` are referenced as closed on remote `main` by `CONTROL/WO90366.md` and `WO90364_CONSUMER_SCALAR_MANIFEST.json`, but were **absent from this workspace snapshot**. Pinned findings from `CONTROL/WO90366.md`, the raw consumer traces (`WO90355_MAF_TRACE.md`, `WO90356_INJECTOR_TRACE.md`, `WO90357_IGNITION_TRACE.md`), and direct byte inspection of `VERSA f501.bin` were used instead.
2. External pinned listing `EL19A_NEXT6_16.lst` (`WO90364_CONSUMER_SCALAR_MANIFEST.json`) is not on disk.
3. `.git` repository metadata is absent inside this isolated Linux execution container (`git` history is unavailable locally; all SHA-256 hashes were computed live from workspace files on disk).

---

## 3. Selected Representative Anchors & Rationale

We evaluated **26 deduplicated normal-control EL19A calibration anchors** across 4 functional groups, plus **2 diagnostic DTC control rows** and **4 negative / false-positive audit controls** (`32` data rows total in `EVIDENCE/WO90368_TECHNIQUE_ATTRIBUTION.tsv`):

- **MAF / Airflow Path (`6` rows):** `0x0FEE0` (`64x1` MAF curve), `0x10A84` (`16x1` conditional airflow/load curve A), `0x10AA4` (`16x1` conditional branch B, unlisted discovery by B), plus consumer scalars `0x087C6` (`26`), `0x08438` (`92` PID `0x10`), and `0x08811` (`4` ADC mux depth).
- **Fuel / Injector Path (`6` rows):** `0x10EEA` (`32x1` `mTTGADNV`, axis `0x1100A`), `0x10F2A` (`32x1` `mTTGADNVH`, axis `0x1104A`, also exposes `WO90363` pre-guard axis cross-wire), `0x093DA` (`4x1 U16` fueling pulsewidth shaping in `sub_543CC` w/ `#0x64`), plus consumer scalars `0x08578` (`92`), `0x08E64` (`75`), and `0x088CE` (`8`).
- **Ignition / Timing / Coil Path (`9` rows):** `0x09B2E`, `0x09C2E`, and conditional/indirect `0x09DAE` (`16x16 U8` ignition family in `sub_472DC`), `0x08F09` (`120` r12 operand in `sub_472DC`), V22/WO90357 timing scalars `0x0841D` (`112`), `0x08E5B` (`10`), `0x08435` (`22`), `0x086F1` (`88`), and coil ATU modulo bound `0x08A9B` (`180` in `sub_27720`).
- **Cross-ROM Relocation & Axis Exemplars (`5` rows):** `0x0F406` (`32x1` NTC curve across all 9 siblings), `0x0DE6E` (`16x1` `mADVPIAT` w/ axis `0x0E2ED`), `0x0C0D6` (`16x16 U16` `EL13A-DIFF` map relocated to MR20 `4ME6B 0x0DEA2`), `0x0A0E2` (`4x4` Map A, ambiguous in `WO90362` `hybrid_cfg`), and `0x10FEA` (`8x1` ECT comp, clarifying `0x2917A -> 0x22E60` ownership).
- **Separate Diagnostic Control (`2` rows, excluded from normal-control coverage):** `0x13270` (`12B` DTC `0x1715` record) and `0x1154A` (`32B` P1715 monitor struct + gate bundle `0x087C8`/`0x090C0`/`0x09296`/`0x096DE`).
- **Negative & Audit Controls (`4` rows):** `0x0B012/0x0B112/0x0B212` (valid tables without MAF/fuel/ign consumer link), `0x10F2A -> 0x1100A` (pre-guard false-positive binding edge), `WO90364` `157/202` noise bucket, and `WO90365-NEG-001/002` false-negative MR20 claim.

---

## 4. Technique-by-Technique Evaluation & Critical Audits

### Technique A — Cross-ROM Code-Reference Triangulation
- **Genuine Corpus Yield (`MR18_MR20_V22_LINKED_CFG_CONTEXT_V1.tsv`):** Across `5,025` CFG-linked callsites in `9` SH7058 siblings, **245 / 374 (65.5%)** V22 root tables match homologically by helper/CFG context (`242` in relocated MR18 `8W83B`/`EM43A`; **`166`** relocated across engine families into MR20DE). Importantly, even when `EL19A != EL13A` calibration values differ (e.g. `0x0C0D6` `16x16 U16`), MR20 relocation still recovers structural placement (`4ME6B 0x0DEA2 @ 0xCBC96`, `8W83B 0x0C0BA @ 0xA8AF2`).
- **Critical Audit of `WO90365` (`WO90365_CROSS_ROM_FUNCTION_REFERENCE_TRIANGULATION.md` & `.tsv`):**
  1. **Same-Build Cohort Limitation:** All `12` matched rows in `WO90365` only compared `EL19A` vs `EL13A` (which share identical `>=0x20000` code and identical table addresses: `8` identical payloads, `4` divergent calibration payloads), proving calibration divergence rather than code-relocation triangulation.
  2. **Decimal-Prefixed-As-Hex PC Bug:** `WO90365` prefixed decimal `call_pcs` from `tables.tsv` with `"0x"` without base conversion—emitting invalid >1 MiB PCs (`0x373354` = dec `373354` → actual `0x5B26A` on `0x0DE6E` / `0xA95D2` on `0x0C0D6`; `0x485708` → `0x7694C`; `0x278274` → `0x43F02`; `0x228586` → `0x37CEA`).
  3. **Call-PC / Helper Misattribution:** `WO90365-002` (`0x09B2E`) and `WO90365-003/008/009` (`0x0B012/B112/B212`) wrote `0x2917A` (`0x22E60`, which actually reads `0x10FEA`). Actual `EL19A calls.tsv` has `0x09B2E` at `0x473C0/0x47430/0x4761E` (`0x22CB8`) and `0x0B012/B112/B212` at `0x77CC8/0x77CE2/0x77CAA` (`0x22DA8`).
  4. **False Negative on MR20 (`WO90365-NEG-001/002`):** `WO90365` claimed `BB13D` and `9AH3E` had *"no cross-ROM evidence available"*, overlooking committed repo files `237109AH3E.tables.tsv` (`484` tables), `Qashqai ...6c807348.*` (`483` tables), and `MR18_MR20_V22_LINKED_CFG_CONTEXT_V1.tsv` (`BB13D`: `482` calls / `90` V22 tables; `9AH3E`: `490` calls / `92` V22 tables).

### Technique B — Backward Slicing from Known Consumers (`WO90366` + `WO90355–357`)
- **Unique Contribution:** Only Technique B recovers indirect/branch-selected table **`0x10AA4`** (`16x1 U16 BE`, absent from V22, `tables.tsv`, `WO90364`, and `WO90344`), resolves indirect ignition pointer selection **`0x09DAE` vs `0x09C2E`** (`r14` in `sub_472DC -> 0x4734C`), confirms actual consumer paths for `0x0FEE0` (and corrects `WO90356` store target to `FFFF15C8+2*ch`), `0x10A84`, `0x10EEA/0x10F2A`, `0x093DA`, and `0x09B2E`, and uncovers **5** unindexed consumer scalars (`0x087C6`, `0x08811`, `0x088CE`, `0x08578`, `0x08E64`).
- **Residual Limitation:** Static backward slicing alone does not prove physical units (e.g., `0x10AA4` volts/g/s), ADC pin-to-sensor wiring, cylinder firing order, coil dwell routine, or full MAF-to-fuel/ignition causal wiring.

### Technique C — Immediate-Value and Constant-Reference Discovery (`WO90364`)
- **Runtime:** **0.0092 s** (bounded disassembly across `sub_36A26`, `sub_4A912`/`sub_543CC`, `sub_472DC`/`sub_470CC`/`sub_27720`).
- **Precision Audit (`202` rows in `WO90364_CONSUMER_SCALAR_CANDIDATES.tsv`):**
  - Only **14 / 202 rows (6.9%)**, covering **11 unique addresses**, point into calibration ROM `0x08000–0x1FFFF`:
    - `2` (`0x087C6`, `0x088CE`) were **seeded from `WO90366`** (`source_dependence`);
    - `8` (`0x093DA`, `0x09DAE`, `0x09C2E`, `0x0841D`, `0x08E5B`, `0x08435`, `0x086F1`, `0x08A9B`) were **already in V22 XML** (and missed by `WO90364`'s matching pass, which wrote `NONE`);
    - `1` (`0x08F09` = `120` in `sub_472DC`) was **already documented in `WO90357_IGNITION_TRACE.md` (L33)**.
  - **157 / 202 rows (77.7%) are non-calibration noise** misclassified under calibration candidate roles: `42` negative / `0xFFFF*` literals, `34` `GBR+` RAM offsets (also hit by a `0x0x` hex-prefix bug), `34` bit shifts (`shlr*`/`shll*`), `25` code pointers `>=0x20000`, `15` register multiplies (`mulu.w`/`dmuls.l`), and `7` indirect `jsr`/`@rN` ops.
  - The remaining **31 rows** are 8-bit immediate operands (`mov #imm`), useful mainly to surface arithmetic scale divisors like `#0x64` (`100`) in `sub_543CC` or channel counts (`#0x04`).

### Technique D — Known-Axis & Pattern-First Search (`WO90344`, `WO90363`, `WO90362`)
- **Vector Recall vs Binding Precision:**
  - `pattern-first` finds `16,647` raw vectors (`10,022` unique payloads), hits **59/59 (100%)** on curated `ROM_AXIS` vectors and **91 exact + 24 partial / 139 (82.7%)** on `curve_axis_vectors_v1.jsonl` (`0/46` negative promotions).
  - However, binding remains heavily ambiguous without helper/CFG context: `pattern-first` emits **45,289** decisions (`accepted=0`, `provisional=275`, `ambiguous=41,076`, `rejected=2,169`, `abstained=1,769` — **94.6%** abstained/ambiguous).
  - `hybrid_cfg` raises coverage to `845` candidate tables (`65,765` decisions), yielding **49 / 293 (16.7%) `selected`** bindings in `WO90362` (`pre-dec5-conservative` via `provisional_with_linkage`), **but pre-guard repo runs falsely `accepted=3` cross-wired edges** (notably `0x10F2A -> 0x1100A`, which contradicts `calls.tsv` and all `9` sibling ROMs where `0x1100A` belongs to `0x10EEA` and `0x10F2A` owns `0x1104A`). The `no_address_or_extent_linkage` guard in `lib/romtool/axis_isolation.py` correctly demotes those 3 false accepts (`accepted=0, provisional=363`).
- **Runtime Bottleneck:** Invoking `tools/context_aware_scantool.py` (`--scan-strategy pattern-first` or `hybrid --helper-call-flow-mode cfg`) live in this environment **exceeded 900 s (>15 min)** before completion—exceeding the **~5-minute** first-pass budget by `>3×`.

### Technique E — Instruction-Pattern Helper Matching (`sh7058_cross_rom_scanner.py`)
- **Fast-Path Engine:** Completes full single-ROM SH7058 helper/table/axis extraction on `VERSA f501.bin` in **1.5444 s**, detecting all **34** lookup helpers (`1,046` resolved / `28` unresolved direct calls) and **293** tables (**289 / 374 = 77.3%** of V22 roots, plus `0x0FCBC`/`0x129EE` [V22 axes] and `0x0D8D6`/`0x0E6F6`).
- **Relocated Architecture Portability:** Matching solely by `(kind, element_type, dim1, dim2, axis1_type, axis2_type)` signature across sibling `.helpers.tsv` files recovers **34/34** helpers in `8W83B` (`34` relocated addresses, e.g. `0x22AB8 -> 0x22AAC`), **33/34** in `CF48D`, **36/37** in `Qashqai` (`33` relocated), **36/37** in `Tiida 3DD9A` (`36` relocated), and **34/34** in `SH7055` (`EE310`/`EM62B`).
- **Unrecovered Gap (`85 / 374 = 22.7%` of V22 roots):** Misses V22 `1D` scalars (`40` roots) and conditional/indirect/non-standard table lookups (`~45` tables, including `0x10AA4` and `0x09DAE`).

### Separate Control: DTC Callback-to-Sink Trace (`WO90232` P1715)
- Tracing `Sub_862D4` slot 12 → `0x86572`/`0x86662` → `sub_71F74(0x5A)` → `0x13270` (`12B` DTC `0x1715` record) and handler table `0x13780[90]` → `0x1154A` (`32B` monitor struct) proves high precision for pinpointing enable gates (`0x087C8`, `0x12866`) and threshold words (`0x090C0=1500`, `0x09296=600`, `0x096DE=600`). Per `CONTROL/WO90368.md` §4.B and §5.7, the **198** diagnostic records (`0x12E38..0x13780`) remain strictly excluded from the `374`-table normal-control V22 denominator.

---

## 5. Benchmark Measurement Matrix (§7) & Overlap Accounting

| Technique | Anchor Cohort Hits (26 Normal Anchors) | Corpus / Reference Coverage | Unique Incremental Contribution | Accuracy / False Positives / Abstention | Warm Runtime |
|---|---|---|---|---|---|
| **E** (`sh7058_cross_rom_scanner`) | **11 / 26** (all direct helper-called MAF/Fuel/Ign/XROM tables) | **289 / 374 (77.3%)** V22 roots; **34/34** EL19A helpers; **36/37** MR20 helper sigs | **Primary structural & helper engine** (`1.54 s`); discovers `0x0D8D6`, `0x0E6F6`, `0x0FCBC`, `0x129EE` | `0` false helpers on EL19A; misses `1D` scalars & indirect ptrs (`0x10AA4`, `0x09DAE`) | **1.5444 s** (live single-ROM) |
| **A** (Cross-ROM Triangulation) | **11 / 26** (`9` relocated into MR20 `BB13D/9AH3E/Qashqai/4ME6B`; `2` MR18-only `0x0FEE0`, `0x10FEA`) | **245 / 374 (65.5%)** V22 roots across 9 siblings; **166** relocated to MR20 | Cross-generation structural & call-homolog transfer (`EL19A->BB13D/9AH3E/4ME6B`, incl. `0x0C0D6`) | Audited `WO90365` had `0x`-decimal PC bugs, `0x2917A` misattributions & 2 false-neg MR20 rows | **0.0918 s** warm corpus load (multi-ROM prep = one-time) |
| **B** (Consumer Backslice) | **21 / 26** (all 21 MAF/Fuel/Ign anchors; 5 XROM anchors not re-sliced) | Proves consumer wiring across MAF/Fuel/Ign + **1** new table + **5** scalars | **Only source** for `0x10AA4` (`16x1`), `0x09DAE` r14 resolution, `5` unindexed scalars, `FFFF15C8` store fix | High precision when instruction-verified; leaves ADC pin/units/firing-order open | **Hours (manual/bounded trace)**; reuse of closed trace = **<1 s** |
| **C** (Constant/Literal Census) | **11 / 26** (derivative on `0x087C6`, `0x088CE`; existing on `9` V22/WO90357 addrs) | **14 / 202** cal-ROM rows (`11` unique addrs) in 3 narrow slices | **0** new unlisted cal-ROM addrs; confirms PC pool sites & arith `#0x64` (`100`) / `#0x04` immediates | **157 / 202 (77.7%) non-calibration noise**; missed `V22` on 8/9 already-known addrs | **0.0092 s** (live manifest) |
| **D** (Pattern / `hybrid_cfg`) | **11 / 26** candidate touches (`4` clean explicit axes, `5` implicit, `2` conflicted/ambiguous) | **59/59** `ROM_AXIS`; **91+24/139** vectors; **49/293** `selected` (`WO90362`) | Independent vector/axis candidate generation when helper calls lack explicit axis args | **94.6%** abstention/ambiguity (`45,289` decisions); **3** pre-guard FPs (`0x10F2A->0x1100A`); **0/46** neg promotions | **>900 s timeout** (fails ~5-min budget) |
| **DTC Control** (`WO90232`) | `2 / 2` separate control rows (`0x13270`, `0x1154A`) | `198` DTC records + `0x13780` handler table (excluded from V22 `374`) | Callback-to-sink gate & debounce recovery pattern | Strict domain isolation prevents diagnostic inflation | Bounded reuse |

### Overlap & Source-Dependence Rules Applied
1. **`E + A` Shared Lineage:** `EVIDENCE/MR18_MR20_V22_LINKED_CFG_CONTEXT_V1.tsv` (`A`) consumes the SH7058 helper/call tables produced by `E` plus V22 XML; matching both does not count as two independent discoveries of table geometry unless verified on target instructions.
2. **`B -> C` Seeding:** `WO90364-0009` (`0x087C6`) and `WO90364-0075` (`0x088CE`) in `C` were explicitly seeded from `WO90366` (`B`) and are flagged `HIT_DERIVATIVE`, not independent `C` discoveries.
3. **`B` vs `D/E` Independence:** `0x10AA4` (`B` only) and `0x10F2A -> 0x1104A` (`calls.tsv` vs `WO90363` pre-guard `0x1100A`) provide genuine cross-method checks.

---

## 6. Cold/Preparation vs Warm Runtime Breakdown (§8)

| Stage | Measured Wall-Clock Time | Notes |
|---|---|---|
| **1. One-time corpus/reference preparation** | Pre-built in repo (`MR18_MR20_V22_LINKED_CFG_CONTEXT_V1.tsv` across 11 ROMs; `SH7058_CROSS_ROM_SCANS_V1` across 8 siblings); multi-ROM full CFG batch runtime not separately pinned in manifest (reported as historical corpus asset) | `E` scales linearly (~`1.5 s`/ROM × 8 ≈ `~12–15 s` for pure helper/table extraction without CFG) |
| **2. Cold-start single-ROM scan** (`sh7058_cross_rom_scanner.py` + CSV/JSON index + `wo90364` filtered constant scan + CFG/backslice summary) | **`~1.65 s`** (single-ROM `E = 1.5444 s` + warm `A` index load `0.0918 s` + `C = 0.0092 s`) | Easily fits inside the **~5-minute (300 s)** warm first-pass target with `>99%` headroom |
| **3. Warm per-ROM fast-path scan (`E + A-lookup + filtered-C`)** | **`~1.65 s`** (plus cached `B` trace reuse `<1 s`) | Recovers **77.3%** V22 helper-backed tables + **65.5%** cross-ROM sibling links + immediate scalar pool pointers in scanned routines |
| **4. Targeted escalation (`context_aware_scantool.py` `pattern-first` / `hybrid_cfg`)** | **`>900 s` (timed out past 15 min RPC limit in Linux container)** | Trigger **only** on named residual tables/axes (`0x0A0E2`, `0x10F2A`, unlinked `2D_IMPL`/`3D_IMPL` curves) — never run unconditionally as gate |

---

## 7. Named Residual Gaps & Cheapest Escalation Path (§5.10, §10)

| Residual Gap | Affected Targets / Scope | Cheapest Sufficient Escalation |
|---|---|---|
| **1. Register-indirect / conditional table pointers missed by literal-pool helper matching** | `0x10AA4` (`sub_3723C`/`sub_76736`), `0x09DAE` (`sub_472DC` `r14`), `85` V22 roots not in `tables.tsv` | Targeted single-function CFG/dataflow slice (`Technique B`) around unresolved `2D_IMPL`/`3D_AXIS` call sites (`28` unresolved calls in `EL19A`) |
| **2. Scalar & struct calibration bytes without helper calls** | `0x087C6`, `0x08811`, `0x088CE`, `0x08578`, `0x08E64`, `0x08F09`, `40` V22 1D roots, `WO90222` `97` scalars | Consumer-anchored slice + **pre-filtered** literal scanner (filtering `0x08000–0x1FFFF` + direct `mov.b/w/l` reads, eliminating the `77.7%` `WO90364` noise) |
| **3. Unbound axis pairings on `2D_IMPL`/`3D_IMPL` or disputed `hybrid_cfg` tables** | `0x0FEE0`, `0x10A84`, `0x09B2E`, `0x0A0E2` (`ambiguous` in `WO90362`), `WO90362` `244/293` non-selected tables | Escalate `context_aware_scantool.py` (`hybrid_cfg` + `no_address_or_extent_linkage` guard) scoped to specific address windows rather than whole-ROM pattern sweeps |
| **4. Physical domain, units, ADC pinout, firing order & bitflags** | `0x10AA4` units, ignition `bit7` sign/enable, `0x08811` mux channel->sensor, injector cylinder order, coil dwell | Cannot be solved by static fast-path pattern scans; requires peripheral I/O register trace (`ATU`/`ADC`/`SCI`) + bench/logging verification |
| **5. `WO90365` / `WO90364` evidence hygiene defects** | `WO90365` decimal-as-hex PCs & false MR20 negative; `WO90364` `0x0x` GBR format & missed V22 matches | Record/patch in dedicated tooling/evidence WOs (`out of scope` for `WO90368` `RECORD_ONLY`) |

---

## 8. Final Disposition

**Disposition B — FAST PATH PLUS TARGETED ESCALATION.**  
The fast path (`Technique E` helper scanner + `Technique A` relocated `MR18/MR20` triangulation + cached/bounded `Technique B` consumer slicing + noise-filtered `Technique C`) meets the **~5-minute** warm runtime goal in **~1.65 s** (excluding manual trace prep) and recovers the core helper-backed calibration inventory (**77.3%** V22 roots via `E`, **65.5%** cross-ROM sibling matches including **166** MR20 relocations via `A`). Deep `Technique D` (`context_aware_scantool.py` `pattern-first`/`hybrid_cfg`, `>900 s`) and targeted `Technique B` slices remain essential—but strictly scoped—escalations for conditional/indirect tables (`0x10AA4`, `0x09DAE`), unindexed scalars (`0x087C6`, `0x08578`, `0x08E64`), and unresolved axis bindings.


**2026-12-21 source-family correction:** 3HN8A is HR12DE, not MR20DE. Its scanner measurements above remain tied to the decoded image, but it is excluded from MR20 cohort comparisons and must not contribute to MR20 prevalence or expected-geometry counts.
