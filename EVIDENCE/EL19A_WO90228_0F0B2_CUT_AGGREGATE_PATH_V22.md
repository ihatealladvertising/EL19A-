# WO90228 V22 — 0x0F0B2 threshold-state return feeds injector-cut request aggregation

**Date:** 2026-12-08  
**Work order:** WO90228 — remains `IN_PROGRESS` (bounded evidence checkpoint)  
**Target:** `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Result

V22 resolves the caller boundary left open in V19. The state controlled by the speed-indexed threshold table `0x0F0B2) is not an isolated state bit: one gated state branch in `sub_49558) sets that function's boolean return, and the caller ORs that return into the broader engine-control cylinder-cut request accumulator. The accumulator is passed through `sub_48876), which returns `0x0F` for any nonzero input. V14 already proves the shared request path reaches `FFFF1C70`, the per-cylinder firing mask `FFFF100E), `sub_28794), and ATUII injector-firing controls `0xFFFFF640`.

This establishes a **conditional contributor to the injector-cut request path**, not a conventional VSL or high-speed overspeed cut. The polarity of the state branch is counterintuitive and must remain explicit.

## 1. The local return from sub_49558

The stack slot at `R15` is the function's local boolean return state. It is initialized from an earlier status check at `0x4957E) and can be set to 1 by several independent checks in this routine (`0x495A2`, `0x495BE`, `0x495F2`, and `0x4969E`). No later clear of this slot appears in the bounded routine body; its current value is loaded into R0 at `0x496A0` before return at `0x496AC`.

The VSS/RPM-threshold-specific setter is:

| PC | Instruction / condition | Consequence |
|---|---|---|
| `0x49636` | `cmp/hs r6,r13` | T=1 when the measured-RPM comparison operand is at/above UWORD threshold `FFFF1472` |
| `0x49638–0x4963E` | branch; `or.b #8` or `and.b #0xF7` at `FFFF1E12) | set bit 3 at/above threshold; clear it below threshold |
| `0x4968A–0x49694` | check `FFFF1E6F.bit6` and `FFFF1E77.bit7` | if both bits are set, skip this return setter |
| `0x49696–0x4969E` | test `FFFF1E12.bit3`; if clear, store `1` to the local return slot | gated low-side state contributes a nonzero return |

The comparison operand includes the previously documented entry offset: when `FFFF1E12.bit3` is clear, ROM UWORD `0x973E = 16` is added to measured RPM; when the bit is set, the offset is not added. At 12.5 RPM/LSB this is a 200 RPM state-dependent comparison bias.

The exact condition for this **specific** setter is:

```text
FFFF1E12.bit3 == 0
AND NOT (FFFF1E6F.bit6 == 1 AND FFFF1E77.bit7 == 1)
=> local_return_slot := 1
```

Other independent setters can also make the function return nonzero. Therefore the returned boolean is not uniquely attributable to the VSS threshold on every invocation.

## 2. Caller consumes the return

The target caller is `sub_47B54`:

| PC | Operation | Dataflow |
|---|---|---|
| `0x47BB2` | load pointer `0x49558` | target for sub_49558 |
| `0x47BB4` | `jsr @r3` | invokes sub_49558 |
| `0x47BB8` | load pointer `0x496B0` | prepares next routine |
| `0x47BBA` | `jsr @r3` | invokes sub_496B0 |
| `0x47BBC` | delay slot `or r0,r14` | ORs the still-live return from sub_49558 into aggregate R14 before entering sub_496B0 |
| `0x47BD2–0x47BD4` | `bsr sub_48876`; delay `mov r14,r4` | passes aggregate R14 to the cut-request helper |

The delay-slot ordering matters: `0x47BBC` executes before control enters `sub_496B0`, so R0 there is the result returned by `sub_49558`, not the subsequent routine's return.

The exact `sub_48876` body is:

- `R4 == 0`: branch to return, with R2 initialized to 0.
- `R4 != 0`: set R2 to `0x0F`.
- Delay slot at return zero-extends R2 into R0.

Thus the nonzero aggregate can become an all-four-cylinder request nibble. The result is propagated through the following `sub_48882` / `sub_488BA` and later cut-request aggregation; V14 documents the final write and per-cylinder handling. This is an aggregate with other independent caller inputs, not an exclusive output of `0x0F0B2).

## 3. Reused downstream hardware path

V14 already proves and records the downstream path; V22 does not repeat its hard-rev-limit investigation:

1. The wider `sub_47B54` request processing combines cylinder-cut request sources and publishes `U8[FFFF1C70]` (bit 1 denotes a requested cut for that cylinder).
2. `sub_4A912` evaluates each channel with additional per-cylinder state/threshold gates and builds `U8[FFFF100E]` (1 = fire, 0 = skip).
3. `sub_4A876` passes `FFFF100E` to `sub_28794`, which controls ATUII `DCNT8A..D` firing at `0xFFFFF640`.

V22 therefore corrects the V19 “no consequential consumer” boundary: a conditional state branch from `FFFF1E12.bit3` is now shown to feed the shared injector-cut request path. It does not show that this table alone causes a cut on every invocation or bypasses the later per-cylinder gates.

## 4. Polarity: do not promote a conventional VSL identity

The table values, query axis and cell conversion remain:

- VSS axis: `0, 16, 32, 48, 64, 80, 96, 112 km/h`.
- Target cells: `100, 100, 116, 144, 176, 180, 180, 180`.
- Cell display: `raw × 25 RPM`.

However, the comparator sets `FFFF1E12.bit3` at/above the RPM threshold and clears it below threshold. The return-setting branch described above is active when the bit is clear, subject to the two status flags. Therefore the observed path is **not** “cut when measured RPM exceeds the speed-indexed ceiling.” Its low-side return polarity suggests a different engine-control feature or mode interaction; that higher-level purpose is not proven.

The proper definition posture is still a provisional VSS-indexed RPM threshold. A V17 description may note its conditional contribution to the injector-cut aggregate and the unresolved lower-side polarity, but must not call it a proven VSL, hard rev-limit map, deceleration fuel cut, or a direct cut-command table.

## 5. Formal Findings and definition handling

- **FND-000085** records the target threshold/state mechanics and the conditional cut-request contribution.
- **REC-000090** additively supersedes the V19 statement that no consequential cut/actuator path from `FFFF1E12.bit3` had been established.
- V16 XML, manifest, reader-source JSON and validation artifacts remain untouched. Their wording that injector-cut linkage is wholly unestablished is historical and should be updated in the next targeted definition revision.
- No ROM, LST, A2L, workbook, catalogue, calibration inventory or other work-order status was modified.

**Disposition:** conditional target-proven contribution from the `0x0F0B2)-controlled state into the injector-cut request aggregate. No conventional VSL or high-side overspeed-cut identity is established. WO90228 remains **IN_PROGRESS** because the remaining 43-root cohort and the broader VSL/function-identity boundary remain open.

**Sources:** pinned target ROM/LST hashes above; WO90228 V19 report; WO90228 V14 downstream hardware-cut proof; FND-000085 / REC-000090.
