# EL19A Z11 Follow-On Cartography — 2027-01-01

**Scope:** Read-only static cartography from `0x05A3B0` through `0x05B1F4`, resolving the remaining `0x05A3B8` entry/orphan question and mapping the `0x05A48C–0x05AFEE` follow-on cluster. The increment closes at entry `0x05B124` with a preliminary body/epilogue read and identifies `0x05B1F4` as the next entry. No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
  - SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
  - MD5 `46991697c502052752a2cabcb84c9e27`
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`
  - SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
  - 455,147 lines / 27,045,080 bytes
- Temp extraction `C:\Users\Vivian\AppData\Local\Temp\kilo\cartography_stash\z11_more.txt` covers `0x05A400–0x05AFFF` and contains 1,448 lines. It is used for the `0x05A48C–0x05AFFE` reads; `0x05B124` and `0x05B1F4` checks use the full listing.
- 32 boundary checks for entries, `RTS`, trailing restores, prologue saves, and pool starts returned `ALL_OK`; `0x05B1F0`/`0x05B1F2`/`0x05B1F4` were checked separately as `00 0B 6E F6 2F D6 4F 22`.
- Boundary rows are ROM byte addresses. `RTS` on SH-2 has no delay slot. Instructions after an `RTS` are unreachable unless a branch or literal reference targets them.
- The previous `2026-12-31` TSV still records provisional `0x05A3B8`; this increment supersedes that provisional entry with the orphan correction below.

## Executive summary

`0x05A3B0` is an internal continuation block, not a standalone entry. `0x05A3B8` is a two-byte `80 46` orphan after `RTS 0x05A3B6`; the real entry is `0x05A3BA`, which saves GBR and ends at `RTS 0x05A440`. The next cluster begins at `0x05A48C`.

`0x05A48C–0x05AAC6` saves `r8-r14/pr/macl/gbr`, but its epilogue `0x05AAB2–0x05AAC6` restores only `gbr/macl/pr/r14-r9`; `r8` is omitted and `0x05AAC8` is an unreachable trailing `r8` restore after `RTS`. The prologue/epilogue pair therefore appears one longword unbalanced in `r8`/SP. `0x05AACA–0x05ACDC` saves `r9-r14/pr/macl/gbr`, branches to `0x05ACCA`, and restores only `gbr/macl/pr/r14-r10`; `r9` is omitted and `0x05ACDE` is an unreachable trailing `r9` restore. The pair appears one longword unbalanced in `r9`/SP. `0x05ACE0–0x05AD06` is a no-prologue leaf confirmed by call sites at `0x05BF44`/`0x05BF46`.

`0x05AD0E–0x05AD24` and `0x05AD68–0x05ADE4` save GBR only and have no visible in-body GBR restore. `0x05ADE6` is a trailing `ldc.l @r15+,gbr` after `RTS 0x05ADE4`, so it is unreachable. `0x05ADE8–0x05AFEE` is the full `pr/macl/gbr` routine. `0x05AFF2` is the next entry; its epilogue is `0x05B114–0x05B120`, restoring `gbr/r14-r10`, with `0x05B122` an unreachable trailing `r9` restore. `r9` is omitted from the in-body restore, so `0x05AFF2` appears one longword unbalanced in `r9`/SP. `0x05B124` is the next entry, preliminarily balanced for `macl/pr` but with `GBR/r14` restoration outstanding.

## Corrections to the 2026-12-31 record

| Prior claim | Evidence | Disposition |
|---|---|---|
| `0x05A3B8` provisional entry; `0x05A3BA` visible prologue save | `0x05A3B6` is `00 0B` (`RTS`); `0x05A3B8–0x05A3B9` is `80 46` (`mov.b r0,@(0,r0)`); `0x05A3BA` starts `4F 13` (`stc.l gbr,@-r15`); `0x05A440` is `RTS`; call site `0x05BF32` uses `jsr @r3` with literal `0x05A3BA`; data pointer `0x05BFB0` is `00 05 A3 BA`. | `0x05A3B8` is a two-byte orphan, not an entry. `0x05A3BA–0x05A440` is the entry. |
| `0x05A3B0` tiny leaf routine | `0x05A3B0–0x05A3B6` is a continuation block ending at `RTS 0x05A3B6`; it is a branch target, not a standalone full entry. `0x05A3BA` is the next prologue/entry. | Reclassify `0x05A3B0` as an internal continuation block. |
| `0x05A48C` epilogue restores `r8-r14/pr/macl/gbr` | Prologue saves `r8-r14/pr/macl/gbr` (10 longwords). Epilogue `0x05AAB2–0x05AAC6` does `add #0x20,r15` (8 longwords) and restores `gbr/macl/pr/r14-r9` (9 longwords); `0x05AAC4` is `69 F6` (`r9`), not `r8`. `0x05AAC8–0x05AAC9` is `68 F6` (`r8`) after `RTS 0x05AAC6`, so it is unreachable. The frame has 10 longword pushes, an 8-longword `add`, and 9 restores; `r8` and one longword of SP balance are missing. | Correct: `r8` is not restored in-body. `0x05AAC8` is a trailing, unreachable `r8` restore. The routine appears unbalanced in `r8`/SP; do not call it balanced. |
| `0x05ACDE` routine / trailing restore | `0x05ACDC` is `RTS`; `0x05ACDE–0x05ACDF` is `69 F6` (`mov.l @r15+,r9`); `0x05ACE0` starts `D6 1D` and is the next entry. | `0x05ACDE` is a two-byte orphan, not an entry. `0x05ACE0–0x05AD06` is the entry. |
| `0x05AD0E`/`0x05AD68` full GBR restore | Both save GBR at entry; neither shows an in-body restore. `0x05AD24` is `RTS`; `0x05AD26` starts the shared pool/data. `0x05ADE4` is `RTS`; `0x05ADE6–0x05ADE7` is `4F 17` (`ldc.l @r15+,gbr`) after `RTS`, so unreachable. | Record both as GBR-only routines with no visible in-body GBR restore. `0x05ADE6` is a trailing unreachable restore, not the routine restore. |
| `0x05AFF2` next entry / `0x05B124` after `0x05B120` | `0x05AFF0` is `00 09` (`NOP`); `0x05AFF2` starts `2F 96`; `0x05B114–0x05B120` is the epilogue; `0x05B122` is `69 F6` (`mov.l @r15+,r9`); `0x05B124` starts `2F E6`. `0x05B1F0` is `RTS`; `0x05B1F2` is `6E F6` (`mov.l @r15+,r14`); `0x05B1F4` starts `2F D6`. | `0x05AFF2–0x05B120` is the next routine. `0x05B124–0x05B1F0` is the following preliminary routine. `0x05B1F4` is the next entry. |

