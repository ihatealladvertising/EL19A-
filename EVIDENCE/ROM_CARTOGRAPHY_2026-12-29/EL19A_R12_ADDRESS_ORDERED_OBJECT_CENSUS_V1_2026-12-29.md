# EL19A R12 Address-Ordered Object Census v1

R12 spans `0x009B00–0x01135A`. This first census records the concrete object families currently supported by target reader evidence and the major unresolved intervals. It is a physical object census, not a final calibration export.

## Confirmed and high-value anchors

| Address/object | Geometry or role | Evidence status | Physical disposition |
|---|---|---|---|
| `0x09B2E` | 16×16 UBYTE ignition surface | shared query/reader contract | calibration-facing |
| `0x09C2E` | 16×16 UBYTE ignition surface | shared query/reader contract | calibration-facing |
| `0x09DAE` | 16×16 UBYTE ignition surface | shared query/reader contract | calibration-facing |
| `0x0E4AC` | 16-point UBYTE axis | shared by ignition family | explicit axis |
| `0x0E4BC` | 16-point UBYTE axis | shared by ignition family | explicit axis |
| `0x0B422` | 8×8 signed-word direct-index surface | common reader; Y caller-supplied | provisional calibration candidate |
| `0x0B4A2` | 8×8 signed-word direct-index surface | common reader; Y caller-supplied | provisional calibration candidate |
| `0x0B522` | 8×8 signed-word direct-index surface | common reader; Y caller-supplied | provisional calibration candidate |
| `0x0B5A2` | 8×8 signed-word direct-index surface | common reader; Y caller-supplied | provisional calibration candidate |
| `0x0FD9C` | 8-point UWORD X axis | direct-index reader verified | explicit raw axis; units unresolved |
| `0x0EA90` | high-ECT enrichment curve | Z10 consumer path | calibration-facing candidate |
| `0x09B1E` | 4×4 load/RPM weighting map | Z10 query path | calibration-facing candidate |
| `0x09272` | slew/step control | Z10 enrichment path | scalar control |
| `0x0950A` | cap/limit control | Z10 enrichment path | scalar control |
| `0x092F2` | Q14 unity/fallback constant | Z10 equivalence-ratio path | operational constant, not enrichment curve |

## Address-order neighborhoods

### R12-A — ignition entry block: `0x009B00–0x009EFF`

Contains the three ignition surfaces beginning at `0x09B2E`, `0x09C2E`, and `0x09DAE`, plus the local transition space between them. The three maps share the explicit axes at `0x0E4AC` and `0x0E4BC`, so they are one map family physically separated by a short address interval.

### R12-B — early correction/control objects: `0x009EFF–0x00B000`

Contains small correction surfaces and scalar/control operands used by ignition, fuel, airflow, and operating-mode paths. Objects in this interval must be separated by reader contract; proximity does not establish one family.

### R12-C — direct-index surface quartet: `0x00B422–0x00B5A2`

Four 8×8 signed-word matrices are read by one common block using row-major offsets `R13*16 + R4*2`. The X/column axis is `0x0FD9C`; the Y/row vector is supplied by the caller and remains unresolved. This quartet is a coherent physical object family even though its engineering domain is not yet proven.

### R12-D — operational lookup and correction islands: `0x00B5A2–0x00E000`

Contains additional curves, weighted correction surfaces, axes, constants, and lookup islands. The `0x0D456` weighted correction surface is a known candidate from the evidence set, but individual physical labels and units remain consumer-dependent.

### R12-E — axis/lookup district: `0x00E000–0x00F000`

Contains explicit axis vectors and lookup support, including the ignition axes at `0x0E4AC/0x0E4BC`, plus other runtime query objects. This district must be treated as mixed axis/data support rather than one calibration table.

### R12-F — direct-index support and residual district: `0x00F000–0x01135A`

Contains the direct-index axis at `0x0FD9C`, additional scalar/lookup objects, and unresolved residual intervals leading to the R12/R13 boundary. These bytes require an address-ordered gap census before export decisions.

## Disposition rules

1. A map becomes calibration-facing only when geometry, query, storage, and consumer are all supported.
2. An axis is recorded separately from the map payload and is not assigned engineering units from address proximity.
3. Operational lookup and diagnostic support objects remain separate from tuneable calibration.
4. The four direct-index surfaces remain provisional until the caller-supplied Y axis is identified.
5. R12 residual gaps remain explicit; they are not silently absorbed into neighboring objects.

## Next census pass

The next pass should enumerate every candidate object between the confirmed anchors, attach byte lengths and payload hashes, and use reader references to split the mixed correction/lookup districts. The first priority is the interval around the direct-index quartet and the `0x0E000–0x0F000` axis district.
