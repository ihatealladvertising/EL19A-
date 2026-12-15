# V4Y713 → M4R → EL19A 74-address shortlist — bounded closeout V2

**Date:** 2026-12-15  
**Disposition:** BOUNDED COMPLETE — DONOR-ONLY / NO EL19A SEMANTIC PROMOTION  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Target LST:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**V22 inventory:** `EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv`, Git blob SHA `b70a7e25e2a01f890288080f50299e8727597adb`  
**Donor parser:** V4Y713 ingestion run `49637286678` (#35), success.

## 1. Final source and parser gate

The five-source manifest was read back and contains exactly five logical A2L sources:

- M4R-746 and M4R-712: correlated cross-architecture M4R family; both `sh705x_compatible=false`.
- Juke-RFCC and V6-RFCC: separate SH7058RFCC sources.
- V4Y713-FCC: separate SH7058FCC source, version `7V4Y9VE9`.
- The uploaded duplicate V6 A2L is recorded as an alias, not a sixth source.
- S19/HEX/PT4/PT53 remain associated with V6 version `7V4YHZEB2`, not V4Y713.

The V4Y713 source-local manifest confirms 8 raw RECORD_LAYOUT declarations, 8 unique indexed names, and an empty `record_layout_raw_names_not_indexed` list. `REC_AXIS_UWORD` is indexed with `axis_x_datatype=UWORD`. Run #35 passed the parser regression, ingestion, source-identity, donor-boundary, output-hash and publication stages.

The five-source comparative layer is complete. Existing Juke, V6 and M4R exports were reused; M4R variants remain correlated. The engine-family overlay remains context only and does not establish ECU interchangeability, firmware identity or calibration equivalence.

## 2. What the 74-address bridge actually contains

The generated bridge has 478 rows, six V4Y713 symbols and 74 unique EL19A addresses. All 478 rows have `is_target_proof=False`.

The six V4Y713 names collapse into two disjoint address sets, not six independent target families:

- `mMGRTQLIM`, `mTBFILFAP`, `mTDGEAR` all map to the same 38 addresses. Their competing M4R descriptions are gearbox torque limitation, alternator-power filter factor, and running-vehicle index by gear.
- `mTPAGBD`, `mTPAGBDR`, `mTPFOBISS` all map to the same 36 addresses. Their competing descriptions are coolant-dependent idle setpoint, drag-reduction idle setpoint, and A/C critical-speed avoidance.

M4R-746/-712 are correlated variants, not independent confirmations. Description similarity and transitive address overlap therefore prioritize target inspection only; they do not choose a semantic assignment.

## 3. Actual V22 membership — no new root objects

The 74 bridge addresses were joined against the actual byte-pinned V22 root/axis inventory from WO90311 V2, not Release 1 or an older preview:

- **73 of 74** bridge addresses already exist as V22 root objects.
- `0x0FEC0` is one of those roots and is also an axis for root `0x0CD56`; do not double-count it as a second calibration object.
- `0x0DAB6` is the sole address without a V22 root entry. It remains a structural hold because its extent overlaps `0x0D8D6`; the target LST also has no direct literal code reference for it.
- Therefore the bridge adds **zero new V22 root objects** and provides no basis for XML expansion.

The 73 existing V22 roots retain their current dispositions:

| Existing V22 category | Count |
|---|---:|
| System / non-tunable constant surfaces | 19 |
| Unresolved SH7058 raw surfaces | 27 |
| M4R cross-architecture quarantined leads (raw only) | 16 |
| EL13A sister-ROM differences | 4 |
| Unitless coefficients | 2 |
| Load / OBD scaling | 1 |
| Airflow correction | 1 |
| Engine operating correction | 1 |
| Coolant warm-up correction | 1 |
| **Total existing roots** | **73** |

These are existing V22 classifications, not new conclusions from donor similarity. In particular, the 16 M4R rows remain quarantined raw leads; the 19 constants remain non-tunable constant surfaces; the 27 unresolved raw rows remain unresolved.

## 4. Target reader/query evidence and residual uncertainty

The target-side census against the pinned LST is:

| Measure | Count |
|---|---:|
| Bridge addresses with direct code pointer references | 68 |
| Bridge addresses with payload and reader/query metadata | 43 |
| Of those 43, explicit ROM axis pointers | 29 |
| Of those 43, fixed query-index domains | 14 |
| Geometry-only addresses | 31 |
| Geometry-only with direct code references | 25 |
| Geometry-only with no direct literal LST reference | 5 |
| Data-only literal | 1 (`0x0FF70`) |

The direct references resolve to 95 nearby helper callsites across the SH7058 lookup families. This establishes reader structure and bounds, not physical units or donor function. The 25 geometry-only code-referenced addresses remain represented in V22 but lack a complete target payload/axis record in this transitive bridge. The five no-reference addresses and one data-only literal remain unpromoted; absence of a direct literal is not proof of non-use.

## 5. Bounded downstream discriminator — `FFFF10CC` does not establish an actuator endpoint

The existing target traces distinguish the strongest apparent idle-domain candidates:

- `mTPAGBD` ↔ `0x100BE`: coolant-domain correspondence. Target query is `U8[FFFF84B8]`, the rescaled AN27 ECT input.
- `mTPFOBISS` ↔ `0x100DE`: RPM-domain correspondence. Target query is `U8[FFFF85A9]`, with a 25-RPM/LSB producer on this path and a 0–6,000 RPM static grid in 400-RPM steps.
- `mTPAGBDR` ↔ `0x100DE` is weakened by the target RPM query versus the donor coolant-temperature axis.

These are domain matches only. The two lookup results are combined/capped into `FFFF109C`, then selected against `FFFF10CA` to form `FFFF10CC`. At target PC `0x068916`, the code reads `FFFF10CC`, `FFFF14C8`, and `FFFF10BC`; it adds the first two, subtracts one quarter of `FFFF10BC`, selects a nonnegative result, caps at `0xFFFF`, and stores the UWORD at `FFFF1630` (store at `0x068940`). The adjacent `FFFF1632` output is a separate converged path involving a table value at `FFFF3ABE+0xE0` and an alternate `sub_22FAC` path.

The pinned LST contains no direct same-base code read of `FFFF1630` or `FFFF1632` after those stores. The bounded scan therefore ends at internal staging outputs. It does not prove idle-speed command, throttle command, fuel quantity, actuator output, or physical units. No further reader/helper rediscovery is warranted without a new dynamic pointer, sink, or capture.

## 6. Final disposition

WO90316 is closed as **BOUNDED COMPLETE — DONOR-ONLY / NO PROMOTION**:

1. Five-source comparative integration: complete.
2. `REC_AXIS_UWORD` source-local parser gap: complete and CI-validated.
3. Engine-family context overlay: complete, with all four relationships kept distinct.
4. V4Y713 transitive 74-address shortlist: reconciled to actual V22 membership and target-side reader evidence; no new root objects, no donor semantics selected, and the one absent address remains a structural hold.
5. `mTPAGBD`/`mTPFOBISS` target-domain leads: retained as donor-only; downstream chain terminates at unproven internal staging, not an actuator sink.

No EL19A XML, titles, scalings, physical units, axes, calibration values, ROM, LST, or source A2Ls were modified. No donor row was promoted to target proof. Reopen only on new target evidence (e.g. a verified terminal consumer, matching V4Y713 calibration image, dynamic trace, or direct writer/sink proof).
