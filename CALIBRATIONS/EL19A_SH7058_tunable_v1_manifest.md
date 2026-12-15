# EL19A SH7058 Tunable Definition V1 Manifest

- **Target ROM:** `VERSA f501.bin` (`8CMCKRN5`, `SH705822N`, `1,048,576` B, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)
- **XML Output:** `CALIBRATIONS/EL19A_SH7058_tunable_v1.xml` (SHA-256 `90df5527a9ab32a90b882f6f123b908b76808f203a4ce64f4294307761c4689a`)
- **Coverage Register:** `CALIBRATIONS/EL19A_SH7058_tunable_coverage_v1.tsv` (`313` entries)
- **xml-audit Validation:** `valid=True`, `errors=0`, `warnings=138`, `tables=313`, `axes=336`

## Finite-Space Summary
- **Total Emitted Definitions:** `313` (`291` helper-backed 2D/3D surfaces + `22` verified/consensus 1D scalars)
- **Constant / Flat Surfaces Quarantined (`[System & Non-Tunable // Constant Surfaces]`):** `108`
- **Actively Tuned Differences vs Sister `EL13A` (`8CMCKRN5`, zero code diffs):** `39` tables/scalars
- **M4R Shape-Only Cross-Arch Leads Quarantined (Raw Scaling Preserved):** `37`

## Provenance Tiers
- `const_surface`: 107
- `el13a_active_diff_raw`: 8
- `m4r_quarantined_raw`: 37
- `raw_structural`: 85
- `sh7058_consensus`: 61
- `target_verified`: 8
- `target_verified_axis_fixed`: 7

## Key Fixes Over Prior Provisional Definitions
- Fixed swapped X/Y axis assignments on `0x09B2E`, `0x09C2E`, `0x09DAE` (`X Axis = 0x0E4AC` Load % via `sub_233CC`, `Y Axis = 0x0E4BC` RPM x50 via `sub_2344C`) per `sub_23254` & `EL19A_SNAPSHOT_AND_QUERY_DOMAIN_MAP_V1`.
- Fixed `0x0A0E2` & `0x0A272` physical axes (`X Axis = 0x0E002` Load %, `Y Axis = 0x0E006` Coarse RPM x50 `[800, 1600, 3200, 6000]`).
- Reclassified `0x0841D` (`112`) from mislabeled `Actuator Command Base` to `OBD 0x0E Ignition Timing Baseline Constant (112 - FFFF85CB)` based on `0xB90F8` CAN/OBD disassembly.
- Separated all `108` constant/flat helper-backed surfaces out of active tuning categories into `[System & Non-Tunable // Constant Surfaces]`.
- Quarantined all M4R TriCore cross-arch shape/Pearson matches so zero M4R symbol names or scalings leak into tunable tables.
- Added missing RomRaider-required child axes on `0x0AB62` (`Y=0x0F54E`, `X=0x0F552`), `0x0ADF2` (`Static X/Y 0..7`), and `0x0F6D2` (`Y=0x1128A`), and disambiguated duplicate X/Y axis names on `0x0A412`, `0x0A8A2`, `0x0AFF2`, and `0x0D8D6`.

## Categories
- `[System & Non-Tunable // Constant Surfaces]`: 108
- `Unresolved Dynamic Surfaces (SH7058 Raw)`: 86
- `M4R Cross-Arch Quarantined Leads (Raw Only)`: 37
- `Electronic Throttle Control//Main`: 11
- `Active Tuned Surfaces // EL13A Sister-ROM Diffs`: 8
- `Electronic Throttle Control//Dashpot`: 5
- `Idle Speed Control//PID Control//Main`: 5
- `Unassigned//Scalars`: 5
- `Fuel Delivery//Fuel Cut//Main`: 4
- `Fuel Delivery//Transient Correction`: 4
- `Airflow//Corrections`: 3
- `Electronic Throttle Control//Corrections`: 3
- `Electronic Throttle Control//Throttle Control Decel`: 3
- `Engine Control//Corrections`: 3
- `Ignition Timing // Knock Control`: 3
- `Ignition Timing // Main`: 3
- `Airflow//Pressure Compensation`: 2
- `Electronic Throttle Control // Main`: 2
- `Electronic Throttle Control//Limiters//Degree Based`: 2
- `Engine Control//Coolant Temperature//Curves`: 2
- `Engine Temperature//Corrections`: 2
- `Airflow//Main`: 1
- `Diagnostics//Monitor Thresholds`: 1
- `Engine Control//Curves`: 1
- `Engine Control//Maps`: 1
- `Engine Start Performance//After Start`: 1
- `Engine Start Performance//Cranking Control//Main`: 1
- `Engine Temperature//Warm-Up`: 1
- `Fuel Delivery // Main`: 1
- `Idle Speed Control//Corrections`: 1
- `Idle Speed Control//Limiters//General Limiters`: 1
- `Ignition Timing//Main`: 1
- `Sensors//Temperature`: 1
