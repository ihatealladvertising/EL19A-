# EL19A One-Shot Stage 1 and Stage 2 Live-Allocation Decision

**Date:** 2026-12-31  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N  
**Status:** User-directed calibration strategy; candidate allocation is not yet frozen.  
**Related authority:** [Sport-first / 7,000 rpm correction](EL19A_SPORT_FIRST_7000RPM_PLAN_CORRECTION_2026-12-31.md) and [Stage 1 + Live Stage 2 master workplan](../EL19A_STAGE1_STAGE2_LIVE_TUNING_WORKPLAN.md).

## 1. User decision: treat the first shop flash as the only likely flash opportunity

The Stage 1 ROM will be flashed by a tuning shop. A later corrective flash is not expected to be available for the foreseeable future. Therefore:

- Stage 1 Flash calibration is a **one-shot, long-lived baseline**, not an intermediate tune that assumes another flash will correct it.
- Stage 1 changes must be defensible before the flash: the active runtime path, branch/gate, units and scaling, axes, paired-map constraints, and likely downstream effects must be understood well enough to choose robust values.
- A candidate whose safe value depends on a later dyno correction, uncertain branch selection, or unresolved output semantics stays stock in Stage 1.
- The baseline must be safe and coherent on its own across the intended Sport operating envelope, especially the available 91 RON pump fuel and expected ambient / intake / coolant temperature variation.
- The 7,000 rpm ceiling and all protections in the Sport-first correction remain controlling. Do not use a later Stage 2 session to justify an unsafe Stage 1 limit or to replace knock, thermal, airflow, ETC, or misfire protections.

This does **not** mean Stage 1 should absorb every desirable calibration change. It means that every static change has to pass a higher evidence and robustness bar because it may remain unchanged for a long time.

## 2. Stage 2 is the deliberate post-flash dial-in layer

Stage 2 live-mirrored surfaces are intended to let the major Sport calibration controls be adjusted after the initial flash. This is a central design requirement, not an optional fine-trim feature.

The Stage 2 allocation must therefore prioritize controls with high practical tuning leverage and a measurable relationship to the desired result:

1. Airflow / calculated-load model and modified-intake rationality.
2. Fuel delivery and its load / temperature / operating-state dependencies.
3. Selected warm ignition map and every active ceiling or clamp that can limit its result.
4. Torque, driver-demand and throttle-command chain, including paired/inverse consistency surfaces.
5. Essential temperature or transient support controls only where they materially affect one of those outcomes and their semantics are sufficiently established.

Stage 2 capacity is not to be spent merely to reach 19 descriptors. A small scalar may outrank a large map when its end-to-end effect is more valuable; a large map may be essential when it is a primary control surface. Each selection must justify both its tuning value and its byte / descriptor cost.

Stage 2 does not excuse a poor Flash baseline. Every mirrored surface must have an acceptable Sport starting calibration in Flash; live adjustment is for dialing in the calibration, not rescuing a fundamentally unsafe default.

## 3. Capacity and draft status

The current patcher infrastructure provides:

- `0x8C0` bytes (2,240 bytes) of live payload mirror;
- up to 32 descriptor indices;
- the present draft allocation of 19 descriptors representing 22 physical ROM surfaces, using 2,144 bytes (`0x860`) and leaving 96 bytes (`0x60`) unused.

The 19-descriptor / 22-surface list is a **draft allocation, not an approved final manifest**. Its remaining bytes and descriptor indices are options, not a target to fill. The 15-item list found in older analysis notes was a priority subset, not the current patcher's capacity limit.

Known corrections that must be carried into the next allocation pass:

- Do not label `0x0A342` / `0x0A382` as established VTC or cam-angle maps. Their physical endpoint meaning is unresolved; remove them from the active VTC allocation pending proof.
- Do not share `0x0AC62` / `0x0ACA2` solely because their stock bytes match. Their reader / staging paths are distinct. Keep them separate unless the full consumer relationship justifies a shared live slot.
- Do not alias `0x09C2E` / `0x09DAE` merely because their stock bytes match. First establish which warm ignition branch Sport selects and whether both branches intentionally receive the same calibration.
- Preserve the paired `0x0CD56` / `0x11FC4` forward/inverse relationship. Their consistency relationship and DTC 0x54 implications make synchronization a functional requirement, not a cosmetic alias.
- Consider `0x10AF4` / `0x10B14` as a candidate use of capacity for modified-intake P0101 rationality only after branch, axes and measured operating range are checked. Do not disable the diagnostic or raise its thresholds arbitrarily.
- Do not include unresolved surfaces simply because they fit: in particular, keep the current caveats around `0x0A342` / `0x0A382`, `0x0AC62` / `0x0ACA2`, the `0x0AC62` / `0x0ACE2` / `0x0AD22` transient family, and the dashpot / VVT candidates.

