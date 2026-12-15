# WO90228 — 0x0DE6E / 0x0E2ED reciprocal lookup and state follow-through (bounded)

Date: 2026-12-09  
Parent: `CONTROL/WO90228.md` — remains IN_PROGRESS  
Target: `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB  
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
Pinned annotated LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Scope and prior evidence

This is a bounded continuation of the V6 43-root register row for the paired `0x0DE6E` axis / `0x0E2ED` data object. V6 listed `0x5B26A` and secondary call `0x5AB5A`; the exact enclosing routines reveal reciprocal table/axis orientation and the first RAM-state sinks.

Reuse:
- WO90255 established that `0x0A272` contributes to U8 `FFFF1D3B`; it is an input state byte here, not a limiter label.
- WO90260 / WO90261 are reused only for their existing RPM and rolling-snapshot boundaries; neither is re-opened.
- WO90228 V25/V26 are separate root closures and are not repeated.

## 1. Helper contract and reciprocal object orientation

The actual helper is `sub_22F28`:
- Incoming R4 = data-table base.
- Incoming R5 = axis/vector base.
- Incoming R6 = UBYTE query coordinate.
- It zero-extends the query, forwards the axis through `sub_233CC`, and dispatches interpolation through `sub_231C8`.

The paired calls in the two target routines use the same two ROM objects in both orientations:
- Orientation A: R4=`0x0E2ED` (data), R5=`0x0DE6E` (axis).
- Orientation B: R4=`0x0DE6E` (data), R5=`0x0E2ED` (axis).

This is a reciprocal two-object calculation, not evidence that the two ROM objects are independent calibration surfaces with separate physical meanings.

## 2. sub_5B1F4 — direct delta query and FFFF10CE result

GBR is saved, then set to `FFFF1D12` at `0x5B1FC–0x5B1FE`. Under the combined ROM/status gates (`0x8CD3.bit4`, `U8[FFFF85FF+7].bit3`, and `U8[FFFF85FF+1].bit3)), the routine performs:

1. `0x5B21E`: reads U8 `FFFF1D3B` (signed byte load).
2. `0x5B222`: reads U8 `FFFF1D4C` (signed byte load).
3. `0x5B224`: subtracts the second signed byte from the first; `0x5B226–0x5B238` floors negative values at zero and caps above `0xFF`. The first lookup query is therefore `qA = clamp(s8(FFFF1D3B) - s8(FFFF1D4C), 0, 255)`.
4. `0x5B240`: calls `sub_22F28` with R4=`0x0E2ED`, R5=`0x0DE6E`; delay slot `0x5B242` zero-extends R6.
5. `0x5B244–0x5B266`: uses the first result, U8 `FFFF1054+0x491 = FFFF14E5`, and fixed `0xFF00` arithmetic to construct a second query. Exact intermediate values are instruction-derived; this is not a direct reuse of qA.
6. `0x5B26A`: reciprocal call with R4=`0x0DE6E`, R5=`0x0E2ED`; delay slot `0x5B26C` zero-extends R6.
7. `0x5B270–0x5B286`: subtracts the second lookup result from signed U8 `FFFF1D3B`, then saturates to signed-byte range [-128,127].
8. `0x5B288–0x5B28C`: stores that signed byte at `FFFF1054+0x7A = FFFF10CE`.

