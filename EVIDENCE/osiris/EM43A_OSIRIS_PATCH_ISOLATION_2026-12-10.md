# EM43A Osiris Patch Isolation — Tuned-vs-Stock Complete Enumeration (2026-12-10)

## Source pins

| Item | Value |
|---|---|
| Tuned ROM | `EM43A.OsirisROM.romdata.bin` (1,048,576 B), SHA-256 `a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca` |
| Stock ROM | `EM43A Back To Stock.OsirisROM.romdata.bin` (1,048,576 B), SHA-256 `cabefd4be7cf13cfb8c81753cee830e0713a156d39487e3ab11f2636b885692c` |
| Tuned listing | `EM43A.OsirisROM.romdata.bin.lst` (477,416 lines) |
| Stock listing | `EM43A.bin.lst` (476,185 lines) |
| Range inventory | `EM43A_OSIRIS_PATCH_ISOLATION_2026-12-10.tsv` (this directory, 166 rows) |
| Prior evidence reconciled | `OSIRIS_RESIDENT_EXTENSION_2026-12-01.md`, `EM43A_LIVE_TUNE_RAM_WRITE_PATH_2026-12-02.md`, `EM43A_MAP_SELECTION_TRACE_2026-12-01.md`, `EM43A_MIRROR_FOLLOWUP_2026-12-01.md` / `_2_PAGES`, `EM43A_UPREV_ADDED_LOOKUP_OBJECT_2026-12-01.md`, `UPREV_EM43A_PATCH_0BE424_0BE710.disasm.txt` |

**Binary diff total: 12,341 differing bytes in 166 contiguous ranges, in three clusters.**

| Cluster | Ranges | Bytes | Stock content | Nature |
|---|---|---|---|---|
| A — low region | 58 (ranges 000–057) | 1,788 | `0xFF` (erased/unprogrammed) | Tuned-only fill: run table, duplicate lookup object, U16 ramps, pointer tables, code-like dead blocks |
| B — stock-code edits | 45 (ranges 058–102) | 167 | Programmed stock code/data | Checksum pair (8 B), 3 payload retargets, 35 RAM-address retargets, 5 selector/stub bytes (+ stub word) |
| C — tail | 63 (ranges 103–165) | 10,386 | `0xFF` except where noted | Patch banner+code `BE3F0–BE70F` (800 B span, 756 diff bytes), tail records `BFF90–BFFFF` (65 B diffs), appended pages `C0000–C27FF` (9,565 B) |

No other byte differs. In particular the SH-2 vector table, all ROM calibration tables consumed by unmodified stock code, and every code byte outside the 45 B-cluster ranges are byte-identical.

---

## Cluster A — low region (`6500–65FF`, `7100–7973`), stock = `FF`

### A1. `006500–0065FF` (256 B, range 000)

Tuned-only descending run table: `0x32` stepping down to `0x28` (11 distinct values, no `00`/`FF`). Referenced exactly once, by a pointer-table entry at `0x751C` (`00006500`) inside the `7518` table (see A4). No reader of the 256-byte span was found in either listing (bounded negative).

### A2. `007100–0072CF` (464 B, ranges 001–002 plus internal `FF`-identical gaps)

| Sub-range | Content |
|---|---|
| `7100–71FF` | 256-byte object, byte-identical to page segment `C0020–C011F` (SHA-256 `5fd59e13…0712f5e`, 43 distinct values `0x22–0x5D`, first byte `0x3C`). No verified reader in stock or tuned code (bounded negative). Treated by prior work as the "UpRev-added lookup object"; binary identity with the `C0020` page segment is confirmed here. |
| `7200–7223` | Head bytes incl. ramp fragments (`05 2F 14 5C 4F BC …`). |
| `7224–72BF` (within range 001) | U16 ramp `0017 0022 002E … 00AC` then repeated `0032`. No `off_7224` reference in either listing. Consumer unresolved. |
| `72C0–72CF` | Ramp `05 0A 0F … 50` (steps of 5). |
| `72E0–72EF` (range 002) | Identity bytes `00 01 02 … 0F`. |

### A3. `0073C0–0074DB` (284 B, range 003)

