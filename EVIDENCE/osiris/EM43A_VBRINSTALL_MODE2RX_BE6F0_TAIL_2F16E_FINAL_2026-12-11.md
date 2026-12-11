# EM43A Final Bounded-Stop Round: VBR Install, sub_3797C Mode-2 RX Drain, BE6F0 Axes, 01229A16 Tail Records, sub_2F16E ERI/RXI Demux

Date: 2026-12-11. Scope: RECORD_ONLY. No ROM/LST/XML edits. Tuned listing = `EM43A.OsirisROM.romdata.bin.lst` (477,416 lines), stock = `EM43A.bin.lst`. ROM addresses identical in both. Line numbers below are tuned-listing lines unless marked stock.

Byte-equality anchors (direct ROM compares, this round): `tuned==stock` for `0x20000-0x20400`, `0x2F110-0x2F1D0`, `0x3797C-0x37BA0`, `0x2AA4-0x2B74` — all True. Everything below is stock code/data; the Osiris patch (`0xBE424-0xBE70F`) touches none of it except the `0x28880/0x2FF50/0xBAA84` slots established earlier.

SH-2 test semantics used throughout: `tst` sets T=1 iff AND result is zero; `BT` taken when T=1, `BF` when T=0; `cmp/gt Rn,Rm` sets T=1 iff Rm>Rn.

---

## 1. Patch-table `0x20300` install site and final VBR — bounded stop

### 1.1 The ROM vector table at `0x20000` (byte-verified, tuned==stock)

```
020000: DF 73 FF FF 00 02 1A 90 FF FF 7F FC 00 02 1A 90
```
- `ROM[0x20000]=DF73FFFF` (header/magic), `ROM[0x20004]=00021A90` `alt_Poweron_Reset` (tuned L19821 `off_20004: .data.l alt_Poweron_Reset`), `ROM[0x20008]=FFFF7FFC` (SP-pattern), `ROM[0x200FC]=000289E8` `INT_TRAPA62` (L19869), `ROM[0x20334]=ROM[0x20338]=0002F110` `INT_SCI1_RXI1` (L19996-19997; L19996 carries IDA comment `SCI1_ERI1 interrupt`, L19997 `SCI1_RXI1 interrupt`), `ROM[0x2033C]=0002F45C` TXI1, `ROM[0x20340]=0002F4B0` TEI1.
- With VBR=`0x20004`: reset entry at `0x20004` ✓; trapa #0x3E (62) at `0x20004+0xF8=0x200FC` ✓; SCI1_RXI1 offset `0x334` (vector 0xCD), SCI1_ERI1 offset `0x330` (vector 0xCC).
- Aligned BE32 literal `0x00020300`: **none** in tuned or stock (full-ROM scan). Aligned BE32 `0x00020000`: only `0x15C4, 0x2C20, 0x92CC`. Aligned BE32 `0x00020004`: `0x26F0, 0xFCC0, 0x21AAC, 0x22DAC, 0x241FC, 0x2421C` (identical both ROMs); code xrefs only `0x26F0` (Poweron trap path) and `0x21AAC` (alt_Poweron). The other four are inside data tables (`0xFC88` line L18771, `dword_22DA4` L26218, `0x24010` table L26554-26556) — no code xref found.

### 1.2 Complete `ldc *,vbr` census (11 sites, tuned listing text scan)

| Site (ROM) | Line | Value installed | Restored? |
|---|---|---|---|
| `0x982` | L1030 | `FFFF8500` (`mov #h'FFFFFF85,r6; shll8`) | Yes @`0x9C8` L1065 (saved VBR popped from stack) |
| `0xC4A` | L1473 | `FFFF8500` (same imm8 trick) | Yes @`0xC8C` L1506 |
| `0x157C` | L2999 | `FFFF8504` (`mov.w word_15C0,r2 ; h'8500; add #4`) then `trapa #0x3E` @`0x157E` | Not in following 10 lines (exit via `loc_1580` epilogue L3004-3006) — bounded |
| `0x26BA` | L5786 | `0x20004` (`mov.l off_26F0,r2`) then `trapa #0x3E` | No (recovery path, §1.3) |
| `0x26C4` | L5794 | `0` (`mov #IVECT1,r2` = imm8 0; bytes `E2 00 42 2E` @`0x26C2`) | **Final normal-boot value** |
| `0x4B78` | L11727 | `0` (`mov #IVECT1,r10` @`0x4B4C` L11705) | Yes @`0x4C3E` L11838 (`ldc r11,vbr`, saved @`0x4B76`) |
| `0x21AA2` | L23334 | `0x20004` (`mov.l off_21AAC,r2`) then `jmp INT_TRAPA62` | No (`alt_Poweron_Reset`, L23330-23344) |
| `0xB7F8C` | L394863 | `r1` (source earlier in `sub_B7EE8`, not read) then `trapa #0x3E` | `bra loc_B7F50` follows — bounded |

