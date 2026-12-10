# EM43A `0x6500+` serial / CAN / diagnostic / RAM-write trace (2026-12-10)

Addendum to `EM43A_OSIRIS_PATCH_ISOLATION_2026-12-10.md` (same diff enumeration; see its Erratum). Scope: every stock-vs-tuned differing range at or above `0x6500`, scanned for SCI / CAN / diagnostic / service-ID handlers and RAM stores.

## Source pins

| Item | Value |
|---|---|
| Tuned ROM | `C:\EL19A-repo\EM43A.OsirisROM.romdata.bin`, SHA-256 `a5df3efd…0b361ca` |
| Stock ROM | `C:\EL19A-repo\EM43A Back To Stock.OsirisROM.romdata.bin`, SHA-256 `cabefd4b…692c` |
| Tuned listing | `C:\EL19A-repo\EM43A.OsirisROM.romdata.bin.lst` (477,416 lines) |
| Stock listing | `C:\EL19A-repo\EM43A.bin.lst` (476,185 lines) |
| Range inventory | `EVIDENCE\osiris\EM43A_OSIRIS_PATCH_ISOLATION_2026-12-10.tsv` (166 rows) |
| Requested `EM43A_osiris_romdata_map.json` | **Absent** from `EVIDENCE\osiris\` (no file by that name; nearest is `EM43A_RAM_ROM_ALIAS_MAP_2026-12-01.json`). Not used. |

## 1. Enumeration ≥0x6500 (166 ranges, 12,341 bytes — every diff is ≥0x6500)

Full per-range table (start/end/len/stock-class/tuned bytes) is in the TSV named above. Cluster summary:

| Cluster | Ranges | Bytes | Stock bytes | Tuned/stock listing representation |
|---|---|---|---|---|
| A low `006500–007973` | 000–057 (58) | 1,788 | `FF`-erased (all 58 ranges) | Tuned: one IDA data blob — `ROM:00007100` L14086 (`.sdata` object), `ROM:00007224` L14127 (`dword_7224` … pointer tables … `BFFC0` ptrs L14214), `.datab.l h'1A3,FFFFFFFF` end L14215, next anchor `ROM:00008000` L14216. The `006500` table sits in the preceding blob anchored `ROM:00006400` L14079–L14085. Stock: single FF run — anchor `ROM:00006400` L14057, `.datab.l h'434,FFFFFFFF` at `ROM:00006F00` L14063 covering `6F00–7FFF`. **IDA disassembles neither side as code in these files.** |
| B stock-code `009964–0BAA87` | 058–102 (45) | 167 | existing data/code | Both listings carry the same instructions/data with the imm/literal edits of §3 below (line pairs cited there). |
| C tail `0BE3F0–0C27FF` | 103–165 (63) | 10,386 | `FF`-erased (all 63) | Tuned: patch disassembly L410632–L411069, pages `ROM:000C0000` L411070 ff. Stock: one FF datab anchored `ROM:000BE3D4` L410485 spanning patch+tail+pages. |

A-cluster ranges (58, all stock=`FF`): `6500–65FF`(256) · `7100–72CF`(464) · `72E0–72EF`(16) · `73C0–74DB`(284) · `7518–757F` sparse pointer/literal entries (ranges 004–019) · `7582–763D`(188) · `7660–7721`(194) · `779E–787B`(222) · `78BA–792F` sparse U16-pair/RAM-pointer table (ranges 023–051) · `7960–7973` sparse (052–057).

## 2. Scans of the A cluster (`6500–7973`): no SCI/CAN, no entered code

Methods: (a) aligned BE32 literal census over `6500–7973`; (b) BE32 search for SCI/CAN register values (`FFFFE000–FFFFEFFF`, `FFFFF000–FFFFFFFF`) over **all** 166 diff ranges; (c) aligned BE32 reference counts for every low-region target in both ROMs; (d) text scan of `EVIDENCE\osiris\T3_low_disasm.txt` (2,618-line linear sweep, the only disassembly of the code-like blocks).

**SCI/CAN result: zero hits.** No `FFFFF00A/B/C` (SCR/TDR/SSR), no CAN-register BE32 anywhere in the diff ranges. `FFFF` substring appears **0 times** in `T3_low_disasm.txt`.

**RAM literals present in A (aligned BE32, tuned):** `FFFF6040`×2, `FFFF6048`×2, `FFFF6044`, `FFFF604C`, `FFFF605E`, `FFFF6060`, `FFFF67AE`, `FFFF2199`×1, `FFFF1916`, `FFFF10F8`, `FFFF84BD`×2, `FFFF85AE`, `FFFF85D6`×2, `FFFF8496`, `FFFF855A`, `FFFF9798`, `FFFF9743`, `FFFF9800`, `FFFF12F0`, `FFFF12F1`, `FFFF1668`, `FFFF1860`×2 — all inside the `7558–7584` literal pool and the `78B8–792F` pointer table (tuned L14157–L14214), i.e. descriptor data for the blocks below, not executed references from stock code.

**Internal pointers:** `7518` table → `72C0, 6500, 0BFFFD, 7200, 7220, 7240, 7260, 7280, 72A0 …`; `7578→0BFF90`, `757C→0BFFA0`; `78B8` table → `0BFFF2/F3/F4/F7/F8/FA/F0/FE` interleaved with the RAM pointers above; `7960` → `0BFFC0/C2/C3/C4/C6`. All targets are themselves inside the diff region.

**Aligned BE32 reference counts (tuned/stock):** `6500` 1/0 · `7100` 0/0 · `7224` 0/0 · `72C0` 2/0 · `72E0` 1/0 · `73C0` 0/0 · `7518` 0/0 · `7586` 0/0 · `7660` 0/0 · `779E` 0/0 · `78B8` 0/0 · `7960` 0/0 · `BFF90` 1/0 · `BFFC0` 1/0. (Substring counts that show stock hits for `6500`/`7100` are unaligned coincidences inside stock calibration data.)

**Code-like blocks in T3 sweep (not in either `.lst`):**

- `73C0` (`T3_low_disasm.txt` L1889): loads U16s via literals `7560/7568/756C`, compares (`cmp/hi`, `cmp/eq`), loads byte via ptr `7520` (=`0BFFFD`), `sett/bt 74C6`; then `jsr @r1` L1917 (`73F8`, r1 ← literal `7584` = `0002676C`) and `jsr @r12` L1970/1987/2004 (`7462/7484/74A6`, r12 ← literal-pool pointer). One byte store `mov.b r0,@r1` at `74C6` (T3 L2020).
- `7586` (T3 L2116), `7660` (T3 L2225), `779E` (T3 L2384): range validators — byte/U16 loads through `78B8`-table pointers, `cmp/hi`/`cmp/eq #112` (0x70) checks, conditional branches to `761E/7632`, `76F6/770A`, `782C/7866`. `7660` head: `mov.l 0x78f0,r0; mov.b @r0,r0; tst #2,r0` — the `78F0` slot holds `FFFF2199`, i.e. a bit1 test on the state byte, mirroring orphan `BE64C`.
- Stores in T3 L1889–2618: 36 total — stack pushes (`mov.l r14,@-r15`) plus `mov.b/w r3/r1/r0,@r0/@r1/@r2` and `mov.l r1,@(24,r9)` etc. (T3 L2172–2309), all through pointer registers loaded from the `78xx` table. **If entered**, these blocks read/write mirror-adjacent RAM cells (`FFFF6040` family, `FFFF2199`) and call stock helpers — but **no entry edge is proven**: no BE32 reference, no vector/dispatch slot, and IDA never made them code. The only jsr/bsr in the whole T3 file inside the blocks are the indirect `jsr @r1/@r12/@r11` sites above; there is no direct call into `73C0/7586/7660/779E` from any identified site. A computed-branch entry cannot be excluded by these scans (inherited WO70116 branch scan, not redone).

