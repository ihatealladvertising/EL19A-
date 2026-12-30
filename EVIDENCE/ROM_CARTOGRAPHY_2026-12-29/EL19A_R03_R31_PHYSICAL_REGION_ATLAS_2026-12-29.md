# EL19A Physical Region Atlas — R03 through R31

This pass continues the physical 31-region atlas after the R01/R02 startup work. Regions are byte neighborhoods; Z01–Z22 are functional overlays and are only used as a secondary subdivision where appropriate.

## Startup and infrastructure

| Region | Exact span | Physical neighborhood character | Granular interpretation |
|---|---|---|---|
| R03 | `0x005C94–0x005FE0` | erased `0xFF` gap | no active code/data object demonstrated |
| R04 | `0x005FE0–0x006000` | 32-byte active island | preserve as an isolated data island; no proximity-based ownership |
| R05 | `0x006000–0x006EFE` | erased `0xFF` gap | no active payload |
| R06 | `0x006EFE–0x006F2E` | secondary identity/metadata record | includes a second `8CMCKRN5` FID at `0x006F09`; metadata, not calibration |
| R07 | `0x006F2E–0x008000` | erased `0xFF` gap | no active payload |
| R08 | `0x008000–0x008080` | short erased block | no function assigned |
| R09 | `0x008080–0x008100` | repeated `0xEE` island | pattern certain; reservation/manufacturing meaning open |
| R10 | `0x008100–0x008200` | erased pre-calibration block | immediately precedes checksum/header area |

R03, R05, R07, R08, and R10 are solved as fill neighborhoods. R04 and R09 remain intentional active islands whose semantics should not be invented from pattern alone. R06 is a compact identity object.

## Configuration and calibration

| Region | Exact span | Physical neighborhood character | Granular interpretation |
|---|---|---|---|
| R11 | `0x008200–0x009B00` | calibration preface and scalar/control pool | checksum at `0x08200–0x08201`, identity/configuration fields, mixed scalar thresholds and small controls |
| R12 | `0x009B00–0x01135A` | main calibration and operational lookup bank | dense 1D/2D/3D maps, axes, fuel, ignition, airflow, ETC, torque, idle, cooling, speed, and correction families |
| R13 | `0x01135A–0x0119C4` | pointer-referenced DTC descriptor payload pool | 198 descriptor targets from the R17 pointer table; diagnostic data, not tuneable calibration by default |
| R14 | `0x0119C4–0x012E38` | secondary/mirror calibration bank | paired Main/Mirror/Trustful payloads, including ETC, pedal, torque, QH0/TVO families; mirror status must be proven per object |

R12 is the primary calibration neighborhood, but it is not homogeneous: calibration payloads, operational lookup data, and unresolved diagnostic tables coexist. R13/R14 must remain separate because pointer-referenced DTC payloads and mirror-related calibration objects have different consumers.

## Diagnostic and service district

| Region | Exact span | Physical neighborhood character | Granular interpretation |
|---|---|---|---|
| R15 | `0x012E38–0x012E44` | DTC array prefix fragment | preserve the disputed 12-byte boundary fragment |
| R16 | `0x012E44–0x013780` | DTC code/status record array | 197 × 12-byte records; structured diagnostic state |
| R17 | `0x013780–0x013A98` | DTC descriptor pointer index | 198-entry pointer table into R13 |
| R18 | `0x013A98–0x013E94` | ECU identity and pointer directory | FID, DATABASE, SH705822N metadata, RAM/ROM references, embedded phase-selector bytes |
| R19 | `0x013E94–0x0144B0` | Consult Mode 22 CID descriptor directory | four-byte rows, 259 mapped CID rows over 391 slots, with gaps |
| R20 | `0x0144B0–0x0150A0` | CID-like records, copied buffers, service curves | mixed diagnostic records and operational lookup curves; L22 crosses into R21 |
| R21 | `0x0150A0–0x0154E0` | runtime extrema pointer lists and residual data | 16-entry UBYTE-min, 16-entry UWORD-max, and 9-entry UWORD-min pointer lists |
| R22 | `0x0154E0–0x016678` | mixed lookup islands and protocol fragments | CAN receive pointer, OBD dispatch neighborhood, and unresolved structured islands |