Code-like SH-2 words (see `T3_low_disasm.txt` L1889). Loads literals from the `7560/7568/756C/7558/755C` pool and calls a helper via `7584 = 0002676C`, and `26A50` via `7550`. BE32 reference counts for `73C0`, `7586`, `7660`, `779E`, `7518` are **zero in both listings**. Prior branch-target analysis (WO70111/WO70116, cited in `OSIRIS_RESIDENT_EXTENSION` §4.1) classifies `73C0–74DB`, `7586–763E`, `7660–7721`, `779E–787B` as unreachable inert remnants whose only references are internal tables. This session confirms the zero-reference counts; the branch-scan conclusion is inherited, not re-derived. **Classification: inert (no proven entry), semantics of contents unresolved.**

### A4. Pointer/literal tables `7518–7587`, `78B8–7973`, `7960–7973` (ranges 004–057, sparse)

- `7518`: 18-entry BE32 pointer table headed by `00006500` (A1), `00007100` (A2), … — entries point only within the low region.
- `7560–7587`: literal pool consumed by the `73C0` block (incl. `7584 = 0002676C`).
- `7586–763E`, `7660–7721`, `779E–787B`: code-like blocks, same inert classification as A3.
- `78B8`: U16-pair-like table (unaligned words, e.g. `84BD 000B FFF2 000B FFF3 FFFF 1860 …`).
- `7960–7973`: BE32 pointers into the low region only.

All A-cluster references are internal to `6500–7973`. No stock-code pointer enters the region.

---

## Cluster B — stock-code edits (45 ranges, 167 bytes)

### B1. Nissan checksum pair

| Address | Stock | Tuned |
|---|---|---|
| `009964` | `3EBF08F7` | `DE29D499` |
| `00996C` | `C5AC899F` | `A8E2CBBD` |

The 12-record × 8-byte table at `009954` is unmodified. Tuned dump (records 2–3 carry the changed words): rec2 = `DE29D499 00C0B022`, rec3 = `A8E2CBBD 002D82D8`, rec4 = `0012BFFF 00000000`. An earlier version of this note attributed `(len …)` values to these records (`00C0B022` len `0x2D82D8` / `002D82D8` len `0xDBFFF`); that attribution is **withdrawn** — it does not parse as (start,len) within the 1 MiB ROM (`0x00C0B022` exceeds the image; `0x2D82D8+0xDBFFF` overruns it), and the 2026-12-11 audit did not reproduce the CRC ranges from it. Both tuned words verify as CRC-32 (IEEE, init `FFFFFFFF`, final XOR, big-endian stored) — inherited from `OSIRIS_RESIDENT_EXTENSION` §6, spot-consistent with the unchanged table; covered-range attribution remains unverified.

### B2. Payload retargets (3 slots; diff byte ranges start at slot+1)

| Slot | Stock EA | Tuned EA | Consumer entry |
|---|---|---|---|
| `028880` | `00081BDC` | `000BE424` | `sub_28830` trampoline (`mov.l off_28880,r2; jsr @r2`), called from `INT_TRAPA62 @289E8+0x66` |
| `02FF50` | `00034214` | `000BE48E` | `sub_2FCA4` dispatch chain (XREF `sub_2FCA4+0x278`) |
| `0BAA84` | `0008375E` | `000BE5DC` | `loc_BAA52` in the `BA9EC` chunk (`mov.l off_BAA84,r2; jsr @r2`), sole caller of the chunk is `sub_BB13C` via `bsr @BAA04` |

The `28880` trampoline is otherwise byte-identical: tuned and stock both `jsr @r2; jmp loc_2CF18` with the `2CF18` block showing zero diffs (`2CF18–2D780`).

### B3. RAM-address retargets (35 aligned BE32 slots)

**Count note:** binary scan finds **35** slots whose stock word is a ROM effective address (`0000xxxx–0008xxxx`) and whose tuned word is a RAM mirror address `FFFF60xx–FFFF67xx`. Prior reports say 34 (and once "forty"); the discrepancy is `04B45C`, the `sub_4B3E8` base literal, which some counts exclude. The full 35-slot list is in the TSV (B-cluster rows). Distinct mirror targets: 14; distinct (stock source → mirror target) pairs: 15, because `FFFF62A0` is fed from two stock sources.

Mirror-segment fidelity measured this session (tuned mirror page `C0000` vs stock source bytes):

