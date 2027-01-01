# EL19A Z11 Gap Closure and Follow-On Entries — 2026-12-31

**Scope:** Read-only static cartography of the Z11 runtime neighborhood `0x0599AE–0x059D94` and the follow-on executable entries through `0x05A48C`. This document closes the `0x0599AE–0x059D92` interval identified as an undocumented gap in `EL19A_Z11_RUNTIME_NEIGHBORHOOD_CENSUS_2026-12-31.md`, resolves its routine boundaries, and records the next entries and their immediate literal pools.

**Disposition:** RECORD_ONLY. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
  - SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
  - MD5 `46991697c502052752a2cabcb84c9e27`
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`
  - SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
  - 455,147 lines / 27,045,080 bytes
- Boundary rows were checked against target ROM bytes at every entry, RTS, literal-pool start, and follow-on entry.
- Address format: ROM byte addresses. `RTS` on SH-2 has no delay slot. Instructions after an `RTS` in this listing are unreachable unless a branch/literal reference targets them.

## Executive summary

The `0x0599AE–0x059D92` interval is not a contiguous gap. It contains at least six executable segments, multiple literal pools, alignment stubs, a shared continuation stub, and a trampoline. The census addendum's routine span `0x05919A–0x0599AC` is correct only for the large paired-channel evaluator ending at `RTS 0x0599AA`; `0x0599AC` is an unreachable trailing restore, not a delay slot. The separate tiny helper at `0x0599AE–0x0599CC` initializes record `FFFF8D5C` and is the start of the interval.

The addendum's `0x059D94–0x059FFC` "tail" is interior to the large routine that begins at `0x059CC4`. `0x059CC4` is a confirmed entry, not an unconfirmed one. `0x059FFA` is the routine's `RTS`; `0x059FFC` is an unreachable trailing `r13` restore. The routine has an internal literal pool at `0x059EBA–0x059EF8` and a final pool at `0x059FFE–0x05A018`. The next executable entry is `0x05A020`, with a one-instruction `RTS/NOP` stub at `0x05A01C`.

The follow-on region `0x059FFE–0x05A48C` contains a repeating pattern: routine → `RTS` → unreachable trailing register restore → literal pool → 2-byte `4F 17` orphan → next entry. The orphan before an entry is not part of the entry; treating it as an entry produces misaligned prologues.

## Corrections to the census addendum

| Addendum claim | Evidence | Disposition |
|---|---|---|
| `0x05919A–0x0599AC` routine; `RTS 0x0599AA`; delay-slot restore `0x0599AC` | `0x0599AA` is `00 0B` (`RTS`). SH-2 `RTS` has no delay slot. `0x0599AC` is `68 F6` (`mov.l @r15+, r8`) after the `RTS`, i.e. an unreachable trailing restore. `0x0599AE` is a separate tiny helper (`mov.w word_599D6, r1` / `RTS 0x0599CC`). | Correct the interval: large evaluator is `0x05919A–0x0599AA`; `0x0599AC–0x0599CE` is trailing restore/padding; `0x0599AE–0x0599CC` is a separate helper. |
| `0x059D94–0x059FFC` tail of a routine; `RTS 0x059FFA`; delay-slot restore `0x059FFC` | `0x059D94` is interior to `0x059CC4–0x059FFA` (`bt/s loc_59D9A` at `0x059D94`). `0x059CC4` is a confirmed entry (`2F D6` save r13, `2F E6` save r14, `4F 13` save gbr). `0x059FFC` is `6D F6` (`mov.l @r15+, r13`) after `RTS 0x059FFA`, i.e. an unreachable trailing restore. The routine has an internal pool `0x059EBA–0x059EF8` and a final pool `0x059FFE–0x05A018`. | Correct the interval: routine is `0x059CC4–0x059FFA`; `0x059D94` is interior; `0x059FFC` is trailing restore, not a delay slot; final pool is `0x059FFE–0x05A018`, with internal pool `0x059EBA–0x059EF8`. |
| `0x059CC4` is not a confirmed function entry | `0x059CC4` starts `2F D6 2F E6 4F 13` (save r13, r14, gbr) and continues into the large main body at `0x059CCA`. | `0x059CC4` is a confirmed entry. |
| `0x0599AE–0x059D92` requires a dedicated read and is an undocumented gap | The interval is fully mapped in this document and the companion TSV. It contains the tiny helper, padding stubs, the `0x0599F0` large routine, the `0x059B58` large routine, the `0x059C48` continuation stub, the `0x059CAE` trampoline, and the `0x059CC4` large routine. | Gap closed; interval is contiguous and documented. |
| `0x059C48–0x059CAA` routine; `RTS 0x059CAA` | The `RTS 0x059CAA` is real. `0x059C48` is a shared continuation target, jumped to by `bra loc_59C48` at `0x059CB4`. The trampoline entry is `0x059CAE` (`4F 22` save pr, `BF 52` bsr prepare_85DF_and_19BF, `AF C8` bra 0x059C48); `0x059CAC` is a 2-byte orphan. | `0x059C48` is a continuation stub, not a standalone full entry. The trampoline entry is `0x059CAE`. |
| `0x0599F0–0x059C0C` as one routine (working interpretation) | `0x0599F0` saves r11-r14/pr/macl/gbr and ends at `RTS 0x059B54`; `0x059B58` is the next entry (saves r13/r14/pr/gbr) and ends at `RTS 0x059C0C`. | Split into `0x0599F0–0x059B54` and `0x059B58–0x059C0C`. |

## Gap closure: `0x0599AE–0x059D94`

### 1. `0x0599AE–0x0599CC` — tiny record initializer

- Entry `0x0599AE`: `91 12` `mov.w word_599D6, r1`; literal `0x0599D6` = `0xFFFF8D5C`.
- Body: zero words at `+0x00`/`+0x02`, zero bytes at `+0x04–+0x0B`, `+0x0C`, `+0x0E`/`+0x0F`, and a trailing `+0x0D` store after `RTS`.
- `RTS 0x0599CC`; `0x0599CE` `80 1D` `mov.b r0, @(0xD,r1)` is an unreachable trailing store.
- Literal pool `0x0599D0–0x0599E3`: words `0x1CB6`, `0x00A4`, `0x008F`, `0x8D5C`; dwords `0x000096D0`, `0x000097AE`, `0x00009588`.
- `0x0599E4–0x0599EF`: `RTS/NOP` pairs at `0x0599E4`, `0x0599E8`, `0x0599EC`, with NOPs at `0x0599E6`/`0x0599EA`/`0x0599EE`. These are alignment/unused return stubs, not a functional entry.
- Working interpretation: initializes a 0x20-byte record at `FFFF8D5C`; the exact field semantics and full zeroing span remain open.

### 2. `0x0599F0–0x059B54` — large paired-channel evaluator

- Prologue `0x0599F0–0x0599FE`: saves r11, r12, r13, r14, pr, macl, gbr.
- Main `0x0599FE–0x059B44`: paired-channel signed differences, fixed-point transforms, saturation/bounds, status aggregation, and calls through literals `0x059C1C`/`0x059C20`/`0x059C24`/`0x059C28`/`0x059C2C`.
- Epilogue `0x059B46–0x059B54`: `add #4, r15`; restore gbr, macl, pr, r14, r13, r12; `RTS 0x059B54`.
- `0x059B56–0x059B5E`: unreachable trailing `r11` restore followed by `r13`/`r14`/`pr`/`gbr` saves. `0x059B58` is the next entry and begins a prologue that saves r13, r14, pr, gbr; `0x059B56` is a 2-byte orphan before it.
- Literal pool `0x059C10–0x059C47`: `FFFF1990`, `FFFF1CA8`, `F38E`, `sub_22E10`, `sub_223FC`, `F092`, `FFFF1D99`, `FFFF1E54`, `0x8296`, `FFFF1D80`, `FFFF1C78`, `FFFF3616`, `FFFF1E63`.
- Working interpretation: large calculation/validity evaluator for paired channels; uses `FFFF8D5C`; exact channel identities and units remain open.

