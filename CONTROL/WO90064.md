# WO90064 — Trace EL19A counterparts to Nissan MBT and fresh-air maps

<!-- WO_META_START -->
{
  "wo_id": "WO90064",
  "title": "Trace EL19A counterparts to Nissan MBT and fresh-air maps",
  "lane": "aistudio",
  "status": "CLOSED",
  "priority": "P2",
  "owner": "chatgpt-worker-wo90064-2026-12-05",
  "branch": "main",
  "target_scope": ["EL19A ROM calibration candidates", "ROM:0x09151", "ROM:0x09191", "ROM:0x091A1", "ROM:0x09471", "CONTROL/WO65156.md", "CONTROL/WO90064.md"],
  "depends_on": ["WO65156", "WO70099", "WO70107"]
}
<!-- WO_META_END -->

**Status:** CLOSED — BOUNDED COMPLETE
**Disposition:** RECONCILE (report-level; no FND/REC record written — see Closeout)
**Baseline:** WO65156 (CF48D donor-only geometry/reader trace), reused as the pinned comparison pattern; nothing from CF48D is transferred to EL19A.

## Claim note

The user directed "work and close WO90064". The record was `IN_PROGRESS` under `local-worker-wo90064-2026-12-05` from 2026-12-05, but that owner never recorded any progress: on takeover the body was still the untouched template (`**Status:** OPEN — available to any worker…`) and no artifact, checkpoint or partial result existed. This is therefore an explicit, user-directed handoff of a stale claim, published as a normal non-force commit on `main`; the protocol's "do not duplicate another owner's active investigation" rule is satisfied because there was no investigation to duplicate. The prior owner ID is retained here rather than erased.

## Verdict

| Question | Result |
|---|---|
| Does EL19A contain the CF48D objects at `0x9191`, `0x91A1`, `0x9471`? | **No.** Those are CF48D addresses. In EL19A `0x9191`/`0x91A1` fall inside a raw data blob (`dword_9190`, `0x80`-filled) and `0x9471` is **code** (`mov.b @(r0,r6)` block near `0x94714`). `0x9151` is a word constant (`word_9152 = h'370`) followed by `dword_9154` data. |
| Is the `0x9000–0x94FF` negative a scan gap? | **No — bounded negative.** The hash-pinned Stage-16 listing carries the complete byte image of the range (1280/1280 bytes present), and the committed scanner inventory (`EVIDENCE/SH7058_CROSS_ROM_SCANS_V1/tsv/VERSA f501_bfe037e8.tables.tsv`) lists **zero** tables in `0x9000–0x94FF`. |
| Does EL19A have a structural counterpart pair? | **Yes — family candidate only.** `0xAB62`/`0xAB72` (`dword_AB20+0x42` / `+0x52`), adjacent 4×4 `uint8` maps, both `3D_AXIS`, read inside one function through one shared engine with one shared 4-point raw-UBYTE axis pair. |
| Same geometry? | **Yes** for extent/type: 16 B each, 4×4 `uint8`, contiguous (`0xAB62–0xAB72–0xAB82`), same shape class as `0x9191`/`0x91A1`. |
| Same reader mechanics? | **No.** CF48D reads both through thin front-ends onto a shared 4-column **bilinear** stage (`loc_74B8`). EL19A's pair uses `sub_22B7C`, a paired **lookup/arbitration** engine that returns exactly one byte; EL19A's other eight 4×4 maps use the bilinear façade `sub_22B44` instead. |
| Chained dependency like CF48D `0x9471` → `0x91A1`? | **Not present.** Neither read is preceded by a 16×16 map read; queries come from raw RAM bytes (`FFFF859C+8`, `FFFF33E6+8`). |
| Do the two EL19A output paths interact? | **Not demonstrated.** Results land in two different result cells (`FFFF2BF7`, `FFFF2B4B`) and neither read consumes the other's cell. |
| MBT flame-speed / fresh-air-rate in EL19A? | **Not supported.** No target bytes, axes, readers or consumers encode those semantics. |

## Pinned inputs (verified this session)