| Mirror offset | Stock source | Slots fed | Exact-prefix / equality vs stock source |
|---|---|---|---|
| `FFFF6040` (+0x00) | `009568` | 1 (`04B45C`) | prefix 17 B; eq512 = 30/512 |
| `FFFF6050` (+0x10) | `0096D8` | 1 (`06DDEC`) | prefix 14 B; eq20 = 20/20 (short) |
| `FFFF6160` (+0x120) | `00FB0C` | 1 (`03A654`) | prefix 128 B; eq129 |
| `FFFF6260` (+0x220) | `00AA6A` | 1 (`051620`) | prefix 64 B; eq71 |
| `FFFF62A0` (+0x260) | `00CA9E` (7 slots) and `011BC4` (6 slots) | 13 | **512/512 exact** for both sources (sources identical over 512 B) |
| `FFFF64A0` (+0x460) | `00D61E` | 1 (`05F614`) | **512/512 exact** |
| `FFFF66A0` (+0x660) | `00A49A` | 2 (`02CE80`, `03B7E8`) | prefix 256 B; eq327 |
| `FFFF67A0/A2/A4/A6/A8/B0` (+0x760) | `009784/009486/009692/009724/00ECF0/00EAA0` | 14 (`67A0`×4, `67A2`×2, `67A4`×2, `67A6`×4, `67A8`×1, `67B0`×1) | head U16/first bytes only (prefix 2–16 B); page bytes at `+0x760`: `78C2 6CF3 2000 00AC 8080 8080 FFFF 74FF` |
| `FFFF67C0` (+0x780) | `00D59E` | 1 (`06DB7C`) | prefix 128 B to page end |

Page tiling (offset within 0x800 page): `+000` 32 B header/descriptor, `+020` 256 B object (= A2/`7100` duplicate), `+120` `FB0C` 128 B, `+1A0–21F` `FF` gap 128 B, `+220` `AA6A` 64 B, `+260` `CA9E` 512 B, `+460` `D61E` 512 B, `+660` `A49A` 256 B, `+760` 16 B scalar/head table, `+770` `EAA0` 16 B, `+780` `D59E` 128 B. Segment semantics beyond the measured prefixes are **not** proven; only the head words at `+0,+6,+8,+0xE` are known-consumed (via `sub_4B3E8`).

### B4. Other single-byte/word edits (7 ranges)

| Address | Stock → tuned | Site | Effect |
|---|---|---|---|
| `033647` | `cmp/eq #1` → `#3` | `sub_33640 @33646` | `U8[FFFF8004]` selector: tuned routes value 3 → `loc_3365C` (stock sent 1 there) |
| `03364F` | `cmp/eq #2` → `#4` | `sub_33640 @3364E` | Tuned routes value 4 → `loc_33762`; otherwise `bra sub_34214` with `r4=0x27`, delay `r5=0x11` |
| `04B36C` (6 B) | stock body → `E000 000B 0009` (`mov #0,r0; rts; nop`) | `sub_4B36C` stub | Body after `4B371` byte-identical but unreachable. Stock body tests `U8[FFFF1DA4]` bit7/`#8` and ROM `8F74/8F63`, returns `NOT(bit7)`. Caller `4AFB6: bsr sub_4B36C; mov r0,r14` OR-chain — tuned always contributes 0. |
| `0B70C9` | `mov #0x81` → `0x83` | `sub_B70BC` service code (+2) | `GBR=FFFFB7BC` block |
| `0B717D` | `mov #0x82` → `0x84` | `sub_B70BC` service code (+2) | Same block |

---

## Cluster C — tail (stock = `FF`)

### C1. Patch `BE3F0–BE70F`

- Banner `BE3F0–BE423`: `MK-Ultra ROM Patch v 1.03 Copyright UpRev, LLC 2007\0` (52 B incl. NUL; 51 B text).
- Code `BE424–BE70F`: **748 bytes / 374 words** (correction of an earlier 752-byte figure; see `UPREV_EM43A_PATCH_0BE424_0BE710.manifest.json`).