### 3. `0x059B58–0x059C0C` — second large routine

- Prologue `0x059B58–0x059B5E`: saves r13, r14, pr, gbr.
- Main `0x059B60–0x059BFE`: global record arithmetic using `FFFF1C78`, `FFFF1CAE`, `FFFF1CCC`, `FFFF860B`, `FFFF85C4`, `FFFF85DF`, `FFFF85E0`, `FFFF1990`, `FFFF1D99`.
- Epilogue `0x059C06–0x059C0C`: restore gbr, pr, r14; `RTS 0x059C0C`. `0x059C0E` is an unreachable trailing `r13` restore.
- Literal pool `0x059C10–0x059C47` is shared with the `0x0599F0` routine; it includes `FFFF1C78`, `FFFF1E63`, `FFFF1CA8`, `FFFF85C4`, and `FFFF85DF`/`FFFF85E0` references.
- Working interpretation: further runtime calculation/update helper; exact state names and channel meaning unresolved.

### 4. `0x059C48–0x059CAA` — shared continuation stub

- `0x059C48`: `4F 13` save gbr; `0x059C4A` load `word_59CB8` (`0xFFFF85C4`); `0x059C4C` set gbr; `0x059C4E` `add #-4, r15`; `0x059C50` load `FFFF1E63`; main through `0x059CA8`; `RTS 0x059CAA`.
- `0x059CB4` `bra loc_59C48` is a jump back to the continuation from the trampoline at `0x059CB0`.
- This is a shared return/continuation stub, not a standalone full routine entry.