## 4. How each Stage 2 descriptor will be selected

Every candidate must be scored and documented against the same criteria before the manifest is frozen:

| Criterion | Required question |
|---|---|
| Runtime authority | Is the target reader, active gate, selected branch and downstream consumer known? |
| Calibration leverage | Does changing the surface materially control a major Sport result, or is it merely a secondary correction? |
| Observability | Can the effect be judged from available logs / wideband / knock / throttle / load measurements rather than inferred from the table name? |
| Dependency closure | Which companion tables, scalars, axes, limits or state machines must be exposed or held constant for the edit to have its intended effect? |
| Safety envelope | Could the change defeat a genuine protection, rationality check, fuel-delivery limit or mode constraint? |
| Alias integrity | Are there paired pointers, inverse tables, branch-specific copies or byte-equality assumptions? Is a shared slot actually correct? |
| Footprint | What are the exact bytes, descriptor cost and pointer-retargeting implications? |
| Static fallback | Is the Flash baseline safe and useful if no live edit is made, the logger is disconnected, or the RAM mirror is reinitialized? |

A descriptor is not approved solely because it is easy to mirror. Conversely, a high-value scalar should not be omitted just because it is not a visually prominent 2D / 3D map.

## 5. Candidate families to evaluate as functional groups

This is a prioritization register, not a final slot list or a declaration that every address below is ready to tune.

### A. Airflow and calculated load

Evaluate `0x0FEE0`, `0x094EE`, `0x097F4`, and `0x0913A` together with the relevant `0x10AF4` / `0x10B14` rationality path. Their roles are coupled but not interchangeable: `0x0FEE0` is an ADC4-conditioned operating / airflow lookup, `0x094EE` is a running-branch Q15 gain, `0x097F4` has broad calculated-load and downstream coordinate effects, and `0x0913A` is an upper-bound control. Do not describe `0x0FEE0` as a proven grams-per-second MAF transfer without the missing physical conversion evidence.

### B. Fuel and operating-state selection

Prioritize evaluation of `0x0A552` and `0x0AB22` as distinct major controls: `0x0A552` is a multiplicative correction with more than one consumer path; `0x0AB22` moves a rich-operation state boundary and is not a continuous AFR / lambda target. Assess enrichment schedules (including `0x09B1E`, `0x0A652`, `0x0EA90`, `0x0EBC8`, `0x0EBD8`, `0x0EBE8`) only after their enable conditions and delivered-fuel joins are closed. `0x0F692` / `0x09106` are conditional A/F feedback target / clamp controls, not assumed WOT targets.

### C. Ignition

Evaluate the selected warm ignition map (`0x09C2E` / `0x09DAE`) together with the active `0x0A0F2` advance ceiling and the separate mode / limit logic at `0x0E850`. Resolve Sport branch selection and the MBT-relative encoding before assigning live aliases or proposing values. Preserve the knock-status bit convention; it is not an extra timing bit. A live spark map without its effective active ceiling can give a false impression of usable timing authority.

### D. Driver demand, torque and throttle

