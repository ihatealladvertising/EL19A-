# WO90311 — Correct V22 baseline pin and re-run affected reconciliations

## Phase A — Locate and pin the actual release (PARTIALLY COMPLETE / BLOCKED)

### Search Results
- **Target ROM**: `C:\EL19A-\versa_f501.bin` ✅ FOUND
  - SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` ✅ MATCHES required
  - MD5: `46991697c502052752a2cabcb84c9e27` ✅ MATCHES Release 1 manifest
  - Size: 1,048,576 bytes

- **V22 XML**: `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` ❌ **NOT FOUND** in workspace
  - Searched: repository root, `CALIBRATIONS/`, `out/`, `EVIDENCE/`, all subdirectories
  - No file matching this exact name exists

- **V22 Manifest**: No manifest file referencing `EL19A_SH7058_tunable_v22.xml` found
  - Only manifest present: `CALIBRATIONS/EL19A_release1_conservative_manifest.md` (describes Release 1 successor, not V22)

- **V22 Reader Source**: No reader-source files found for V22 release

### Available XML Files (NOT V22)
| File | Path | Tables | Notes |
|------|------|--------|-------|
| `EL19A_release1_conservative.xml` | `CALIBRATIONS/` | 254 | Release 1 successor per manifest; NOT V22 |
| `EL19A_best_guess_provisional_full_definition.xml` | `CALIBRATIONS/` | 549 | Selected baseline for Release 1 build |
| `EL19A_WO65325_provisional_tiered_v1.xml` | `CALIBRATIONS/` | ? | Provisional tiered v1 |

### Blocked Status
**Phases B, C, D, E are BLOCKED_MISSING_INPUT** — they require the actual V22 XML (`EL19A_SH7058_tunable_v22.xml`) and its companion manifest/reader-source files, which are not present in the available workspace.

Per WO90311 stop rules:
- Rule 1: Do not substitute Release 1, V7, a newly generated preview, a master tree, or any other XML for the actual V22 release.
- Rule 3: Do not claim that a missing file is present. The actual V22 XML is missing.
- Rule 4: Do not change, regenerate, normalize, or overwrite the released V22 XML or its manifest.

### Phase A Commands Run
```bash
# ROM verification
python -c "import hashlib; rom=open(r'C:\EL19A-\versa_f501.bin','rb').read(); print(hashlib.sha256(rom).hexdigest())"
# Exit: 0 ✅
# SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a ✅ MATCHES

# Search for V22 XML
find /c/EL19A- -name "EL19A_SH7058_tunable_v22.xml" 2>/dev/null
# Exit: 0 (no output) ❌ NOT FOUND

# List CALIBRATIONS XML
ls C:\EL19A-\CALIBRATIONS\*.xml
# Exit: 0 ✅ (3 files, none named V22)
```

### Missing Inputs Summary
| Required Input | Expected Path | Status |
|----------------|---------------|--------|
| V22 XML | `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` | **MISSING** |
| V22 Manifest | `CALIBRATIONS/EL19A_SH7058_tunable_v22_manifest.md` (or similar) | **MISSING** |
| V22 Reader Source | `CALIBRATIONS/` or `EVIDENCE/` | **MISSING** |
| Target ROM | `versa_f501.bin` (or `EVIDENCE/VERSA f501.bin`) | ✅ PRESENT, HASH VERIFIED |

### Next Steps Required
The actual V22 release artifacts must be located in the project's release storage (outside this workspace) and made available. Until then:
- Phase A ROM verification: ✅ COMPLETE
- Phase A V22 XML parsing: ❌ BLOCKED_MISSING_INPUT
- Phases B–E: ❌ BLOCKED_MISSING_INPUT

No corrections to WO90296–WO90299 can be performed without the actual V22 baseline.

(End of report)