| Input | Status | Identity |
|---|---|---|
| EL19A Stage-16 annotated listing (`out/wo90063/el19a.lst`, extracted byte-for-byte from `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip`) | verified | SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`, 27,045,080 B, 509,428 lines — matches WO90067's pin |
| `EVIDENCE/SH7058_CROSS_ROM_SCANS_V1/tsv/VERSA f501_bfe037e8.tables.tsv` | verified | 291 table records; read from `origin/main` |
| `EVIDENCE/SH7058_CROSS_ROM_SCANS_V1/tsv/CF48D_fceae3e6.tables.tsv` | verified | CF48D baseline inventory |
| `CALIBRATIONS/EL19A_1.3.xml` / `EL19A_1.3_manifest.md`, `EL19A_1.0_manifest.md` | verified | prior provisional labels and axis rows for `0xAB62`/`0xAB72` |
| Raw `EVIDENCE/VERSA f501.bin` | **not present** in this workspace or on `origin/main` (only traces/scans reference it) | target bytes therefore taken from the hash-pinned listing; its derived payload hashes are cross-checked against the committed inventory and manifest, which agree |

## 1. Target-side `0x91xx` / `0x94xx`

The listing has full byte coverage of `0x9000–0x94FF`, so absence is meaningful:

| CF48D address | CF48D | EL19A |
|---|---|---|
| `0x09151` | 4×4 `uint8` map (`3D_AXIS`) | `word_9152 = h'370` + `dword_9154` data; a `h'9151` word constant is compared against `FFFF9151` at `0x60E2E`–`0x643C8` |
| `0x09191` | 4×4 `uint8` map | inside `dword_9190` data (bytes `C8 FF FF 00 00 03 D8 03 E8 FF FF FF FF 00 0B 00 …`) |
| `0x091A1` | 4×4 `uint8` map | inside the following `0x80`-filled data blob (`22 00 00 FF FF 00 18 00 88 00 2D …`) |
| `0x09471` | 16×16 `uint8` map | **code**: `mov.b @(r0,r6), r5` / `extu.b r5,r4` block at `0x94714`–`0x9471E` |

The EL19A analogue of `0x09471` is therefore not a map at all, and none of the four WO-quoted "EL19A candidates" is a target object in EL19A. The scanner inventory independently reports zero tables for the whole `0x9000–0x94FF` range.

## 2. The EL19A structural family: `0xAB62` / `0xAB72`

Both pointer entries are symbol-relative, not literal:

- `off_6E820` (`0x6E820`): `.data.l dword_AB20+h'52` → `0xAB72`
- `off_6E828` (`0x6E828`): `.data.l dword_AB20+h'42` → `0xAB62`
- `off_6E81C` (`0x6E81C`): `.data.l dword_F518+h'36` → `0x0F54E` (axis base)

Payloads, verified from listing bytes and matching the committed inventory and both manifests (`sha256 fc748890f384f6580d98ec165be97c1035444ca3cb4f3c6b68f2fc404d98b9c2`):

| Object | Bytes (4×4, row-major) |
|---|---|
| `0x0AB62` | `14 14 1E 1E` / `14 1E 1E 1E` / `14 1E 28 32` / `19 28 32 3C` |
| `0x0AB72` | `14 14 1E 1E` / `14 1E 1E 1E` / `14 1E 28 32` / `19 28 32 3C` |

**The two payloads are byte-identical.** This is a real difference from CF48D, whose twins also share geometry and axes but hold distinct payloads.

Axes (shared by both reads, both raw UBYTE, no ×4 or ×16 transform):

| Axis | Bytes | Points |
|---|---|---|
| `0x0F54E` (r5) | `00 2C 46 50` | 0 / 44 / 70 / 80 |
| `0x0F552` (r6) | `00 17 28 2D` | 0 / 23 / 40 / 45 |

Adjacent `0x0F556` = `00 32 64 96 C8 FA FD FF` is an 8-point axis used by the 8×8 readers; it is not read by this 4-point pair (max index 3), and is recorded only to bound the window.

## 3. Instruction-anchored trace

**Callsite 1 — `0xAB72`, `call_pc 0x6E6B8`, inside `sub_6E3CC` (entry `0x6E3CC`, `r11 = FFFF2150` at `0x6E56C`, `r14 = 0x0F54E` at `0x6E6A6`):**

| PC | Effect |
|---|---|
| `0x6E6A2` | `r7 = FFFF859C` |
| `0x6E6AA` | `mov.b @(8,r7), r0` → **query = u8[FFFF859C+8]**, `extu.b` at `0x6E6B4` |
| `0x6E6AC`/`0x6E6B0` | `r6 = r14`, `r6 += 4` → `0x0F552` |
| `0x6E6AE` | `r4 = 0xAB72` (map base) |
| `0x6E6B2` | `r2 = sub_22B7C` |
| `0x6E6B6` | `r5 = r14` → `0x0F54E` |
| `0x6E6B8` | `jsr @r2` → `sub_22B7C(0xAB72, 0x0F54E, 0x0F552, q)` |
| `0x6E6BE`/`0x6E6C2` | `r0 = h'AA7`, `mov.b r6, @(r0,r11)` → **result `u8[FFFF2BF7]`** |