| Entry | Role |
|---|---|
| `sub_BE424` (via `28880` trampoline) | Loader. Gate `U32[FFFF6004]==0xAA5555AA` (first-entry only). Zeroes `FFFF6000/FFFF6008/FFFF600C` (`mov #IVECT1,r6` = 0 stores), copies `0x800` B from flash `0xC0000` (literal at `BE6C0`) to `FFFF6040` (512-word loop, `word_BE48C=0x200`). Literal at `BE440` is BE32 `FFFF32A9`, so the `BE42A` block sets bit0 at RAM `FFFF335A` (`FFFF32A9+0xB1`) — **not** a code byte. Tuned listing L410636–L410691. |
| `sub_BE48E` (via `2FF50`) | Diagnostic-request dispatch (verified against tuned listing L410696–L410888; semantics per `OSIRIS_UPREV_RESIDENT_PROTOCOL_2026-12-01.md` §2). Requires `r5==0x11` (request 17) and `U8[FFFF8003]==0xA1` (sign-extended `FFFFFFA1` compare) and nonzero static byte at `BE6E4`; reads op selector `U8[FFFF8005]`: op1 → `BE4D8`, op2 → `BE578`, op3 → `BE51E`; invalid op → `r5=18` + `jmp sub_34214`; failed `0x11`/`0xA1` guards → `r5=17` + `jmp sub_34214`. All writers take slot from `U8[FFFF8105]`, write marker `0xE1` at `FFFF810A+slot`, then call OEM frame builder `sub_2F01E`. Op1 `BE4D8`: copy 32 B from caller pointer `U32[FFFF8006]` → `FFFF810B+slot`, `2F01E` r5=34. Op3 `BE51E`: copy 32 B from static record `BE6D0+((U8[FFFF8006]&3)*32)` → `FFFF810B+slot`, `2F01E` r5=34. Op2 `BE578`: `L=(U8[FFFF8000]&0x3F)-6`; if L>0 copy L bytes `FFFF800A` → caller pointer `U32[FFFF8006]`, `2F01E` r5=2. |
| `sub_BE5DC` (via `BAA84`) | Per-cycle hook in the `BA9EC` chunk (tuned listing L410900–L410974). Calls `sub_8375E`, then `sub_BAC52`; decrements `U16[FFFF6000]` each call; bit5 of the decremented counter sets/clears bit2 of `U8[FFFF3402]` (`or #4` when clear via `bf loc_BE604`, `and #FB` when set); then page-selection state machine on `U8[FFFF2199]&0x0A`: stores that mask to `U8[FFFF6002]` every call (`BE640`); if previous `U8[FFFF6002]==0` → `U8[FFFF6003]:=0`; if `==8` and mask bit1 set → `U8[FFFF6003]++`; if `==8`, bit1 clear and mask nonzero → reload counter `U16[FFFF6000]:=(U8[FFFF6003]<<6)` (`bsr sub_BE674` delay slot at `BE63E` executes first) and call `sub_BE674`. **Epilogue anomaly (CFG-verified):** `BE5DC` pops `gbr/pr` (`BE644/BE646`) and `rts @BE648` with no pushes of its own; the caller chunk pushed `pr/gbr` once at `BA9EC`. `BE5DC` therefore consumes the chunk epilogue and tail-returns to the chunk's caller, making the tuned `BAA58: bsr sub_BAC52` unreachable — consistent since `BE5DC` already called `sub_BAC52` at `BE5E4`. Stock `sub_8375E` entry pushes normally. |
| `sub_BE64C` | Orphan getter: returns `U8[FFFF2199]&2` (`and #2,r0` in rts delay, tuned listing L410977–L410980). **No BE32 reference in either ROM** (aligned count 0/0) and no caller inside the patch disassembly. External branch-target scan bounded/unresolved. |
| `sub_BE674` | Mirror page-copy (tuned listing L410994–L411035). Selector is `idx=U8[FFFF6003]&0xF` only: if `idx==0` or `idx>5` returns; else `U8[FFFF6008]:=idx` and copies `0x800` B from flash `0xC0000+(idx-1)*0x800` to `FFFF6040`. (Side effect: `U32[FFFF600C]:=((U32[FFFF600C]<<4)|(U8[FFFF6003]&0xF))` — a nibble history register, not the selector.) Pages 0–4 reachable by computed offset even though only `0xC0000` has a BE32 literal. Does **not** write `FFFF2199`. |
| Descriptor `BE6BA–BE70F` | BE32s `FFFF6000` @`BE6BC`, `000C0000` @`BE6C0`, `FFFF6040` @`BE6C4`, `FFFF8105` @`BE6C8`, word `0800` @`BE6CC`, ASCII `UPRV` @`BE6D0`, `FFFFFFFF 01` data @`BE6D8`, `FFFFFFA1` @`BE6E8`, `OSRS` @`BE6EC`, then U16-like sequence `E1BC E1CC DD52 DF5D E049 DFA1 FAEC DFD9 …`. Record layout beyond the named literals unresolved. |

### C2. Tail records `BFF90–BFFFF` (65 diff bytes)

Stock all `FF`. Tuned: `BFF90–BFFAF` two repeats of `08 10 18 … 80`; `BFFB0: 74 FF 00 A0` then `FF` to `BFFC0`; `BFFC0: 01 22 9A 16 01 90 00 F0`; `BFFE0: 01 22 9A 16 02 58 00 F0 00 04`; `BFFF0: 16 FF 6E 9B 02 F8 FF 1E 01 00 01 00 FF FA AD FF`. The `01229A16` tag is **not** a CRC (prior finding, retained). Only references are dead low-region tables (`7518`/`7960`). Semantics unresolved.

