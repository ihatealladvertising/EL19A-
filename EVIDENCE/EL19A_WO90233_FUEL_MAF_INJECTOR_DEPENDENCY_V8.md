# WO90233 Fuel / MAF / Injector Dependency Checkpoint V8

Date: 2026-12-09
Work order: CONTROL/WO90233.md — IN_PROGRESS
Target: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
Annotated listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
V17 XML baseline blob: e9aa71f1de6efd1b49cd014ca4dea2e4146ad8ba (read-only; unchanged)

## 1. Disposition

This is an additive source-trace checkpoint, not a WO closeout or physical MAF/injector-unit conclusion.

- **FFFF124C:** a direct writer is confirmed. `sub_4A4C8` writes `U8[FFFF124C]` at `0x4A566`. The routine builds a lookup-derived byte and clamps it to 0..255; its caller invokes it once before the four-channel loop.
- **FFFF119C+2×channel:** producer remains unresolved. Three distinct consumers are now characterized: `sub_4A784`, `sub_4A912`, and `sub_4B498`. The earlier `sub_5425C` producer attribution remains disproven.
- Neither result establishes physical airflow, MAF voltage/flow, injector pulsewidth, fuel quantity or engineering units.
- Physical MAF input, air-mass-to-fuel-mass endpoint, injector K, dead-time, base fuel and AFR/lambda remain NOT ESTABLISHED. Injector timer timebase and duration units remain unresolved.

## 2. FFFF124C — direct writer confirmed: sub_4A4C8

The decisive code is in the pinned listing range `0x4A4C8..0x4A572`.

### 2.1 Effective-address proof

- At `0x4A528`, the function loads `R13 = FFFF1054`.
- At `0x4A562`, it loads `R0 = 0x7E`; `shll2 R0` at `0x4A564` produces `0x1F8`.
- At `0x4A566`, `mov.b R2,@(R0,R13)` therefore writes `FFFF1054+0x1F8 = FFFF124C`.
- The value is clamped to an unsigned byte, maximum `0xFF`, before the store.
- The same routine writes intermediate values to `FFFF124D` at `0x4A52E` and `FFFF1249` at `0x4A53C`; these are separate fields.

This is a concrete store with locally established base-pointer provenance, not an inference from a matching displacement alone.

### 2.2 Lookup and arithmetic inputs

The function calls `sub_22DF8` with:
- Query `U8[FFFF84B8]` and ROM table pointer `0xE898).
- The same `U8[FFFF84B8]` query and ROM table pointer `0xE860); the calculation also consumes `U8[FFFF84ED]` as an intermediate.
- Query `U8[FFFF85A9]` and ROM table pointer `0xE880).

The lookup outputs are combined through multiply/rounding operations, including `sub_22448` and `sub_223FC`, then clamped to `0..255`. This establishes a lookup-derived internal byte, not the physical identity or units of its query cells or ROM curves.

### 2.3 Caller and downstream effect

The shared calculation is called at `0x4ACF0). The per-channel loop begins at `0x4AD00), so this result is produced before the channel loop, not separately for each cylinder.

`sub_4A784` consumes `U8[FFFF124C]` at `0x4A7B2), multiplies it by the channel-specific `FFFF1247` term and incorporates the result into `FFFF126E+2×channel`. The established downstream chain remains:

`FFFF126E+2×channel → sub_543CC / ROM 0x093DA..0x093E1 → FFFF1276+2×channel → sub_28794`.

The final quantity participates in the injector timer-compare path, but its timebase and physical duration units are not proved.

**Boundary:** a direct writer for FFFF124C is now confirmed. This does not prove it is the only writer under every possible indirect/copy mechanism, nor does it justify a physical MAF/airflow/load label.

## 3. FFFF119C+2×channel — three consumers; producer still open

The four signed U16 slots beginning at `FFFF119C` remain producer-unresolved.

1. **`sub_4A784` — timer-builder arithmetic.** It reads the channel-selected signed word at `0x4A806` (within `0x4A7FC..0x4A80C`). The sign-extended value multiplies an adjusted intermediate contributing to `FFFF126E+2×channel`.
2. **`sub_4A912` — channel fire/skip decision.** It reads the channel-selected word at `0x4A942), compares it against a threshold derived from ROM value `0x88CE), and participates in updating per-channel bits in `U8[FFFF100E]`. This is a read path, not a producer.
3. **`sub_4B498` — separate channel arithmetic.** It reads the same channel-selected word at `0x4B4F2` and uses it in multiply/round/clamp operations. It writes a result to `FFFF11CC+2×channel` at `0x4B554`; this is not a write-back to FFFF119C. Separately, it reads `FFFF1D66+2×channel` and writes that value to `FFFF15C8+2×channel` at `0x4B566`.

The caller sequence confirms their separation: the channel loop calls `sub_4A912` at `0x4AD16), `sub_4A784` at `0x4AD28), and `sub_4B498` at `0x4AD32).

### 3.1 Corrected prior attribution and near-address candidates

The earlier WO90228 V12 attribution to `sub_5425C` is not supported by its decoded body. Its relevant stores are:
- `FFFF1D66+2×channel`, and
- `FFFF1054+0x574+2×channel = FFFF15C8+2×channel`.

It does not store to `FFFF119C..FFFF11A2`.

Other candidates are distinct after effective-address resolution:
- `0x5FDDC` uses GBR `FFFF8E54`; its effective address is `FFFF8F9C), not `FFFF119C`.
- `sub_5A066` writes a byte to `FFFF1054+0x143 = FFFF1197` at `0x5A096), not a channel U16 slot.
- `sub_5FA70` writes a word to `FFFF1054+0x146 = FFFF119A` at `0x61F7A), the preceding word rather than `FFFF119C`.

The unresolved WO65118 access xref contains a broad candidate population of indexed stores associated with an `FFFF1054` base. The bounded instruction-side review has not identified a store whose effective address is one of `FFFF119C`, `FFFF119E`, `FFFF11A0`, or `FFFF11A2`. This is **not** a whole-program negative: computed pointers, structure/block copies, callbacks and other indirect initialization remain possible and have not all been proven or excluded. The producer therefore stays OPEN.

## 4. Physical-domain and fuel boundaries

The FFFF124C writer establishes an internal lookup-derived byte. Its query inputs and ROM tables have not been assigned a physical sensor domain. The FFFF119C consumers establish software use, not physical meaning. Neither result proves a MAF voltage-to-flow curve, air-mass-to-fuel-mass path, injector K, dead-time, target AFR/lambda or a fuel-quantity endpoint.

The V7 FFFF84A8 non-OBD accumulator/threshold-monitor conclusion is unchanged: it remains an internal accumulated-value monitor and does not establish a physical MAF input or downstream fuel endpoint.

## 5. Source pins, validation and changed paths

- Target ROM: `VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Annotated listing: Stage-16 file above, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Effective-address corrections use the WO65803 corrected xref. The WO65118 unresolved xref is treated as a candidate inventory, not proof of absence.
- V17 XML blob `e9aa71f1de6efd1b49cd014ca4dea2e4146ad8ba` was read to confirm the baseline and not modified.
- V7 matrix was validated as 52 data rows with 10 columns each; V8 preserves that exact row and column count.
- Changed paths: V8 report, V8 dependency matrix and the additive V8 checkpoint in `CONTROL/WO90233.md). No XML, ROM, LST, A2L, Findings/index, tools or unrelated work order changed.

**Disposition:** FFFF124C direct writer confirmed; physical source domain unresolved. FFFF119C+2×channel producer remains open despite three characterized consumers. WO90233 remains IN_PROGRESS; V17 remains unchanged.
