# EL19A — Nistune workshop tuning notes: functional cross-reference (2026-12-23)

**Disposition:** additive evidence note / comparative functional context only.  
**Target:** Nissan Versa f501.bin, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**Reference document:** [Nistune — Workshop Training Notes: Tuning by Example](https://nistune.com/docs/Workshop%20Tuning%20Notes.pdf).  
**Document context:** 22-page training deck using an S14 200SX SR20DET example. It is a donor/conceptual tuning reference, not an EL19A definition or a direct ECU-family crosswalk.

## 1. Why this source is useful — and its boundary

The deck gives useful functional descriptions and recognizable map-shape patterns for Nissan engine-management calibration: injector/K scaling, theoretical pulse width (TP), TP min/max limits, crank enrichment, MAF transfer changes, injector latency, fuel feedback trims, and ignition/knock handling.

It does **not** establish that the S14 map names, addresses, axes, scalings, or mode logic exist unchanged in the EL19A. Use it to generate or eliminate functional hypotheses only. No donor conversion, units, or map semantics are imported into V23 solely from this document.

The slide images and descriptions were reviewed by topic. The relevant visual patterns are recorded below so they can be compared with EL19A candidates without treating screenshot appearance as target-side proof.

## 2. Workshop slide logic and visual fingerprints

### Injector resizing / injection multiplier (K)

The injector-resize sequence presents an injection multiplier (K) as a global calibration factor. Changing injector size requires recalculating this factor; the notes also warn that it changes both fuel calculation and load/TP calculation. The accompanying TP discussion treats theoretical pulse width as a load-like quantity used to index multiple fuel and timing tables.

**Useful fingerprint:** a global K is conceptually a scalar or global normalization factor, not an ordinary 2D compensation surface. It should have broad downstream influence on TP/load calculations and on multiple table-indexing paths.

**EL19A disposition:** `0x0A552` is not global K. Target arithmetic establishes it as a 16×16, RPM/state-dependent multiplicative TP correction surface, neutral at raw 128. Its X input physical domain remains unresolved. The target MAF transfer and global airflow-to-load K remain **NOT LOCATED**. Do not promote `0x0FEE0` (ETC conditioning), `0x08438` (PID 0x10 reporting factor), or `0x883A` (VSS-conditioned correction blend weight) to K.

### TP minimum / TP maximum

The deck describes TP Min and TP Max as bounding values used to prevent MAF undershoot/overshoot from driving TP outside an expected range, particularly during deceleration and acceleration. The illustrated tables are distinct limit curves rather than the main RPM/load fuel surface; their threshold/plateau-like shapes are a useful search signature.

**EL19A search lead:** the Nissan V6 SH7058 A2L `EVIDENCE/64811000p2_m.a2l` contains `mTTPMAX` (“TPMAX value table”), a 16-point UBYTE curve at donor address `0xDB06`, indexed over an RPM axis from 0 to 6000. It also contains runtime measurement names `vNTPMAX` and `vNTPMIN`. This is donor-side evidence only; it does not identify an EL19A address or prove a corresponding EL19A TPMIN/TPMAX calibration pair.

Candidate target 16-point UBYTE curves that may be considered during a bounded follow-up include `0x0E974`, `0x0ECEE`, `0x0E424`, and `0x0F082`. Each already has separate target-side context or a partial role. None is assigned as TP Min or TP Max by this note. In particular, do not relabel a candidate solely because its shape resembles a clamp curve.

### Crank enrichment / initial TP

The injector-resize sequence separately calls out crank enrichment during and immediately after starting, and notes that this family needs injector-size adjustment. The deck distinguishes this from changes made through the global injection multiplier.

**EL19A correspondence:** `0x10FEA` is an eight-point UWORD_BE curve queried using an AN27 / ECT-derived input. Its target-side path produces an initial TP-like quantity. The comparative M4R A2L lead `mTTPINT` (“TP initial value table”) is an eight-point coolant-indexed UWORD curve, and its function description is “Pulse width equivalent to cylinder air quantity / TP”. This is a strong functional-family correspondence, but it does not prove final injector on-time, fuel mass, or the donor's physical conversion on the EL19A.

The target equation already recorded in `EVIDENCE/EL19A_TP_INITIAL_VALUE_FUEL_CORRECTION_RECONCILIATION_2026-12-23.md` is:

```
W = interpolation(0x10FEA, ECT-derived query)
M = interpolation(0x0A552, raw state query, RPM query)
FFFF8496 = min(4 * floor((W * M) / 512), 0xFFFF)
```

Thus `0x0A552` modifies the initial TP-like base. It is not the base schedule, global K, or a direct final-injector-pulsewidth table.

### MAF transfer resizing and TP table scaling

The MAF-resize slides describe changing the voltage-to-airflow transfer curve and recalculating K, then ensuring fuel/timing tables are scaled consistently with the new TP range. The “checking TP scaling” material emphasizes validating the actual indexed quantity rather than assuming a map's visual axis is physical load.

**EL19A disposition:** this supports keeping TP/load-domain questions separate from the map's visual appearance. It does not resolve the physical domain of the `0x0A552` X query (`FFFF857A`). No EL19A MAF transfer or global K has been established by the source deck.

### Injector latency / dead time

The latency slide describes a reference injector-latency value at 14 V and a battery-voltage-dependent correction. The total latency is added to injector pulsewidth; the notes associate this correction particularly with idle and low-load mixture accuracy. The slide's units are microseconds.

**Useful fingerprint:** voltage as the active axis/input, an additive correction into the injector pulsewidth path, and a voltage-dependent shape. This is distinct from a timer scheduling interval or dwell factor.

**Comparative donor:** M4R-712 A2L `EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L` contains `ip_ti_add_dly`, an eight-point UWORD curve indexed by the shared battery-voltage axis (0–25.898 V), with donor output conversion in milliseconds. This is a donor example of a plausible latency-table contract, not an EL19A address match.

**EL19A eliminations / non-promotions:**
- `0x0E994` does not match this signature. Its active query in the reviewed reader context is timer-reciprocal-derived, not proven battery voltage or RPM. Its interpolation feeds a conditional ATU-II Timer-1A / channel-8 pulse-service path. Keep its working description as a timer/channel service interval curve; do not call it injector latency or dwell.
- `0x0FB32` / `0x10A74` and `0x0FC40` / `0x110DA` remain rejected as latency candidates for the active path because the relevant query `FFFF84BE` resolves to AN27/NTC-derived input, not battery voltage.
- `0x08446` / `FFFF1E81` remains a donor-taxonomy hint only; target physical meaning and consumer are not established.
- Injector dead time/latency and minimum injector pulse width therefore remain **NOT LOCATED** in EL19A.

Do not confuse M4R `ip_td_*` dwell-factor maps with `ip_ti_add_dly` injector latency. The former are a separate donor family and do not match the EL19A `0x0E994` shape/query contract.

### Fuel feedback trims (AF Alpha)

The fuel-trim slides describe AF Alpha feedback as a dynamic oxygen-sensor correction, distinguishing immediate short-term trim (FTS) from learned/stored long-term trim (FTL). The slides explain that these feedback values adapt mixture after closed-loop operation; they are not simply static base-map cells.

**EL19A disposition:** keep this feedback/adaptation family separate from static calibration surfaces. `0x0A552` is a ROM-resident multiplicative TP correction surface, not an AF Alpha live trim or learned adaptation variable. This distinction helps avoid renaming a static table as an adaptive fuel-trim state.

### Fuel maps, ignition maps and knock handling

The workshop tuning material describes fuel maps as RPM/load-indexed calibration surfaces, and shows separate timing/knock handling concepts: idle/off-idle timing maps, knock-map behavior, and trace/log review to determine which regions or maps are being used.

**EL19A correspondences:**
- `0x09B2E`, `0x09C2E`, and `0x09DAE` remain 16×16 ignition timing-trim candidates with RPM/load-like structural geometry. The deck's separation of timing families and use of trace evidence is conceptually consistent, but it does not settle the target's bit-7 and x-minus-64 scaling questions or prove the exact operating-mode names.
- `0x0B012`, `0x0B112`, and `0x0B212` remain target-side Knock Slice Map candidates. The deck supports the general concept of distinct knock-related calibration/selection behavior, but does not prove a particular EL19A switched knock-map strategy. The competing VQ40DE XDF labels “Misfire detection threshold” remain unresolved alternatives and are not promoted by this comparison.
- The workshop example's SR20DET-specific control behavior is not copied to the EL19A MR18DE target.

## 3. Consolidated findings and confidence

| Topic | EL19A target item | Current disposition |
|---|---|---|
| Initial TP / TP-equivalent base | `0x10FEA` | Strong provisional `mTTPINT`-family correspondence; target-side ECT query and TP-like production path established. Donor units are not target-verified. |
| Main fuel correction | `0x0A552` | Target-confirmed multiplicative TP correction surface; neutral raw 128. Not global K or AF Alpha. |
| TP Min / Max | No address assigned | V6 donor `mTTPMAX` creates a useful 16-point RPM-curve search signature. EL19A candidates remain unassigned. |
| MAF transfer / global K | Not located | Still open. The deck reinforces why the two should be traced as global normalization/transfer functions, not guessed from a 2D map. |
| Injector latency / minimum PW | Not located | Voltage-indexed additive latency signature established conceptually; available EL19A candidates do not satisfy it. |
| Fuel feedback trims | No static ROM map assignment | AF Alpha FTS/FTL is a dynamic feedback/adaptation family, distinct from `0x0A552`. |
| Ignition trims | `0x09B2E`, `0x09C2E`, `0x09DAE` | Structural candidates retained; workshop context is conceptual only. |
| Knock-related tables | `0x0B012`, `0x0B112`, `0x0B212` | Target-side knock-slice interpretation retained; XDF “misfire threshold” conflict remains open. |
| Timer/channel interval | `0x0E994` | Keep as conditional ATU-II Timer-1A / channel-8 pulse-service interval curve; not latency or dwell. |

## 4. Next bounded investigation steps

1. Run a bounded candidate comparison for TP Min/Max using existing target 16-point RPM-indexed UBYTE curves. Compare dimensions, raw shape, exact/near donor vectors, RPM query source, read/write path, and evidence from other SH7058 ROMs. Treat any target-side already established function as an elimination constraint; do not overwrite it with a shape-only guess.
2. Keep injector latency, minimum injector pulse width, and dwell as three separate searches. For latency, require a battery-voltage input plus an additive consumer-side correction. Do not accept a timer-derived index as a substitute.
3. Continue the MAF/global-K search from target MAF acquisition and TP construction paths. Do not reopen already reconciled `0x10FEA` / `0x0A552` arithmetic absent new contradictory evidence.
4. Keep AF Alpha feedback/adaptation distinct from ROM fuel compensation and per-channel normal fuel computation.
5. Preserve explicit confidence labels and raw axes/scalings where EL19A-side evidence is incomplete.

No broad scanner/tool-development task is proposed by this note.

## 5. Files and evidence already present on main

- `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml` — current curated V23 XML.
- `EVIDENCE/EL19A_V23_XDF_A2L_REFINEMENT_2026-12-23.md` — XDF/A2L and RomRaider-tree refinement, including the existing provisional ignition, knock and fuel labels.
- `EVIDENCE/EL19A_TP_INITIAL_VALUE_FUEL_CORRECTION_RECONCILIATION_2026-12-23.md` — exact target-side `0x10FEA` / `0x0A552` arithmetic and normal fuel-path connection.
- `EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L` — M4R-712 donor declarations including `ip_ti_add_dly`; donor evidence only.
- `EVIDENCE/64811000p2_m.a2l` — Nissan V6 SH7058 donor declarations including `mTTPMAX`; donor evidence only.
- `EVIDENCE/EL19A_WO90227.md` / `CONTROL/WO90227.md` — correction of the `FFFF84BE` query interpretation, where present in the repository's control/evidence layout.
- `EVIDENCE/EL19A_WO90233_FUEL_TIMER_SINK_TRACE_V1.md` — normal fuel timer sink context.

## 6. Work-order and change boundary

This is a comparative evidence record only. It does not create, close, reopen, or alter any work order. It does not change V23 XML, ROM bytes, LST annotations, A2L files, or calibration definitions. No new scanner/tool development is initiated. Existing unresolved work-order reconciliation remains a separate project-control issue.
