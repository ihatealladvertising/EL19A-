# EL19A Z11 Runtime Neighborhood Census — 2026-12-31

**Scope:** Read-only physical disassembly census within Z11 (`0x052B6E–0x05D2AC`). This addendum records the completed local neighborhoods currently established in the R31 continuation. It does not change ROM, XML, XDF, or calibration definitions.

## Evidence and interpretation rules

- Addresses below are ROM byte addresses in the stock `VERSA f501.bin` disassembly.
- Routine boundaries are stated only where the listing's control flow and return/delay-slot sequence establish them.
- RAM records and state fields are described structurally. Their engineering labels and physical channel identities remain open unless independently proven.
- Literal pools are treated as data, not executable instructions.
- The census is not contiguous yet: the interval `0x599AE–0x59D92` has not been re-documented in this addendum and must not be silently attributed to the following routine.

## Correction note — 2026-12-31

The interval `0x0599AE–0x059D92` has now been mapped. See `EL19A_Z11_GAP_CLOSURE_AND_FOLLOW_ON_ENTRIES_2026-12-31.md` and its TSV. Key corrections:

- `0x0599AC` is an unreachable trailing restore after `RTS 0x0599AA`; SH-2 `RTS` has no delay slot. `0x0599AE–0x0599CC` is a separate tiny helper.
- `0x059D94` is interior to `0x059CC4–0x059FFA`; `0x059CC4` is a confirmed entry. `0x059FFC` is an unreachable trailing `r13` restore, not a delay slot. The routine has an internal pool `0x059EBA–0x059EF8` and a final pool `0x059FFE–0x05A018`.
- `0x0599F0–0x059B54` and `0x059B58–0x059C0C` are separate routines; `0x059B56`/`0x059C0E` are trailing/orphan bytes.
- `0x059C48` is a shared continuation stub; the trampoline entry is `0x059CAE`, with `0x059CAC` a 2-byte orphan.

## Correction note — 2027-01-01

The follow-on increment `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01.md` and its TSV resolve the remaining `0x05A3B8` entry/orphan question and map `0x05A48C–0x05AFEE` through `0x05B124`.

- `0x05A3B8` is a two-byte `80 46` orphan after `RTS 0x05A3B6`; the real entry is `0x05A3BA` (`4F 13` save GBR), ending at `RTS 0x05A440`.
- `0x05A3B0` is an internal continuation block, not a standalone entry.
- `0x05A48C–0x05AAC6` saves `r8-r14/pr/macl/gbr` but its epilogue restores only `gbr/macl/pr/r14-r9`; `r8` is missing and `0x05AAC8` is an unreachable trailing `r8` restore after `RTS 0x05AAC6`. `r8`/SP balance is unresolved.
- `0x05AACA–0x05ACDC` saves `r9-r14/pr/macl/gbr`, uses `bra 0x05ACCA`, and its epilogue restores only `gbr/macl/pr/r14-r10`; `r9` is missing and `0x05ACDE` is an unreachable trailing `r9` restore, not an entry. `r9`/SP balance is unresolved.
- `0x05ACE0–0x05AD06` is a no-prologue entry; `0x05AD08` is an unreachable trailing store, `0x05AD0A` is `RTS`, and `0x05AD0C` is `NOP`.
- `0x05AD0E–0x05AD24` and `0x05AD68–0x05ADE4` save GBR only; neither shows an in-body GBR restore. `0x05ADE6` is a trailing `ldc.l @r15+,gbr` after `RTS 0x05ADE4` and is unreachable.
- `0x05ADE8–0x05AFEE` saves `pr/macl/gbr`; `0x05AFF0` is `NOP`; `0x05AFF2` is the next entry (`r9-r14/gbr`, epilogue `0x05B114–0x05B120` restores `gbr/r14-r10`, trailing `r9` at `0x05B122`). `r9` is missing from the in-body restore, so the `r9`/SP balance is unresolved.
- `0x05B124` is the next entry after `0x05B120`; it saves `r14/pr/macl/gbr`, restores `macl/pr`, and has an unreachable trailing `r14` restore at `0x05B1F2`; next entry `0x05B1F4`. Its GBR/r14 restore remains unbalanced and preliminary.

## Established neighborhoods

