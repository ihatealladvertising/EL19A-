# FFFF85CE callback-set review and existing producer reconciliation

**Disposition:** RECORD ONLY — bounded callback review reconciled against existing target evidence, 2026-12-25.  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**Pinned annotated listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Purpose and correction

A bounded pass reviewed the nine fixed callback entries dispatched by `sub_2088C` for accesses to the `FFFF85C4` structure and a write to its offset `+0x0A = FFFF85CE`.

The callback-set pass did **not** identify a writer in those entry bodies or the directly-followed structure paths. That negative result must not be read as meaning that `FFFF85CE` has no known producer: the existing closed `CONTROL/WO65181.md` already records the direct producer at `loc_3470C`. The previous conversational conclusion that the producer remained unidentified was stale and is superseded by that target-side evidence.

## Callback-set result

The fixed callback addresses dispatched from the table at `0x21A64` are:

`0x34464`, `0x4D02C`, `0x3C45E`, `0x59CAE`, `0x47276`, `0x5F81E`, `0x500EC`, `0x951E0`, and `0xC29A2`.

| Callback / path | Bounded observation | `FFFF85CE` writer? |
|---|---|---|
| `0x34464` | Calls `sub_34476`, `sub_344A4`, and `sub_344B6`. The capture-derived `FFFF85E4` path produces `FFFF8596` / `FFFF85D6`; the examined `FFFF85C4` structure accesses are at offsets `+0x02` / `+0x04`, not `+0x0A`. | Not in the reviewed path |
| `0x59CAE` | The followed `loc_59C48` path uses GBR=`FFFF85C4` and updates `FFFF85E0` / related `+0x1B) state. | No |
| `0x4D02C`, `0x500EC` | Direct structure-pointer accesses read the base byte (offset `+0`); no `+0x0A` store was identified. | No |
| `0x3C45E`, `0x47276`, `0x5F81E`, `0x951E0`, `0xC29A2` | No direct `FFFF85C4` / `FFFF85CE` reference was found in the bounded callback-entry checks. | No direct writer found |

The separate `sub_257AC` path uses GBR=`FFFF85C4` and writes the timer-difference result to offset `+0x20 = FFFF85E4`; it does not write offset `+0x0A`. The block copy `FFFF85C4 → FFFF859C` maps source `FFFF85CE` to mirror `FFFF85A6`, but is propagation, not a source writer. Apparent stores at PCs `0x207EC` and `0x20816` resolve to `FFFFB626` under their actual base register, not `FFFF85CE`.

This is a bounded callback/structure-path negative only. It is not a global RAM writer census and does not exclude computed pointers, unrelated ISR paths, bulk initialization or external acquisition paths.

## Existing direct producer — reuse, do not repeat

The direct producer and immediate query transform are already established in `CONTROL/WO65181.md`:

1. `sub_257AC` forms a branch-dependent, shifted difference from current sample `FFFF14E0` and previous sample `FFFF8650`, and stores the result at `FFFF85E4` (`0x257CC–0x257E0`). The routine is called from the ATU input-capture interrupt path via `sub_2088C`.
2. `sub_34476` uses the `FFFF99E9.bit3` gate and `sub_21BE4` with the 48,000,000 constant and `FFFF85E4` to produce the bounded UWORD result at `FFFF8596`; the gate-clear / zero-divisor path has the documented `0x044E` sentinel behavior.
3. `loc_3470C` loads UWORD `FFFF8596`, shifts right three, and writes UWORD `FFFF85CE` at PC `0x3472C`.
4. `sub_346E0` reads `FFFF85CE`, shifts right four, caps at `0xFF`, and writes UBYTE `FFFF85D1` in the RTS delay slot at `0x346F8`. Combined with the established structure copy, the lookup query is `min(UWORD[FFFF8596] >> 7, 255)` at `FFFF85A9`.

Thus the immediate source of `FFFF85CE` is **resolved**. The physical timer counter frequency, capture channel/pin, divider chain, and interpretation of the 48 MHz constant remain bounded unknowns in WO65181. This callback review does not revise the current V23 axis/display decisions or the separate downstream F3D6/F3DE semantic/endpoint limitations.

## Disposition and no-repeat boundary

- **Immediate producer:** resolved — `loc_3470C`, `U16[FFFF8596] >> 3 → U16[FFFF85CE]`.
- **Callback-set contribution:** negative/bounded — none of the nine reviewed callback-entry paths supplied a new `+0x0A` writer.
- **Upstream provenance:** capture-interval / reciprocal-derived software state is established by WO65181; hardware timer/timebase identity remains unresolved.
- **Next action:** none for the `FFFF85CE` producer question. Do not repeat the nine-callback pass, `sub_257AC` reader path, `loc_3470C` writer, or `sub_346E0` transform absent a new contradiction or target lead.

**Evidence reused:** `CONTROL/WO65181.md` (closed target-side query-source and endpoint trace), `CONTROL/WO64832.md` (reader / mirror relationship), and current `FINDINGS/records/FND-000002.md`.  
**Artifact boundary:** no ROM, LST, A2L, XML/XDF, calibration, workbook, scanner/tool, or work-order lifecycle changes. This note records/reconciles evidence only.
