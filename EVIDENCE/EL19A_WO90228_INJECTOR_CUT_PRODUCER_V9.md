# WO90228 V9 — RPM-gated status-chain and ATU compare-path erratum

**Date:** 2026-12-07  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH705822N, big-endian, 1 MiB  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Disassembly:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, 27,045,080 bytes, MD5 `99635224d16ab7705445e27bf233e549`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**RAM xref:** `EVIDENCE/WO65118_ram_byte_bit_xref.tsv`, blob `2665ee62669ddcc141c1f659c0a1d4ac2cdaf423`.

## 1. Erratum to V8: what `FFFF1C70` does in `sub_28794`

The V8 wording that a set bit in `U8[FFFF1C70]` directly “skips firing that cylinder's hardware DCNT8x pulse” is **not supported by the instructions** and is withdrawn.

At `sub_28794` (`0x28794..0x288AA`):

- The loop iterates channel masks `r2 = 1,2,4,8`. The actual early channel skip is `tst r2,r11` at `0x287CA` followed by `bt loc_28884` at `0x287CC`. That decision uses the **caller-supplied `r11` channel-selection mask**, not `FFFF1C70`.
- `U8[FFFF1C70]` is loaded at `0x287D0` and intersected with `r11` at `0x287D2`. When the intersection is nonzero, control branches to `loc_287E2`; it does **not** branch to the loop-skip at `loc_28884`.
- The `loc_287E2` branch loads `U16[FFFF1D04]` into the channel arithmetic and marks the corresponding per-channel state in `U8[FFFF1054+0x55B]`. The subsequent `ATUII_DSTR` test and threshold/subtraction arithmetic determine the compare increment before the write at `0x2886C`.
- The same `FFFF1D04` branch can also be reached through the per-channel state byte even when the `FFFF1C70` bit is not set. Thus `FFFF1C70` is one selector into an alternate channel-compare path, not a proven standalone skip/cut command.

The MMIO census identifies `0xFFFFF640` as `ATUII_DCNT8A_W`, with the loop stepping the compare-register pointer by two bytes. This establishes ATU-II compare-register activity; it does **not**, by itself, identify the external pin/load as an injector or prove that the resulting compare arithmetic suppresses a pulse.

**Corrected disposition:** retain the `FFFF1C70` writer/reader chain as a target-proven channel-control input to ATU-II compare scheduling. Do not call it a proven injector-cut bitmask or claim a per-channel pulse skip until the compare-to-output behavior is established.

## 2. Exact writer at `0x47C5C`: DTC-gated low-speed / engine-speed status encoding

The unique direct static writer in the pinned RAM byte/bit xref is `sub_47988` at `0x47C5C`, `mov.b r0,@(4,r6)` with `r6=FFFF1C6C`. The effective destination is `FFFF1C70`.

The call chain at `0x47C2C..0x47C50` calls `sub_491BC`, `sub_4951C`, `sub_49780`, `sub_497BC`, and `sub_496FA`. For the final byte written at `0x47C5C`, the decisive value is the return from `sub_496FA`:

1. `sub_496FA` calls `sub_228F0` with DTC slot `0x5E` (slot 94). If the slot-reader returns zero, `sub_496FA` returns zero.
2. If slot 94 is present, `sub_496FA` ORs the returns of `sub_49722` and `sub_49764`.
3. `sub_49722` reads `U8[FFFF85A9]`. It compares that coordinate with `0x2B,0x2C,0x2D,0x2E,0x2F,0x30` and returns the corresponding status code:
   - query below `0x2B`: `0`
   - `0x2B`: `1`
   - `0x2C`: `5`
   - `0x2D`: `7`
   - `0x2E`: `15`
   - `0x2F`: `31`
   - `0x30` or greater: `15`
4. `sub_49764` reads `U8[FFFF8531]` (the VSS snapshot query) and `U8[FFFF850E].bit2`. It returns `0x0F` only when the VSS query is `<=2` and bit 2 is set; otherwise it returns zero.
5. The call at `0x47C4E` targets the five-instruction helper at `0x497D8`. Although the listing labels these bytes as `.sdata`, they decode as two adds, a move, RTS, and the low-nibble mask in the RTS delay slot. The caller supplies the `sub_496FA` return in both `r4` and `r5`, and `r6=0`. Therefore the value written is:
   `FFFF1C70 = (2 * sub_496FA_return) & 0x0F`.