`stc vbr,*` save sites (no install): `0x97A, 0xC42, 0x4B76, 0x1304E, 0x13252, 0xB5A4`.

### 1.3 Boot paths (`Poweron_Reset`, tuned L5760-5803; bytes @`0x26B0`)

- Recovery/trap entry `loc_26B8` (L5784-5787): `VBR:=0x20004; trapa #0x3E` → `INT_TRAPA62` @`0x289E8`. Reached when the `0xFFF80` block check passes (`U32[0xFFF84]==0x4E4855F9`, `bt loc_26B8` L5779) with `U8[0xFFF80]&1==0`, i.e. watchdog/recovery re-entry. `INT_TRAPA62` itself never returns (infinite `bra loc_28A76` loop, L34859; it inits SYCSR2, calls `sub_2937A/sub_2878C/sub_28660/sub_2888C/sub_28830/sub_28926`, then `sub_20E36`, loops).
- Normal entry `loc_26BE` (L5789-5802): `bsr sub_2AA4` (init dispatcher: `sub_281E, sub_2832, sub_283E, sub_2898, sub_258C, sub_2562, sub_275C` BSS-zero incl. `FFFF8000` block, `sub_28EE, sub_2982, sub_41D6(r4=0)`, tail-jmp `loc_DD0`; L6384-6417); then `VBR:=0` (`0x26C2: E2 00`); `jsr sub_3A0` (main loop).
- `alt_Poweron_Reset` @`0x21A90` (L23330-23344): `r15=r4` (SP from `off_21A98=FFFF7FFC`), `VBR:=0x20004`, `jmp INT_TRAPA62`.

### 1.4 What `sub_2B74` and `sub_830` actually do (not vector install)

- `sub_2B74` (L6523-6630, called from `sub_3A0+58` when `U8[FFFF827A]==1`): word-checksums two blocks (`dword_83B4` ptr + `0x30C0` bytes → `word_83B0`; `dword_83B8` ptr → `word_83B2`, 16-bit sum loops L6544-6574), then compares first words against `ROM[0x20000]` (`off_2C20`, L6587-6591) and `RAM[FFFF8200]` (`off_2C24`, L6597-6602), sets state bytes `FFFF827A/FFFF827B` (values 1/2/4/8). **No copy, no VBR write.**
- `sub_830` (L818-954, called from `sub_3A0+8C`): MD5 — IV constants `67452301 EFCDAB89 98BADCFE 10325476 C3D2E1F0` (L831-846), 64-byte block loop (`cmp/hs #0x40`, L836-857), over buffer at `FFFF8500+BE32[FFFF8500]` with length = that BE32 (`sub_3A0` L122-142 assembles it). Integrity check only; `FFFF8500` here is a stored-checksum block, not a vector copy being installed.
- `sub_139C` (L2678+, called from `loc_15A6` near the `0x157C` trapa site): uses `off_15C4=0x20000` at `+0xC4` and writes `dword_83B4` at `+0xC8` — parameter/state setup for the checksum family (`sub_2B74` inputs), not a table copy (tail read L2815-2872; no `ldc vbr`, no bulk copy to `FFFF8500`).

### 1.5 Bounded-stop conclusion (VBR)

**Proven:** final VBR on the normal boot path is **0** (`Poweron_Reset:0x26C4`, byte-verified). The only `VBR:=0x20004` installs are the recovery path (`0x26BA`) and `alt_Poweron_Reset` (`0x21AA2`), both feeding `INT_TRAPA62`. All other switches are save/restore temp installs (`FFFF8500`/`FFFF8504` RAM temps, `0` at `0x4B78`) around HCAN/trapa services. No aligned BE32 literal loads `0x20300` anywhere, and no code copies ROM `0x20000` → RAM `FFFF8500` was found in this round.

