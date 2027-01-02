# EL19A / MR18DE — MR18/MR20 cam profile and intake-phasing reconciliation V1

**Date:** 2027-01-02  
**Disposition:** RECORD_ONLY — mechanical specification reconciliation and calibration-development design.  
**Target:** 2008 Nissan Versa MR18DE / EL19A / FID 8CMCKRN5.  
**ROM:** stock VERSA f501.bin, SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
**Change boundary:** no ROM, calibration, XML/XDF, A2L, hardware, ECU state or live vehicle state changed.

## 1. Executive conclusion

The strongest supported common-profile group is the naturally aspirated **MR18DE / MR20DE (Renault M4R)** pair.

Three kinds of evidence converge:
1. Nissan service specifications report matching MR18DE and MR20DE camshaft heights and valve-timing events.
2. Nissan parts catalog fitment records show camshaft assembly **13020-EN20C** across MR18DE and MR20DE applications.
3. Both engines use intake-only continuously variable valve timing, with the exhaust cam events fixed in the published timing diagram.

This supports shared or very closely related factory cam hardware for the NA MR18/MR20 branch. It does not prove every camshaft, sprocket, signal plate, cylinder head or calibration component is interchangeable across all model years.

The broader label “MR16/18/20/M4R/M5Pt family” must not be treated as one common profile:
- MR16DDT is a different turbocharged engine with variable timing on both intake and exhaust cams and materially different published valve-lift/event specifications.
- M5Pt is the Renault 1.8-litre turbocharged direct-injection engine, associated with the MRA8DE-derived architecture and Renault Sport cam/piston/rod development. It has dual-cam phasing and is not the MR18DE 1.8 NA.
- This pass does not establish MR16DE or MR20DD cam interchangeability. Those variants remain unclassified rather than being inferred from displacement or family naming.

For the current Versa, use **MR18DE/MR20DE/M4R NA data** as the primary mechanical reference. Use MR16DDT/M5Pt only as separate control-architecture examples.

## 2. MR18DE / MR20DE factory timing comparison

### 2.1 Published service data

The MR18DE and MR20DE service-manual valve-timing diagrams report the same values:

| Factory timing item | MR18DE | MR20DE |
|---|---:|---:|
| Intake duration shown by Nissan diagram | 224° | 224° |
| Exhaust duration shown by Nissan diagram | 212° | 212° |
| Intake opening, VTC off | 8° ATDC | 8° ATDC |
| Intake opening, VTC on | 32° BTDC | 32° BTDC |
| Intake closing, VTC off | 52° ABDC | 52° ABDC |
| Intake closing, VTC on | 12° ABDC | 12° ABDC |
| Exhaust opening | 25° BBDC | 25° BBDC |
| Exhaust closing | 7° ATDC | 7° ATDC |
| Intake cam lobe height | 44.605–44.795 mm | 44.605–44.795 mm |
| Exhaust cam lobe height | 43.175–43.365 mm | 43.175–43.365 mm |

Primary references:
- Nissan MR18DE service manual, EM-112, valve timing and camshaft specifications: https://mecanicadelmotor.com/download/1970/?tmstv=1757143740#page=112
- Nissan MR20DE service manual, EM-107, valve timing and camshaft specifications: https://valvulita.com/sites/default/files/manual_de_servicio_nissan_mr20de.pdf#page=107

**Convention warning:** the 224°/212° values are the event durations shown in Nissan's service timing diagram. The reviewed specifications do not define a common aftermarket checking height such as 0.050-inch tappet lift. Do not compare these figures directly with aftermarket cam-card durations measured at a different checking height.

The measured camshaft height is not net valve lift. Without the base-circle dimension and the relevant follower/lifter geometry, net valve lift cannot be calculated from cam height alone. This pass does not establish a verified MR18DE/MR20DE valve-lift figure, lobe ramp, acceleration profile or opening/closing rate.

### 2.2 Parts-catalog corroboration

Nissan camshaft assembly part **13020-EN20C** is listed across MR18DE Versa/Cube and MR20DE Sentra/NV applications in the reviewed catalog fitment records.

