# WO90258 Population A — sink-first discovery checkpoint V2

**Status:** PARTIAL / IN_PROGRESS. This checkpoint records a first independently discovered sink tranche and its backward input inventory. It is not a completed sink census, not an A/B join, and not a whole-ECU completeness claim.

## Target and source pins

- Target: `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Pinned annotated LST: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`.
- LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`, recomputed from the materialized file before tracing.

Discovery was performed against the pinned target listing and peripheral/diagnostic endpoints. No V19 axis, XML object, variant difference, donor match or scanner candidate was used to define these first roots.

## Population A artifacts published

1. `EVIDENCE/EL19A_WO90258_CONSUMER_SINK_INVENTORY_V1.tsv` — 3 initial sink roots.
2. `EVIDENCE/EL19A_WO90258_CONSUMER_INPUT_DEPENDENCY_MATRIX_V1.tsv` — 45 input/dependency rows, including lookup-independent and non-lookup inputs.
3. `EVIDENCE/EL19A_WO90258_POPULATION_A_ROM_SOURCE_INVENTORY_V1.tsv` — 11 reachable ROM/literal source entries from the first root tranche.

All three are partial inventories. The sink/input row counts are not coverage percentages because the complete sink and consumer denominators have not yet been established.

## First independently discovered sink roots

### PA-SINK-0001 — ATU-II per-channel compare scheduling

- `sub_4A876` passes R4 = `U8[FFFF100E]` and R5 = `FFFF1276` to `sub_28794`.
- `sub_28794` iterates four channel bits, reads `U16[FFFF1276+2*ch]`, calculates compare updates and writes `U16[FFFFF640+2*ch]` at `0x2886C`; it updates the DSTR channel word at `0x28882`, effective address `FFFFF666`.
- The pulse-width words are generated separately: `sub_4A784` reads/interacts with per-channel and shared RAM state, writes an intermediate `U16[FFFF126E+2*ch]`, calls `sub_543CC`, and writes the shaped word `U16[FFFF1276+2*ch]` at `0x4A866`.
- The immediate per-channel scheduling mask is `FFFF100E`, produced/updated in `sub_4A912`. `FFFF1C70` is not the direct early-skip mask: V9's target erratum establishes that it selects an alternate compare compensation path involving `U16[FFFF1D04]`. Do not revive the older “FFFF1C70 directly skips the pulse” description.
- The input matrix follows two separate branches: (1) channel-mask qualification through `sub_4B3AA` and `sub_4A912`, and (2) per-channel pulse-width calculation/shaping through `sub_4A784` / `sub_543CC`.
- Reachable ROM inputs discovered in these branches include `0x088CE`, `0x088F8`, `0x0E21A`, `0x0EA8C`, and the four-word coefficient block `0x093DA..0x093E1`. Their cross-ROM equality/difference status has not been tested and is not used for discovery.
- This proves target timer-compare scheduling from the pulse-width words. External harness pin/load mapping is not claimed from the compare-register writes alone.

### PA-SINK-0002 — ignition-timing-driven ATU-II channel-11 compare scheduling

- `sub_470CC` calculates a timing byte using ROM constants and target state, stages it at `U8[FFFF85CB]), and calls `sub_27720`.
- `sub_27720` reads timer/state inputs and writes channel-11 GR compare values at `FFFFF5C4` (`ATUII_GR11B_W`, PC `0x27860`) and `FFFFF5C2` (`ATUII_GR11A_W`, PC `0x278DA`). At `0x27868` it writes `FFFFF5CA` (`ATUII_TSR11_W`), not TIER11 at `FFFFF5CC`.
- The target code connects ignition-timing computation to timer-11 compare scheduling. External coil pin/load mapping remains separate from this register-level observation.
- Reachable ROM bytes include `0x0841D`, `0x08E5B`, `0x08435`, `0x086F1` and `0x08A9B`. Their identity across ROM variants has not been tested.

### PA-SINK-0003 — Mode 01 PID 0x44 diagnostic response

- The handler writes PID byte `0x44` and two response bytes to the caller-provided diagnostic buffer.
- The 16-bit result uses `U16[FFFF1C7A]`, `U16[FFFF1C9A]` and the U16 literal-pool constant `0x0E5B`, followed by division via `sub_21BE4` and a U16 clamp.
- The diagnostic response is an externally visible software sink, not an actuator. The upstream writers of both RAM words remain unresolved in this tranche.

## What the first input inventory establishes

The matrix deliberately includes inputs that would not appear as RomRaider axes:
- The `sub_4A912` channel selector, `FFFF1C70`, `FFFF13D5`, `FFFF1038`, per-channel `FFFF119C+2*ch`, and the computed-address read `U16[FFFF1000 + (U8[0x088CE]*128 + 0x16)]`.
- The `sub_4B3AA` mode/state inputs, its use of `FFFF84E4`, and conditional ROM threshold/index sources.
- The `sub_4A784` multiplier/selector/state words `FFFF124C`, `FFFF1247`, `FFFF1DD2`, `FFFF12F8`, `FFFF127E`, `FFFF126E+2*ch`, `FFFF134E), and `FFFF1D6E`.
- The `sub_28794` alternate compare input `FFFF1D04), channel status and ATUII peripheral state.
- The timer-11 routine's mode/status flags, timer state and RAM values, beyond the timing lookup input itself.

This makes the current sink-first pass materially broader than an axis-only/helper-only census. It does not yet prove the full provenance of those state words; each untraced writer remains explicitly unresolved.

## Separate populations and deferred join

- **Population A:** 3 initial sinks, 45 input/dependency rows and 11 reachable ROM/literal entries so far. All three inventories are explicitly partial.
- **Population B:** retain the original V19 denominator of 158 active non-`[CONST]` raw axes, with 117 constant raw axes and 90 already physical axes kept outside that denominator as before. Continue its separate per-axis/per-callsite census.
- **A/B join:** **not performed yet**. It must wait until the Population-A sink/consumer envelope and input/source inventory are sufficiently enumerated to make unmatched and unconsumed classifications meaningful. The first three sinks are not a complete sink denominator.
- Cross-ROM equality/difference classification is also deferred until after target reachability has recorded the sources. No shared or byte-identical classification is asserted yet; reachable objects are retained whether or not they differ.

## Remaining gaps and next action

1. Continue sink-root discovery from the remaining target peripheral registers, port writes, interrupt/callback output paths, software command/state destinations and externally visible protocol responses in the pinned LST. Do not start by enumerating the 158 V19 axes.
2. Expand every newly found root into its complete consequential consumer/call-path set, including indirect calls, callback tables and computed-pointer paths where resolvable.
3. For each root already recorded, continue upstream through the known helper boundaries (including `sub_4B3AA`, `sub_803EC`, `sub_25D36`, `sub_5425C`, `sub_543CC`) to enumerate all contributing RAM, hardware, constant, selector and conditional inputs; retain exact unresolved producers.
4. Once Population A has an independently stated sink/consumer/input denominator, continue Population B as a separate read-only reconciliation and build the bidirectional A/B join.
5. Only after that join should new address-specific source WOs be considered.

No XML, ROM, LST, A2L, V19 reader-source, manifest, scanner or calibration-definition files were changed. WO90258 and parent WO90232 remain IN_PROGRESS.
