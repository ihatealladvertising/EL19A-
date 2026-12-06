# WO90041 Residual Scope Audit V1

**Purpose:** Additive audit of WO90041's original acceptance criteria against later target-side evidence.  
**Target:** EL19A `VERSA f501.bin`, FID `8CMCKRN5`, SH7058, big-endian.  
**Pinned target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Disposition:** WO90041's `CLOSED` status is not supported by its own acceptance criteria. This audit does not alter the historical WO or any existing file.

## 1. Executive determination

WO90041 delivered a useful first-pass OBD PID 0x44 arithmetic trace and a provisional classification of 0x0A552, but its own closeout explicitly left most assigned scope unresolved. Subsequent work has closed several *structural* questions, corrected one major target identity (0x0ED64), and established bounded negative results for fuel/AFR/injector endpoints. It has **not** completed the original sink-to-source fuel-delivery objective.

The key distinction is:

- **Structurally resolved:** table geometry, reader/caller, query cell, selector, staging address, or a bounded no-consumer/no-actuator result.
- **Functionally resolved:** proven connection to fuel quantity, injector pulse width, target AFR/lambda, trim, or a hardware command endpoint.

The later record supports many structural conclusions and repeated negative endpoint conclusions. It does not support declaring the fuel-delivery chain complete.

## 2. Acceptance-criteria scorecard

| WO90041 acceptance item | Later evidence | Current disposition |
|---|---|---|
| Complete sink-to-source OBD 0x44 / 0x0A552 / injector-PW trace | WO90094 traces only the FFFF1C9A writer; FFFF1C7A remains unresolved. WO90065 traces 0x0A552 axes/query contexts and first consumers, not a fuel-quantity endpoint. WO65813/WO65819 report no verified injector-PW endpoint. | **NOT MET** |
| Resolve callers, axes and output units for 0x0C0D6 | WO90095 resolves reader/caller chain, axes, query and UWORD sink FFFF2936. WO65338 reports zero indexed downstream reads of that sink. Physical axis meaning/output units remain unknown. | **PARTIALLY MET** — structural trace complete to staging; physical semantics and endpoint absent |
| Resolve callers, axes and output units for 0x10206 / 0x10CC2 | WO65008/WO65305 establish selector-dependent paired lookups, common axis 0x109B4, query UWORD[FFFF9878], staging and blend. Later evidence corrects final blend destination to FFFF2286. No fuel/injector endpoint or physical meaning established. | **PARTIALLY MET** — structural path known; semantic identity/output units not |
| Resolve 0x10286 | WO65278 establishes it as a 16-point UWORD blend-weight lookup on axis 0x1072C, query UWORD[FFFF16C2] (conditionally refreshed from FFFF84FE), stored at FFFF158C and used to blend other map outputs. | **PARTIALLY MET** — reader/query/first consumer known; physical role/units unresolved; no injector identity |
| Resolve 0x10BC8 | FND-000044 / REC-000047 prove 8-entry UWORD data/axis vectors; non-monotonic axis forces every nonnegative U16 query to index 7, yielding zero; both observed consumers subtract 0x8000. | **STRUCTURALLY RESOLVED / FUNCTIONALLY INERT UNDER CURRENT BYTES** — not a usable physical curve |
| Resolve 0x12A4E / 0x12D18 | Stage-2 triage and FND-000068 / REC-000069 establish two 16×1 UWORD data curves, shared explicit axis 0x12C3E, query UWORD[FFFF9878], selected by FFFF1E13.bit3, and paired respectively with Release-1 0x12A6E / 0x12D38. | **PARTIALLY MET** — structural and selector facts known; physical semantics/units and fuel endpoint unresolved |
| Resolve 0x0ED64 | FND-000018 / REC-000022 supersede the original fuel-cut interpretation: 16×1 UBYTE coolant-temperature-keyed threshold curve sharing U8[FFFF84B8] with 0x0EDA0; results feed a plausibility verdict/status bit, not a fuel-cut actuator. | **RECLASSIFIED / NOT A FUEL-DELIVERY TARGET** |
| Verify injector latency / K-multiplier addresses and physical scalings | WO65813 records K-value and injector dead-time/latency as NOT LOCATED. WO64902 retains voltage-dependent lookup candidates 0x0FC40/0x110DA and 0x0FB32/0x10A74 (query FFFF84BE), but explicitly leaves latency/14-V identity unproven. No exact target physical scaling or verified K scalar is established. | **NOT MET** |

## 3. Detailed residuals and corrected interpretations

### 3.1 OBD PID 0x44

- WO90041 proves the response arithmetic: clamp((U16[FFFF1C7A] × U16[FFFF1C9A]) / 0x0E5B, 0, 0xFFFF).
- WO90094 finds a confirmed writer for **FFFF1C9A** at PC 0x4E1F8 in `sub_4E0E4`. Its input selection/clamping is described in WO90094, but its physical interpretation is not proven as target AFR or injector duty.
- WO90094 finds **no direct writer for FFFF1C7A** by its bounded base-attributed search; block-copy or missed-path possibilities remain.
- The 0x0E5B divisor's derivation and the OBD scaling interpretation remain unverified.