## 1. `0x05A3B0–0x05A440`: continuation, orphan, and real entry

- `0x05A3B0–0x05A3B6` is an internal continuation block ending at `RTS 0x05A3B6`. It is a branch target, not a standalone entry.
- `0x05A3B8–0x05A3B9` is `80 46` (`mov.b r0,@(0,r0)`), an unreachable orphan after the `RTS`.
- `0x05A3BA–0x05A440` is the real entry: `4F 13` saves GBR; the body uses `FFFF1D7C`/`FFFF1D80`; `RTS 0x05A440`. `0x05A442` begins the shared literal pool `0x05A442–0x05A48B` used by the preceding cluster.
- Call-site evidence: `0x05BF32` uses `jsr @r3` with literal `0x05A3BA`; data pointer at `0x05BFB0` is `00 05 A3 BA`.
- `0x05A442–0x05A48B` is a shared literal pool, not an executable region.

## 2. `0x05A48C–0x05AAC9`: prologue/epilogue and missing `r8` restore

- Prologue at `0x05A48C` saves `r8-r14/pr/macl/gbr` (10 longwords).
- Main body runs to `0x05AAB1`; epilogue `0x05AAB2–0x05AAC6` does `add #0x20,r15` (8 longwords) and restores `gbr/macl/pr/r14-r9` (9 longwords). `0x05AAC4` is `69 F6` (`r9`), not `r8`; `RTS 0x05AAC6`.
- `0x05AAC8–0x05AAC9` is `68 F6` (`mov.l @r15+,r8`), a trailing `r8` restore after `RTS`; unreachable. `r8` is missing from the in-body restore, so the routine appears unbalanced in `r8`/SP (one longword).
- Literal pool `0x05A5F0–0x05A67F` inclusive; the last data word starts at `0x05A67C` (`FF FF 36 28`); code resumes at `0x05A680`.
- The prior shared pool `0x05A442–0x05A48B` is retained for the preceding cluster.

## 3. `0x05AACA–0x05ACDF`: branch-split routine and trailing restore