References:
- NissanPartsDeal 13020-EN20C fitment: https://www.nissanpartsdeal.com/parts/nissan-camshaft-assy~13020-en20c.html
- MR18DE Versa catalog: https://www.nissanpartsdeal.com/parts-list/2008-nissan-versa-sedan/engine_mechanical/camshaft_valve_mechanism.html
- MR20DE Sentra catalog: https://www.nissanpartsdeal.com/parts-list/2010-nissan-sentra/engine_mechanical/camshaft_valve_mechanism.html

This is corroborating parts evidence for a common catalogued camshaft assembly, not proof that every intake/exhaust cam, signal plate, phaser, timing component or calibration is identical across all years and engine variants. Confirm VIN/market/production-date fitment before treating a part as interchangeable.

### 2.3 What the common profile means for delivery

The published profile has a longer intake event than exhaust event by the factory diagram's stated duration convention. The phaser moves the intake events while leaving exhaust events fixed.

At the VTC-off timing point:
- Intake opens 8° ATDC.
- Exhaust closes 7° ATDC.
- The listed event positions leave approximately a 1° gap rather than positive overlap.

At the VTC-on timing point:
- Intake opens 32° BTDC.
- Exhaust still closes 7° ATDC.
- The listed event positions produce approximately 39° of overlap.

These are arithmetic comparisons of the service-manual event positions, not claims about valve-seat overlap measured at an aftermarket checking height.

The intake opening and closing events each shift by approximately 40 crankshaft degrees between the two listed reference positions. The phaser therefore has substantial authority over intake closing and overlap without changing physical lobe duration or lift.

Nissan's service description states that the ECM continuously controls intake cam phase based on engine operating conditions, to improve low/midrange torque and high-speed output. This establishes the intended role of the system, not the exact optimum schedule for a modified engine.

## 3. Separate the turbo engine branches

### 3.1 MR16DDT

The MR16DDT Juke service material identifies variable timing controllers on both intake and exhaust camshafts. Its published data include:
- Intake valve lift: 8.90 mm.
- Exhaust valve lift: 7.20 mm.
- Intake/exhaust duration figures in the service timing data: 236° / 212°.
- A substantially wider overlap control range through the two phasers.

Reference: 2015 Nissan Juke F15 service manual, Engine Mechanical, MR16DDT: https://www.zinref.ru/avtomobili/Nissan/003_10_00_Nissan_Juke_F15_2015_year_Manual_ENGLISH/652.htm

MR16DDT camshaft catalog references use different part families from the naturally aspirated MR18/MR20 13020-EN20C listing. The MR16DDT's lift values, event schedule, dual-phaser control and turbo/exhaust architecture must not be transferred to the MR18DE.

This pass does not establish a common profile for the naturally aspirated MR16DE. MR16DE requires its own exact service-document and parts-number reconciliation.

### 3.2 M5Pt / MR18DDT

M5Pt is the Renault 1.8-litre turbocharged direct-injection engine used in performance applications. The available technical description identifies it as derived from the MRA8DE branch, with Renault Sport development of cams, pistons and connecting rods. It uses intake and exhaust variable timing.

References:
- M5Pt technical overview: https://mf-topper.jp/engines/detail/786
- Mégane IV valve-timing parts catalogue, showing separate intake/exhaust camshaft applications by engine suffix and production date: https://solocatalog.com/catalogue/renault/megane-iv-1805/valve-timing-14-30-1345-n114420-1110h

The Mégane parts catalogue demonstrates variant/date-specific camshaft references; it is not a universal cam interchange declaration. This pass does not establish one M5Pt lobe profile across all suffixes, model years or applications.

**Disposition:** M5Pt is not a valid source of MR18DE valve lift, duration, target phasing or solenoid duty. It is useful for broad Renault/Nissan dual-VVT architecture comparison only.

### 3.3 Family matrix

| Engine designation | Relationship to target MR18DE | Cam control | Disposition |
|---|---|---|---|
| MR18DE NA | Target engine | Intake-only VVT | Direct target |
| MR20DE / M4R NA | Closest same-profile evidence | Intake-only VVT | Strong mechanical comparison |
| MR16DE NA | Not reconciled in this pass | Do not assume | Open |
| MR16DDT turbo | Distinct turbo branch | Intake + exhaust VVT | Separate design |
| MR20DD | Not reconciled in this pass | Do not assume | Open |
| MRA8DE | Related 1.8 NA architecture | Variant-specific | Context only |
| M5Pt / MR18DDT | MRA8DE-derived turbo/performance branch | Intake + exhaust VVT | Separate design |

