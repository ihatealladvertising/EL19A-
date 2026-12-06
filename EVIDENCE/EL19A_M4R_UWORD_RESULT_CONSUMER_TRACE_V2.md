# EL19A M4R-Quarantined UWORD Curves — Final Result-Member Consumer Trace V2

**Date:** 2026-12-06  
**Parent:** WO90043  
**Disposition:** LIVE-READ CONFIRMED; PHYSICAL SEMANTICS UNRESOLVED. No calibration promotion.

## Scope

This V2 continues the target-side caller trace in `EL19A_M4R_UWORD_TARGET_CALLER_TRACE_V1.md`. It follows the result words returned by the four selected table-call uses in `sub_8D510` and verifies that later routines actually read and reuse the result members within the same runtime structure based at `FFFF2150`.

## Direct read consumers

| Runtime result member | Originating map call | Later reads | Observed use |
|---|---|---|---|
| `FFFF2150+0x5BA` | `0x10AF4`, call PC `0x8E24E` | `0x8F2FC`, `0x9002C` | Read as UWORD, combined with another indexed UWORD to form an updated 32-bit array value; later copied to secondary GBR frame member `+0xEC` |
| `FFFF2150+0x5BC` | `0x10B14`, call PC `0x8E2B4` | `0x8F338`, `0x90032` | Read as UWORD in a parallel indexed-array path; later copied to secondary GBR frame member `+0xEE` |
| `FFFF2150+0x5CA` | `0x10AF4`, call PC `0x8E112` | `0x8F956`, `0x8FB06`, `0x8FFCA` | Read and squared for subsequent indexed-array calculations; also copied through stack staging and then to GBR frame member `+0x100` |
| `FFFF2150+0x5CC` | `0x10B14`, call PC `0x8E17C` | `0x8FA46`, `0x8FABE`, `0x8FAFC`, `0x8FFCE` | Read in a parallel indexed-array path, saved to stack staging and copied to GBR frame member `+0x102` |

The consumers at `0x8F2FC`, `0x8F338`, `0x8F94C`–`0x8FB0E` access `FFFF2150` directly through literal base references. The later block sets `r11=FFFF2150` at `0x8FEC8` and keeps that base while copying the structure. In particular, `0x8FFCA/0x8FFCE` copy `+0x5CA/+0x5CC` to GBR-relative frame slots `+0x100/+0x102`, and `0x9002C/0x90032` copy `+0x5BA/+0x5BC` to `+0xEC/+0xEE`.

## What this proves — and what it does not

- All four result members are live runtime state and have post-lookup consumers.
- The two data vectors remain distinct runtime fields despite their identical 16-point target payloads: `0x10AF4` supplies the `+0x5BA/+0x5CA` results and `0x10B14` supplies `+0x5BC/+0x5CC`; the two query/coefficient paths for each table remain distinct.
- The result members feed subsequent indexed-array processing and are copied into another working frame. The trace has not reached an unambiguous actuator command, named physical quantity, engineering-unit conversion, or externally defined output endpoint.
- This downstream use does not corroborate the M4R donor labels `ip_tia_mes` or `Ctp_tco_dec_sta_fim`, nor does it justify time, temperature, speed, airflow, torque, or percentage scaling.

## Disposition

Keep `0x10AF4` and `0x10B14` as separate raw UWORD 16-point candidates in V8. Preserve their existing explicit raw axis and data declarations. Do not merge the byte-identical vectors, rename them using M4R metadata, or alter cell/axis conversions. The result paths are sufficiently traced to classify them as active target-read/consumed calibration surfaces, but not sufficiently identified to give a physical calibration meaning.

No ROM, XML, work-order owner, or work-order lifecycle status was changed by this V2.