**Bounded stop:** how SCI1 interrupts resolve under VBR=0 is not statically closed. Scan of ROM page `0x0-0x400` finds **no** aligned BE32 `0x0002F110` (nor TXI1/TEI1/`sub_3797C`/`INT_TRAPA62`); `ROM[0x134]=ROM[0x154]=0x0000264C`. Either this silicon fetches SCI1 vectors from the `0x20000` table by a mechanism outside the `ldc vbr` text census (e.g. reset-value VBR variant), or a computed-register `ldc` exists that IDA renders differently. The RAM `FFFF8500` table population site (assumed by the temp-install services at `0x982/0xC4A`) likewise remains unlocated. Not claimed either way.

---

## 2. `sub_3797C` mode-2 RX: fill, resets, and downstream drain

Entry chain: `INT_SCI1_RXI1` @`0x2F110` → `bsr sub_2F16E` (L50395) → if `U32[FFFF8220]==2` (`mov.l @r6,r0; cmp/eq #2` L50397-50400) → `jsr sub_3797C` via `off_2F348` (L50401-50402). Tuned==stock `0x2F110-0x2F1D0` and `0x3797C-0x37BA0`.

### 2.1 `sub_3797C` gates (L72239+; mode-2 detail L72288-72371)

- `GBR=FFFF8460`. Shadow `U8[FFFF82E0]` (set by `sub_2F16E`, §5): bit7 clear → `bsr sub_37A88`, exit. Bit7 set → test `U8[FFFF8462]` bit0: clear → `FFFF8462&=0xFD`, exit; set → test `U8[FFFF8463]` bit2: clear → if `U8[FFFF8468]<2` exit-set `U8[FFFF8467]=0xFF`, else peek RDR1 (`@(5,SCI)`): `!=0xF7` exit-set `8467=0xFF`, `==0xF7` set `8462` bit0, exit. Bit2 set → `loc_379CA` (L72290).
- `loc_379CA`: requires `U8[FFFF8466]==2` (L72291-72293) else plain exit. `r5=U8[FFFF8464]`, `r6=bit0`. Bit0 set: if `U8[FFFF378D]!=0` → fill `loc_379F0`; else fall to `loc_379E4` where `tst r6` (1) → `bf loc_37A28` reset. Bit0 clear (`bt/s loc_379E4`): `r6==0` → if `U8[FFFF378F]!=0` → reset `loc_37A28`, else fill.

### 2.2 Fill and reset paths (exact)

Fill `loc_379F0` (L72313-72341):
```
r5 = 0xAC                                    ; L72317-19 mov #unk_FFFFFFAC,r5; extu.b
U8[FFFF8464] |= 1                            ; L72314-16
U16[FFFF3886] = 0x1770                       ; L72318-22 (FFFF3878+0xE)
U8[FFFF378D] = 0x16                          ; L72323-24 (FFFF3787+6)
b1 = RDR1 @(5,r4)  r4=FFFFF008               ; L72325-27
[FFFF2D54+0xAC+U8[FFFF846A]] = b1  (=FFFF2E00+idx) ; L72328-34, then 846A++
b2 = RDR1                                    ; L72335-36
U8[FFFF846B] = (U8[FFFF846B]+b2)&0xFF         ; L72337-41 (mov.b truncates)
```
Reset `loc_37A28` (L72344-72357): `846A:=0`; `U16[FFFF3886]:=0x1770`; `846B:=0`; `FFFF8464=(FFFF8464&0xFE)|2` (saved `r5&0xFE` store, then `or.b #2,@(4,gbr)`). Exit `loc_37A40` (L72359-72362): `U8[FFFF8467]=0xFF`, restore GBR/PR/r14, `rts`.

### 2.3 `sub_37A88` remainder (called when shadow bit7 clear; L72418-72466)

