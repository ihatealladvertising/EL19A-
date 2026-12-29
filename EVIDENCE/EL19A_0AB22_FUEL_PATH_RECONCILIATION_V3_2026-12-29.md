# EL19A 0x0AB22 fuel-path reconciliation V3 — 2026-12-29

## Disposition

The 8×8 UBYTE surface at `0x0AB22` is confirmed to participate in the stock ROM's fuel-correction path. The earlier V2 conclusion that its output had no varying route into the per-cylinder injector calculation was too strong: it omitted the caller's ROM-option branch. The current best functional description is:

**RPM × load AFR/rich-operation threshold surface feeding a runtime fuel-correction factor.**

The CF48D donor identity as a Target AFR map remains a useful working identity. However, the EL19A consumer does not forward the rich-side cell magnitudes as a continuous AFR target. It applies a hysteretic stoichiometric/rich-operation qualification and then uses that state and the staged value in further correction logic. Therefore, the target's literal AFR conversion remains unproven.

## Target reader and hysteresis

`sub_4E24C` calls `sub_22C38` at `0x4E2B8` with data pointer `0x0AB22`, RPM axis `0x0E24D`, and load axis `0x0E022`. The interpolated UBYTE is centered at `0x80`, multiplied by the lookup result from `0x0EBB0` (eight bytes, all `0x80` in stock), and passed through `sub_223FC`.

The shared `sub_223FC` helper performs seven arithmetic-right shifts, including its RTS delay-slot instruction. With the constant `0x80` multiplier, the centered product is therefore normalized by 128; after adding `0x80`, the processed byte is the interpolated map byte (subject to the routine's byte clamp). V2's ASR6/double-delta description is superseded.

The reader then applies a Schmitt-style state transition using bit 7 of `U8[FFFF1E18]` and ROM bytes `0x8D38=130` and `0x8D3C=129`:

- When bit 7 was clear, the state sets when the processed byte is at least 130.
- When bit 7 was already set, the comparison is offset by `130−129=1`; the state remains set at 129 and clears at 128.
- When bit 7 is set after the update, the staged byte `FFFF1302` is forced to `0x80`. Otherwise, the processed byte is staged.

Thus the high side of the map is primarily consumed as a rich-operation/threshold state, not as a direct numeric AFR command. On the stock table's exact knots, values are either 128 or at least 138, so every exact knot stages 128. Between knots, however, interpolation moves the 129/130 transition contour; the table values above the threshold still materially shape where the state changes.

## Stock callback writer arbitration

The actual caller at `loc_50374` executes:

1. `sub_4DA88`
2. `sub_4E24C` — reads `0x0AB22` and writes the derived UWORD to `FFFF1C9C` at `0x4F6C4`
3. Reads ROM byte `0x8CC8`, tests bit 1, and conditionally calls `sub_4E0E4`
4. `sub_4DDEC`, `sub_4DC32`, `sub_4B5B0`, `sub_4DAB0`, `sub_4E034`, `sub_4E076`
5. Tail-calls `sub_4E144`

The stock ROM byte `0x8CC8` is `0x81`; bit 1 is clear. SH-2 `TST #2,Rn` sets T when the masked bit is zero, so the following `BT loc_50390` is taken and skips the alternate `sub_4E0E4` writer. The `0x0AB22`-derived `FFFF1C9C` therefore survives this callback's writer-selection point. The same `0x8CC8` byte is present in `f501_MOD.bin`.

`sub_4DDEC` reads `FFFF1C9C` into the `FFFF12FA` derivation; `sub_4E034` produces `FFFF1C9E`; `sub_4E076` supplies the `FFFF1054+0x4F4` term. `sub_4E144` then reads `FFFF1C9C` and combines it with those terms to produce `FFFF1C9A` at `0x4E1F8`. The later `sub_5425C` four-channel calculation consumes `FFFF1C9A` and feeds the per-cylinder correction / injector-timer-building chain documented in the fuel-path evidence.

This establishes a real route from `0x0AB22` into the stock fuel-control calculation. It is not merely a diagnostic or unused surface. Physical AFR units and the exact normalization of the runtime factor remain unresolved.

## MOD image interpretation

The installed `f501_MOD.bin` differs from stock at 32 of the 64 `0x0AB22` cells, and all 32 differences are reductions. Under the CF48D working conversion `AFR ≈ 1881.6/raw`, those reductions correspond numerically to leaner AFR targets at the affected RPM/load points (for example, 158→145 corresponds to about 11.91→12.98 AFR).

That donor conversion is not yet proven as the EL19A's physical scaling. In the EL19A reader, 29 of the changed cells remain on the rich side of the 130 threshold; those reductions change the interpolated threshold contour, not a continuous downstream AFR command at the knots. Three changed knots move to 129 or below (two 138→128 changes and one 143→129 change), changing the state boundary itself. This is consistent with the image being edited under an AFR-table assumption that does not exactly match the target consumer; the MOD image should not be used as an authoritative tune.

## Confidence and XML disposition

- **High confidence:** map address/axes/reader; ASR7 normalization; 130/129 hysteresis; `0x8CC8=0x81` branch polarity; survival of the `FFFF1C9C` write in the stock callback; consumption by `sub_4E144` into `FFFF1C9A`.
- **High confidence:** the map contributes to the fuel-correction path that feeds the per-cylinder calculation.
- **Medium confidence:** its intended functional role is a target-AFR-derived rich-operation / fuel-mode boundary surface.
- **Unproven:** `1881.6/raw` is the EL19A's literal AFR conversion, or that the raw cell values are sent to a closed-loop target as a continuous AFR setpoint.

No XML title, scaling, axes, calibration value, or ROM byte is changed by this note. Retain raw UBYTE scaling until target-side physical units are proven. This V3 note supersedes the V2 statement that the table has no varying connection to the normal injector calculation, while retaining the V2 warning against assigning a direct AFR conversion from donor evidence alone.
