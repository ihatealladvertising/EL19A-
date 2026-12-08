# EL19A 15-Hour Finite-Space Reverse-Engineering Roadmap

- **Target ROM:** `VERSA f501.bin` (`FID = 8CMCKRN5`, `SH705822N`, `1,048,576` bytes, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)
- **Current Baseline Tunable Artifact:** `CALIBRATIONS/EL19A_SH7058_tunable_v7.xml` (`321` top-level calibration objects, `348` axes, `669` inline scaling declarations, `0` root-level scaling elements; `xml-audit` `errors=0, valid=True`; `v1`–`v6` remain unchanged predecessors)
- **Foundational Domain Map:** `EVIDENCE/EL19A_SNAPSHOT_AND_QUERY_DOMAIN_MAP_V1.{md,json,tsv}` (`24` `sub_20DCE` block copies, `70` scalar mirrors, `35` OBD/Consult-anchored RAM cells, `58` resolved axis rows) + V3 axis-query resolver (`WO90144`) + 4-ROM MT/AT/CVT matrix (`WO90145`)
- **Completed / Active Phase-1 Work Orders:** `WO90040` (CLOSED), `WO90041` (CLOSED / fuel residual open), `WO90042` (CLOSED), `WO90043` (`IN_PROGRESS`)
- **Active Two-Tier Continuation (2026-12-06):**
  - **Tier A — Local-Agent Micro-WO Pipeline (`WO90146`–`WO90219`):** Tightly bounded per-surface traces processed continuously by local agents (`RECORD_ONLY`, no XML edits). Do not cancel or duplicate these in ChatGPT.
  - **Tier B — Integrator Consensus & Subsystem Closure (`WO90220`–`WO90223` → `v8.xml`):** Unblock `[SH7058-CONSENSUS]` / `[P]` cell-scaling promotion (`311/321` tables remain `Raw_*` in `v7`) and run focused Fuel/Limiter/VTC-MAF subsystem closures while halting reset/interrupt/SCI-protocol deep dives (`WO90092`-style).

---

## Why the Finite-Space Strategy Works Here

The EL19A calibration region is **bounded and small**, and we have an **exact structural twin** inside `EVIDENCE/mr18bin.zip`:

| Comparison ROM | MCU / FID | Code Diffs (`>= 0x20000`) | Calibration Diffs | Structural Role |
|---|---|---:|---:|---|
| `23710-EL13A-08-C11-MR18DE-CVT.bin` | `SH705822N` / `8CMCKRN5` | **0 bytes** | **3,708 bytes across 98 regions** (`0x08200..0x12E37`) | Exact twin (`1,183` functions, `377` lookup calls, `18` snapshot block copies) |
| `23710-8W83B-08-C11-MR18DE-AT.bin` | `SH705822N` | Minor | `300 / 313` tables differ | Automatic transmission variant (`1,178` functions, `376` lookup calls) |
| `23710-EE310-07-C11-MR18DE-MT.bin` | `SH705822N` | Variant | Large | Manual transmission variant (`1,007` functions, `325` lookup calls) |

Even before any further disassembly, partitioning the calibration surface eliminates clutter:
- **`109` are constant (`distinct_bytes <= 2` or flat)** -> quarantined in `[System & Non-Tunable // Constant Surfaces]`.
- **`36` remain `M4R Cross-Arch Quarantined Leads (Raw Only)`** -> quarantined until independently corroborated in SH7058 (`23710-EE310` / `CF48D` / `8W83B` / `EL13A` / A2Ls / target readers).
- Only **`86` dynamic raw surfaces** (`EVIDENCE/EL19A_84_SURFACE_ASSIGNMENT_MANIFEST_V1.md`, tokenized across `WO90146`–`WO90219`) plus **`73` raw-scaled functional tables** and **`97` `EL13A`-diffed scalar runs (`0x08200..0x09300`)** stand between `v7` and a complete tunable definition.

---

## Core Methodology Rules (Mandatory for Tier-B Integrators & Secondary Workers)

1. **Sink-First Over Source-Forward Tracing:**
   Start at proven physical sinks (`OBD 0x0C / 0x0E / 0x05 / 0x0F / 0x11 / 0x43 / 0x44 / 0x45 / 0x49`, `Consult 0x121A`, injector/ignition/ETC outputs) and trace *backward* through callers and `sub_20DCE` snapshot aliases. Do **not** start multi-round cold-start reset-seed, ATU interrupt-priority, or SCI diagnostic-parser deep dives (`WO90092`-style) unless a tuning map's axis is directly blocked by them.