`GBR=FFFF8464`; `r6=U8[FFFF8466]`. If `r6∈{3,4}`: `bsr sub_37B26`, then `U8[FFFF8466]:=2` (`@(2,gbr)`, L72432-72436). If saved `r6∈{2,3,4}` (`loc_37AB6`): `U8[FFFF846A]:=0` (`@(6,gbr)`, r0=0, L72449-72451); `U16[FFFF3886]:=0x1770` (L72452-72453); `FFFF8464=(FFFF8464&0xFE)|2` (L72454-72456); `U8[FFFF846B]:=0` (`@(7,gbr)`, L72457). All paths end `loc_37AC8`: `U8[FFFF8467]=0xFF` (`@(3,gbr)`, L72460-72461), epilogue `rts`.

### 2.4 Reset/arm helpers

- `sub_37B26` (L72521-72553; callers `sub_37A88`, `sub_2F790+1AC`): full clear — `8467=0, [FFFF2D54+0x3EF]=0` (FFFF3143), `8469=0, 846A=0, [FFFF2D54+0x3F2]=0` (FFFF3146 count), `846C=0, 846B=0, 8468=0, 8466=0`; `8463&=0xF0, 8464&=0xFC, 8465&=0xFE, 8462&=0xFC`.
- `sub_37B60` (L72559-72581; callers `sub_355D0+16C`, `sub_3576C+B6`): mode-2 arm — `846A:=0, 846B:=0, U16[FFFF3886]:=0x1770, 8466:=2, 8464=(8464&0xFE)|2, 8465&=0xFE, 8467:=0xFF`.
- `sub_37ADC` (L72476-72515; caller `sub_35470+2A`): same clears as `sub_37B26` plus `U32[FFFF8220]:=0` (L72510 `mov.l r2,@r6`, r6=`off_37B8E=FFFF8220`), `U32[FFFF8224]:=0` (L72507), `jsr sub_2FB48`, `8462&=0xFC` in delay slot.

### 2.5 Downstream consumer: `sub_35868` drain (called from `sub_35470+62`)

`sub_35868` (L66831+; `GBR=FFFF8465`):
- Gate: if `U8[FFFF3650+0xF5]!=0` → exit (L66841-66846).
- `count=U8[FFFF2D54+0x3F2]` (FFFF3146), `idx=U8[FFFF846C]` (`@(7,gbr)=FFFF846C`; L66847-66853). `cmp/gt r0,r6` → T=1 iff count>idx.
- count>idx (streaming): `byte=[FFFF2D54+0xB7+idx]` (L66855-66858: `r6=0xB7` extu, `add r6,r2`); `sum=(U8[FFFF846B]+byte)&0xFF`; `jsr sub_2ED62` (SCI1 single-byte TX) with sum in r0/r4 (L66859-66865); `846B:=sum` (delay `mov.b r0,@(6,gbr)`); `846C++` (L66866-66870).
- count<=idx (finalize, `loc_358AE` L66873+): TX final `U8[FFFF846B]` via `sub_2ED62`; `846C:=0, 846B:=0`; if `FFFF8465` bit0==0: `U16[FFFF3886]:=0x1770`, `U8[FFFF378F]:=0x34` (`FFFF3787+8`), `846A:=0` (`@(5,gbr)`), `8466:=2` (`@(1,gbr)`), `SCR1|=4` (`@(2,r6)|#4`, L66885-66899) — re-arm mode 2.
- Alternate filler for the same drain buffer: `sub_37A64` (L72390-72406; callers `sub_35918+36`, `loc_3597C`) writes `[FFFF2D54+0xB7+U8[FFFF3146]]` and increments count at `FFFF3146`.

**Buffer geometry (proven):** fill index base `FFFF2D54+0xAC` (`FFFF2E00+idx`, `loc_379F0`); drain base `FFFF2D54+0xB7` — an 11-byte header skipped on drain. `FFFF846B` reader census (listing grep `byte_846B`): only writer/reader sites are `sub_3797C` fill/reset, `sub_37A88`, `sub_37B26`, `sub_37B60`, and this drain `sub_35868` (+2E/+48 xrefs L14648-14649). No other consumer exists in either listing.

---

## 3. BE6F0 ramp EAs: axis assignments