### C3. Appended pages `C0000–C27FF` (9,565 diff bytes)

Five identical `0x800`-byte pages at `C0000, C0800, C1000, C1800, C2000` (pairwise identical; page-0 SHA-256 `85595494…880dc8c` per prior `EM43A_MAP_SELECTION_TRACE`; 135 `FF` bytes, 76 zero bytes, 237 distinct values per page). Only page 0 (`0x0C0000`, literals at `BE480`/`BE6C0`) has a BE32 reference; pages 1–4 have **zero BE32 references** (verified) but **are reachable** via `sub_BE674`'s computed offset `0xC0000+(idx-1)*0x800` for `idx=U8[FFFF6003]&0xF ∈ 1..5` (see C1 erratum). Beyond `C2800` there are no diffs.

---

## Consumer-first traces (this session)

### `FFFF2199` state byte (uprev-consumed, stock-written)

- Producers (byte-identical in both ROMs): the pack at `sub_BB13C @0xBC366` (`mov.b r14,@(r0,r9)`, `r0=0x131`, `r9=FFFF2068` → `U8[FFFF2199]`). Bits: `0x40←FFFF219B&4, 0x20←FFFF33F9&4, 0x10←FFFF33F9&8, 0x08←FFFF219B&8, 0x04←FFFF219B&0x10, 0x02←FFFF219B&2, 0x01←FFFF32BA&1`.
- Shipped config (`ROM[0x8C8E]=0x00`, bit0=0; `ROM[0x8CA4]=0x80`) forces `loc_BC0E6 bf/s loc_BC0FC` taken (`r6=0`), `tst #2` not taken → `bra loc_BC20A`; `loc_BC106/BC112/BC136/BC150/BC1A2` all bypassed. At `loc_BC20A`, `tst r6,r6` with `BF` semantics (taken when T=0) → `bf/s loc_BC214`, delay `mov #0,r14`, so `r14=0` on both paths and the long `loc_BC214` path runs (swaps `U16[FFFF219E]`/`U16[FFFF218C]`, `jsr sub_22400`, clamp, `FFFF32C8/FFFF32BB` bit ops gated by `U8[FFFF33FB]` bit2). SH-2 correction: `BT` taken when T=1, `BF` taken when T=0 — an earlier gating reading is superseded.
- `sub_BCB68` (sole caller `BAA0A`): gate1 `ROM[0x8CA4]&0x80` always taken → `bra loc_BD06C` only; the `loc_BD132` mirror-shift body is config-dead (entry gate `U8[FFFF2198]==0xA0` never satisfied; shipped value is `A2`). Live path stores `U8[FFFF3530]:=ROM[0x8A63]=0x28`, `U8[FFFF352E]:=ROM[0x8A61]=0x0A`. Zero diff bytes across `sub_BCB68`, `BD0D8` chunk, `sub_BD2E6`, `sub_BD676`, `sub_BB13C`, `sub_BC3F4`, `sub_B30A4`, `sub_78506`, `sub_7B1C4`, `sub_7BFC4` (verified by direct region diff).
- Tuned-only reader of the state byte is `sub_BE5DC` (mask `&0x0A` → `FFFF6002` history + page counter `FFFF6003`), which conditionally calls `sub_BE674` for the mirror page copy. `sub_BE674` does not write `FFFF2199`; the only patch writer of `U8[FFFF2199]` bit0 remains none in the patch (bit1 read by orphan `sub_BE64C`). Counter `U16[FFFF6000]` decrements per `BE5DC` call, tested bit5, reloaded `(U8[FFFF6003]<<6)`; `U8[FFFF6002]` is rewritten each call with `U8[FFFF2199]&0x0A`.

### `FFFF97E7..FFFF97EB` source block for the `FFFF973D` chain

