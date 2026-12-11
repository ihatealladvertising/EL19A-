# EM43A `sub_4B3E8` downstream: caller-chunk `r14` chain, `sub_4BC7A`, `FFFF1D78`/`FFFF1E28` consumers (2026-12-11)

Pins: tuned `C:\EL19A-repo\EM43A.OsirisROM.romdata.bin.lst`, stock `C:\EL19A-repo\EM43A.bin.lst`; `C:\Users\Vivian\AppData\Local\Temp\kilo\trace_4b3e8_out.txt` (UTF-16, 229 decoded lines — headers only `TUNED sub_4B3E8 lines 122214..122324` / `STOCK sub_4B3E8 lines 122074..122185`; pure listing dumps, no independent analysis; every line duplicates the `.lst` ranges cited here).

## 1. Caller chunk `0x4AF84–0x4B090` (inside `sub_4ADB8`, tuned lst L121533–L121674)

Chunk prologue pushes `r12/r13/r14/pr/gbr`, sets `GBR=FFFFB3D4` (L121538–L121540), calls `sub_4B092`, `sub_4B1CC`, `sub_4B206` (returns discarded), gated `sub_4B250`+`sub_4B282` on `ROM[0x87A3]` bit7 (L121548–L121555), then `bsr sub_4B320` (return discarded, L121558).