`0xBE6F0-0xBE70F` (tuned==stock contents; in tuned image): eight BE32 `0000E1BC 0000E1CC 0000DD52 0000DF5D 0000E049 0000DFA1 0000FAEC 0000DFD9`. This is Op3 staging record 1 source (`BE6D0+1*32`); when staged, the 32 bytes are TX payload via `sub_2F01E(r5=0x22)` (prior round). All eight target EAs are **byte-identical tuned vs stock** (direct compares); stock tail is FF, patch does not modify them.

| EA | BE32 @EA | Byte context (EA bytes bold in prior dumps) | Stock consumer(s) |
|---|---|---|---|
| `0xE1BC` | `08101820` | ramp `...30 38 40 48 | 08 10 18 20 | 28 30 38 40` (step-8 ascending, restart) | `mov.l off_463FC,r14` @`0x4633E` (L109617) → `sub_2676C` r6 arg; `off_485B4` @`0x484BE` (L114889); `off_4A9BC` @`0x4A71E` (L120260) |
| `0xE1CC` | `080C1018` | ramp `68 70 78 80 | 08 0C 10 18 | 20 28 34 38` | `mov.l off_463F8,r11` @`0x4633C` (L109616) → `sub_2676C` r5 arg |
| `0xDD52` | `40505860` | `00 00 00 00 | 40 50 58 60 | 68 70 80 88` | BE32 co-occurrence `off_51628` @`0x51628` (consumer context not read — bounded) |
| `0xDF5D` | `28304050` | `A0 A0 A0 A0 | 28 30 40 50 | 58 60 70 78` | `mov.l off_51624,r5` @`0x51442` (L137473) |
| `0xE049` | `10203040` | `00 40 80 C0 | 10 20 30 40 | 50 60 70 80`; stock label `byte_E049` (L17913-17915), xref `sub_28926+4342`, `off_2CE88` | `sub_2672C` r6 arg @`0x2CC68` (L44850) |
| `0xDFA1` | `08101820` | `00 40 80 C0 | 08 10 18 20 | 28 30 34 38`; stock label `byte_DFA1` (L17893-17894), xref `sub_28926+4340`, `off_2CE84` | `sub_2672C` r5 arg @`0x2CC66` (L44849) |
| `0xFAEC` | `00000800` | `08 98 13 88 | 00 00 08 00 | 10 00 20 00` — U16 table `{0x0800,0x1000,0x2000,...}` following | **None found** — no lst label/xref (bounded) |
| `0xDFD9` | `00101820` | `5C 64 6C 74 | 00 10 18 20 | 28 30 38 40` | **None found** in searches (bounded) |

Call contexts read:
- `0x4633C/0x4635C` (L109616-109633): `r11=E1CC, r14=E1BC`; two `jsr sub_2676C` (via `off_46400`, r12) with `r4=0x9BB6` then `r4=0x9D36`, `r7=U16[FFFF8598+0x16]=U16[FFFF85AE]` both times; results `&0x7F`. So E1BC/E1CC are the two axis-table arguments (r6/r5) of stock helper `sub_2676C` — the same helper Cluster-A block `73C0` references via `0x7584=0002676C`.
- `0x2CC66` (L44849-44853, inside `sub_28926` chunk): `r4=FFFF66A0` (RAM mirror page), `r5=DFA1, r6=E049`, `r7=U16[FFFF85AE]` (via `@(0x16,r1)`, r1=`FFFF8598` base set earlier in chunk); `jsr sub_2672C` (via `off_2CE8C`); result byte stored `FFFF17E8+0x78`, word `U16[FFFF9290]` clamped at `0x8000` stored `FFFF17E8+0x74` (L44854-44876).

**Axis assignment (bounded):** seven of eight EAs are ascending byte-ramp lookup tables (step 8, with a `00 40 80 C0` lead-in at DFA1/E049 and restart at E1BC) consumed as `sub_2676C`/`sub_2672C` table arguments with common index source `U16[FFFF85AE]`; `0xFAEC` is a U16 offset/size table. Which physical axes (beyond "table args to the two stock interp helpers, index from FFFF85AE") is not further resolvable from static listing alone — stated as bounded stop, not guessed.

---

## 4. `01229A16` records and `BFFF0` values

Tuned tail dumps (stock tail = all `FF` at these addresses; 65 tuned diff bytes in `BFF90-BFFFF`):