The diagnostic district is a chain of distinct physical object types, not one “DTC region.” R15/R16/R17 form a record/pointer system; R19–R22 form service and protocol descriptors with mixed schemas.

## Reporting and initialization

| Region | Exact span | Physical neighborhood character | Granular interpretation |
|---|---|---|---|
| R23 | `0x016678–0x016CD0` | Mode 06 descriptor/index family | includes 43 rows at `0x016750–0x016CAF`, 0x20-byte stride, plus adjacent runtime/index data |
| R24 | `0x016CD0–0x017118` | static initialization/copy-source district | `dword_16CD0` feeds RAM `FFFFB61C`; neighboring descriptors remain mixed |

R23 is now a concrete descriptor neighborhood with a target-backed row schema. R24 is an initialization source district and should not be merged with Mode 06 simply because of adjacency.

## Runtime/application

| Region | Exact span | Physical neighborhood character | Granular interpretation |
|---|---|---|---|
| R25 | `0x017118–0x020000` | erased gap | no active payload despite checksum coverage |
| R26 | `0x020000–0x0203A4` | alternate VBR vector table | vector entries point into runtime application and interrupt handlers |
| R27 | `0x0203A4–0x020404` | repeated default-handler vector slots | 24 entries target `0x021A9C`; strong vector-slot pattern |
| R28 | `0x020404–0x021A9C` | early interrupt/exception service district | transition from alternate vectors into primary runtime dispatcher |
| R29 | `0x021A9C–0x0C2CC8` | main runtime/application envelope | contains Z01–Z22, with code and embedded data interwoven |

### R29 functional overlay

R29 is not one neighborhood. Its granular subdivisions are the established functional zones:

`Z01 0x020404–0x021A9C`, `Z02 0x021A9C–0x025D36`, `Z03 0x025D36–0x02A000`, `Z04 0x02A000–0x031DAA`, `Z05 0x031DAA–0x036A26`, `Z06 0x036A26–0x03B2B0`, `Z07 0x03B2B0–0x040000`, `Z08 0x040000–0x04A784`, `Z09 0x04A784–0x04B498`, `Z10 0x04B498–0x052B6E`, `Z11 0x052B6E–0x05D2AC`, `Z12 0x05D2AC–0x05FA70`, `Z13 0x05FA70–0x0644B2`, `Z14 0x0644B2–0x070000`, `Z15 0x070000–0x080000`, `Z16 0x080000–0x090000`, `Z17 0x090000–0x0AE670`, `Z18 0x0AE670–0x0AFB1A`, `Z19 0x0AFB1A–0x0AFE5A`, `Z20 0x0AFE5A–0x0B437E`, `Z21 0x0B437E–0x0B5818`, `Z22 0x0B5818–0x0C2CC8`.

Each Z zone must now be subdivided further by local neighborhoods: entry/dispatcher code, helper clusters, literal pools, calibration reads, RAM-state writers, and cross-zone edges. Zone boundaries are not object boundaries.

## Upper ROM

| Region | Exact span | Physical neighborhood character | Granular interpretation |
|---|---|---|---|
| R30 | `0x0C2CC8–0x0FFF80` | large erased tail | entire interval is `0xFF`; no active code/calibration payload established |
| R31 | `0x0FFF80–0x100000` | trailer candidate | 128-byte trailer with only five non-FF bytes; checksum/programming role unresolved |

## Physical atlas conclusions

1. R03–R10 are mostly sparse infrastructure neighborhoods with only R04, R06, and R09 active.
2. R11–R14 contain the main calibration and pointer-referenced diagnostic payloads, but must be split by consumer type.
3. R15–R24 form a structured diagnostic/service/reporting district with multiple record families.
4. R25–R29 form the runtime transition and application envelope; R29 requires the Z01–Z22 overlay plus finer local neighborhoods.
5. R30/R31 are upper-ROM tail/trailer neighborhoods, not missing application code by default.

## Next regional priority

The next high-payoff physical drill-down is R11/R12: enumerate every calibration object, axis, literal pool, and operational lookup island while preserving the R13–R14 diagnostic/mirror boundary. After that, return to R29 and solve each Z neighborhood locally.