**Residual:** resolve FFFF1C7A producer and the meaning/derivation of both operands and divisor. Do not describe the PID output as proven target equivalence ratio beyond the PID label/handler arithmetic.

### 3.2 0x0A552 and transient/correction maps

- WO90065 establishes 0x0A552 as 16×16 UBYTE, axes Y=0x0E291 (reader-internal ×4 coordinate transform) and X=0x0E339 (raw), with two caller contexts.
- Caller 1 query is UBYTE[FFFF857A]; result is stack-staged. Caller 2 query is (r10)+0x46; result proceeds to a 0x0A272 lookup and is staged at FFFF2F00+0x3EA.
- Neither WO90065 nor WO65305 demonstrates a path from this result to injector pulse width, fuel quantity, or an AFR target. The ×4 is helper arithmetic, not a physical unit conversion.
- The 0x0AC62/0x0ACE2/0x0ACA2/0x0AD22 and 0x0AB62/0x0AB72 families are also traced to runtime or raw query coordinates and RAM staging, without a verified actuator/fuel-schedule endpoint. The Juke mMTEX1 temperature interpretation remains donor-only.

**Residual:** if these are to remain within a fuel-delivery completion effort, trace only the outstanding staging consumers / feeder provenance needed to test an actual fuel endpoint. Do not repeat the completed reader/axis work or relabel them as fuel maps by donor analogy.

### 3.3 0x0C0D6

- WO90095: 16×16 UWORD, reader `sub_22D30` at 0xA95D2, wrapper `sub_A95BA`, caller chain through `sub_A90BA` and `sub_A8252`; query UWORD[FFFF859C+0x16], selector UBYTE[FFFF1C70].
- Lookup output is stored to UWORD[FFFF2936] at 0xA95E2; related store to FFFF2150+0x7E0.
- WO65338 reports zero indexed downstream reads of FFFF2936. WO90095 leaves the initial indirect/vector entry to `sub_70620`, physical axis/result meaning and downstream consumers unresolved.

**Residual:** no reason to repeat geometry/caller lookup. A narrowly bounded RAM consumer/indirect-entry check is the only remaining structural follow-up; absent a consumer, retain raw/provisional status.

### 3.4 UWORD curve families

- **0x10206 / 0x10CC2:** both are 16-point UWORD_BE data curves sharing axis 0x109B4 and query UWORD[FFFF9878]. Selector FFFF1E13.bit3 selects normal pair 0x10206/0x10226 or alternate pair 0x10CC2/0x10CE2. Results stage at FFFF2B4E/FFFF2B50, then enter a weighted correction/blend chain. This is not proof of fuel quantity or injector PW.
- **0x10286:** a separate 16-point UWORD_BE curve with axis 0x1072C, query UWORD[FFFF16C2], producing blend weight FFFF158C. It weights the 0x0D456/0x0D656 map results; no fuel/injector role is established.
- **0x12A4E / 0x12D18:** 16-point UWORD_BE data curves, axis 0x12C3E, query UWORD[FFFF9878], selector-dependent alternatives paired with 0x12A6E / 0x12D38. Their payload relationship to 0x10CC2 and cross-generation donor matches are discovery context only, not target semantics.
- **0x10BC8 / 0x10BD8:** the helper's full 8-point search plus terminal zero means effective result zero for all nonnegative U16 queries; consumers produce signed-minimum sentinel 0x8000. Do not treat this as a physical curve.

**Residual:** semantic/physical identity is unresolved for the live selector/blend families. There is no evidential basis to call them MAF, K multiplier, injector compensation, cranking fuel or purge maps. The 0x10BC8 pair is not a productive fuel-map target under current bytes.

### 3.5 Fuel-cut and coolant-threshold candidates

- WO65822 / WO65831 report no traced fuel-cut result reaches actuator, injector-pulse or spark endpoints.
- FND-000018 / REC-000022 positively identify 0x0ED64/0x0EDA0 as coolant-temperature-keyed strict/soft thresholds sharing U8[FFFF84B8], producing a verdict/status result. The old RPM/fuel-cut display interpretation is contradicted.
- FND-000019 separately identifies 0x0F01C and 0x0EE68 as coolant-temperature curves with byte publications to FFFF1441 / FFFF1384; 0x0F02C is a separate four-entry bin-floor table.

**Residual:** do not include 0x0ED64 as fuel delivery. Other fuel-cut family objects remain generic threshold/prohibition candidates with no verified actuator endpoint; their bounded negative status should not be mistaken for proof of fuel-system function.

### 3.6 Injector latency, K-value, AFR and trims