**OR-accumulation into `r14`** (each return `r0` ORed, usually in the next instruction's delay slot):

| # | Callee | Site (tuned lst) | Contribution |
|---|---|---|---|
| seed | `sub_4B36C` | `bsr` L121560, `mov r0,r14` L121561 | **r14 seed** (tuned stub returns 0; stock returns `NOT(U8[FFFF1DA4] bit7)`) |
| 1 | `sub_4B3E8` | `bsr` L121562, delay `or r0,r14` L121563 | `NOT(bit7 of FFFF1D78)` (see `EM43A_PAGES_VS_9568_SUB4B3E8_2026-12-11.md` §3) |
| 2–6 | `sub_4B4BE`, `sub_4B5F4`, `sub_4B820`, `sub_4B8AC`, `sub_4B908` | L121564–L121573 | each `bsr`+delay-`or` |
| 7 | `sub_4BB28` | `bsr` L121574, `extu.b r0,r2` L121576 | via r2 |
| — | `sub_4B98C` | `bsr` L121577, delay `or r2,r14` L121578 | its own return **discarded** (r2 = #7 result is ORed) |
| 8 | `sub_4BABE` | `bsr` L121579, `extu.b r0,r2` L121581 | via r2 |
| 9 | `sub_4C90C` | `jsr @r3` L121583, delay `or r2,r14` L121584 | (`off_4B184`) |
| 10 | `sub_4CA26` | `jsr` L121586 (load `mov.l off_4B188,r3` L121585), delay `or r0,r14` L121587 | — |
| 11 | `sub_4BC62` | `bsr` L121589 (delay ORs #10 via `extu` L121588) | its return ORed in #12's delay |
| 12 | `sub_4CB8A` | `jsr` L121592 (load L121591), delay `or r0,r14` L121593 | — |
| 13 | `sub_4CC36` | `jsr` L121595 (load L121594), delay `or r0,r14` L121596 + plain `or r0,r14` L121597 | double-OR (idempotent) |
| — | `sub_4BC6E` | `bsr` L121598, delay `mov r14,r4` L121599 | return discarded; sets up r4 (see §2) |

Then `bsr sub_4BC7A` at `0004B006` (L121600), delay `mov r0,r13` (L121601) — `sub_4BC7A`'s return seeds a second accumulator `r13`. Downstream: `sub_4BCC2` return → `r12` (gated nonzero + `U8[FFFF1054+0x197]==0`, L121602–L121624, also writes `U8[FFFF1054+0x194]`/`+0x195`); `r13` OR-accumulates `sub_4C8DA` (L121648–L121650) and `sub_4CB34` (L121651–L121653), then `extu.b r13,r4` → `jsr sub_4CA70` (L121656–L121658); `sub_4CA70` return byte stored to `U8[FFFF1BF4]` (L121659–L121667, `r6=FFFF1BF0`+4). `r14` is later reused (overwritten by `sub_4C0EA` return gated nonzero, L121631–L121642) as `r5` arg to `sub_4C562` (L121643–L121647). Chunk epilogue L121668–L121674.

## 2. `sub_4BC7A` and the `r4` argument: dead on arrival

Call setup looks like `r14→r4`, but the argument is doubly dead: (a) `mov r14,r4` at L121599 is the **delay slot of `bsr sub_4BC6E`** — `sub_4BC6E` executes next and may clobber `r4`; (b) `sub_4BC7A` overwrites `r4` as its first instruction (`mov.l off_4BDC0,r4 ; h'FFFF1D00`, tuned lst L123585). The accumulated `r14` therefore never reaches `sub_4BC7A`'s logic.

What `sub_4BC7A` actually does (L123584–L123619): `r1=U8[FFFF1D04]` (`@(4,r4)`, L123586). Gates, any failure → `loc_4BCAA` (clear bit6):

1. `U8[FFFF1D00]` bit6 (`tst #h'40`, L123589–L123590; `bt` taken when **clear** → clear-path, since `tst` sets T=1 iff AND result is 0);
2. `U8[FFFF84D0+0x5C]` vs `U8[FFFF855D]` (`cmp/hs`, L123591–L123597; fail if `852C < 855D`);
3. `U8[FFFF8607]` bit3 (`tst #8`, L123598–L123601; fail if **clear** — `bt` taken iff bit3==0);
4. `U8[FFFF85F1]` bit7 (`tst #h'80`, L123602–L123605; fail if **set** — `bf` taken iff bit7==1).

All pass → `r0=r1|0x40` (delay slot L123608); clear path → `r0=r1&0xBF` (L123614). Both store `mov.b r0,@(4,r4)` → `U8[FFFF1D04]` (delay slot L123618) and return the new `FFFF1D04` value in `r0`. I.e. a bit6 latch for `U8[FFFF1D04]` (neighbour of `FFFF1D00`, **not** `FFFF1D78`) under four conditions (pass iff `FFFF1D00.6==0 ∧ U8[FFFF852C]>=U8[FFFF855D] ∧ U8[FFFF8607].3==0 ∧ U8[FFFF85F1].7==1`); return consumed as `r13` seed (§1).

## 3. `FFFF1D78` / `FFFF1E28` consumer census (both listings)

Binary fact: **zero** BE32 occurrences of either address in either ROM (aligned or unaligned) — both are reached only GBR-relative / register+index. `.lst` census (IDA prints sign-extended full EAs in comments, e.g. `mov.w word_4B590,r4 ; h'FFFF8598`):

**`U8[FFFF1D78]` — touched only inside `sub_4B3E8`, both ROMs:**
- read at entry `r1=U8[FFFF1D78]` (tuned L122217 / stock L122077);
- write `FFFF1D78|=0x40` then store (tuned L122294–L122295 / stock ≈L122156);
- write clear-masks `&=0x3F` (L122278 path) / `&=~0x40` (L122310 path) stored at `loc_4B4AE` (tuned L122313 / stock L122174);
- read before return (tuned L122317 / stock L122178) for `NOT(bit7)`.
- RAM decl `DATA XREF: sub_4B3E8+6↑r, +B0↑w` only (tuned L419151–L419152 / stock L417939–L417940).
- Bits: **bit7** = latch (tested L122270, set by `or.b #0x80,@(0x78,gbr)` L122305); **bit6** = staged flag (tested L122286, set L122294, cleared L122310/L122278); **bit5 of `FFFF1D78` is never tested or individually cleared** (`&0x3F`/`&0xBF` preserve it) — the bit5 selector in `sub_4B3E8` is on `U8[FFFF1D00]` (different byte, L122220–L122222; `bt` taken iff bit5 **clear** → `+0/+8` path — see prior MD §3 erratum). No other reader/writer exists in either listing.

**`U8[FFFF1E28]` (= `FFFF1DF4+0x34`) — touched only inside `sub_4B3E8`, both ROMs:**
- write: `mov.b r2,@(r0,r6)` with `r0=0x34`, `r6=FFFF1DF4`, `r2=U8[0x8DE7]` (tuned L122288–L122292 / stock L122153); **ROM byte `0x8DE7` is `0x00` in both ROMs**, so the staged value is always 0 with shipped bytes;
- read: `mov.b @(r0,r6),r2` (tuned L122300 / stock L122161); zero ⇒ set `FFFF1D78` bit7, nonzero ⇒ return unchanged.
- No `byte_FFFF1E28` GBR-form access anywhere (GBR=`FFFF1DF4` users in `sub_53768`/`sub_550B8`/`sub_75D34` touch `1E01–1E5E` neighbours but not `1E28`); refined `@(r0,rX)`+`#0x34`-index census with `FFFF1DF4` base finds exactly the two `sub_4B3E8` sites in each listing. RAM decl has no xrefs (tuned L419380 / stock L418169).

**Governance answer:** neither cell governs ignition/fuel/timing/bank/mode state downstream — they have **no other consumers**. Their entire downstream effect is `sub_4B3E8`'s return `NOT(bit7)` entering the chunk OR-accumulator `r14` (§1), and even that path to `sub_4BC7A` is dead (§2: argument overwritten). The live downstream latch in this chunk is `U8[FFFF1D04]` bit6 via `sub_4BC7A` → `r13` → `sub_4CA70` argument and `U8[FFFF1BF4]` store. Physical subsystem naming for `FFFF1D00`-page bits (`1D00/1D04/1D78`) is not established by these listings.

## 4. Stock vs tuned differences in this chain

Code bytes for the chunk, `sub_4B3E8`, and `sub_4BC7A` are identical except: (1) `off_4B45C` base (`9568` stock / `FFFF6040` tuned) — behavior-equal head words per prior MD; (2) `sub_4B36C` stub — tuned `r14` seed is 0 where stock seeds `NOT(bit7 of U8[FFFF1DA4])` (entry bytes `E000 000B 0009` at `4B36C`, see isolation MD B4). No other tuned/stock difference touches `FFFF1D78`, `FFFF1E28`, `FFFF1D04`, or the OR-chain.

## 5. Bounded stops

Unresolved-GR-relative accesses (GBR base not proven at the site ⇒ numeric displacement in `.lst`) to `FFFF1D78`/`FFFF1E28` cannot be excluded by label census; exotic computed-index addressing likewise. `sub_4BC6E`'s clobber of `r4` not disassembled here (immaterial: `sub_4BC7A` overwrites `r4` anyway). Producers of gate inputs `U8[FFFF852C]`, `U8[FFFF855D]`, `U8[FFFF8607]`, `U8[FFFF85F1]`, `U16[FFFF85AE]`, `U8[FFFF1D00]` not traced in this pass.

No ROM/listing/pre-existing evidence modified.

**Erratum (2026-12-11, audit `EM43A_CONSOLIDATED_AUDIT_2026-12-11.md` M4, M8):** §2 gates 1/3/4 originally inverted SH-2 `tst` direction; pass conditions corrected above (gate 2 was correct). §1 OR-chain `jsr` lines for callees #10/#12/#13 corrected to L121586/L121592/L121595 (cited lines were the preceding `mov.l` loads).
