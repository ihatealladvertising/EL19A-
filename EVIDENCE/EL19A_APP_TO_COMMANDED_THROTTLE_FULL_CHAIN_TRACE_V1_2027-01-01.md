# EL19A APP-to-Commanded-Throttle Full Software-Chain Trace V1

**Date:** 2027-01-01  
**Disposition:** RECORD_ONLY — target-software chain closure; no calibration values or binary changed.  
**Target:** stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned disassembly:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Result

The software chain is now joined from APP capture through plausibility arbitration, 0..800 normalization, pedal progressivity/ratio selection, weighted pedal-demand surfaces, torque request/arbitration, QH0/target-TVO processing, filtering, commanded throttle state, actual TPS acquisition and command/monitor discrepancy checks.

**Closed to:** software-commanded throttle and monitor state.  
**Still open:** the physical/electrical connection from those RAM command values to an SH7058 PWM/GPIO/ATU output, H-bridge, external controller, connector or throttle motor. No motor duty, blade angle, polarity or physical output pin is assigned.

This supersedes the earlier description of a broadly unresolved APP/ETC software chain and resolves the alleged `sub_6B484` decoder gap at `0x6B49E`.

## 2. APP acquisition, arbitration and normalization

- `sub_25220` calls `sub_2AA64(0x16)` for ADC2 AN22. APS2 is shifted right by three into 10-bit form and stored at `U16[FFFF2CAC+2]`. `loc_64BDC` / `sub_64BE6` forms `FFFF9938 = U16[FFFF2CAC+2] << 1` and `FFFF9936 = FFFF9938 - U16[FFFFB2E4]`; `FFFFB2E4` is APS2 PID 0x4A. APS1 is separately processed from ADDR1 into `FFFF9932/FFFF9934`.
- `sub_6502C` (scheduler PC `0x217C8`) performs fault/plausibility arbitration: negative candidates floor to zero; `FFFF1E64.bit7` selects APS2 substitution; `FFFF1E63.bit0` selects min(APS1, APS2); the selected value is bounded by `FFFF10FC` and fault bits `FFFF860D.bit3`, `FFFF8602.bit7`, `FFFF864A.bit7`, `FFFF3617.bit4`, `FFFF3619.bit7/bit6`. The clamped raw state is `FFFF9858), then `sub_20DCE` snapshots working state through `FFFF9854` and `FFFF9860+0x18 = FFFF9878`.
- `sub_65174` subtracts learned closed-pedal floor `U16[0x942E]` (stock deadband -6), applies the cap (`0x071A` or `ROM[0x8380]` under `FFFF1E47.bit3`), then scales by `0x320/U16[0x91B4]` (800/727) into 0..800 at `FFFF992E`. It also calculates `FFFF992C` using `0x2D7/0x49`, derives positive slew delta `FFFF8542), and updates idle/WOT transitions using `0x918E=800` and `0x9196=984`.

## 3. Pedal progressivity and ratio network

### 3.1 Blend coefficient and map

`sub_6F230` (`0x6F230..0x6F494`) calculates U8 `FFFF2462` (`FFFF2150+0x312`) from the `0xE5C0`, `0xA3C2` and `0xA092` source paths. When `U8[FFFF8CC1].bit5=1`, it overrides the result with `U8[FFFF850F]`.

In `sub_6F69E` (`0x6F6B4..0x6F6E8`), stock `ROM[0x8405]=0x0C` has bit 7 clear, so the ECU interpolates `0x0C3D6` via `sub_22CF8(0x0C3D6,0x0FE20,U8[FFFF2462],FFFF84EA)` and writes `FFFF28E6`. The alternate fixed `U16[0x965C]=0x8000` Q15-unity branch is not selected on stock.

### 3.2 Normal/alternate curve-pair selection

`FFFF1E13.bit3` selects the pair evaluated by `sub_22F80(...,0x109B4,FFFF9878)):

- Bit clear: `0x10206` → `FFFF2B4E`; `0x10226` → `FFFF2B50`.
- Bit set: `0x10CC2` → `FFFF2B4E`; `0x10CE2` → `FFFF2B50`.

`sub_6F768` blends A and B as `(A*(0x8000-blend)+B*blend)>>15`, using `FFFF28E6).

### 3.3 Conditional gain, ramped scalar and final normalized demand

