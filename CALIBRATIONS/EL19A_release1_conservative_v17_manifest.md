# EL19A Release 1 Conservative v17 — additive raw/provisional increment

**Status:** PUBLISHED — additive successor to v16.
**Target:** Nissan EL19A / MR18DE MT / SH7058 / FID 8CMCKRN5.
**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.

## Published XML identity

| Artifact | Git blob SHA-1 | Bytes |
|---|---|---:|
| CALIBRATIONS/EL19A_release1_conservative_v16.xml | 4af3438b98de20148c5d3df326a815ab98d593ab | 193166 |
| CALIBRATIONS/EL19A_release1_conservative_v17.xml | 1eecfda42c828032e6635e78249cc685025b1755 | 248628 |

v16 remains byte-identical (blob 4af3438b98de20148c5d3df326a815ab98d593ab).

## Preserved inventory

- 273 preserved v16 objects + 102 added raw/provisional = 375 unique calibration objects.
- 70 2D_IMPL + 32 2D_AXIS added objects.
- 76 constant + 26 non-constant payloads retained as raw/provisional.
- Holds 0x0D8D6 and 0x0DAB6 excluded.
- 86 v16 XML-only objects preserved.

## Validation

- XML well-formed (stdlib parse).
- 375 top-level tables, 789 total table elements, 375 unique storage addresses.
- v16 objects byte-identical.
- Holds absent.
- Validation JSON: EVIDENCE/EL19A_RELEASE_COVERAGE/EL19A_v17_delta_validation.json.