**Touch verdict for A:** touches `FFFF6000–6040`/`FFFF2199` only as inert descriptor values; contains no SCI/CAN/diagnostic handler; reachable only through its own internal tables (dead). **Classification: confirmed tuned-only data + unentered code-like bytes; not a serial/CAN path.**

## 3. B/C clusters ≥0x6500: the actual diagnostic/SCI/RAM-write surface

### 3.1 Diagnostic selector/service-code edits (stock code, tuned immediates)

| Site | Stock (`.bin.lst`) | Tuned (`.romdata.bin.lst`) | Role |
|---|---|---|---|
| `sub_33640 @33646` | `EM43A.bin.lst` L61313 `cmp/eq #1,r0` | L61452 `cmp/eq #3,r0` → `bra loc_3365C` | `r6=h'FFFF8003` (L61449), `mov.b @(1,r6),r0` = `U8[FFFF8004]`; tuned routes value **3** to the `FFFF8104`-GBR handler |
| `sub_33640 @3364E` | byte `03364F` stock `#2` | L61459 `cmp/eq #4,r0` → `bra loc_33762` | Tuned routes value **4**; else `mov #h'27,r4; bra sub_34214; mov #h'11,r5` (L61466–L61468) |
| `sub_B70BC @B70C8` | `EM43A.bin.lst` L392391 `mov #unk_FFFFFF81,r6` | L392508 `mov #unk_FFFFFF83,r6` | Compares `U8[@r4]` vs service code **0x83** (stock 0x81); caller `bsr sub_B70BC` at `B72F4` (tuned L392867), `GBR=h'FFFFB7BC` |
| `sub_B70BC @B717C` | byte `0B717D` stock `0x82` | `loc_B717A` L392615 region, `mov #0x84` | Second service code **0x84** (stock 0x82), +2 shift |

