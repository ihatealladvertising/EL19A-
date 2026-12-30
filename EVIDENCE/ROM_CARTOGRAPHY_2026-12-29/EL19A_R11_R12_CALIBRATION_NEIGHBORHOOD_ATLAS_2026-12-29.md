# EL19A R11–R12 Calibration Neighborhood Atlas

R11 and R12 are the central physical calibration district. They are not one homogeneous bank: R11 contains identity, checksum, configuration, and scalar/control objects, while R12 contains the dense calibration payload and several operational lookup families.

## R11 — configuration and scalar preface

Physical span: `0x008200–0x009B00`.

| Neighborhood | Address focus | Character | Status |
|---|---:|---|---|
| R11-N01 checksum/header | `0x008200–0x008204` | Cal16/header words; checksum control | verified structural |
| R11-N02 identity/configuration | `0x008204–0x008300` | FID, database identity, configuration bytes | verified object class |
| R11-N03 scalar/control pool | `0x008300–0x009000` | mixed UBYTE/UWORD scalar controls, thresholds, rates, limits | needs operand-level census |
| R11-N04 lookup preface | `0x009000–0x009B00` | small curves, axes, correction constants, and transition objects feeding R12 readers | mixed; object-by-object classification required |

R11 should not be exported as a single “scalar table.” Its objects have different widths, consumers, and roles. The checksum/header and identity areas are infrastructure; only the scalar/control objects with proven query and consumer contracts are calibration candidates.

## R12 — main calibration and operational lookup bank

Physical span: `0x009B00–0x01135A`.

| Neighborhood | Address focus | Character | Status |
|---|---:|---|---|
| R12-N01 ignition family | `0x009B2E`, `0x009C2E`, `0x009DAE` | three 16×16 UBYTE surfaces sharing axes at `0x0E4AC/0x0E4BC` | query contract established |
| R12-N02 explicit-axis calibration blocks | distributed through R12 | 1D/2D/3D objects with embedded or adjacent axes | requires object census |
| R12-N03 direct-index surfaces | `0x00B422`, `0x00B4A2`, `0x00B522`, `0x00B5A2` | four 8×8 signed-word surfaces sharing X axis `0x0FD9C`; Y axis supplied by caller | geometry/access high; physical semantics open |
| R12-N04 ETC/torque/throttle families | distributed through R12 | QH0/TVO/APS/TPS/ETC and torque-related maps and scalars | family-level mapping established; local query contracts vary |
| R12-N05 fuel/load/correction families | distributed through R12 | fuel normalization, enrichment, latency, airflow/load and correction surfaces | high calibration payoff; separate by consumer path |
| R12-N06 idle/cooling/speed families | distributed through R12 | idle, coolant, speed, start-up and operating-mode curves | mixed calibration and state-control roles |
| R12-N07 operational/diagnostic lookup islands | distributed through R12 | tables used by runtime or reporting paths rather than direct tuning | retain separately from calibration candidates |
| R12-N08 residual/literal pools | distributed through R12 | constants, pointer literals, small arrays, and unresolved islands | explicit residual register required |

## Important R12 object contracts

### Ignition family

The three surfaces at `0x09B2E`, `0x09C2E`, and `0x09DAE` are 16×16 UBYTE objects using shared axes at `0x0E4AC` and `0x0E4BC`. Their low seven bits feed interpolation; bit 7 is carried separately. The map family is selected/blended by state and coolant conditions. They are calibration-facing, but final spark-unit conversion remains an endpoint question.

### Direct-index family

The four surfaces at `0x0B422`, `0x0B4A2`, `0x0B522`, and `0x0B5A2` share an 8×8 reader. The column axis at `0x0FD9C` contains raw UWORD values `80,112,144,176,208,240,272,800`. The row/Y vector is caller-supplied and remains unresolved. Cells are read as signed words downstream. These objects should remain provisional until the caller-supplied Y axis and physical domain are closed.

## R11/R12 solving criteria

The district will be considered solved when every non-fill object is assigned one of: verified calibration, operational lookup, diagnostic data, identity/configuration, literal/pointer support, or residual; every map has a query/axis contract or an explicit unresolved-axis record; and each calibration candidate has at least one proven consumer path.

## Next granular exercise

Build the R12 object census in address order, starting with all objects that have explicit geometry or reader evidence, then classify the gaps between them. The direct-index family and ignition family should be used as templates for recording axes, storage type, query transforms, consumer routines, and calibration confidence.