Evaluate the complete chain, not only the large torque / throttle maps: target pedal surfaces `0x0D456` / `0x0D656` and their mirror relationships `0x121C4` / `0x123C4`; the Q16 blend path; `0x0D8D6`; paired `0x0CD56` / `0x11FC4); `0x0F3D6` / `0x0F3DE` TVO limit schedules; and related QH0 ceilings. Keep the paired surfaces synchronized and retain P2101 / ETC rationality. Do not impose a blanket 1:1 pedal-to-throttle curve or a guessed low-gear torque cap.

### E. Temperature and transient support

Consider `0x0A8A2`, `0x0A652` and other small support controls only where they materially improve the preceding groups and the target query / units are known. The transient family `0x0AC62`, `0x0ACA2`, `0x0ACE2`, `0x0AD22` remains four distinct candidate paths; stock byte equality is not semantic proof. Dashpot / idle surfaces need separate treatment because unresolved element-width, input and mode semantics make an unqualified live allocation premature.

## 6. Stage 2 live values are RAM-volatile: persistence boundary established

The static implementation audit is recorded in [`EVIDENCE/EL19A_STAGE2_RAM_RETENTION_AND_RESTORE_BOUNDARY_2026-12-31.md`](EL19A_STAGE2_RAM_RETENTION_AND_RESTORE_BOUNDARY_2026-12-31.md).

The current `A2` path has now been traced in the patcher source:

- `A2 02` writes 1 / 2 / 4 bytes to `ram_data_base + offset` in the RAM mirror. It does not write the Flash-backed page and does not invoke a Flash erase/program routine.
- The init hook checks the RAM header guard. If the guard is present, it skips reinitialization and preserves the mirror (warm-restart path). If the guard is absent, it copies Flash Page 1 into the mirror, verifies its build-time CRC, and publishes the guard.
- `A2 04` verifies the selected Flash page and then copies the entire page over the RAM mirror. All unsaved live edits are replaced.
- There is no `A2` Flash-commit command and no Stage-2 ECU nonvolatile save path in the current patcher.
- Whether the real vehicle retains RAM through an ordinary key-off interval is not established. The guard is itself in RAM. Full power removal / battery disconnect must be treated as loss of the live mirror unless an actual vehicle retention test proves otherwise.

**Conclusion:** live Stage-2 values are not inherently persistent across cold initialization. The current implementation must not be represented as writing permanent ECU calibration values.

### Required no-follow-up-flash solution

A true in-ECU Flash commit is not required if we implement and validate a host-side saved-profile restore path. The proposed workflow is:

1. At the shop, after live dial-in, read the active Stage-2 descriptor payloads from the RAM mirror and save a versioned profile tied to the exact patched-ROM hash, page index, descriptor manifest and payload layout.
2. On every connection after ECU initialization, verify the guard, active page, page size, page CRCs and descriptor map before restoring anything.
3. Replay the stored descriptor payloads using `A2 02`, then read them back with `A2 01` and verify exact payload equality.
4. Repeat the correct page-specific restore after every `A2 04` map switch, because page selection reloads the complete Flash baseline.
5. Keep Flash Page 1 as a safe, driveable Sport fallback whenever the host is not connected or restore verification fails.

The host profile save/restore controller is **not implemented yet**. It is now a required Phase-0/Phase-1 deliverable before the shop visit, not a future optional enhancement. Its transaction ordering must preserve paired tables and must refuse stale / mismatched ROM hashes, descriptor manifests, page CRCs or page indices. No live profile should be replayed against an unrecognized image.

Do not add speculative ECU Flash programming to the current CAN handler to solve this. A genuine Flash-commit route would require a separate target-side flash-service safety analysis and validation.


## 7. Immediate work sequence

1. Build a complete Stage 1 inventory split into (a) Flash-only changes, (b) initial Flash baselines for Stage 2 mirrors, and (c) hold-stock / do-not-touch items. For every proposed static change, record the exact runtime effect, uncertainty and reason it is robust without a later flash.
2. Build a Stage 2 candidate matrix using the criteria in §4. Start with the highest-leverage coupled families in §5 and include exact descriptor byte cost, aliases and companion dependencies.
3. Implement and test the host-side Stage 2 profile save / restore controller in §6 before the shop visit. It must restore after cold initialization and map switch, verify readback, and leave the safe Flash baseline active if validation fails.
4. Only after those steps, revise the 19-descriptor draft. Keep spare bytes / indices where an unresolved but potentially essential dependency remains; do not freeze aliases or the final manifest prematurely.
5. Do not invent cell values in the plan. Final values require the appropriate target data and measurement strategy; the final baseline must remain safe without live edits.

## 8. Boundaries retained from the controlling Sport correction

- Sport remains the sole active calibration-development priority; Normal and Ludicrous are deferred derivatives.
- 7,000 rpm remains the absolute engine-speed ceiling. The real soft-throttle intervention is still to be identified; `0x102E6` is not established as that limiter.
- Retain genuine knock, thermal, fuel-delivery, MAF, ETC and misfire protections.
- No generic WOT AFR values, blanket spark offsets, blanket pedal linearization, arbitrary airflow rationality increases, or unsupported donor engineering units are to be promoted as target calibration facts.
- The Stage 1 / Stage 2 strategy does not constitute a finished tune, an approved descriptor manifest, or authorization to flash unmeasured calibration values.
