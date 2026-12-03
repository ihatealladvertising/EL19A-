# EL19A Release 1 Conservative v3 — Fixed-grid axes and nested-extent HOLD

**Status:** PUBLISHED — XML, matrix and manifest read back from remote main  
**Target:** EL19A / MR18DE MT / SH7058 / FID `8CMCKRN5`  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Successor lineage and source identities

| Role | Path | Git blob SHA |
|---|---|---|
| Original conservative definition | `CALIBRATIONS/EL19A_release1_conservative.xml` | `d4b7f4568bcabe23aea49e3b0f7676ac6612d275` |
| v2 fixed-grid axis correction | `CALIBRATIONS/EL19A_release1_conservative_v2.xml` | `b8d553f36c14be31656af4bc448f9368865f6640` |
| v3 current successor | `CALIBRATIONS/EL19A_release1_conservative_v3.xml` | `aac26ebea90cec26961d27286c73ebc552f414a4` |
| v3 scope matrix | `CALIBRATIONS/RELEASE1_SCOPE_MATRIX_R2.csv` | `bba09d3d37728bbf7c700735ee736cc818ba0a48` |
| Map axis register | `EVIDENCE/EL19A_AXIS_COMPLETION/map_axis_register_v1.tsv` | `130715f65b523a1d507d0c1c037d1de2b39b637d` |
| Map reader/query register | `EVIDENCE/EL19A_AXIS_COMPLETION/map_reader_query_register_v1.tsv` | `1830cf391e0757a5686b7fe1185c7827dccfed57` |

## v3 changes

### 1. Preserve v2's target-backed fixed raw-query axes

For `0x0A0F2` and `0x0A8A2`, both X and Y static axes now display the target helper's raw fixed query breakpoints:

`0, 32, 64, 96, 128, 160, 192, 224`

The query operands and unresolved physical domains are documented in the v2 manifest. No physical conversion is asserted.

### 2. Remove the structurally conflicting 0x0D8D6 surface from the editable XML

The 16×16 UWORD surface at `0x0D8D6` declares the half-open extent:

`[0x0D8D6, 0x0DAD6)` — 512 bytes.

The target candidate at `0x0DAB6` declares:

`[0x0DAB6, 0x0DAD6)` — 32 bytes.

Those extents overlap for all 32 bytes of the latter object. This is not merely unknown physical semantics: the structural readiness row marks `0x0D8D6` `HOLD_STRUCTURAL_CONFLICT` / `MATERIAL_NESTED_EXTENT_OVERLAP`; the `0x0DAB6` candidate is also held. WO70079 §7.10 explicitly states that its fixed grid does not clear the structural conflict or authorize XML inclusion.

The v3 XML therefore removes `0x0D8D6` as an independently editable calibration object. It does not add `0x0DAB6`; that view remains unresolved/held. The XML contains a comment at the former object's position documenting the reason.

### Scope accounting

| Disposition | Objects |
|---|---:|
| Included — established | 2 |
| Included — provisional | 251 |
| Held — structural conflict | 1 |
| Excluded | 7 |
| **Total reconciled source objects** | **261** |
| **Top-level XML objects** | **253** |

The held object is `0x0D8D6`. The seven previously excluded entries are unchanged. The original conservative XML, v2 XML and earlier 1.0–1.3 files remain preserved.

## Validation

- XML tag nesting/balance: PASS.
- Top-level object count: 253 (from 254 in v2).
- `0x0D8D6` no longer emitted as a `<table>`; its hold rationale is retained as an XML comment.
- `0x0A0F2` and `0x0A8A2` retain all four corrected raw fixed-grid axes from v2.
- R2 matrix row 117 changes disposition from `INCLUDE — PROVISIONAL` to `HOLD`, with the exact 32-byte overlap and WO70079 reference.
- XML and matrix remote readbacks: exact.
- RomRaider GUI import of v3: **NOT YET VERIFIED**. No new GUI import is claimed.

## Next bounded step

Proceed with the remaining exact-address joins between the 254-object lineage and target Findings/reader-query/consumer evidence. Do not rerun ROM-wide scans or create donor-derived physical labels. Every additional update must either improve a specific object or record a specific hold; broad evidence accumulation is not an acceptance result.
