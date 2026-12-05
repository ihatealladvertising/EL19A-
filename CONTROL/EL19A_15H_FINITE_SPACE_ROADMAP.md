# EL19A 15-Hour Finite-Space Reverse-Engineering Roadmap

- **Target ROM:** `VERSA f501.bin` (`FID = 8CMCKRN5`, `SH705822N`, `1,048,576` bytes, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)
- **Current Baseline Tunable Artifact:** `CALIBRATIONS/EL19A_SH7058_tunable_v6.xml` (`316` top-level calibration objects, `343` axes, `659` inline scaling declarations, `0` root-level scaling elements; v1–v5 remain unchanged predecessors)
- **Foundational Domain Map:** `EVIDENCE/EL19A_SNAPSHOT_AND_QUERY_DOMAIN_MAP_V1.{md,json,tsv}` (`24` `sub_20DCE` block copies, `70` scalar mirrors, `35` OBD/Consult-anchored RAM cells, `58` resolved axis rows)
- **Queued `RESERVED` `standalone` Work Orders:** `WO90040` -> `WO90041` -> `WO90042` -> `WO90043`

---

## Why the Finite-Space Strategy Works Here

The EL19A calibration region is **bounded and small**, and we have an **exact structural twin** inside `EVIDENCE/mr18bin.zip`:

| Comparison ROM | MCU / FID | Code Diffs (`>= 0x20000`) | Calibration Diffs | Structural Role |
|---|---|---:|---:|---|
| `23710-EL13A-08-C11-MR18DE-CVT.bin` | `SH705822N` / `8CMCKRN5` | **0 bytes** | **3,708 bytes across 98 regions** (`0x08200..0x12E37`) | Exact twin (`1,183` functions, `377` lookup calls, `18` snapshot block copies) |
| `23710-8W83B-08-C11-MR18DE-AT.bin` | `SH705822N` | Minor | `300 / 313` tables differ | Automatic transmission variant (`1,178` functions, `376` lookup calls) |
| `23710-EE310-07-C11-MR18DE-MT.bin` | `SH705822N` | Variant | Large | Manual transmission variant (`1,007` functions, `325` lookup calls) |

Even before any further disassembly, partitioning the `291` helper-backed surfaces eliminates clutter:
- **`108` are constant (`distinct_bytes <= 2` or flat)** -> quarantined in `[System & Non-Tunable // Constant Surfaces]`.
- Only **`183` helper-backed tables** are non-constant in `VERSA f501.bin`, and only **`37` tables + `2` QDSPT scalars (`39` total)** actually differ from `EL13A`!
- Furthermore, **every M4R TriCore cross-arch lead (`37` tables)** stays strictly quarantined until independently verified in SH7058 code; `EL19A_SH7058_tunable_v2.xml` preserves zero M4R symbol/unit leakage.

---

## Core Methodology Rules (Mandatory for Secondary Workers)

1. **Sink-First Over Source-Forward Tracing:**
   Instead of tracing every cold ADC pin forward into dozens of intermediate flags, start at proven physical sinks (`OBD 0x0C / 0x0E / 0x05 / 0x0F / 0x11 / 0x43 / 0x44 / 0x45 / 0x49`, `Consult 0x121A`, igniter dwell/spark timer, injector PW output, ETC motor duty) and trace *backward* through callers and `sub_20DCE` snapshot aliases (`EL19A_SNAPSHOT_AND_QUERY_DOMAIN_MAP_V1`).
2. **Respect SH7058 Matrix Orientation:**
   For `sub_231F8`, `sub_23254`, `sub_232D0`: **`R5 / axis1` = `Y` (row index * `nx`)** and **`R6 / axis2` = `X` (column index * `+1`)**. Always validate edits with `xml-audit --reader-source CALIBRATIONS/EL19A_M4R_master_tree_reader_source.json` and require `swapped = 0`.