## 4. Intake-only phasing: physical interpretation

With the exhaust cam fixed, advancing the intake cam moves both intake opening and intake closing earlier. Retarding it moves both later.

Potential effects of additional intake advance:
- Earlier intake closing can improve charge trapping at lower engine speed where intake-charge inertia is relatively weak.
- Earlier opening increases overlap with the fixed exhaust event; that may help scavenging under some conditions but can also increase reversion/residual-gas effects at low speed.
- More overlap is not automatically better. Its effect depends on exhaust pressure, header tuning, intake pressure waves, RPM and load.

Potential effects of reducing intake advance / retarding the intake cam:
- Later intake closing can take advantage of intake-charge inertia at higher RPM.
- With exhaust timing fixed, reducing advance also reduces overlap.
- Less overlap may reduce reversion or residual dilution in some operating regions, but may also give up useful scavenging where the exhaust system supports it.

The user's M4R intake manifold and full catless header/exhaust mean the stock-manifold/stock-exhaust optimum should not be assumed. The installed system may move the best torque-versus-phase relationship.

**Initial hypothesis only:** evaluate a stable, lower-advance strategy at idle/low speed; sweep additional advance through loaded midrange; then investigate reducing advance through the upper band if later intake closing helps preserve torque. Do not implement this as a guessed table. Actual optimum must be measured at crank-referenced cam position.

## 5. EL19A readiness and current software evidence

The current repository investigation has established a state-conditioned feed-forward command chain with a strong Nissan VTC/IVT functional correlation:
- 0x0ADF2/0x0AF72: paired temperature/state-conditioned request lookups; 0x0ADF2 is all 0x80 in stock, while 0x0AF72 varies.
- 0x0A452: strong proportional-gain functional analogue; target arithmetic applies a percentage-like gain to a centered request. Do not import donor symbol scaling or calibration cells.
- 0x0EA5C: all zero in stock; not an active integral-gain correction.
- 0x0F48E: coolant-indexed neutral/base-duty function analogue; exact target hardware endpoint remains unproven.
- The command construction reaches the slot-0 state, previous-sweep snapshot and Channel 7B BFR7B compare update, with the SH7058 PB5/TO7B MCU output route established.

Controlling evidence:
- CONTROL/WO90375.md
- EVIDENCE/EL19A_WO90375_FULL_CHAIN_SYMBOL_AND_CALC_XREF_V1_2027-01-01.md
- EVIDENCE/EL19A_WO90375_MR18DE_PHASE_AND_IVT_TERMINAL_RECONCILIATION_V1_2027-01-01.md
- EVIDENCE/EL19A_WO90375_PHASE_AND_AF72_TUNING_READINESS_RECONCILIATION_V1_2027-01-01.md
- EVIDENCE/EMS3110_M4R_VVT_SIGNAL_MAP_V1.md

### 5.1 Remaining hard boundaries

The following are not proven:
1. PB5/TO7B → ECU PCB driver → ECM terminal 73 → physical MR18 IVT solenoid.
2. ECM terminal 65 PHASE input → F501 PCB → SH7058 receive pin.
3. A runtime measured cam angle, validity state and target-minus-actual phase calculation.
4. A closed-loop cam-position controller in the audited F501 path.
5. The engineering unit of the 0x0AF72 request values.

The known ICI0A input-capture path is a crank/POS interval candidate, not proof of intake-cam PHASE measurement. M4R A2L measurements for actual phaser angle, setpoint, validity and PWM are useful functional comparison landmarks, but their TriCore addresses, scalings and symbols are not transferable to F501.

### 5.2 Critical axis correction

The physical RPM scaling of FFFF85A4 used as the Y query for the 0x0ADF2/0x0AF72 lookups is unresolved in the newest target reconciliation. The values in axis 0x0F4AE must remain raw.

Do not use the earlier ×50 / 1,200–5,200 RPM interpretation. The alternate ×400 interpretation is also not approved. The lookup helper performs no hidden ×50 conversion. Both interpretations are withheld pending a complete producer/writer/freshness and physical-domain proof.

Consequently, do not re-grid these VVT-related tables to a 7,000-RPM domain or relabel the raw axes using desired redline assumptions. The owner's 7,000-RPM soft limit and 7,100-RPM hard backup are design boundaries, not evidence about current stock table axes.