2. **Respect SH7058 Matrix Orientation:**
   For `sub_231F8`, `sub_23254`, `sub_232D0`: **`R5 / axis1` = `Y` (row index * `nx`)** and **`R6 / axis2` = `X` (column index * `+1`)**. Always validate edits with `xml-audit --reader-source CALIBRATIONS/EL19A_M4R_master_tree_reader_source.json` and require `swapped = 0`.
3. **Protect Baseline Files & Preserve Local Micro-WOs:**
   Never overwrite `EL19A_release1_conservative_v10..v17.xml`, `EL19A_best_guess_provisional_full_definition.xml`, `EL19A_M4R_master_tree_v1.xml`, `CONTROL/active_work_orders.md`, or `CONTROL/WO_LIVE_INDEX.md`. Leave `WO90146`–`WO90219` open/active for local agents.
4. **Promote SH7058 Consensus in Tier-B XML WOs (Keep Micro-WOs Raw/Read-Only):**
   Tier-A local-agent micro-WOs stay `RECORD_ONLY` / no-XML so parallel traces never collide. Tier-B integration WOs (`WO90220`–`WO90223`) **must** emit tested `EL19A_SH7058_tunable_v8.xml` increments promoting `[SH7058-CONSENSUS]` / `[P]` names, `COMPU_METHOD` scalings, and categories wherever same-arch SH7058 signals align without contradiction (`CONTROL/DEFINITION_PROGRESS_POLICY.md` §9 & §9.5).

---

## Post-V7 Schedule (`v7` → `EL19A_SH7058_tunable_v8.xml`)

| Workstream | Work Order | Focus | Key Concrete Targets | Primary Outputs |
|---|---|---|---|---|
| **Tier A (Continuous)** | **WO90146–WO90219** (`P2`) | Local-Agent Micro-Traces | 86 `Unresolved Dynamic Surfaces (SH7058 Raw)` itemized by shared reader/caller | `EVIDENCE/EL19A_WO90*_TRACE_V1.md/.tsv` (`RECORD_ONLY`) |
| **Tier B / Track 1** | **WO90220** (`P0`) | Batch `[SH7058-CONSENSUS]` Scaling & Category Promotion → `v8` | `73` raw functional tables (`0x09B2E/9C2E/9DAE` `[P]` Ign Degrees, `0x0AC62..0AD22`, `0x0AB62/0AB72`, `0x0ED64`, `0x0F406`, `0x0F426`, `0x0E904/0E914`, `0x10974/10F8A`, `0x0C756..0D656`) + closed micro-WOs | `CALIBRATIONS/EL19A_SH7058_tunable_v8.xml` + manifest + tests |
| **Tier B / Track 2A** | **WO90221** (`P0`) | Fueling, K-Multiplier, Injector Latency & `0x0C0D6` Closure | `WO90094` (`FFFF1C7A`), `0x0C0D6` (`FFFF2936`), voltage/UWORD pairs (`0x0FB32/10A74`, `0x0FC40/110DA`, `0x10206/10CC2`, `0x12A4E/12D18`), K-mult & deadtime | Subsystem closeout report → `v8` fuel/injector patch |
| **Tier B / Track 2B** | **WO90222** (`P0`) | Rev Limiter, Speed Limiter & `EL13A`-Diff Scalar Sweep | `97` `EL13A`-diffed scalar/flag runs (`0x08200..0x09300`) cross-matched vs `EE310`/`CF48D`/`8W83B` RPM/VSL constants + `0x0ED64`/`0x0F426` | Limiter & scalar dossier → `v8` limiter patch |
| **Tier B / Track 2C** | **WO90223** (`P1`) | VTC / Cam Phasing, MAF Transfer & Variant Pruning | `36` M4R-quarantined leads (`0x10286`, `0x10EAA`, `0x1109A`, `0x12A0E`, `0x12B0E`, `0x12D98`, `0x1501C`) + `32x1` UWORD tables + `WO90145` `34` zeroed / `5` FF-disabled quarantine | VTC/MAF & variant pruning report → `v8` cleanup |

---

## Tooling Commands Ready to Use Immediately

```bash
# 1. Audit any updated tunable XML with target reader orientation and bounds checks
python3 tools/nissan_sh705x_workbench.py xml-audit \
  --xml CALIBRATIONS/EL19A_SH7058_tunable_v7.xml \
  --rom "VERSA f501.bin" \
  --reader-source CALIBRATIONS/EL19A_M4R_master_tree_reader_source.json

# 2. Run XML regression & metadata validation checks
python3 -m unittest tools/test_romraider_xml_export.py
python3 tools/wo_registry.py validate
```