When `FFFF8617.bit3` is set, the blended curve is multiplied by `0x10246` into `FFFF29AC); otherwise Q15 unity `0x8000` is used. The result is then multiplied by `FFFF28F8), produced from `0x10A34` by `sub_6F5E8) and ramp state `FFFF28FA`. The ramp step is `U16[0x9684]=0x0600`; gates include `FFFF1E07.bit4`, `FFFF8617.bit3`, `FFFF1E13.bit3`, `ROM[0x8405].bit6` and `FFFF34D1.bit7`.

The result is clamped to 0..0x320. When `FFFF9878>=0x320`, the high-pedal override uses `FFFF278A), or `FFFF278C` when `FFFF355E.bit3` is set. The final value is written to `FFFF1000).

### 3.4 Mirror and auxiliary curves

The mirror task at scheduler slot `0x21898` takes `FFFF1026` through `sub_6EB68 → sub_6F8EC), uses `0x11944` in `sub_6F958), and reaches mirror weighted-demand maps `0x121C4/0x123C4`.

Other proven auxiliary paths:
- `0x09F7E` in `sub_6F542): `FFFF9878>>2` and `FFFF84EA>>3` contribute to `FFFF27D0`.
- `0x10EAA/0x10ECA` in `sub_7004E): indexed by `FFFF854A), subtracted into `FFFF2A72/FFFF2A74`.
- `0x0BB56/0x104EC` in `sub_703A8): use `FFFF3472) and write `FFFF2460/FFFF24E6).
- `0x10954` is gated by `ROM[0x8405].bit0). Stock bit 0 is clear, so `sub_6FBF6` bypasses it in favor of `0x0CD56`.

## 4. Weighted pedal-demand surfaces

At scheduler slot `0x21894`, `loc_66DF6` in `loc_6ECF0` reads `FFFF1000` and `FFFF84FE), evaluates `0x0D456` to `FFFF10C6` and `0x0D656` to `FFFF10C8), and blends them with `0x10286`. The blend index is `FFFF16C2), or `FFFF84FE` when `FFFF99E7.bit0=1`; the result is written to `FFFF158C`.

The independent mirror task at `0x21898` uses `FFFF1026`, mirror blend `0x11944), and weighted mirror surfaces `0x121C4/0x123C4). Keep the primary/mirror dependency structure intact in any edit analysis.

## 5. Driver torque, operating torque and arbitration

- In `loc_6C450` (`0x6BB0C..0x6BB50`), `FFFF1000` indexes `0x0C756` and `0x0C956); each result is centred by subtracting `0x8000` into `FFFF1570/FFFF1572`. `0x6C660` separately walks `0x0C756) in reverse for inverse torque-to-demand lookup.
- Operating torque map `0x0D8D6) is queried using `FFFF12EC` and `(FFFF85AC<<5)-0x1000`; its centred result is written to `FFFF154A) (`FFFF1054+0x4F6`).
- `loc_67388` runs at scheduler slot `0x218D0`. Stock `ROM[0x8CD3]=0x80` and `ROM[0x87C8]=0x00` select `sub_67C96). `sub_6758C` evaluates `0x102E6` at `0x6766E` into `FFFF2B8C), alongside `sub_679D0`, `sub_676CC`, `sub_677EA`, `sub_678CA`, and `sub_67AC8`.
- Min/max arbitration across `FFFF2B8E/2B8C/2B8A/2BAE/2B98/2BA6) passes through `sub_672C4) and upper bounds `FFFF2BAA`, `FFFF1652), and `FFFF1658` (QH0 PI output), yielding `FFFF2B7C). It is re-arbitrated with `FFFF245E` and `FFFF3470` into `FFFF1642), then bounded by `FFFF2B7A) into `FFFF1644`.

**`0x102E6` is read and participates in stock torque arbitration, but its stock payload is eight `0xFFFF` no-cap sentinels. It is not the 7,000-rpm soft rev limiter.**

## 6. Target throttle processing, filter and QH0 PI

`sub_6FADC` adds `FFFF1D4E+FFFF1D54` into `FFFF2B76), evaluates `0x0CD56), adds `0x8000), and writes `FFFF3472). `sub_6FBF6` converts `FFFF13D8) with `0x0CD56` on stock because `ROM[0x8405].bit0=0`.

`loc_68D94` (scheduler slot `0x218E4`) executes `sub_690C6(FFFF13D8)), arbitrates `FFFF1FFC`, `FFFF99F7.bit2` and `FFFF161A/1612/1610/1616`, uses `0x1100A/0x10EEA` and above `0x3E` also `0x1104A/0x10F2A), applies `FFFF13D8` scaling, `ROM[0x8F67]=0x48), and the `0x0F712) floor, then writes `FFFF14C8` at `0x690B4`.

At scheduler slot `0x218D8`, `loc_660CC/sub_660F2` compute `FFFF14FA-FFFF150C) into `FFFF1198) through inverse `0x0CD56). `sub_661D6..sub_66B58` produce filtered target `FFFF150C) and signed/scaled state `FFFF163A); `loc_66BB8` handles pedal-transition state in `FFFF1F9A).