- `sub_20DCE @20F34` copies `0xAA` bytes `FFFF977A..FFFF9823 → FFFF96D0..FFFF9779` via `sub_22450` (length `r13=0xF0` then `add #-70,r13 @20E5E` = `0xAA`, not reassigned between). No copy **into** `FFFF977A..FFFF9823` was found in the inspected `sub_20E36` windows.
- DST chain re-verified (`sub_BB13C` L402990–403034): loads `FFFF96D0+6D..71` → `FFFF973D..FFFF9741`; all-equal chain `BB278` (`6D` vs `6E`, then `6F`, then index `71` at `BB2AA`); on success stores the value to `U8[FFFF219B]` at `BB2B6`.
- Live populators of `FFFF97E7..FFFF97EB`: **none found** by three independent methods — (1) direct-literal scan (0 hits; apparent hit at `ROM:0006D1FA` is a tracker false positive: BE32 at `0x6D280` = `0x000097EA`, a flash EA, not RAM `FFFF97EA`); (2) GBR-displacement census `6D..71` with base resolution (50/53 resolved, remaining 3 manually resolved to `FFFF20D8`/`FFFF331A` etc.; none land in `FFFF97E7..FFFF97EB`); (3) tracked-store inventory (only stores to `FFFF97E7`/`FFFF97EB` are the config-dead `loc_BD132` shift). Under shipped config the bytes retain prior initialization; startup/descriptor-driven population and computed-destination copy helpers (e.g. `sub_21FFC`) remain unexcluded outside the inspected windows.

---

## Classification summary

| Category | Sites |
|---|---|
| **Confirmed runtime (tuned-only code executing)** | `BE424` loader via `28880`; `BE48E` dispatch + writers via `2FF50` (32-byte staging to `FFFF810B+slot`, OEM `2F01E` framing); `BE5DC` via `BAA84` (counter/`FFFF3402` bit2/`FFFF2199&0x0A` page state machine → `BE674` computed page copy, pages 0–4) |
| **Modified stock (hooks/retargets live in stock flow)** | 3 payload retargets; 35 RAM retargets (B3, with measured fidelity); `33640` selector increments; `B70BC` service-code +2; `4B36C` stub (OR-chain zeroed); checksum pair |
| **Inert tuned-only bytes (no proven entry/reference)** | Cluster A low region (`6500`, `7100` object, `7224` ramp, `72E0` identity, `73C0`/`7586`/`7660`/`779E` code-like blocks, pointer tables — internal refs only, aligned BE32 counts 0); `sub_BE64C` orphan getter; `BFF90` ramp/record block (dead-table refs only) |
| **Unresolved** | Reader of `6500` table and of `7224` ramp; semantics of `01229A16` records and `BE6F0` U16 sequence; descriptor record layout `BE6BA–BE70F`; `BE64C` external callers; live populators of `FFFF97E7..FFFF97EB`; mirror segment semantics beyond measured exact-prefixes; physical/board meaning of `FFFF2199` bits and of `FFFF352E`/`FFFF325A` selection |

## Reproducibility

Enumeration/classification scripts are not committed; regenerate with any two-pass byte diff of the pinned ROMs (`osiris_full_enumeration.py`, `osiris_classify2.py`, `osiris_targets.py`, `osiris_tsv.py` logic reproduced in the TSV). Listing line references are to the pinned `.lst` files above. No ROM, XML, LST, or pre-existing evidence file was modified by this isolation; outstanding discrepancies vs prior reports are limited to the 35-vs-34 RAM-retarget count (B3 note) and the 748-byte patch length (C1).

**Erratum (2026-12-10, same day):** the C1 rows for `sub_BE424`/`sub_BE48E`/`sub_BE5DC`/`sub_BE674`, the C3 page-reachability sentence, the `FFFF2199` consumer bullet, and the classification summary were corrected against tuned listing L410636–L411069 and `OSIRIS_UPREV_RESIDENT_PROTOCOL_2026-12-01.md` §2. The first version of this file misstated the BE48E writers (32-byte staging to `FFFF810B+slot` via OEM `2F01E`, not byte writes to `FFFF8F87–8A`), the BE674 selector/copy (computed page offset from `U8[FFFF6003]&0xF`, no `FFFF2199` write), and the BE424 init (zeroes `FFFF6000/6008/600C`). Follow-up detail: `EM43A_6500_SCI_CAN_DIAG_TRACE_2026-12-10.md`.

**Erratum 2 (2026-12-11, audit `EM43A_CONSOLIDATED_AUDIT_2026-12-11.md` M6, M7, M9):** B3 per-row slot-fed counts corrected (`FFFF66A0` 1→2 slots `02CE80`+`03B7E8`; `+760` row 6→14; `FFFF67C0` slot @`06DB7C` named — totals 35/14/15 unchanged); banner/patch counts clarified (52 B incl. NUL, 800 B span, 756 diff bytes); B1 checksum-record `(len …)` attribution withdrawn as garbled/unverified (stored words unchanged, CRC claim inherited).