3. **Protect Baseline Files & Control Discipline:**
   Never overwrite `EL19A_release1_conservative_v10.xml`, `EL19A_best_guess_provisional_full_definition.xml`, `EL19A_M4R_master_tree_v1.xml`, `CONTROL/active_work_orders.md`, or `CONTROL/WO_LIVE_INDEX.md`. Work inside `CALIBRATIONS/EL19A_SH7058_tunable_v*.xml` and `EVIDENCE/` reports for `WO90040..WO90043`.
4. **Never Promote Unproven Donor/M4R Hypotheses:**
   `M4R` leads and `SH7058-CONSENSUS` labels are triage aids, not single-target proof. Promotion to `[SH7058-TARGET]` requires exact instruction-level caller, query domain, and output-sink proof on `VERSA f501.bin`.

---

## 15-Hour Parallel / Phased Execution Schedule

| Hours | Work Order | Subsystem Focus | Key Concrete Targets | Primary Outputs |
|---:|---|---|---|---|
| **0.0 – 3.5h** | **WO90040** (`P0`) | Ignition Timing & Knock Window | `0x0841D` (`OBD 0x0E`), `FFFF85CB`, `0x09B2E`, `0x09C2E`, `0x09DAE` (bit7 knock flag), `0x0B012/0B112/0B212` (`EL13A` diffs 204–254), `0x0A0E2/0A272`, `0x0A452`, `0x0AFF2` | `EVIDENCE/EL19A_IGNITION_SINK_FIRST_TRACE_V1.md/.json` |
| **3.5 – 7.5h** | **WO90041** (`P0`) | Fuel Delivery, Target AFR & Injectors | `OBD 0x44` (`0xB9B18` `U16[FFFF33DE]`), `0x0A552` (`16x16`), `0x0C0D6` (`16x16 u16`, `diff13=150`), `0x10206/10CC2`, `0x10286`, `0x10BC8`, `0x12A4E/12D18`, `0x0AC62..0AD22`, `0x0ED64`, `K-mult` & injector latency | `EVIDENCE/EL19A_FUEL_SINK_FIRST_TRACE_V1.md/.json` |
| **7.5 – 11.0h** | **WO90042** (`P1`, CLOSED) | ETC, Torque Model, Dashpot & MT/AT Diff | Snapshot RPM axes for `0x0B756/0x0B956`; mirror pairs `0x0C756/0x119C4`, `0x0C956/0x11BC4`, `0x0CD56/0x11FC4`, `0x0D456/0x121C4`, `0x0D656/0x123C4`; weighted blends; `0x0D8D6/0x0DAB6` held | `EVIDENCE/EL19A_ETC_TORQUE_TRACE_V1.md/.json`, `CALIBRATIONS/EL19A_SH7058_tunable_v5.xml` |
| **11.0 – 15.0h** | **WO90043** (`P1`, RESERVED) | Remaining Surface Closure & Tunable V7 | All remaining `EL13A` diff regions, VTC, Rev/Speed limiters, MAF/ECT/IAT curves, and triage of remaining raw + M4R quarantined leads; integrate from v6 only | `EVIDENCE/EL19A_REMAINING_ACTIVE_SURFACES_V1.md/.json`, `CALIBRATIONS/EL19A_SH7058_tunable_v7.xml` + manifest |

---

## Tooling Commands Ready to Use Immediately

```bash
# 1. Regenerate / inspect SH7058 semantic context across VERSA or mr18bin.zip members
python3 tools/sh705x_semantic_context.py --rom "VERSA f501.bin" --out /tmp/el19a_sem_ctx.json

# 2. Audit any updated tunable XML with target reader orientation and bounds checks
python3 tools/nissan_sh705x_workbench.py xml-audit \
  --xml CALIBRATIONS/EL19A_SH7058_tunable_v2.xml \
  --rom "VERSA f501.bin" \
  --reader-source CALIBRATIONS/EL19A_M4R_master_tree_reader_source.json

# 3. Validate work-order registry integrity before committing updates
python3 tools/wo_registry.py validate --forbid-register-edit --changed-files CONTROL/WO90040.md
```