`sub_33640` entry: `CODE XREF: sub_2FCA4+278` (tuned L61444), `jsr @r2` at `2FF1C` (tuned L52835), literal `off_2FF4C` (L52876) — i.e. inside the OEM command dispatcher `sub_2FCA4` that the patch dispatch hook also hangs off (slot `2FF50`).

### 3.2 Patch hooks into the OEM diagnostic/SCI path (all tuned-only code, stock=FF)

| ROM | Tuned listing | Stock listing | Behavior |
|---|---|---|---|
| `28880` slot → `BE424` | L34508 `.data.l sub_BE424` | L34369 `.data.l sub_81BDC` | Trampoline `sub_28830` (called from `INT_TRAPA62`): loader copies page0 `C0000→FFFF6040`, zeroes `FFFF6000/6008/600C`, sets `U32[FFFF6004]=0xAA5555AA`, sets bit0 of `U8[FFFF335A]` (L410641–L410649). |
| `2FF50` slot → `BE48E` | range 063 | stock `00034214` | Diagnostic dispatch: requires `r5==0x11`, `U8[FFFF8003]==0xA1`, nonzero byte `BE6E4`; ops 1/2/3 on `U8[FFFF8005]` (L410696–L410746). Op1 `BE4D8` (L410752): `slot=U8[FFFF8105]`, marker `0xE1→FFFF810A+slot`, copy 32 B caller-ptr `U32[FFFF8006]` → `FFFF810B+slot`, `jsr sub_2F01E` r5=`0x22`. Op3 `BE51E` (L410792): same with static 32-B record `BE6D0+((U8[FFFF8006]&3)*32)`. Op2 `BE578` (L410842): `L=(U8[FFFF8000]&0x3F)-6`, copy L bytes `FFFF800A` → caller ptr, `jsr sub_2F01E` r5=2. Invalid → `jmp sub_34214`. **This is the RAM-write surface: staging into `FFFF810B+slot` for OEM SCI framing — not a direct calibration-mirror write.** |
| `BAA84` slot → `BE5DC` | L401696 `.data.l sub_BE5DC` | L401579 `.data.l sub_8375E` | Per-cycle: `jsr sub_8375E`, `jsr sub_BAC52`, counter `U16[FFFF6000]--`, bit5 → `U8[FFFF3402]` bit2 (L410902–L410928); `U8[FFFF2199]&0x0A` state machine → `U8[FFFF6002]` history, `U8[FFFF6003]` page counter, conditional `bsr sub_BE674` (L410931–L410969). |

`sub_BE674` (L410994–L411035): `idx=U8[FFFF6003]&0xF`; 0 or >5 → return; `U8[FFFF6008]=idx`; copy `0x800` B from `0xC0000+(idx-1)*0x800` → `FFFF6040` (`mulu` by `word_BE6CC=h'800`, L411012–L411027). **Pages 1–4 are statically reachable** — this contradicts the "no `base+index*0x800` code" bounded negative in `EM43A_UPREV_HOST_LIVE_TUNE_2026-12-02.md` §7.4 / WO70111; runtime reachability still depends on `FFFF6003` ever reaching 2–5 (incremented only on the `prev U8[FFFF6002]==8 ∧ (FFFF2199&2)` path, L410945–L410953).

