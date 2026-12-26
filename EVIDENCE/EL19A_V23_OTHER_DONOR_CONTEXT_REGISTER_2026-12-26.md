# EL19A V23 Other — A2L / XDF donor-context register (2026-12-26)

## Purpose and source baseline

This is a read-only donor-context register for **every root object currently in the V23 `Other` tree**. It cross-references address-specific A2L, VQ40 XDF and M4R evidence already recorded in the repository. It does not promote tables, change XML/XDF definitions, import donor engineering units, or imply that donor names describe EL19A.

- Target ROM: `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- V23 XML read from `main`: `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`, blob `e3ab80e38c9216dabe651abd636fec5bb5859866`.
- Coverage: **184 root objects** under `Other//`, each represented by one row in the companion TSV.
- Scope: the current V23 A2L refinement, M4R/V6 full crosswalk, VQ40 XDF bridge, VVT / D-N classification, misfire B-family classification, and throttle/fuel-cut/VVT sync documents. This is a scoped evidence register, not a new full donor-database scan.

## Inventory coverage

| Current V23 Other subgroup | Roots |
|---|---:|
| `Diagnostics & Emissions//Eligibility` | 1 |
| `Diagnostics & Internal Monitors//ETC Diagnostic Maps` | 2 |
| `Diagnostics & Internal Monitors//Internal Gates & Control Limits` | 9 |
| `Diagnostics & Internal Monitors//Thresholds, Counters & Monitors` | 15 |
| `Legacy Preserved Candidates (v17 & Best-Guess)//2D Curves` | 3 |
| `Legacy Preserved Candidates (v17 & Best-Guess)//3D Surfaces` | 5 |
| `M4R Donor Hypotheses (Non-Target-Proof)//Cross-Arch Candidates` | 4 |
| `Static, Near-Constant & Step Data (Tunability Unproven)//Constant & Binary-Step Blobs` | 88 |
| `Static, Near-Constant & Step Data (Tunability Unproven)//Verified Non-Tunable & Sentinels` | 2 |
| `Unknown-Use & Unconfirmed Candidates//1D Scalars` | 13 |
| `Unknown-Use & Unconfirmed Candidates//2D Curves` | 41 |
| `Unknown-Use & Unconfirmed Candidates//Ignition Strategy Candidates` | 1 |
| **Total** | **184** |

The TSV retains the current root title/category and the complete existing V23 description, then adds a donor source/symbol, why the comparison was made, target-side fit/conflict, a disposition, confidence **in the donor correspondence**, and the next discriminator. For rows without a direct match in the reviewed documents, the register says so explicitly; it does not infer a negative identity.

## Main findings

### A2L / Nissan-family context worth retaining as leads

- **`0x0EE96` — `mTPAMBHK`** and **`0x0F12E` — `mTTAMBHK`**: useful payload/helper-family matches for pressure and IAT correction characteristics. The observed EL19A readers are in the P0101 MAF diagnostic path, not proven WOT or normal-fuelling consumers. `FFFF85A9` remains unresolved, and the IAT reader uses `FFFF851E`. Keep both as candidates; do not import donor conversion or assert a WOT correction pair.
- **`0x0F0DE` — `mTSQASL`**: payload/helper match; target query `FFFF84B7` still lacks a physical producer/domain. Retain the candidate wording and raw values.
- **`0x0EEDE`**: V6 `mTPDNSLIM` and Juke `mTVTCKTN` are conflicting family leads. Target-side evidence supports a live lookup with raw axis `0x0E04A`, but not the producer domain, cam-phase relation or first consequential consumer. It remains an unclassified raw lookup with possible VTC context only.
- **`0x0F256` / `0x0EF9C` / `0x10FFA`**: target trace places these in the thermostat/P0128 diagnostic path. The V6 `mTTHVSR`, V6 `mTQATHM` and M4R coolant-delay lookalikes are context or rejected alternatives, not target function labels. `0x0F256` has a target vehicle-speed axis (0–120 km/h); donor percent scaling is not adopted.
- **`0x0E828`**: Nissan GOV-family symbols remain competing donor leads. Target query is load-derived (`FFFF849A`), not a confirmed RPM axis; the value is combined at `0x4B176`, but final spark contribution and MBT/GOV relationship remain open. Do not import donor degree offset, coolant, gear/clutch, Drive/Neutral or MBT-bypass semantics.
- **`0x0F4C2` and `0x154D0/0x154D8`**: M4R knock-family alternatives remain unconfirmed. `0x0F4C2` has an RPM x50 axis and moderate shape correlation but no proven knock consumer; `0x154D0/0x154D8` have a raw 0..224 axis and unresolved reader/consumer. Neither pair should be renamed as knock integration or knock-count maps.
- **`0x10B34/0x10B44/0x110DA`**: M4R `Ctp_sta_off_ofs` is a weak shape-only lead; target objects are vectors, and the query `FFFF84BE` is AN27/NTC-derived rather than proven donor coolant temperature. Inspect adjacent curves before interpreting these as value axes or curves.
- **`0x0E6F8`**: M4R `Ctp_owe_toil` is a poor direct match (target UBYTE curve versus donor PWM-to-oil-temperature conversion). Keep raw; no oil-temperature semantics.

