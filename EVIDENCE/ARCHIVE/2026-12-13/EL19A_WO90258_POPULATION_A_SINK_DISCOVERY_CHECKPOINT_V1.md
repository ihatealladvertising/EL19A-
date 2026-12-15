# WO90258 Population A — sink-discovery checkpoint V1

**Status:** PARTIAL / IN_PROGRESS. This is the first sink-derived tranche, not the completed Population-A sink inventory and not a system-wide coverage claim.

**Target pins**
- ROM: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Pinned annotated LST: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`.
- LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` (recomputed from the materialized source before this pass).

## Discovery method and first roots

Population A was started independently from the target disassembly and consequential output paths, not by selecting V19 axes or variant-diff roots. The initial scan examined hardware peripheral-register definitions and their target code references, then traced backwards from identified timer compare writes and an externally visible diagnostic response.

Three initial roots are recorded in `EL19A_WO90258_CONSUMER_SINK_INVENTORY_V1.tsv`:

1. **ATU-II per-channel compare scheduling:** `sub_4A876` passes the per-cylinder fire mask `U8[FFFF100E]` and pulse-width base `FFFF1276` to `sub_28794`. That routine iterates four channel bits, reads `U16[FFFF1276+2*ch]`, updates timer compare word `U16[FFFFF640+2*ch]`, and updates the ATU-II DSTR control word. The pulse-width words are produced by the four-channel calculation/shaping loop at `0x4ACF4..0x4AD3A`, including `sub_4A784` / `sub_543CC`. The hardware channel's external pin/load is not independently identified here.

   **Erratum protection:** `U8[FFFF1C70]` is not itself the direct per-cylinder early-skip mask in `sub_28794`. The immediate loop-selection mask is `U8[FFFF100E]` (passed as R4 and used as R11). `FFFF1C70` selects an alternate compensation/state path involving `U16[FFFF1D04]`; the V9 erratum explicitly withdrew the earlier direct-skip interpretation. Do not restore the older wording.

2. **Ignition-timing-driven ATU-II channel-11 compare scheduling:** `sub_470CC` computes a timing byte and calls `sub_27720`; the latter writes the channel-11 GR compare words at `FFFFF5C2` and `FFFFF5C4` and updates associated timer control/status. This is a target timer-register endpoint associated with the ignition timing path. The external coil pin/load assignment is not independently demonstrated in this checkpoint.

3. **Mode 01 PID 0x44 diagnostic response:** the target handler emits the PID byte and two result bytes into its caller-provided response buffer. Its local formula uses `U16[FFFF1C7A]`, `U16[FFFF1C9A]` and divisor `0x0E5B`. This is an externally visible diagnostic sink, not an actuator.

## Explicit limits

- These three rows are an initial root sample, not an exhaustive scan of every peripheral, port, interrupt, callback, actuator, diagnostic and control sink in the target.
- No complete sink/callsite denominator is established yet.
- The injector-timer and ignition-timer register writes establish target peripheral scheduling, not by themselves the physical harness pin/load mapping.
- The complete input dependencies of all three roots are not enumerated. Known inputs and untraced branches are separated in the matrix; subsequent work must expand each dependency, including non-lookup inputs.
- No V19 XML axis or variant difference was used to discover these roots. No XML, ROM, LST, A2L, reader-source, scanner or calibration-definition files were changed.
- Population B remains the separately defined 158 active non-`[CONST]` V19 raw axes. This checkpoint makes no A/B join and does not claim any of those roots are the entire system input space.

## Next Population-A action

Continue from the remaining target peripheral and software command/state sinks, not from the known map cohort. Expand sink families and their consumer paths independently; add each newly established root and its exact output register/first consequential consumer to the sink inventory. For each root, enumerate all lookup and non-lookup inputs, then trace provenance to actual ROM/hardware/constant sources before performing the Population A/B join.