### 5. `0x059CAE–0x059CB4` — trampoline

- `0x059CAE`: `4F 22` save pr; `0x059CB0` `BF 52` `bsr prepare_85DF_and_19BF`; `0x059CB2` NOP; `0x059CB4` `AF C8` `bra loc_59C48`.
- `0x059CB6` `4F 26` restore pr; pool `0x059CB8–0x059CFF` (`0xFFFF85C4`, `0x0000`, `FFFF1E63`, `FFFF1CA8`).
- `0x059CAC` is a 2-byte `4F 17` orphan before the real trampoline entry `0x059CAE`.

### 6. `0x059CC4–0x059FFA` — large state-dependent evaluator

- Entry `0x059CC4`: `2F D6` save r13; `2F E6` save r14; `4F 13` save gbr.
- Main code `0x059CCA–0x059EBA`; internal literal pool `0x059EBA–0x059EF8`; code `0x059EF0–0x059FF4`: state-dependent qualification/dispatch using `FFFF1D12`, `FFFF1DD5`, `FFFF1D81`, `FFFF860B`, `FFFF1D99`, `FFFF1054`, `FFFF1F9A`, and literals `0x059EC0` onward.
- Epilogue `0x059FF4–0x059FFA`: `add #8, r15`; restore gbr, r14; `RTS 0x059FFA`. `0x059FFC` is an unreachable trailing `r13` restore.
- Internal literal pool `0x059EBA–0x059EF8`: `FFFF1D12`, `FFFF1C6C`, `0x87C9`, `FFFF1054`, `FFFF1F9A`, `0x8D47`, `0x8B9E`, `0x869A`, `FFFF20E0`, `0x8EEF`, `0x8E23`, `FFFF1E6E`.
- Final literal pool `0x059FFE–0x05A018`: `0x02AD`, `0x0686`, `0x859C`, `FFFF1E6E`, `FFFF1054`, `FFFF1F9A`, `0x8D47`, `0x869A`, `0x9686`.
- Working interpretation: state-dependent qualification/dispatch evaluator; exact state labels and channel identities remain open.

### 7. `0x05A01C–0x05A062` — stub and next routine

- `0x05A01C` `00 0B` `RTS`; `0x05A01E` `00 09` `NOP`: one-instruction return stub / padding.
- `0x05A020` entry: `4F 13` save gbr; main uses `FFFF1D99`, `FFFF859C`, `FFFF1DB6`, packed flags, and `FFFF99E4`; `RTS 0x05A062`.
- `0x05A064` is a 2-byte `4F 17` orphan before the next entry; it is not an entry.

## Follow-on entries through `0x05A48C`

| Entry | Span | Return | Notes |
|---|---|---|---|
| `0x05A066` | `0x05A066–0x05A0BA` | `RTS 0x05A0BA` | Uses `FFFF1D99`, `FFFF34C1`, `FFFF3628`; `0x05A064` orphan precedes. |
| `0x05A0BE` | `0x05A0BE–0x05A14C` | `RTS 0x05A14C` | Uses `FFFF1D7C`, `FFFF1D99`, `FFFF1E0C`, `FFFF1E0B`; `0x05A14E` is an unreachable trailing `r14` restore; pool `0x05A150–0x05A15E`. |
| `0x05A160` | `0x05A160–0x05A22E` | `RTS 0x05A22E` | Uses `FFFF1D7C`, `FFFF1DCB`, `FFFF1DB6`, `FFFF1D99`; pool `0x05A230–0x05A26C`. |
| `0x05A270` | `0x05A270–0x05A298` | `RTS 0x05A298` | Uses `FFFF34C1`, `FFFF1D99`, `FFFF3628`, `FFFF99F0`; `0x05A29A` orphan precedes next entry; pool `0x05A442–0x05A48B`. |
| `0x05A29C` | `0x05A29C–0x05A344` | `RTS 0x05A344` | Uses `FFFF1D80`, `FFFF87C8`, `FFFF1054`, `FFFF8602`, `FFFF861A`; `0x05A29A` orphan precedes. |
| `0x05A348` | `0x05A348–0x05A37A` | `RTS 0x05A37A` | Uses `FFFF1D7C`, `FFFF1DD5`; `0x05A346` orphan precedes. |
| `0x05A3B0` | `0x05A3B0–0x05A3B6` | `RTS 0x05A3B6` | Tiny leaf routine. |
| `0x05A3B8` | `0x05A3B8–0x05A440` | `RTS 0x05A440` | Provisional entry; `0x05A3BA` is the visible prologue save. Uses `FFFF1D7C`, `FFFF1D80`. |
| `0x05A48C` | next routine | — | Begins the next cluster; literal pool `0x05A442–0x05A48B` is shared by the preceding cluster. |