### VQ40 XDF context

The evidence-gated VQ40 XDF bridge currently has **no anchor promotion landing in `Other`**. Its seven reviewed anchors are the three ignition-trim leads, the fuel-compensation scaling and the three disputed B-family threshold candidates; those roots are already in Main. This does **not** mean the VQ40 XDF has no contextual information for Other:

- **`0x10498`**: donor XDF describes an 8-point EVAP leak-test axis/curve association; the user-supplied cross-reference score is 0.933. EL19A reader, query and EVAP semantics remain unproved. Keep UWORD raw/ordinal only.
- **`0x106EC`**: donor XDF describes a low-range torque-model throttle-area axis. The target payload is byte-identical to the low-flow throttle-flow-potential vector family, but the bounded target reader search found no reader for this exact subrange. Family association is plausible; live target use is not established.
- **`0x10A34`**: the donor's 16-point pedal-degree axis is not this target's scale. EL19A target evidence identifies a shared APS-count axis 0..840 queried from `FFFF9878`; do not use donor x0.1 degree scaling.
- The XDF's disputed “Misfire detection threshold” trio (`0x0B012/0x0B112/0x0B212`) is outside this `Other` inventory and remains a donor hypothesis, not target proof.

### M4R crosswalk: examples of why shape rank is not identity

The register records explicit rejections where target axes, storage width, payload or use contradict the donor contract: `0x0AB62/0x0AB72` vs `Cmp_blow_ctr_dec`; `0x14FDC/0x14FFC` vs gear-ratio/torque axes; `0x1007E` vs coolant-temperature delay axes; `0x10146`, `0x10186`, `0x1037C`, `0x10B64`, `0x10C08`, `0x10D02`, `0x10E8A` where sentinel/zero payloads or incompatible domains defeat the candidate; and `0x10F6A` where target breakpoints do not match the proposed RPM-difference or gear-index domains. These are useful eliminations, not missed promotions.

## Highest-value next discriminators

1. Resolve producers and first consequential consumers for `FFFF85A9` (`0x0EE96`) and `FFFF851E` (`0x0F12E`) to determine whether the two A2L matches are diagnostic-only or shared with normal fuelling.
2. Resolve `FFFF84B7` for `0x0F0DE`, including the input's raw/physical domain and downstream sink.
3. Close `0x0EEDE` by tracing the producer of `0x0E04A` and the first branch/decision consuming `FFFF28E8`.
4. Trace `FFFF16F6` from `0x0F4C2` and establish the meaning of its `FFFF85A4` query before considering any knock-family identity.
5. Trace readers of `0x154D0/0x154D8` and identify what the raw 0..224 axis indexes.
6. Resolve `FFFF84BE` and inspect adjacent objects for `0x10B34/0x10B44/0x110DA`; determine whether these are true axes or values.
7. Follow `0x0E828` past `0x4B176` into a final-spark/idle-deceleration sink to test GOV-family participation.
8. Only investigate `0x106EC` further if a reader/access trace becomes available; byte-family correlation alone does not establish live use.

## Disposition and non-change statement

This register is documentary and additive. **No ROM bytes, calibration values, axes, scalings, XML titles, XML categories, XDF entries or table memberships were changed.** The current V23 `Other` classification is preserved. Donor confidence describes only the correspondence to a donor symbol/axis, not the confidence in the current target-side description.

## Sources

- [V23 XDF/A2L refinement](EL19A_V23_XDF_A2L_REFINEMENT_2026-12-23.md)
- [Full M4R/V6 A2L and XDF crosswalk](EL19A_V23_M4R_XDF_CELL_CROSSWALK_V1.md)
- [VQ40 XDF bridge evidence](EL19A_V23_XDF_BRIDGE_EVIDENCE_V1.md)
- [VVT and D/N air-quantity classification](EL19A_VVT_DN_AIR_QUANTITY_CLASSIFICATION_2026-12-25.md)
- [B-family misfire classification](EL19A_MISFIRE_B_FAMILY_CLASSIFICATION_2026-12-23.md)
- [Throttle/fuel-cut/VVT investigation sync](EL19A_THROTTLE_FUELCUT_VVT_INVESTIGATION_2026-12-23.md)

Companion complete per-root ledger: [TSV register](EL19A_V23_OTHER_DONOR_CONTEXT_REGISTER_2026-12-26.tsv).
