# WO90228 — 0x0F33E ECT query and state-sink follow-through (bounded)

Date: 2026-12-09  
Parent: `CONTROL/WO90228.md` — remains IN_PROGRESS  
Target: `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB  
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
Pinned annotated LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Scope / prior evidence

Follow the V6 43-root register row for `0x0F33E` through its two listed calls, the shared ECT-indexed lookup family, the resulting threshold/state bank, and the first reader of `U16[FFFF1D60]`. This does not repeat the existing AN27 producer trace or assign a physical ECU output from the state names.

Reuse:
- The V6 register contains two calls: `0x4F8C8` in `loc_4F8AC` (one of the scheduled callback-table entries) and `0x4FBE0` in `sub_4FBC2`, called from `0x290BE`.
- Existing WO90232 / V19 evidence establishes `U8[FFFF84B8]` as the target AN27-derived temperature-query byte. The physical harness identity and the meaning of each individual threshold-curve output are not inferred here.
- WO90255 establishes `U8[FFFF1D3B]` as the downstream state byte produced by the separate 0x0A272 branch. It is an input to the distinct reciprocal pair in WO90228 V27; do not merge the two paths.

## 1. Query and lookup calls

### Call A — scheduled routine at 0x4F8AC

- `0x4F8C0` loads R13=`FFFF84B4`; `0x4F8C6` loads R14=`sub_22E10`.
- `0x4F8C8` calls table `0x0F33E`. Immediately before the call, `mov.b @(4,R13),R0` at `0x4F8C4` reads `U8[FFFF84B4+4] = U8[FFFF84B8]`; the JSR delay slot `0x4F8CC` captures the UBYTE result in R12.
- Sibling calls use the same query source and helper: `0x0F34E` at `0x4F8D2` (result R11), `0x0F35E` at `0x4F8DC` (result R8), and `0x0F36E` at `0x4F8E8` (result saved to stack).
- The same routine also calls `0x0EB40` using the UWORD query `FFFF84F8` (R13=`FFFF84D4`, offset `0x24`); do not treat that fifth lookup as another AN27 query.

The four AN27-indexed return bytes are retained separately and combined with other target inputs in the later fixed-point / `sub_543CC` calculations. This is a multi-input correction path, not a direct conversion from ECT to a physical output.

### Call B — sub_4FBC2

- `0x4FBD0` loads R10=`FFFF84B4`; `0x4FBD4` loads table base `0x0F33E`; `0x4FBD8` reads byte `U8[FFFF84B4+4]=U8[FFFF84B8]`.
- `0x4FBE0` calls `sub_22E10`; delay slot `0x4FBE2` zero-extends the UBYTE query into R5; `0x4FBE4` captures the returned UBYTE in R6.
- `0x4FBE8` reads UWORD `FFFF1054+0x2FA = FFFF134E), zero-extends it, and multiplies by the lookup result. The routine multiplies the product by `0x64` (100), shifts right by 14 total bits (`shlr8` then three `shlr2` instructions), caps at `0xFFFF`, and stores a UWORD to `FFFF1D12+0x46 = FFFF1D58` at `0x4FC08`.
- It repeats the same coefficient/normalization for `0x0F34E`, `0x0F35E), and `0x0F36E`; the three resulting UWORDs are staged at `FFFF15A2`, `FFFF15A4`, and `FFFF15A6`, then copied into `FFFF1D5C`, `FFFF1D5E`, and `FFFF1D60`. The `0x0F33E` result at `FFFF1D58` is also copied to `FFFF1D5A`.
- This call is made from `0x290BE`; the caller then continues to `sub_748B8` and additional state operations.

The table outputs therefore become normalized/clamped UWORD state/threshold candidates. The `x100 / 2^14` arithmetic is proven for this specific call; it is not an engineering-unit conversion for the stored values.

## 2. First reader of the threshold bank

`loc_4AA7C` establishes GBR=`FFFF1D12` at `0x4AA84–0x4AA86`. Its selection path is:

- It selects the query input from UWORD `FFFF84F8` when `U8[FFFF99F0].bit6` is clear, or from UWORD `FFFF85B2` when that bit is set. It shifts the selected UWORD left four places and multiplies by ROM coefficient `0xC49B`, with fixed-point extraction at `0x4AAB2`.
- It reads four consecutive UWORD candidates from `GBR+0x12`, i.e. `FFFF1D24`, `FFFF1D26`, `FFFF1D28`, `FFFF1D2A`, selecting their minimum.
- At `0x4AAC6`, it reads `U16[FFFF1D12+0x4E] = U16[FFFF1D60]`, zero-extends it, and compares it against the current minimum. When smaller, it replaces the minimum. This is the first directly proven consumer of the `0x0F36E)-derived `FFFF1D60` value, and therefore the next consumer of the threshold family populated by the ECT-indexed routine.
- The selected minimum is combined with the scaled query and `U16[FFFF1054+0x554] = FFFF15A8`; the path calls `sub_21AC0` and `sub_21D18`, clamps the final small result to the range 0–4, and shifts it before storing byte `FFFF1D12+3 = FFFF1D15` at `0x4AB50`.
- A second byte at `FFFF1D12+0x28 = FFFF1D3A` is written at `0x4AB5E`. Its value is selected by the state gate `U8[FFFF3628+0x0A].bit3`: the local stack value is initialized to zero and set to 3 only when that bit is clear.

The effective addresses are base-proven: GBR is explicitly loaded with `FFFF1D12` at `0x4AA84–0x4AA86`; the output writes are `mov.b r0,@(3,GBR)` and `mov.b r0,@(0x28,GBR)`.

## 3. Bounded downstream result

The path reaches an internal threshold/qualification result represented by bytes `FFFF1D15` and `FFFF1D3A`. The present bounded follow-through does not identify a physical actuator write from either byte.

A focused pinned-listing check in the local `FFFF1D12) access region found the only `GBR+3` and `GBR+0x28` instructions there are the writes at `0x4AB50` and `0x4AB5E`; an exact literal-symbol search found no code references to `FFFF1D15` and only the RAM declaration for `FFFF1D3A`. This is **not** a global no-reader conclusion: indexed/computed pointers, copy paths and callback use beyond this bounded region are not eliminated.

No ATU-II compare, injector-cut bitmask, ignition timer, throttle command, cam actuator, or verified VSL endpoint is shown by this path. The ECT-indexed curves should therefore remain threshold/correction candidates rather than being relabeled as rev, VSL or physical actuator tables.

## 4. Denominator and disposition

- V6 root register: two listed calls for `0x0F33E`, `0x4F8C8` and `0x4FBE0`; both verified in the pinned LST.
- Sibling ECT-indexed calls: `0x0F34E`, `0x0F35E`, `0x0F36E` in each routine.
- First downstream reader: `U16[FFFF1D60]) at `0x4AAC6` under GBR=`FFFF1D12`; path continued through `0x4AB50` and `0x4AB5E`.
- This closes the first-consumer / immediate state-output boundary for the ECT-indexed threshold family. It does not close all readers of `FFFF1D15` or `FFFF1D3A`, the full WO90228 43-root cohort, or the independent physical VSL feature question.
- No XML/V19, ROM, LST, A2L, tooling, manifests, Findings, closed work orders or WO90247 changes.

**Disposition:** `0x0F33E) and its `0x0F34E/0x0F35E/0x0F36E) siblings are AN27/temperature-query-indexed threshold/correction inputs that feed normalized UWORD bank values and an internal 0–4 qualification state. No physical rev-limiter/VSL/actuator interpretation is proven. Keep WO90228 IN_PROGRESS.