`loc_6B918) runs at scheduler slot `0x218B4` on the stock branch (`ROM[0x8CD3].bit7=1`). `sub_6B484) evaluates `FFFF850C) against `U16[0x9750]=2000), updates I-term `FFFF165A), and writes `FFFF1658). The bytes at `f501.bin[0x6B49E:0x6B4A0]` are `C8 80`, decoding as `tst #h'80,r0` on `FFFF864A.bit7`; this is not a backend decode gap. `loc_6B53C) combines `FFFF1458/145C/1652/1658) through `0x0CD56) into `FFFF1D4A/FFFF3476).

## 7. Software command endpoints

- `loc_67070` (scheduler `0x218E8`) interpolates `0x10F8A/0x0F712) at `FFFF14C8), shifts right two and writes `FFFF33EC). `sub_20DCE) snapshots this to `FFFF33E4`; `loc_38A2C) logs it in the 10-word ring `FFFF169E..FFFF16B0`.
- `loc_65724` (scheduler `0x219B0`) maps `FFFF1630) and `FFFF10CC` through `0x10F8A/0x0F712). `FFFF10CC` derives from `0x100BE+0x100DE), capped by `FFFF10CA). Under the documented enable gates it adds `FFFF1630+FFFFB5C0), then applies `0x0F3D6 × 0x0D`, `sub_228F0(0x5C/0x5D)), and `U16[0x957E]=0x0221), before writing `FFFF33EA). `sub_20DCE) copies it to `FFFF33E2), which is OBD PID 0x4C; `sub_6595C) also copies it to `FFFF2AB0`.

These are software command states, not proven PWM duty, motor voltage or blade angle.

## 8. Actual TPS and command/monitor reconciliation

TPS2 uses ADC AN23 through `sub_2AA64(0x17)), shifts by three, inverts as `1024-raw` in `loc_39BD4), offsets with `U16[FFFFB346]), and writes `FFFF99B8) (OBD PID 0x47). TPS1 uses ADDR1 (`FFFFF802)), shifts by three, and writes `FFFF99B4) (CAN PID 0x11); arbitration via `FFFF1E6B.bit1/bit0` and `FFFF1E6C.bit7` gives selected `FFFF99B0/FFFF99AE). `sub_65548) computes tracking state `FFFF84BD = clamp_u8(max(0,FFFF99B0-U16[FFFF2150])×0x505B>>16)`.

`loc_694CA) converts `FFFF177C` through `0x12CBE/0x12BDE` and `0x12B9E/0x12C7E`, then writes `FFFF1754). When `U8[FFFF92A4]=1`, `sub_82820) calculates `FFFF2422=abs(FFFF14C8-FFFF1754)`; differences above `0x38` set fault state at `FFFF38DF+0x12A) and feed back into `sub_6B236). A separate check compares `FFFF33EA` with `FFFF33F2` against `0x6D); `sub_689BA) also feeds `FFFF33EA` through `0x0F712/0x10F8A) into `FFFF1580`.

Keep the domains separate: `FFFF99B0/FFFF99AE` are actual TPS sensor/arbitrated states; `FFFF1754` is a converted monitor state; `FFFF14C8`, `FFFF33EC` and `FFFF33EA` are software command values.

## 9. Negative hardware boundaries

- The examined `sub_BE2B8/sub_BE352` (ATUII_BFR7B_W / timer 7A), `sub_3B2B0`, `sub_24F42) and `sub_25A08), plus the SH7058 MMIO census, do not establish a write from `FFFF14C8`, `FFFF33EC) or `FFFF33EA/FFFF33E2) to an ATU PWM register, GPIO pin, SCI, HCAN1 or H-bridge.
- `FFFF1820` in `sub_36E02) is MAF lead/lag state, not TPS feedback.
- SCI2 `sub_5E90E) is external SPI EEPROM (`0x03)), not a throttle driver IC.
- `0x23F9A/0x70F76 (+0x474)` index `FFFFA7EC` (base `FFFFA378)), not `FFFF14C8`.
- HCAN1 RX/TX traces do not establish an external ETC command bus.

## 10. Remaining gaps

The software chain to commanded throttle and monitor state is closed. The physical/electrical actuator join remains unresolved. The separate 7,000-rpm high-side soft throttle intervention also remains unresolved: `0x0F3D6/0x0F3DE) are low-range TVO schedules ending at 3,200 rpm (query saturation at 6,375 rpm), not the 7,000-rpm intervention. The 0x102E6 table is a stock no-cap torque-arbitration input, not the soft limiter.

**Final classification:** `APP_TO_SOFTWARE_COMMANDED_THROTTLE_AND_MONITOR = TARGET_CLOSED_END_TO_END`; `THROTTLE_ACTUATOR_HARDWARE_JOIN = UNRESOLVED`; `7000_RPM_SOFT_LIMITER = UNRESOLVED`.