For the normal-speed branch where `sub_49764` returns zero, the resulting written values are therefore `0x00` below the first `0x2B` band, `0x02` at `0x2B`, `0x0A` at `0x2C`, and `0x0E` from `0x2D) upward. The low-speed/bit-2 branch of `sub_49764` forces the OR result to `0x0F`, which becomes `0x0E` after the final doubled low-nibble operation.

## 3. Correct physical scale of the `FFFF85A9` thresholds

The previously circulated `200 RPM/LSB` interpretation is withdrawn. The exact SH-2 delay-slot lineage is:

- `sub_34476` computes `U16[FFFF8596]` from `0x02DC6C00 / U32[FFFF85E4]`, subject to the `FFFF99E9.bit3` gate.
- In `sub_3470C`, `r13 = U16[FFFF8596] >> 3` is stored at `FFFF85CE` (PC `0x3472C`).
- The routine shifts `r13` three more places to `U16[FFFF8596] >> 6`. At `0x34778`, `BSR sub_34680` has a delay slot at `0x3477A`; that delay-slot instruction stores the **pre-call** `r0=r13` value to `FFFF85DA`. It does not store the helper's return value.
- `sub_346E0` reads `FFFF85CE`, shifts right four, clamps to `0xFF`, and stores the result to `FFFF85D1`. The 40-byte snapshot copy at `0x20F08) mirrors `FFFF85D1` to `FFFF85A9`.

Therefore, on the valid unsaturated path:
`FFFF85DA = floor(FFFF8596/64)`,
`FFFF85CE = floor(FFFF8596/8)`,
`FFFF85A9 = min(floor(FFFF8596/128),0xFF) = min(floor(FFFF85DA/2),0xFF)`.

WO65245 establishes the OBD PID 0x0C diagnostic representation of `FFFF85DA` as 12.5 RPM per count. Consequently `FFFF85A9` is approximately 25 RPM per count (two `FFFF85DA` counts per `FFFF85A9` step). The six `sub_49722` comparison breakpoints `0x2B..0x30` therefore represent approximately **1,075, 1,100, 1,125, 1,150, 1,175, and 1,200 RPM**, respectively, subject to the timer-validity gate and byte saturation.

This is a **low-speed / engine-running monitor threshold ladder** inside the slot-94 status path. It is not a 6,500–7,200 RPM hard rev limiter, and it does not establish a high-RPM fuel-cut curve. The observed DTC-gated status path is not sufficient proof of the vehicle's global rev-limit actuator.

## 4. Reconciliation of `0x08B98/0x08B99`

ROM bytes are `0x08B98=0x29 (41)` and `0x08B99=0x2C (44)`. They are used as an additive threshold pair in the routine around `0x34BD4`, but the input is not proven to be RPM, ECT, IAT, or injector dead-time:

- `U8[FFFF84F0]` is read and added to each constant to form two stack thresholds, `41 + U8[FFFF84F0]` and `44 + U8[FFFF84F0]`.
- `sub_652FE` writes the source word at `FFFF8550` from the nonnegative difference `max(U16[FFFF9916+0x16] - U16[FFFF188C],0)`, with the `FFFF1E44.bit4` branch selecting the alternate record-update path.
- The snapshot copy from source `FFFF8534` to destination `FFFF84D4` carries the word at offset `0x1C` to `FFFF84F0`. The consumer reads its high byte as the residual coordinate.
- The two threshold comparisons also depend on `FFFF84CC+1` mode/state and `U8[FFFF1054+0x9D]`; `FFFF1C70` is one of the later gates in this branch.

This proves a raw two-threshold qualification structure with a three-count gap. It does **not** prove an injector-cut scalar or a physical unit. V13's label/category “Injector-Cut Routine Control Scalar” at `0x08B98` is therefore unsupported and is queued for correction in V14. Keep the bytes raw and preserve the adjacent pair as evidence; do not transfer a physical scale.

## 5. Updated conclusions and remaining WO90228 work

- Proven: an engine-speed-derived low-speed threshold ladder participates in a DTC-slot-94-gated state calculation that writes `FFFF1C70`.
- Proven: VSS query `FFFF8531` is 2 km/h/LSB; the `<=2` branch in `sub_49764` is a <=4 km/h qualifier.
- Proven: `FFFF1C70` selects an alternate per-channel ATU-II compare-arithmetic path in `sub_28794`; it is not a literal early skip.
- Not proven: a global hard rev limiter, direct injector pulse suppression, an external injector pin/output, a target rev-limit calibration object, or a physical scale for the `0x08B98/0x08B99` residual thresholds.
- VSS threshold scalar `0x08570=0xFF` remains a target-proven 510 km/h diagnostic-domain threshold and is effectively disabled in this target; it does not prove a speed-limiter endpoint.
- WO90228 remains **IN_PROGRESS**. The V7 open consumer/source items remain: `0x0F256 -> FFFF2AC0`, the second `0x10A84 -> FFFF1406` call, and the bounded `FFFF8567/FFFF84D7` callback/computed-pointer reader boundary. The full 43-root cohort is not closed by this status-chain erratum.

**Disposition:** bounded technical erratum / evidence update only. No global hard-limiter negative, no injector-cut promotion, and no XML/ROM/LST/A2L/tool source changes in this checkpoint. V14 should incorporate only the corrected raw/provisional labels until additional target evidence supports more.