**Callsite 2 — `0xAB62`, `call_pc 0x6E6FE`, same function:**

| PC | Effect |
|---|---|
| `0x6E6C0`/`0x6E6C4`/`0x6E6C8` | `r3 = FFFF33E6`; `u16[FFFF33E6+6]` read, `extu.w`, rounded down (shift sequence `0x6E6C8`–`0x6E6E8`) and clamped — staged as the second axis query byte |
| `0x6E6F0` | `mov.b @(8,r3), r0` → **query = u8[FFFF33E6+8]**, `extu.b` at `0x6E6F8` |
| `0x6E6F2` | `r5 = r14` → `0x0F54E` (unchanged) |
| `0x6E6F4` | `r4 = 0xAB62` (map base) |
| `0x6E6FC` | `r14 += 4` |
| `0x6E6FE` | `jsr @r1` → `sub_22B7C(0xAB62, 0x0F54E, 0x0F552, q)`; delay slot `mov r14, r6` → `0x0F552` |
| `0x6E704`/`0x6E708` | `r0 = h'9FB`, `mov.b r5, @(r0,r11)` → **result `u8[FFFF2B4B]`** |
| `0x6E70E`/`0x6E712`/`0x6E716` | `mov.w @(r0,r11)` with `r0 = h'9F8` → `u16[FFFF2B48]`, `extu.w`, clamped against `r7 = 0xFFFF` — a different cell, **not** the stored result |

**Shared engine `sub_22B7C` (`0x22B7C`, already carrying the prior `[RP-002]` annotation "paired 4×4 UBYTE lookup/arbitration engine"):**

- `extu.b r7,r7`; moves the query into the search argument.
- Two 4-point searches, each via `sub_233CC` with `r4 = 3` (`0x22B88`, `0x22B96`).
- `sub_233CC` (`0x233CC`) is a descending raw-UBYTE axis scan (`mov.b @(r0,r4)`, `extu.b`, `cmp/eq`, `cmp/hi`, `add #-1,r4`, `cmp/pz`, return index `r4` / fraction `r5`) with a 16-bit fixed-point interior fraction via `sub_23700`; its sibling `sub_2344C` (`0x2344C`) is the same search with axis breakpoints ×4 and the query unchanged. This is the exact structural analogue of CF48D's `sub_7680` (raw) / `sub_7700` (×4), and it explains the CF48D reader asymmetry seen at `0x6F18`.
- After the two searches it composes a single byte offset (base + returned index + 4 × a returned fraction, `0x22BA2`–`0x22BB2`) and returns exactly one byte with `mov.b @r4, r0` (`0x22BB6`). **There is no 4-point bilinear blend block analogous to CF48D's `loc_74B8`.** The exact fraction roll-up is left explicitly unresolved rather than asserted.
- Callers are only these two sites (`0x6E6B8`, `0x6E6FE`); the census is exhaustive for the literal pointer entries (grep count 8 = 2 calls + pointer/annotation lines).

## 4. Comparison with the CF48D pattern (WO65156)

| Dimension | CF48D `0x9191` / `0x91A1` | EL19A `0xAB72` / `0xAB62` |
|---|---|---|
| Geometry | 4×4 UBYTE, 16 B, contiguous | identical (16 B, 4×4 `uint8`, contiguous) |
| Payloads | distinct | **byte-identical duplicates** |
| Axis pair | shared: `0xB2D9` (`08 38 58 78`), `0xB2D5` (`10 20 40 70`) | shared: `0x0F54E` (`00 2C 46 50`), `0x0F552` (`00 17 28 2D`) |
| Reader façade | two separate front-ends (`sub_6E94`, `sub_6F0C`) | **one** engine (`sub_22B7C`) for both, in the **same** call block |
| Shared tail | 4-column **bilinear** (`loc_74B8`, `r5 = 4`) | single-byte **arbitration** lookup; bilinear is the *other* façade (`sub_22B44`) |
| Axis-search helpers | `sub_7680` (raw) + `sub_7700` (×4 query) | `sub_233CC` (raw) + `sub_2344C` (×4 breakpoints) — same family, different callers |
| Query source | two different RAM bytes (`FFFF85DC+5`, `FFFF846E`, `FFFF847E`) | two different RAM bytes (`FFFF859C+8`, `FFFF33E6+8`) plus a rounded/clamped `u16[FFFF33E6+6]` |
| Result cells | `FFFF10B4+0x2CB` / `FFFF8548+0x47` | `FFFF2BF7` / `FFFF2B4B` |
| Chained input dependency | fresh-air map fed from the `0x9471` 16×16 map's input domain | **none** — no preceding map read |
| Output-path interaction | none traced | none traced |
| Physical identity/units | unresolved | unresolved |