```
0BFFC0: 01 22 9A 16 01 90 00 F0 FF FF FF FF FF FF FF FF
0BFFE0: 01 22 9A 16 02 58 00 F0 00 04 FF FF FF FF FF FF
0BFFF0: 16 FF 6E 9B 02 F8 FF 1E 01 00 01 00 FF FA AD FF
```

Structure (observed): two 32-byte-spaced records sharing BE32 tag `01229A16`, then fields `id` (01/02), `param` (`0x90`/`0x58`), BE16 `0x00F0` (=240) in both; rec1-only BE16 `0x0004` at `+8`. `BFFF0` is a separate 16-byte value block whose first byte `0x16` is the tag's low byte.

References (aligned BE32 scan, tuned full ROM): `0x0BFFC0` only @`0x7960`; `0x0BFFE0` only @`0x7914`; `0x0BFFF0` only @`0x78DC`; `0x0BFF90` only @`0x7578` — all Cluster A. Field-level pointers (prior round's verified 22-pointer list, re-confirmed by aligned scan + dumps): rec0 fields via `0x7964→+2, 0x7968→+3, 0x796C→+4, 0x7970→+6`; rec1 via `0x7918→+2, 0x791C→+3, 0x7920→+4, 0x7928→+6, 0x792C→+8`; `BFFF0` block via `0x78BC→+2, 0x78C0→+3, 0x78C8→+4, 0x78CC→+7, 0x78D4→+8, 0x78D8→+0xA, 0x78E4→+0xE, 0x7520→BFFFD`. Patch→tail aligned refs: **0** (`@0xBE480/@0xBE6C0` → `0x0C0000` page0 only, prior round).

CRC check (this round, `zlib.crc32` = IEEE init `FFFFFFFF`/final XOR, same convention verified at `0x9964`): `BFFC0+16→D1A65B0D`, `BFFE0+16→FD602C0D`, `BFFF0+16→FCC94BC6`, `BFF90-BFFFF→11896A54`, `BFFC0-BFFF0→FC8F691F`, `BE6F0+32→4F53D9EC`. None equals `01229A16` — tag remains opaque magic, **not CRC** (consistent with prior finding; no CRC32 of any tested range matches).

**Bounded stop:** record field semantics beyond `{tag, id, param, 0x00F0, rec1 0x0004}` and the `BFFF0` byte roles are not statically resolvable: the only pointers live in unreachable Cluster-A tables (§prior rounds: zero branch xrefs into `73C0/7586/7660/779E`, zero A↔patch refs). No host-side meaning is present in ROM.

---

## 5. `sub_2F16E` ERI-vs-RXI bit-mask proof

### 5.1 Vector level: ERI1 and RXI1 share one handler

`ROM[0x20334]=ROM[0x20338]=0x0002F110` (tuned L19996-19997; IDA comments `SCI1_ERI1 interrupt` / `SCI1_RXI1 interrupt`). TXI1 (`0x2033C→0x2F45C`) and TEI1 (`0x20340→0x2F4B0`) have separate handlers. `INT_SCI1_RXI1` @`0x2F110` (L50383-50439) is therefore entered for **both** SCI1 error interrupts and SCI1 RX-data-full interrupts; demux is entirely in software:

```
0x2F110  save r0-r7,pr
0x2F122  bsr sub_2F16E
0x2F126  if U32[FFFF8220]==2: jsr sub_3797C            ; mode-2 fill (§2)
0x2F138  elif U8[FFFF8212]!=6 and (U8[FFFF82E3]&0x09)==0: bsr sub_2F288   ; SCI+5 fill (@(5,r5), §prior)
0x2F154  bsr sub_2F1D0; restore; rte
```
Fill gate detail (L50408-50422): `*FFFF8212==6` → skip (`bt loc_2F154`); `tst #8,FFFF82E3` → `bf/s` taken when bit3 **set** → skip; `tst #1` → `bf` taken when bit0 **set** → skip. Fill runs only when `(FFFF82E3&0x09)==0`. Byte-equal tuned/stock (`0x2F110-0x2F1D0`).

### 5.2 `sub_2F16E` SSR screen (L50445-50505; `GBR=FFFF82E0`, `r1=SCI_SMR1_B=FFFFF008` L473201, SSR1=`@(4,r1)=FFFFF00C`)

1. **Gate 1 — mask `0x38`:** `r0=SSR1; tst #0x38,r0; bt/s loc_2F1C8` (L50451-50453). T=1 iff `(SSR&0x38)==0` → `loc_2F1C8`: `FFFF82E0&=0x7F`, return (L50499-50500). Otherwise `FFFF82E0|=0x80` (data-available shadow, L50454-50456) — this shadow bit7 is exactly what `sub_3797C` tests first (§2.1). NOTE: bit7 (RDF) and bit2 are **not** in gate-1 mask; a pure-RDF RXI with `(SSR&0x38)==0` clears the shadow and returns without setting it.
2. **Gate 2 — bit `0x10`:** `tst #0x10,SSR; bt loc_2F1BC` (L50458-50459). Bit4 clear → common exit `loc_2F1BC`: `SSR1 &= 0xC7` (keeps bits 7,6,0; clears 5,4,3,2,1) stored back (L50490-50495). Error arm requires bit4 **set**.
3. **Gate 3 — port bit:** `r0=U16[FFFFF73A+4]` (`word_2F250=FFFFF73A` PCIOR_W, L50460-50464); `tst #2; bf loc_2F1BC`. Bit1 set → exit as above. Error arm requires bit1 **clear**.
4. **Error arm** (L50465-50486): `FFFF82E3&=0xFE`; `FFFF82E0|=0x40`; if `*FFFF8212==6` → `loc_2F1AA`; elif `(FFFF82E3&8)==0` → exit `loc_2F1BC`; else `loc_2F1AA`: `SCR1 &= 0x5B` (L50478-50483: `extu.b`, `and #FF5B` low byte — clears SCR bit6 RIE and bit2), `*FFFF8212:=0`, `FFFF82E0&=0xFE`.

**Proof statement:** ERI-vs-RXI discrimination is: shared vector target (`0x20334`) + gate-1 mask `0x38` controlling the data-available shadow `FFFF82E0.7`, + gate-2 bit4 (`0x10`) selecting the error arm (which disables RIE via `SCR&=0x5B` and zeroes state `FFFF8212`), + common exit clearing SSR bits 5-1 (`&0xC7`). Bit *names* (SH7058 SCI SSR1: RDF7/TDRE6/TEND5/PER4/FER3/ER2) are the standard datasheet naming for mask `0x38`=bits5,4,3 / gate bit4 — presented as naming only; all gating above is proven from the listing text itself.

---

## 6. Summary

| Item | Status |
|---|---|
| Patch-table `0x20300` BE32 install | **None exists** (full-ROM aligned scan, both ROMs) |
| Final VBR (normal boot) | **0** (`Poweron_Reset:0x26C4`, byte-verified) |
| `VBR:=0x20004` installs | Recovery (`0x26BA`) + `alt_Poweron_Reset` (`0x21AA2`) only |
| RAM `FFFF8500` table population | Bounded stop (temp installs proven; populater not located) |
| SCI vector resolution under VBR=0 | Bounded stop (ROM0 page has no SCI handler BE32s) |
| `sub_3797C` mode-2 fill/reset | Fully traced (fill `FFFF2E00+idx`, `846B+=b2`) |
| `sub_37A88`/`sub_37B26`/`sub_37B60`/`sub_37ADC` | Fully traced |
| Downstream drain | `sub_35868` via `sub_35470+62`: TX running sum, final-byte finalize, re-arm |
| BE6F0 EAs | 7 stock byte-ramp interp tables (`sub_2676C`/`sub_2672C` args, idx `U16[FFFF85AE]`), 1 U16 table (`FAEC`); physical axis names bounded |
| `01229A16` tag | Opaque magic, not CRC32 of any tested range; field semantics bounded (Cluster-A pointers only) |
| `sub_2F16E` ERI/RXI | **Proven**: shared vector `0x20334`, SSR masks `0x38`/`0x10`/`0xC7`, `SCR&=0x5B` error arm |

No files modified except this document. Next bounded follow-ups if reopened: RAM `FFFF8500` populater short-search (`sub_91C` callees `FFFF09E6/FFFF0A1A` region copy loops), `0x157C` trapa restore check, Cluster-A `73C0` block computed-entry re-scan.