- WO65813's family-level reconciliation records K-value, injector dead time/latency, target AFR/lambda, AFR conversion, STFT/LTFT limits and cylinder trims as NOT LOCATED.
- WO64902 has voltage-dependent lookup candidates 0x0FC40/0x110DA and 0x0FB32/0x10A74 with query FFFF84BE. Their structural lookup paths do not by themselves prove injector latency, 14-V offset, units or physical scaling.
- The MAF transfer pair 0x0F712 / 0x10F8A is the only identified fuel-adjacent family with an established target-side physical identity in the broader negative screen; this does not establish injector PW construction.
- Base-fuel/start schedule candidates 0x101E6/0x110EA, 0x102A6/0x12AAE and 0x102FC (axis 0x112CA) remain provisional. Stage-2 triage adds reader/query/sink evidence for 0x102FC but does not establish an injector/fuel-quantity endpoint.

**Residual:** a finite, targeted scalar/voltage-path investigation is still needed before any K-value or latency claim. AFR targets, conversions and trims remain not located in the audited evidence.

## 4. Work genuinely outstanding

1. **OBD 0x44 operand chain:** locate the actual writer/copy path for FFFF1C7A; validate FFFF1C9A's role; derive or bound the 0x0E5B divisor; establish actual output scaling.
2. **Fuel quantity / injector pulse-width endpoint:** identify the target's actual endpoint and trace backward. None of the reviewed candidate lookup chains proves this endpoint.
3. **0x0A552 consumer chain:** resolve whether either caller's output enters a fuel-quantity or mixture-control calculation; preserve the two distinct call contexts.
4. **Voltage-dependent scalar candidates:** assess 0x0FC40/0x110DA and 0x0FB32/0x10A74 against target-side arithmetic and consumers; do not assume injector latency.
5. **K-value / AFR / trims:** current evidence says NOT LOCATED. Any further work should be a bounded candidate search with explicit stop conditions, not a semantic relabeling exercise.
6. **0x0C0D6:** optional structural follow-up only for the unresolved indirect entry / possible FFFF2936 readers. It is not presently a demonstrated fuel table.

## 5. Completed / no-repeat boundaries

Do not repeat:
- PID 0x44 handler arithmetic and WO90094's confirmed FFFF1C9A writer.
- WO90065's 0x0A552 axis/query/first-consumer reconciliation.
- WO90095's 0x0C0D6 geometry, caller chain, query and FFFF2936 store.
- WO65008 / WO65305 normal-vs-alternate curve selection and blend structure for 0x10206/0x10CC2.
- WO65278's 0x10286 query, writer and immediate blend-weight use.
- FND-000044 / REC-000047's effective-zero proof for 0x10BC8/0x10BD8.
- FND-000018 / REC-000022 and FND-000019 / REC-000023 coolant-query and no-fuel-cut corrections.
- WO65813 / WO65819 / WO65822 / WO65831 bounded negative endpoint screens.

## 6. Recommended replacement scope

Treat WO90041 as **historically closed but substantively incomplete**; do not rewrite its original closeout or lifecycle metadata. If the project wishes to finish the original objective, create a new follow-up with four bounded deliverables:

A. OBD 0x44 operands/scaling (FFFF1C7A + 0x0E5B).  
B. Actual injector/fuel-quantity endpoint discovery and backward trace.  
C. 0x0A552 caller-output endpoint trace only.  
D. Voltage-dependent scalar candidates and K-value/latency classification.

A negative result is an acceptable deliverable if the search boundary and coverage are explicit. Do not require physical units for raw/provisional structural objects, but do require direct target evidence before assigning fuel/injector semantics.

## 7. Source register

- `CONTROL/WO90041.md`; `EVIDENCE/EL19A_FUEL_SINK_FIRST_TRACE_V1.md`
- `CONTROL/WO90094.md`; `CONTROL/WO90095.md`
- `CONTROL/ARCHIVE/2026-12-06/closed-work-orders/WO90065.md`; `EVIDENCE/EL19A_FUELING_AXES/EL19A_fueling_transient_axes_evidence_v1.md`
- `CONTROL/WO65008.md`; `CONTROL/WO65278.md`; `CONTROL/WO65305.md`; `CONTROL/WO65338.md`
- `CONTROL/WO65813.md`; `CONTROL/WO65819.md`; `CONTROL/WO65822.md`; `CONTROL/WO65831.md`
- `FINDINGS/records/FND-000018.md`; `FINDINGS/reconciliations/REC-000022.md`
- `FINDINGS/records/FND-000019.md`; `FINDINGS/reconciliations/REC-000023.md`
- `FINDINGS/records/FND-000044.md`; `FINDINGS/reconciliations/REC-000047.md`
- `FINDINGS/records/FND-000068.md`; `FINDINGS/reconciliations/REC-000069.md`
- `EVIDENCE/STAGE2_RELEASE2_15TABLE_TRIAGE.md`; `EVIDENCE/EL19A_REMAINING_ACTIVE_SURFACES_V1.md`

**Change boundary:** this audit is a new evidence file only. No existing file, work-order status, queue, inventory, XML, ROM, LST, A2L, finding or tool was modified.