OEM SCI helpers themselves (`2F01E` framing, `2FAF0` staged sender → TDR `FFFFF00B`, `2ED62` byte helper, `2FB48` SCR callback) are **byte-identical stock code outside every diff range** — the patch reuses them; it does not modify them. CAN: no CAN-register literal or CAN handler appears in any diff range; host-side CAN paths (`mem_write_can`, `updateRamCAN`) remain host-only per `EM43A_UPREV_HOST_LIVE_TUNE_2026-12-02.md` §4.3/§6.

### 3.3 RAM retargets (35 slots, B3 of the isolation MD)

Stock code reads the mirror through retargeted literals (`FFFF6040/6050/6160/6260/62A0/64A0/66A0/67A0–67C0`); the writes into the mirror are the two patch copies above (`BE424` init, `BE674` page copy). No other tuned-only RAM writer exists in ≥0x6500.

## 4. Cross-reference vs `EVIDENCE\osiris\` notes

| Note | Agreement / delta |
|---|---|
| `OSIRIS_UPREV_RESIDENT_PROTOCOL_2026-12-01.md` §2–§4 | **Agrees** on BE48E ops, `2F01E` framing, SCI TDR/SCR helpers, slot/`FFFF8105` semantics. This trace adopts its writer semantics over the isolation MD's first version (erratum applied there). |
| `EM43A_LIVE_TUNE_RAM_WRITE_PATH_2026-12-02.md` | Agrees that the resident service stages 32-B payloads via OEM framing; its `FFFF8F87–8A` byte-write summary (inherited into the isolation MD v1) is **superseded** by listing L410752–L410888. |
| `EM43A_UPREV_HOST_LIVE_TUNE_2026-12-02.md` §7 | Agrees: host `A1 01/A1 02` memory service ≠ resident `FFFF8003/8005` service; no host mirror constants. **Delta:** §7.4's "no page selector / no `base+index*0x800`" is superseded by `BE674` listing evidence (static selector exists; runtime values unproven). |
| `OSIRIS_RESIDENT_EXTENSION_2026-12-01.md` | Agrees on patch placement, hooks, checksum. Its "34 RAM retargets" count remains off-by-one vs binary 35 (`04B45C` exclusion). |
| `EM43A_MAP_SELECTION_TRACE_2026-12-01.md` (WO70111) | Page-0-only BE32 claim still true; "no consumer of pages 1–4" superseded statically by `BE674` (see above). |

## 5. Classification

- **Confirmed Osiris patch code/data ≥0x6500:** patch `BE3F0–BE70F` (banner, loader, diag dispatch + SCI staging writers, `BE5DC/BE674` mirror page engine, `UPRV/OSRS` records); 3 payload retargets; 35 RAM retargets; checksum pair; `33640`/`B70BC` immediate shifts; `4B36C` stub; appended pages `C0000–C27FF`.
- **Confirmed inert (no SCI/CAN/diag function reachable):** entire A cluster `6500–7973` incl. code-like blocks `73C0/7586/7660/779E` (zero aligned refs, data-blob in tuned `.lst`, zero SCI/CAN literals, indirect-only calls in T3 sweep); tail records `BFF90–BFFFF` (internal dead-table refs only); orphan `BE64C`.
- **Unconfirmed / bounded stops:** any computed-branch entry into `73C0+` blocks (branch scan inherited, not redone); runtime values of `U8[FFFF6003]` (pages 2–5 selection) and `U8[FFFF8105]` slot; `BE64C` external callers; semantics of `01229A16` records and the eight `BE6F0` values; the OEM `A1 01/02` memory-service handler address (host path target-side handler still untraced); CAN target-side handling (no evidence in diff ranges).

No ROM, listing, XML, or pre-existing evidence was modified for this trace except the erratum correction to `EM43A_OSIRIS_PATCH_ISOLATION_2026-12-10.md` noted above.