## Literal pools and RAM record contracts

- `0x0599D0–0x0599E3`: record initializer constants for `FFFF8D5C`.
- `0x059C10–0x059C47`: shared pool for the `0x0599F0`/`0x059B58` routines; includes `FFFF1C78`, `FFFF1E63`, `FFFF1CA8`, `FFFF85C4`, `FFFF85DF`/`FFFF85E0`.
- `0x059CB8–0x059CFF`: trampoline pool (`FFFF85C4`, `FFFF1E63`, `FFFF1CA8`).
- `0x059EBA–0x059EF8`: internal literal pool of the `0x059CC4` routine (`FFFF1D12`, `FFFF1C6C`, `0x87C9`, `FFFF1054`, `FFFF1F9A`, `0x8D47`, `0x8B9E`, `0x869A`, `FFFF20E0`, `0x8EEF`, `0x8E23`, `FFFF1E6E`).
- `0x059FFE–0x05A018`: final pool of the `0x059CC4` routine; `0x059FFC` is the trailing restore, not pool data.
- `0x05A150–0x05A15E`: `0x05A020`/`0x05A0BE` pool (`FFFF859C`, `FFFF99E4`, `FFFF9A04`, `FFFF143`, `FFFF8602`, `FFFF861A`, `FFFF9860`, `FFFF99F0`).
- `0x05A230–0x05A26C`: `0x05A160`/`0x05A270`/`0x05A29C`/`0x05A348` pool (`FFFF1D99`, `FFFF8CD3`, `FFFF87C8`, `FFFF1054`, `FFFF34C1`, `FFFF3628`, `FFFF1D7C`, `FFFF20CA`, `FFFF33E6`, `FFFF92C8`, `FFFF8CD1`).
- `0x05A442–0x05A48B`: shared pool for `0x05A270–0x05A440`; includes `FFFF34C1`, `FFFF3628`, `FFFF1D99`, `FFFF1D80`, `FFFF1054`, `FFFF1E63`, `FFFF1CA8`, `0x8B0C`, `0x87C8`, `0x35CB`.

The Z11 working records referenced in these routines include `FFFF8D5C`, `FFFF1990`, `FFFF1CA8`, `FFFF1D80`, `FFFF1D99`, `FFFF1C78`, `FFFF1E63`, `FFFF85C4`, `FFFF85DF`, `FFFF85E0`, `FFFF860B`, `FFFF8CD3`, `FFFF87C8`, `FFFF1054`, `FFFF1F9A`, `FFFF1E6E`, and `FFFF1E0C`. Their structural roles are established; engineering labels and physical channel identities remain open.

## Confidence and open items

- High confidence: all entry/RTS boundaries in the TSV, the `0x059CC4` entry, the `0x0599AE` helper, the `0x0599F0`/`0x059B58` split, the `0x059C48` continuation, the `0x059CAE` trampoline, and the literal-pool extents listed above.
- Provisional: `0x05A3B8` as an entry (visible prologue is at `0x05A3BA`); the exact zeroing span of the `FFFF8D5C` initializer; whether the trailing restores after `RTS` are compiler artifacts or intentional unreachable padding.
- Open: semantic labels for the Z11 calculation/qualification helpers; physical channel identities; the full field layout of `FFFF8D5C`; the exact end of the `0x05A442–0x05A48B` pool's consumers; and the next entry after `0x05A48C`.

## Next steps

1. Use the companion TSV as the boundary register; do not re-enter `0x0599AE–0x059D94` as a gap.
2. Resolve the `0x05A3B8` entry/orphan question by checking call sites and the `0x05A3B0` leaf return path.
3. Continue the follow-on census from `0x05A48C`, reusing the `RTS → trailing restore → pool → 2-byte orphan → entry` pattern.
4. Update the Z11 census addendum with a short correction note or supersede it with this report when the next cartography increment is published.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes. This report is intended to be read with `EL19A_Z11_RUNTIME_NEIGHBORHOOD_CENSUS_2026-12-31.md` and `EL19A_Z11_GAP_CLOSURE_AND_FOLLOW_ON_ENTRIES_2026-12-31.tsv`.
