# EL19A Release 1 Conservative v10 — A0E2/A272 unsupported-label and scaling correction

**Status:** PUBLISHED — XML, matrix and delta read back exactly from remote `main`  
**Target:** Nissan EL19A / MR18DE MT / SH7058 / FID `8CMCKRN5`  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Artifact lineage

| Role | Path | Git blob SHA |
|---|---|---|
| v9 baseline | `CALIBRATIONS/EL19A_release1_conservative_v9.xml` | `e3d79bedf8f57e65932f78b9169570d8754fc336` |
| **v10 current successor** | `CALIBRATIONS/EL19A_release1_conservative_v10.xml` | `07316cc44ba0a7b78f60223562663017a37d6ff7` |
| v10 matrix | `CALIBRATIONS/RELEASE1_SCOPE_MATRIX_R9.csv` | `18372adf9267001d8d0050990c180419e0e9a5cb` |
| Object delta | `EVIDENCE/EL19A_DEFINITION_PROVENANCE/a0e2_a272_semantic_demotion_2026-12-03.tsv` | `bde6816c805023dc90dee0809717f732f0280f33` |
| Target finding | `FINDINGS/records/FND-000009.md` | current |

## Corrections

The prior XML labelled `0x0A0E2` and `0x0A272` as accelerator-pedal-to-throttle-target maps and used `Data_Pct_x0p78125` display scaling. FND-000009 explicitly says their physical meaning is unresolved and cautions against promoting accelerator-pedal/throttle semantics from the legacy XML label or the rejected 0x43 screenshot scalar association.

v10 therefore:
- Renames both objects to neutral **[P] 4x4 UBYTE Lookup Surface** titles, preserving distinct addresses and reader identities.
- Removes the unsupported percent conversion and changes data scaling to `Raw_UBYTE`.
- Retains the exact X axis ROM vector at `0x0E002` and Y axis ROM vector at `0x0E006`.
- Labels X as the helper's raw comparison axis and Y as the helper's ×4 comparison axis.
- Keeps the two maps separate: A0E2 uses `sub_22B44`; A272 uses the sole direct `sub_22BC0` caller. Shared axes do not imply identical payloads or functions.

For A272, the target caller loads R5=E006 (Y, ×4 path), R6=E002 (X, raw path), a UWORD query in R7, and a second query from the caller stack. The physical producers and domains remain unknown. A0E2's query producers and function also remain unresolved.

## Validation

- v9/v10 top-level object count: **260**, unchanged.
- Both maps remain 4×4 UBYTE at their original addresses.
- Both retain X=0x0E002 and Y=0x0E006.
- Data scaling changes from `Data_Pct_x0p78125` to `Raw_UBYTE` on both objects.
- All other objects, extents, data addresses, geometries and axis vectors are unchanged.
- XML nesting/balance: PASS.
- R9 matrix retains 268 rows and updates only the two object descriptions/evidence.
- XML, matrix and delta remote readbacks: exact.
- RomRaider GUI import of v10: **NOT YET VERIFIED**.

## Interpretation boundary

The X/Y comparison conventions are now explicit, but physical domains and the meaning of the stored UBYTE cells are not. The v10 labels deliberately avoid the prior unsupported accelerator-pedal/throttle-target interpretation. Raw values remain editable as bytes; do not treat them as percentages until a target-supported conversion is found.

## Next bounded step

Continue with the remaining current XML labels whose promoted target findings explicitly contradict old donor-derived or assumed physical names/scalings. Do not reopen FND-000009's caller, axis or screenshot scalar history absent new target evidence.