## 5. Unresolved edges (explicit stop boundary)

1. Physical identity, units, direction and engineering scaling of `0xAB62`/`0xAB72` — nothing in the engine encodes a physical unit; both are unsigned-byte quantities.
2. The exact interior fraction roll-up inside `sub_22B7C` (`0x22BA2`–`0x22BB2`), and whether the single returned byte is a nearest-cell selection or a degenerate interpolation.
3. Query producers: `u8[FFFF859C+8]`, `u8[FFFF33E6+8]` and `u16[FFFF33E6+6]` are RAM reads of untraced origin; their enabling conditions (`0x6E676`–`0x6E6A0`, `0x6E6C0`–`0x6E6D8`) were not resolved.
4. First real consumer of `FFFF2BF7` and `FFFF2B4B`: no literal reference was traced; the `u16[FFFF2B48]` read at `0x6E70E` is a neighbouring cell, not the result.
5. The remaining eight 4×4 EL19A maps (bilinear `sub_22B44`, e.g. `0x9F7E`, `0xA0E2`, `0xA272`, `0xA3C2`, `0xA652`, `0xAC12`, `0xAFC2`, `0xAFF2`) were inventoried and classified, not fully traced; that is a separate bounded scope.
6. Computed-address / GBR-relative readers for these two maps: none found (all accesses go through the literal pointer pool); a fully computed base for them is not excluded.
7. Donor A2L/XML sources: no donor file names `0xAB62`/`0xAB72`; the EL19A labels in `EL19A_1.3.xml` ("[P] Fuel Cut Timing Map 1/2 [S]") are prior **provisional target** labels (WO70031), not donor-derived and not evidence of MBT/flame-speed/fresh-air semantics.

## 6. Reused evidence / no-repeat work

- Reused the WO65156 CF48D verdict and its pinned `CF48D.bin`/`.lst`/`.xml` triplet; did not re-derive the CF48D reader tails beyond the comparison needed here.
- Reused the existing `[RP-002]`/`[RP-007]` listing annotations for `sub_22B7C`/`sub_233CC`/`sub_2344C`, the existing `EL19A_F501_0AFF2_2AXIS` and `EL19A_F501_0F10E` reader traces, the committed scanner inventory (291 EL19A tables) and the committed EL19A 1.0/1.3 axis manifest rows rather than re-deriving them.
- Did not re-run the `0x7800–0x9B00` limiter sweep, the `0x91xx` family census, or the canonical 377 reconciliation.

## Closeout

- **BOUNDED COMPLETE.** EL19A has **no** counterpart at the CF48D MBT / fresh-air addresses (`0x9151`, `0x9191`, `0x91A1`, `0x9471` — two are data blobs, one is a word constant, one is code), established against a fully covered range rather than a scan gap. EL19A does contain a **family candidate** pair, `0xAB62`/`0xAB72`: same 4×4 `uint8` geometry and a shared raw-UBYTE 4-point axis pair, but byte-identical payloads, one shared **arbitration** reader instead of two bilinear front-ends, distinct queries and distinct result cells, and no chained `0x9471`-style input dependency. No target evidence supports MBT flame-speed or cylinder fresh-air-rate semantics in EL19A; CF48D's "flame speed"/"fresh air" labels remain donor XML hypotheses only.
- **Disposition: RECONCILE.** The result materially qualifies the provisional reading of `0xAB62`/`0xAB72` (they mirror the CF48D structural pattern but are not MBT/fresh-air counterparts, and their reader is not bilinear). It is recorded in this report rather than as a new FND/REC because this WO's own acceptance clause forbids modifying Findings; a follow-on WO is the correct place to promote it into `FINDINGS/INDEX.md`.
- **Files changed:** `CONTROL/WO90064.md`, `EVIDENCE/EL19A_MBT_DISCOVERY/wo90064_crosswalk.tsv`. No ROM, LST, A2L, calibration XML, Findings, workbook, tool or legacy FIFO file was modified.