- Prologue at `0x05AACA` saves `r9-r14/pr/macl/gbr` (9 longwords).
- Main `0x05AAE2–0x05AAFC`; `bra 0x05ACCA`; epilogue `0x05ACCA–0x05ACDC` does `add #4,r15` (1 longword) and restores `gbr/macl/pr/r14-r10` (8 longwords); `RTS 0x05ACDC`.
- Continuation code `0x05AB20–0x05ACCA`; literal pool `0x05AB00–0x05AB1F` inclusive, with code resuming at `0x05AB20`.
- `0x05ACDE–0x05ACDF` is `69 F6` (`mov.l @r15+,r9`), a two-byte trailing restore after `RTS 0x05ACDC`. It is unreachable; `r9` is missing from the in-body restore, so the routine appears unbalanced in `r9`/SP (one longword). `0x05ACDE` is not an entry; `0x05ACE0` is the next entry.

## 4. `0x05ACE0–0x05AD0C`: no-prologue leaf

- `0x05ACE0–0x05AD06` is a confirmed no-prologue entry via data pointer `0x05BF44` and `jsr` at `0x05BF46`.
- Body ends `RTS 0x05AD06`. `0x05AD08–0x05AD09` is `80 65` (`mov.b r0,@(5,r6)`), an unreachable trailing store. `0x05AD0A–0x05AD0B` is `RTS`; `0x05AD0C–0x05AD0D` is `NOP`.
- No visible literal pool is assigned in this increment. `0x05AD0E` is the next entry.

## 5. `0x05AD0E–0x05ADE7`: GBR-only routines and missing restores

- `0x05AD0E–0x05AD24` saves GBR at entry; main `0x05AD10–0x05AD22`; `RTS 0x05AD24`. No visible in-body GBR restore appears.
- `0x05AD26–0x05AD67` is shared literal pool/data. The first dword is `4F 17 01 9E` (`0xFFFF9E01`), followed by `05 58` (`0x00000558`). It is not executable.
- `0x05AD68–0x05ADE4` saves GBR at entry; main `0x05AD6A–0x05ADE2`; `RTS 0x05ADE4`. `0x05ADE6–0x05ADE7` is `4F 17` (`ldc.l @r15+,gbr`), an unreachable trailing restore after `RTS`.
- `0x05AD68` uses the far literal pool `0x05AF40–0x05AF93`.
- Open consistency issue: if these are real entries, they leave GBR unbalanced. The listing does not show an in-body restore, and the trailing restore is unreachable. Do not assert full balance without a call-site/tail-call/trampoline check.

## 6. `0x05ADE8–0x05AFF1`: full routine and NOP padding

- `0x05ADE8–0x05AFEE` saves `pr/macl/gbr`; main `0x05ADEE–0x05AF94`; epilogue `0x05AFE6–0x05AFEE`; `RTS 0x05AFEE`.
- Literal pool `0x05AF50–0x05AF93` inclusive. The routine uses `0x05AE90` for GBR setup and `add #-4,r15` at `0x05ADF2`.
- `0x05AFF0–0x05AFF1` is `00 09` (`NOP`), padding before the next entry `0x05AFF2`.

## 7. `0x05AFF2–0x05B1F4`: next entry and preliminary `0x05B124`

- `0x05AFF2–0x05B120` saves `r9-r14/gbr` (no `pr`); body `0x05AFF2–0x05B113`; epilogue `0x05B114–0x05B120` restores `gbr/r14-r10`; `RTS 0x05B120`. `0x05B122–0x05B123` is `69 F6` (`mov.l @r15+,r9`), an unreachable trailing restore. `r9` is missing from the in-body restore, so the routine appears one longword unbalanced in `r9`/SP. `0x05B124` is the next entry.
- `0x05B124–0x05B1F0` is preliminary: saves `r14/pr/macl/gbr`; main `0x05B12C–0x05B1EB`; epilogue `0x05B1EC–0x05B1F0` restores `macl/pr`; `RTS 0x05B1F0`. `0x05B1F2–0x05B1F3` is `6E F6` (`mov.l @r15+,r14`), an unreachable trailing restore. Literal pool `0x05B180–0x05B1C8` inclusive. GBR/r14 restore remains unbalanced and preliminary.
- `0x05B1F4` starts `2F D6` and is the next entry after `0x05B1F2`; it saves `r13/pr/macl/gbr` and uses the far literal at `0x05B410`. Its body and return boundary are not mapped in this increment.

## Literal pools and data boundaries