**Calibration disposition:** retain 0x0ADF2, 0x0AF72, 0x0A452, 0x0E12C, and 0x0F48E unchanged until the hardware and measured-phase boundaries are closed. No raw-to-degree or raw-to-duty conversions are authorized by this evidence.

## 6. Practical development plan for the current Versa

### Stage A — establish command and measurement paths

Before editing calibration:
1. Identify the exact F501 ECU part number and board revision.
2. Trace ECM terminal 73 through the PCB output driver to the MCU PB5/TO7B route, including driver polarity/topology.
3. Trace ECM terminal 65 to its PCB net and SH7058 input, then identify the first actual edge/timing consumer.
4. Establish whether the diagnostic cam-position signal is measured, estimated, or only a status/adaptation value.
5. Compare requested command, PWM electrical signal, and actual crank-referenced cam position.

Service-manual connector assignments are not a substitute for board-net evidence.

### Stage B — create a repeatable stock-command baseline

The 2010 MR18DE service diagnostic reference for INT/V TIM (B1) reports a warmed idle reference around -5° to +5° crank angle with A/C off and no load, and a quick no-load rev to approximately 2,000 RPM around 0–40° CA. Its INT/V SOL (B1) reference is 0–2% at idle and 0–90% during the quick rev.

Reference: 2010 Nissan Tiida MR18DE service data monitor page: https://www.carmanualsonline.info/amp/nissan-tiida-2010-service-repair-manual/191

These are diagnostic reference conditions, not loaded high-RPM targets and not proof that the F501 monitor has identical scaling. Verify monitor units, sign, reference datum and response before using them as calibration coordinates.

Record:
- RPM and load/airflow.
- Requested and measured intake phase, with validity/synchronization.
- IVT solenoid command and measured electrical PWM.
- MAF, throttle target/actual, lambda, ignition and knock correction.
- ECT, IAT, battery voltage and fuel grade.
- Gear, dyno load, test direction, correction method and repeat number.

### Stage C — map torque versus actual cam phase

On a controlled dyno:
1. Verify a repeatable baseline torque/power curve first.
2. At selected steady RPM/load points, sweep actual intake phase through a bounded range that is inside the OEM mechanism's verified operating envelope.
3. Allow temperature and phaser position to stabilize at every point.
4. Record torque, airflow, lambda, ignition requirement, knock activity and cam tracking error.
5. Repeat points to reject heat-soak and run-to-run variation.
6. Build a smooth target surface from measured torque response, retaining stable idle, transient and warm-up behavior.

Initially isolate phase effects with consistent combustion settings. Then re-optimize ignition and fueling for the selected phasing schedule while preserving knock, mixture, temperature and fuel-delivery protections.

Do not optimize only peak horsepower. Compare the area under the wheel-torque/power curve over the actual acceleration range and the post-shift recovery.

### Stage D — align to gearbox crossovers

Once the user's own wheel-power curve and exact transmission ratios/final drive/tire rolling circumference are known:
- Calculate each gear's post-shift RPM.
- Compare wheel power before and after each shift.
- Prioritize phase settings that retain torque over the RPM band the gearbox actually uses.
- Treat 6,800–6,900 RPM as possible momentary shift headroom only when the measured curve and gear crossover support it; it is not a forced shift point or continuous operating target.

## 7. Development conclusion

The stock MR18DE/MR20DE/M4R NA cam hardware is not yet shown to be the main reason the Versa's power falls away too early. The matching factory cam/event specifications and approximately 40 crank degrees of intake phasing range make the existing hardware worth fully exploiting before spending on a regrind.

The likely path to the user's broad 4,500-RPM-through-upper-6,000s goal is:
1. Understand the actual intake-phaser command and feedback signals.
2. Measure torque as a function of real intake cam phase.
3. Optimize midrange advance without creating excessive overlap/reversion.
4. Investigate less advance/later intake closing in the upper band.
5. Build a smooth, measured phase schedule and validate its shift-recovery value.

No measured dyno curve for the user's car is currently available, so no specific horsepower gain, phase target or RPM breakpoint is claimed.

## 8. Final disposition

RECORD_ONLY. This report narrows the engine-family comparison and defines a measurement-led phasing strategy. It does not authorize calibration edits or assert a complete closed-loop IVT implementation in EL19A.