The only direct-symbol result for `FFFF10CE` in the pinned listing is its RAM declaration; no fixed-symbol code reader was identified in this bounded search. The direct-offset search also shows `GBR+0x7A` is used with several different proven bases (for example `FFFF1D99`, `FFFF1D98`, `FFFF8D5C`, and `FFFFA074)); displacement alone cannot identify FFFF10CE. Indexed/computed-pointer, copy, or callback readers of FFFF10CE remain unclosed. Do not claim a global no-reader result.

## 3. sub_5AACA — reciprocal pair and internal state outputs

GBR is explicitly set to `FFFF1D12` at `0x5AADA–0x5AADE`. Additional outer gates read `U8[FFFF34C1+0x0F]` and ROM `0x8CCC`. A further state gate tests `U8[FFFF1DCA].bit4`.

On the active branch:
- `0x5AB20–0x5AB2E` reads signed U8 `FFFF1D3B` and signed U8 `FFFF1D4C`, forms their difference, and preserves it on the stack.
- `0x5AB38–0x5AB4C` floors the query at zero and saturates it to UBYTE.
- `0x5AB5A` calls orientation A: data `0x0E2ED`, axis `0x0DE6E`; delay slot `0x5AB5C` sets R5=`0x0DE6E`.
- `0x5AB60–0x5AB7E` constructs a reciprocal query using U8 `FFFF1054+0x498 = FFFF14EC` and `0xFF00`.
- `0x5AB80` calls orientation B: data `0x0DE6E`, axis `0x0E2ED`; delay slot `0x5AB82` zero-extends R6.
- The subsequent result/boundary arithmetic at `0x5AB86–0x5ABA8` writes a UWORD to `GBR+6 = FFFF1D18` at `0x5ABA8`. The alternate path can instead stage a ROM-derived fallback from `0x8E56` at `0x5ABD8`.
- Later in the same routine, the pair is used again at `0x5ABFA` and `0x5AC1C`; their results feed bounded state/record calculations. The code stores a byte at `FFFF1054+0x19E = FFFF11F2` (`0x5AC58`) and conditionally writes a byte at `FFFF2150+0x558 = FFFF26A8` (`0x5AC82`). These are RAM state/record outputs, not hardware actuator registers.

The direct downstream reader of `FFFF1D18` is `sub_5AD0E`:
- GBR is set to `FFFF1D12` at `0x5AD10–0x5AD12`.
- `0x5AD14` reads UWORD `FFFF1D18`.
- `0x5AD1C–0x5AD22` sets or clears bit 3 of U8 `FFFF1DB6` according to whether that word is zero.
This is a state-bit continuation. Other routines inspect or modify the same state byte, but the reviewed path does not establish an ATU-II compare, ignition timer, throttle command, cam actuator, or physical VSL endpoint.

## 4. What this closes — and what it does not

- The reciprocal object orientation and the two central call paths are confirmed. The V6 root row's `0x5AB5A` and `0x5B26A` leads are verified, and the additional reciprocal calls in the enclosing routines are recorded.
- `FFFF1D3B` is shown contributing to a query delta with `FFFF1D4C`; this is a real connection from the WO90255 state byte to the reciprocal lookup pair.
- `sub_5B1F4` produces signed U8 `FFFF10CE`; no direct-symbol reader was found, but computed/indexed/copy/callback reader completeness is not claimed.
- `sub_5AACA` writes `FFFF1D18`, whose direct reader sets `FFFF1DB6.bit3`; the following state/record paths remain internal in the reviewed evidence.
- The 43-root cohort and independent physical VSL/actuator endpoint remain open. No RPM, VSL, rev-limiter, injector-cut, spark, VTC, ETC, or physical sensor role is inferred from the map names or these internal state paths.

## Denominator / limits

- V6 43-root register row: one primary target call `0x5B26A` and secondary target call `0x5AB5A`.
- Full target bodies inspected: `sub_5AACA` from `0x5AACA–0x5ACDC`; `sub_5B1F4` from `0x5B1F4–0x5B296`; `sub_22F28` helper contract at `0x22F28–0x22F48`; direct `FFFF1D18` reader `sub_5AD0E`.
- Fixed direct-symbol search for `FFFF10CE` returned only the RAM declaration. This is not a global indexed/computed-pointer/callback/copy census.
- No XML/V19, ROM, LST, A2L, tooling, manifest, Findings, closed work-order, or WO90247 edits.

**Disposition:** `0x0DE6E / 0x0E2ED` — reciprocal interpolation used in an internal state/correction calculation. It receives a proven `FFFF1D3B - FFFF1D4C` query and reaches `FFFF10CE`, `FFFF1D18`, `FFFF1DB6.bit3`, and other RAM record fields. No physical VSL or actuator sink is established. Keep WO90228 IN_PROGRESS.
