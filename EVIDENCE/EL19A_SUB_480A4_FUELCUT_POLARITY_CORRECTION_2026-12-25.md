# EL19A `sub_480A4` fuel-cut state-machine polarity correction — 2026-12-25

**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB, big-endian.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Listing:** project-pinned annotated SH7058 listing, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.  
**Scope:** instruction-level correction of the existing `sub_480A4` interpretation. This does not change ROM bytes, calibration values, XML, or work-order lifecycle.

## Corrected branch semantics

The earlier WO65202 / WO90170 narrative and the 2026-12-23 synthesis misread several SH-2 `TST` branch polarities. SH-2 `TST #imm,Rn` sets T when the tested masked bits are zero; consequently `BT` branches on a clear tested bit and `BF` branches on a set tested bit.

The annotated target listing resolves the relevant entry gates:

- At `0x480B8`, `TST R2,R2` followed by `BT` takes the branch when `FFFF8529 == 0`.
- At `0x480C4`, `TST #0x80` followed by `BF` takes the branch when `FFFF8600.bit7 == 1`.
- At `0x480D0`, `TST #8` followed by `BT` takes the branch when `FFFF860B.bit3 == 0`.
- At `0x480DA`, `TST #8` followed by `BF` tests the set case for `FFFF1DC0.bit3`. The clear-bit path writes `0x64` to `FFFF1FDB` and sets bit 3.
- At `0x480F6`, `TST R2,R2` followed by `BF` skips the curve lookup when `FFFF1FDB` is nonzero; the zero case executes the lookup.

These polarity corrections supersede the corresponding prose interpretations in the older reports. They do not imply that the entire earlier evidence packages are invalid.

## Curve-derived bit-4 enable

The `0x0EB30` 16-point UBYTE lookup is queried from the PID-0C-derived `FFFF85B2` path through `sub_22E10`. Its transformed result accumulates in `FFFF1382`.

Within `sub_480A4`, the accumulator is compared with ROM word `0x9318`. The subsequent logic also compares `FFFF84BA` with ROM word `0x8EE2` and consults `FFFF860B.bit4`. This logic sets or clears **`FFFF1DC0.bit4`**. Therefore `0x0EB30` is not merely an unrelated correction/feedback path: its result contributes to the enable condition for the high-threshold fuel-cut transition.

Keep the distinction between the accumulator `FFFF1382` and the state byte `FFFF1DC0`; they are different objects. The accumulator's local use does not mean the later state bit is unconsumed.

## Corrected hysteresis and return

- **State:** `FFFF1DC0.bit5`.
- If bit 5 is clear, the cut-in leg tests bit 4. Only when bit 4 is enabled does it compare live `U8[FFFF85A4]` against ROM UBYTE `0x868D`; reaching/exceeding the high threshold sets bit 5.
- If bit 5 is set, the recovery leg compares the same live RPM byte against ROM UBYTE `0x868E`; falling below the lower threshold clears bits 3–5 via the `AND #0xC7` update.
- The routine's final sequence at approximately `0x48214` tests `FFFF1DC0.bit5`, executes `MOVT`, then `XOR #1` and byte-extends the result. Since `TST` sets T when bit 5 is clear, the final R0 equals **bit 5 itself**: one when set, zero when clear. It is not the inverse.

The scalar pair remains target-side high/low hysteresis: `0x868D` (`mEXNFC`, raw 40) is the high leg and `0x868E` (`mEXNRC`, raw 30) is the recovery leg. `U8[FFFF85A4]` is target-backed at 50 RPM/LSB, so the displayed thresholds remain 2,000 and 1,500 RPM respectively. Preserve the existing `[P]` caveat because legacy donor-to-target scalar alignment still conflicts and the exact no-load/deceleration operating envelope is not fully established.

## Aggregate / actuator boundary

The call at `0x47B8E` invokes `sub_480A4`; the caller ORs its returned R0 into R14 at `0x47B90`. R14 is a shared aggregate of multiple helper results. `sub_48876` maps a nonzero aggregate to `0x0F`, feeding the already-traced shared injector-cut request path.

This establishes a conditional contribution from `sub_480A4` to the all-cylinder cut request. It does not make this routine the sole source of the aggregate or bypass downstream per-cylinder injector control.

## Disposition

- Supersede the earlier claim that the return is inverted relative to `FFFF1DC0.bit5`.
- Supersede the claim that the `0x0EB30` path is wholly separate from cut-in enable.
- Correct the listed `TST`/branch polarity statements in historical narrative by reference to this erratum; preserve those historical files unchanged.
- Keep `0x868D` / `0x868E` names, raw bytes, RPM display scale, and existing provisional donor-alignment markers unchanged.
- No XML, ROM, A2L, LST, calibration-value, scanner/tool, or lifecycle changes.

**Sources:** pinned target annotated listing; `EVIDENCE/EL19A_V19_RPM_AXIS_BATCH_V1.md`; `EVIDENCE/EL19A_WO90170_TRACE_V1.md`; `EVIDENCE/EL19A_WO90228_RESIDUAL_TRACE_V2.md`; `EVIDENCE/EL19A_WO90228_0F0B2_CUT_AGGREGATE_PATH_V22.md`; `FINDINGS/records/FND-000085.md`; `CONTROL/ARCHIVE/2026-12-13/WO65202.md`.
