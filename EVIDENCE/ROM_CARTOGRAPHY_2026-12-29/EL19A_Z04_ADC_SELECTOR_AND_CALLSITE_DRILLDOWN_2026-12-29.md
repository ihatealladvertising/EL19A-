# EL19A Z04 ADC selector and callsite drill-down

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / bounded shared-helper analysis  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Zone anchor:** Z04 `sub_2AA64`.

## 1. Result

`sub_2AA64` is confirmed as a selector-driven ADC acquisition primitive used from Z02, Z06, Z10, and Z11. The helper’s generic mechanics are established, but the current evidence does not provide a complete selector-to-hardware-register matrix. Physical signal names must therefore remain caller-specific and unresolved.

## 2. Proven helper contract

```text
r4 selector
    → selector-dependent ADC register path
    → configure/start conversion
    → poll ADC completion/status
    → clear control/status state
    → return zero-extended UWORD sample in r0
```

One explicit branch reaches `ADCR2_B` at literal address `0xF859` and polls the associated `0x80` status/control bit. That branch proves the hardware acquisition role. It does not prove that all selector values use `ADCR2_B` or that all callers sample the same physical channel.

## 3. Callsite census

### Z02 callers — `0x252A4–0x253A6`

The Z02 cluster calls the helper from interrupt-side/shared acquisition logic. The immediate caller-side scaling and destination must remain separate from the Z04 helper contract. No physical sensor identity is promoted here.

### Z06 callers — `0x39D2C`, `0x39D3E`, `0x39DC6`, `0x39E0C`

These callsites sit in the airflow/throttle-conditioning zone. Their presence supports an acquisition-to-conditioning relationship, but does not by itself identify MAF, throttle, pressure, or another input. Each callsite requires its own selector, returned-sample transform, and destination trace.

### Z10 callers — `0x525A2`, `0x525B4`

These callers sit inside the load/coolant/enrichment corridor. The helper call is acquisition infrastructure; the physical meaning must come from the caller’s immediate destination and subsequent arithmetic, not from zone proximity.

### Z11 callers — `0x536BC`, `0x536D8`

These callers sit inside per-channel fuel shaping and timer logic. The helper call must not be assumed to be an injector or fuel-channel measurement without a caller-side source and consumer trace.

## 4. Current matrix status

The known census is structurally complete at the callsite-cluster level, but the following fields remain open for all listed callers:

- selector source and concrete selector value/domain;
- selector-to-ADC register mapping;
- completion/status bit for the selected register path;
- returned sample destination;
- caller-side scaling and filtering;
- physical signal and engineering units;
- later control or diagnostic consumer.

This is an intentional stop boundary. It prevents the explicit `ADCR2_B` branch from being generalized to the entire helper.

## 5. Recommended next extraction

For each callsite, inspect the immediate pre-call and post-return windows and record:

1. the instruction that defines `r4`;
2. whether `r4` is constant, table-derived, or runtime state;
3. the first RAM or register destination for returned `r0`;
4. any shifts, masks, signed extension, or filtering;
5. the first consequential consumer;
6. whether the callsite is acquisition, correction, diagnostic sampling, or unresolved.

The resulting matrix should be upgraded only when each row has target-side evidence. Donor A2L names can be retained as hypotheses but must not fill missing target fields.

## 6. Non-changes

No ROM bytes, listing, calibration XML/XDF, axes/scalings, zone boundaries, or work-order lifecycle was changed. No physical sensor label was promoted.