| ROM span | Boundary / return evidence | Working structural interpretation | Confidence / open points |
|---|---|---|---|
| `0x056B3C–0x057E60` | RTS `0x057E5E`; delay-slot restore `0x057E60` | Multi-input measurement/qualification evaluator using working record `FFFF8B64`; reads several shared runtime records and writes qualification/status results. | High for evaluator structure; engineering purpose and individual input labels not proven. |
| `0x057E62–0x057E88` | Initializer | Clears/initializes fields in working record `FFFF8B64`. | High for initialization role. |
| `0x057E9C–0x057EA0` | Short branch trampoline | Control-flow bridge into next executable neighborhood. | High. |
| `0x057EA0–0x05808C` | RTS `0x05808A`; delay-slot restore `0x05808C` | Status-conditioned fixed-point measurement/limit preparation; uses `FFFF8C58`, shared state, helper calls, and writes results into `FFFF2118`. | High for calculation/limit-preparation structure; engineering quantity unknown. |
| `0x05808E–0x05837A` | RTS `0x058378`; delay-slot restore `0x05837A` | Signed-difference calculations, fixed-point transformations, saturation/bounds, and ROM constant/table references; working record `FFFF8C98`. | High for arithmetic and bounds; units/meaning unresolved. |
| `0x05837C–0x0588B6` | RTS `0x0588B4`; delay-slot restore `0x0588B6` | Further paired-value calculation and bounded output path; working record `FFFF8CC8`; references ROM data near `0x0E8C0`, `0x0E94C`, `0x0F53E`, `0x0F58E`, `0x0F59A`. | High for pair/bound structure; calibration semantics not assigned. |
| `0x0588BA–0x058BE4` | RTS `0x058BE2`; delay-slot restore `0x058BE4` | Validity-aware pairwise limit selector using working record `FFFF8D18`; includes sentinel handling. | High for selector/validity behavior; source quantity unknown. |
| `0x058BF8–0x059196` | RTS `0x059194`; delay-slot restore `0x059196` | Status aggregation and runtime-record update. Uses indexed arrays/state from `FFFF34C1`, `FFFF1D8E`, `FFFF860B`; calls `sub_58F16` and `sub_5919A`; updates `FFFF33E6` and packed flags in `FFFF34C1`. | High for aggregation/update structure; state names and channel meaning unresolved. |
| `0x05919A–0x0599AC` | RTS `0x0599AA`; delay-slot restore `0x0599AC` | Paired-channel calculation/validity evaluator using working record `FFFF8D5C`; signed differences, fixed-point transforms, saturation, and paired outputs/validity flags. References ROM data near `0x08D5E`, `0x096D0`, `0x097AE`, `0x0987E`, `0x09588`; calls `sub_22F54`, `sub_223FE`, `sub_21AC0`. | High for calculation and validity structure; physical channel identities and engineering units unknown. |
| `0x059D94–0x059FFC` | RTS `0x059FFA`; delay-slot restore `0x059FFC` | Tail of a state-dependent runtime status/correction qualification evaluator. Checks shared flags/state including `FFFF1D81`, `FFFF860B`, `FFFF1C6C`, `FFFF1D7C`, `FFFF1D7E`; uses `FFFF1054`, `FFFF1F9A`, thresholds/constants and updates status fields including `FFFF1E6E+3` and result at `FFFF1D12+0x24`. | High for state-dependent qualification/dispatch structure; exact routine entry is not established by the excerpt and no specific state labels should be assigned. |

## Literal-pool and boundary notes

- The routine begins at `0x059CC4` and returns at `0x059FFA`; `0x059FFC` is an unreachable trailing `r13` restore, not a delay slot. The routine also has an internal pool at `0x059EBA–0x059EF8`.
- The following bytes beginning at `0x059FFE` are a literal/data pool, not part of the preceding executable body. The observed pool includes words `0x02AD`, `0x0686`, `0x859C` and pointers/references including `FFFF1E6E`, `FFFF1054`, `FFFF1F9A`, `0x8D47`, `0x869A`, and `0x9686`. The full pool end and next executable entry remain to be verified.
- `0x059CC4` is a confirmed function entry (`2F D6` save r13, `2F E6` save r14, `4F 13` save gbr). The available excerpt begins at `0x059D94`, inside the routine that returns at `0x059FFA`.
- The intervening physical interval `0x0599AE–0x059D92` has been mapped in `EL19A_Z11_GAP_CLOSURE_AND_FOLLOW_ON_ENTRIES_2026-12-31.md`; the older table rows are superseded by that report where they conflict.

## Structural observations

This neighborhood is a cluster of runtime calculation and qualification helpers, not a single monolithic function. Repeated patterns include:
1. per-channel or paired-value staging into RAM working records;
2. signed-difference and fixed-point arithmetic;
3. saturation, limit selection, and sentinel/validity handling;
4. status aggregation and packed-flag updates;
5. shared runtime records used across helper boundaries.

These patterns support a common measurement/qualification subsystem interpretation. They do not, by themselves, establish that the inputs are particular sensors, identify the physical channels, or prove a specific control-system function.

## Next physical census steps

1. The `0x0599AE–0x059D92` interval and the follow-on entries through `0x05A48C` are mapped in `EL19A_Z11_GAP_CLOSURE_AND_FOLLOW_ON_ENTRIES_2026-12-31.md` and its TSV; the interval is no longer a gap.
2. The `0x05A3B8` entry/orphan question is resolved: the entry is `0x05A3BA`, `0x05A3B8` is a two-byte `80 46` orphan, and `0x05A3B0` is an internal continuation block. The `0x05A48C–0x05AFEE` cluster and the `0x05B124`/`0x05B1F4` boundary are recorded in `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01.md` and its TSV.
3. Continue from `0x05B1F4`, reusing the `RTS → trailing restore → pool → 2-byte orphan → entry` pattern.
4. Reconcile the new boundaries with the existing Z11 neighborhood map before extending the census further.

**Change control:** This document records evidence only. No ROM bytes, calibration definitions, XML/XDF files, or existing atlas boundaries are modified by this addendum.