| Range | Role | Notes |
|---|---|---|
| `0x05A442–0x05A48B` | Shared literal pool for `0x05A270–0x05A440` | Includes `FFFF34C1`, `FFFF3628`, `FFFF1D99`, `FFFF1D80`, `FFFF1054`, `FFFF1E63`, `FFFF1CA8`, `0x8B0C`, `0x87C8`, `0x35CB` |
| `0x05A5F0–0x05A67F` | Literal pool for `0x05A48C–0x05AAC6` | Last data word starts `0x05A67C`; code resumes `0x05A680` |
| `0x05AB00–0x05AB1F` | Literal pool for `0x05AACA–0x05ACDC` | Includes `FFFF3628`, `FFFF1D12`, `FFFF1D7C`, `FFFF2150` |
| `0x05AD26–0x05AD67` | Shared pool/data for `0x05AD0E` | First dword `0xFFFF9E01`; then `0x00000558`; not executable |
| `0x05AF40–0x05AF93` | Far literal pool for `0x05AD68` | Includes `FFFF1D99`, `FFFF3628`, `FFFF1E7C`, `FFFF1C78`, `FFFF1D12` |
| `0x05AF50–0x05AF93` | Literal pool for `0x05ADE8` | Overlaps `0x05AF40–0x05AF93`; includes `FFFF8CD3`, `FFFF2150`, `FFFF1D7C`, `FFFF1E6E`, `FFFF1D12`, `FFFF1D80`, `FFFF1E63`, `FFFF1CA8`, `sub_22EFC`, `FFFF33E6`, `FFFF1D12` |
| `0x05B180–0x05B1C8` | Literal pool for preliminary `0x05B124` | Includes `0x908`, `0x504`, `0x506`, `0x4F2`, `FFFF85FF`, `FFFF1FBA`, `FFFF1FC2`, `FFFF1FAA`, `FFFF1FB2`, `sub_22DF8`, `FFFF2150`, `FFFF1D83`, `8CD3`, `FFFF1F9A`, `8B1B`, `855D`, `855E`, `FFFF1D99`, `FFFF3628`, `FFFF1054`, `FFFF1D12` |
| `0x05B410` | Far literal for next entry `0x05B1F4` | Used with `mov.l off_5B410,r0` / `ldc r0,gbr` at `0x05B1FC–0x05B1FE`; body not mapped |

## Confidence and open items

- High confidence: the `0x05A3B0` continuation, `0x05A3B8` orphan, `0x05A3BA` entry, all mapped entry/`RTS` boundaries, the `0x05A48C`/`0x05AACA` prologue/epilogue byte sequences (with their missing `r8`/`r9` restores flagged), the `0x05AACA` branch split, the `0x05ACDE` orphan, the `0x05ACE0` no-prologue entry, the `0x05AFF2` prologue/epilogue bytes (with its missing `r9` restore flagged), and the literal-pool extents listed above.
- Provisional: `0x05B124` as a full routine; its GBR/r14 restoration remains unbalanced. The `0x05B1F4` next-entry prologue is confirmed, but its body/return boundary is not.
- Open: apparent missing `r8`/`r9` restores and one-longword SP imbalance in `0x05A48C`/`0x05AACA`; missing in-body GBR restore for `0x05AD0E`/`0x05AD68`; missing in-body `r9` restore and one-longword SP imbalance in `0x05AFF2`; whether those are true entries, continuations, or trampolines; the exact zeroing span of the `FFFF8D5C` initializer; semantic labels/physical channel identities; whether trailing restores after `RTS` are compiler artifacts, intentional padding, or an ABI/listing issue; and the full `0x05B1F4` body.
- No semantic labels or physical-unit assignments are promoted.

## Next steps

1. Use the companion TSV as the boundary register; do not re-enter `0x05A3B8` as an entry.
2. Resolve the missing `r8`/`r9` restores and one-longword SP imbalance in `0x05A48C`/`0x05AACA`, the missing GBR restore for `0x05AD0E`/`0x05AD68`, and the missing `r9` restore/one-longword SP imbalance in `0x05AFF2`, by checking call sites, tail calls, trampolines, and return-address assumptions before declaring these routines balanced.
3. Map `0x05B1F4`'s body and the far literal `0x05B410`, then resolve the `0x05B124` GBR/r14 imbalance.
4. Update the Z11 census addendum with the `2027-01-01` correction note and continue the census from `0x05B1F4`.

**Change control:** evidence only; no ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes. This report is intended to be read with `EL19A_Z11_GAP_CLOSURE_AND_FOLLOW_ON_ENTRIES_2026-12-31.tsv` and `EL19A_Z11_RUNTIME_NEIGHBORHOOD_CENSUS_2026-12-31.md`.