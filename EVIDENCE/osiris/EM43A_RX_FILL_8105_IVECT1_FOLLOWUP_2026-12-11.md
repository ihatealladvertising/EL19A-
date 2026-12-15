# EM43A Osiris — RX fill into `FFFF8000`, `U8[FFFF8105]` setter, `IVECT1`, `BE6F0`/`01229A16` semantics, TX drain mode

Date: 2026-12-11. Follow-up to
`EM43A_BE48E_STAGING_DISPATCH_CONSOLIDATED_2026-12-11.md`, resolving its
§7 bounded stops. Artifacts (unchanged): tuned ROM SHA-256
`a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca`, stock ROM
`cabefd4be7cf13cfb8c81753cee830e0713a156d39487e3ab11f2636b885692c`, tuned
listing 477,416 lines, stock listing 476,185 lines. All listing citations are
tuned unless marked; stock code addresses are identical and every range cited
below was byte-compared tuned == stock in this pass.

## 1. Byte-level RX fill into `FFFF8000+` — SCI1 RX interrupt, not polling

### Why `SCI_RDR1_B` had zero code references

The symbol `SCI_RDR1_B` (RAM `0xFFFFF00D`, tuned L473206) is never referenced
by any instruction in either listing, and neither is the literal `F00D`
(zero code hits). All SCI1 access goes through a base register loaded with
`SCI_SMR1_B = 0xFFFFF008` (26 sites in ROM `0x2ED00–0x35900`: e.g. L49753,
L50257, L50449, L52114) plus a displacement: `+2` SCR, `+3` TDR, `+4` SSR,
`+5` RDR. The four RDR reads in the whole subsystem are the
`mov.b @(5,r5), r0` sites at `0x2F2DC`, `0x2F356`, `0x2F3D0`, `0x2F3FA`
(L50699, L50772, L50848, L50874), all inside the RX fill function below.
There is no DMA involvement (zero DMA-register references in the subsystem;
the single `HCAN1_MB12` hit at `0x2C314` is unrelated mailbox config).

### Entry: `INT_SCI1_RXI1` @ `0x2F110` (tuned L50383–L50439)

Exported handler, DATA XREF from the vector patch table at `ROM:0x20334`
(SCI1_ERI1) and `0x20338` (SCI1_RXI1) (L19996–L19997). It is also reachable
polled via the SR-raised entry `loc_2ECA4` (`@0x2ECA4`, L49617, last entry of
the `0x21790` handler table), which raises SR to level 7, calls `sub_2F790`
(mode negotiation) and `sub_2ED04` (flag setters), then calls `sub_2ED8C` —
the same dispatcher state machine traced previously, whose states 5/6/7 call
`sub_2FC04` / `sub_2FCA4` / `sub_34F3C` respectively.

`INT_SCI1_RXI1` flow:

1. `bsr sub_2F16E` (L50445–L50505): reads SSR (`SCI+4`), tests error bits
   (mask `0x38`), sets shadow flags in the `FFFF82E0` block,
   clears SSR bits (`& 0xC7` store at L50495); on the error arm
   (`loc_2F1AA`, reached when `*U8[FFFF8212]==6` via `bt` at L50472 or via
   the bit3-set fallthrough at L50474–L50476, gates passed) masks SCR
   (`& 0xFFFFFF5B` at L50479–L50483) and zeroes `U8[FFFF8212]`.
2. If `U32[FFFF8220] == 2`: `jsr sub_3797C` (alternate-mode RX path,
   L72239) and return — the `FFFF8000` fill below is bypassed in mode 2.
3. Else, if `U8[FFFF8212] == 6` or `U8[FFFF82E3]` bit3 set or bit0 set:
   skip the fill (fill runs iff `(U8[FFFF82E3]&0x09)==0`; `bf/s` at L50415,
   `bf` at L50420). Otherwise `bsr sub_2F288` (the fill, §1.1).
4. `bsr sub_2F1D0` (L50511–L50520): saves SSR, clears SSR bit6 (`& 0xBF`),
   restores. Registers restored, `rte`.

### 1.1 Fill function `sub_2F288` @ `0x2F288` (tuned L50647–L50936)

`GBR = FFFF8104` (`word_2F342`, L50650). Entry dispatch reads shadow byte
`U8[FFFF82E0]` bits 7/4 and `U8[FFFF82E2]` bit7 (L50653–L50676), writing the
RX state dword `U32[FFFF8218]` (`@(h'114,gbr)`) and resetting the byte index
`U8[FFFF8109] := 0` on entry to the indexed paths (L50679–L50683). Four fill
paths, selected by `U32[FFFF8218]`:

| Path | State | RDR read | Destination | Completion |
|---|---|---|---|---|
| A `loc_2F2C2` (L50685) | `!= 0` set at entry | `@(5,SCI)` L50699 | `FFFF8000 + U8[FFFF8109]` (L50704); SSR bit3 set/clr around read | `sub_2F1E0` recomputes `FFFF8105/8108` (§2); if idx ≥ `U8[FFFF8105]` bound (`cmp/hs` L50749) → idx := 0, state := 1 at `FFFF8218` |
| B `loc_2F34C` (L50764) | `== 1` | `@(5,SCI)` L50772 | `FFFF8003 + idx` (L50781), idx stored back to `FFFF8109` | First byte (`idx==1`) classifies frame: `U8[FFFF8106] := 1 or 2` (L50824), `U8[FFFF8107] := U8[FFFF8108] - that` (L50825–L50827); when `idx >= U8[FFFF8106]` → idx := 0, return state 2 (or 3 if `FFFF8107==0`) |
| C `loc_2F3C8` (L50841) | `== 2` | `@(5,SCI)` L50848 | `FFFF8005 + idx` (L50853) | When `idx >= U8[FFFF8107]` → idx := 0, return state 3 |
| D `loc_2F3F2` (L50867) | `== 3` | `@(5,SCI)` L50874 | single byte → `U8[FFFF8104]` (L50875) | Sets SSR bit2; writes `0x19` to `U8[FFFF82E7]` if mode `FFFF8220==0`; state := 4 at `loc_2F41C` (L50897–L50901) |

So `FFFF8000` byte0 is filled by path A, bytes 3.. by path B, bytes 5.. by
path C, and path D collects a trailing/status byte into `FFFF8104`. The
header bytes `FFFF8001/FFFF8002` are filled by path A at idx 1/2 (path A
writes the whole frame prefix contiguously from `FFFF8000`). Header *writes*
outside RX also exist for locally-originated requests: the `GBR=FFFF8000`
setters at `0x2C4E/0x2C74/0x2CCA/0x2DB2/0x2DEA/0x3172/0x3340` (e.g.
`sub_2C70` L6699+ writes `FFFF8006/8007/800A/800B/800E/8010/8014…` template
fields) — these build outgoing/diagnostic request frames, they are not the
RX path. `sub_275C` (L5878+) only zeroes `FFFF8000–FFFF825E` at init.

Termination of a received frame: state `U32[FFFF8218]` returns to 0 with
`U8[FFFF8109] := 0` at `loc_2F43E` (L50920–L50927) once `U8[FFFF82E0]` bit1
clear and SSR bit2 set conditions met; the poller `sub_2ED8C` then validates
(via `sub_2F5FC`) and dispatches. Stock identical: `sub_2F288` range
`0x2F288–0x2F45C` byte-equal, as are `INT_SCI1_RXI1`, `sub_2F16E`, `sub_2F1D0`.

## 2. Setter of `U8[FFFF8105]` — `sub_2F1E0`, derived from first RX byte

`sub_2F1E0` @ `0x2F1E0` (tuned L50526–L50641; sole caller `sub_2F288` path A,
L50719; byte-identical in stock) is the only writer of `U8[FFFF8105]`
other than the init zeroing in `sub_275C`. `GBR = FFFF8104`; fields:
`8104` trailing byte, `8105` frame class/length-mode, `8106` header length
class, `8107` payload length, `8108` length operand, `8109` RX index.
It runs when `U8[FFFF8109] == 1` (first byte `b0 = U8[FFFF8000]` just landed)
or `== 2`:

**Mode word `U32[FFFF8220] == 0`** (L50533–L50591):

- `b0 == 0` → `U8[FFFF8105] := 2` (delay store L50543), return 2.
- `b0 & 0x80` set → `U8[FFFF8105] := 1`, `U8[FFFF8108] := b0 & 0x3F`
  (L50569–L50572); if `b0 & 0x40` clear, sets `0x40` in `U8[FFFF82E2]`
  (L50563–L50565).
- else → `U8[FFFF8105] := 3`, `U8[FFFF8108] := b0 & 0x3F` (L50556–L50559).
- If `idx == 2` and class is 2: `U8[FFFF8108] := U8[FFFF8001]` (raw,
  L50591→L50635).

**Mode word `U32[FFFF8220] != 0`** (L50607–L50635): if
`(b0 & 0xC0) == 0xC0`, sets `0x40` in `U8[FFFF82E2]`; then
`U8[FFFF8105] := ((b0 & 0xC0) == 0) ? 3 : 1` (L50624–L50630) and
`U8[FFFF8108] := b0 & 0x3F`.

`U8[FFFF8106]` is set only in `sub_2F288` path B (1 or 2, §1.1);
`U8[FFFF8107] = U8[FFFF8108] - U8[FFFF8106]`; `U8[FFFF8109]` is the running
RX index (reset to 0 on completion/overflow in paths A/B/C).

This closes the dual-use question: `U8[FFFF8105] ∈ {1,2,3}` is the received
frame's class, computed from its first byte. `BE48E` reuses the same byte as
the TX staging slot/mode because `sub_2F700`'s header forms 1/2/3 are keyed
to exactly these frame classes — the reply is framed in the class of the
request. The `== 3` consumer test at `sub_2ED8C loc_2EF14` (L50021) is the
same class byte.

## 3. `IVECT1` = 0 — label address, not a seed constant

`IVECT1` is the IDA label at `ROM:0x00000000` (tuned/stock L25:
`IVECT1: .data.l Poweron_Reset`). Every `mov #IVECT1, rN` encodes imm8
`0x00` (verified from ROM bytes: `0x434: e4 00`, `0x2F5DE: e5 00`,
`0x2EE3C: e0 00`, `0x2FB8C: e2 00` — `1110nnnn 00000000`), sign-extended to
`0x00000000`. So:

- `sub_2F5DC` checksum seed (`mov #IVECT1, r5` @ `0x2F5DE`) is **0** — the
  checksum is a plain byte sum. The prior note's "seed displayed as IVECT1,
  value unverified" stop is resolved: seed = 0.
- State stores via `mov #IVECT1` write 0 (e.g. `U32[FFFF8218] := 0`,
  `U8[FFFF8109] := 0`, BSS zero-fill loops in `sub_275C`).
- Census: 3,823 tuned vs 3,820 stock occurrences; two are in the patch
  (`0xBE450` in `sub_BE424`, L410663; `0xBE618` in `sub_BE5DC`, L410939),
  both imm 0. The third count-delta occurrence was not isolated (listing
  comment/xref artifact possible) — immaterial, both encode 0.

Vector architecture: the ROM table at `0x0000` has every entry =
`Poweron_Reset` (`0x264C`) except SP slots (`0xFFFF7FFC` at `+4/+0xC`), and
is byte-identical tuned/stock (first diff at `0x6500`). `Poweron_Reset`
sets `VBR := 0` (`mov #IVECT1, r2; ldc r2, vbr` @ `0x26C2`, L5793–L5794)
before calling main init `sub_3A0`. Real interrupt dispatch uses the patch
table at ROM `0x20300–0x203FF` (byte-identical stock/tuned), whose SCI1
entries are `0x20334 → INT_SCI1_RXI1` (ERI1), `0x20338 → INT_SCI1_RXI1`
(RXI1), `0x2033C → INT_SCI1_TXI1`, `0x20340 → INT_SCI1_TEI1` (L19996–L19999).
**Bounded:** the init code that copies this table into the active vector
area (and final VBR value) was not traced in this pass; temporary-VBR swaps
exist elsewhere (e.g. HCAN at `0x97A`, `VBR := FFFF8500`), indicating a RAM
vector area, but the SCI1 table install site is not pinned here. No
stock-vs-tuned diff touches any vector byte.

## 4. `BE6F0` eight BE32s and `01229A16` records

### The eight values are flash EAs of calibration ramp tables

All eight point into the low-ROM data region (`0xDD50–0xFAEC`), all
byte-identical stock/tuned, all containing byte/U16 ramp data. In stock they
occur as consecutive BE32 *pairs* inside descriptor tables (the `BE6F0`
record preserves the pairs but swaps each pair's order):

| `BE6F0` slot | Value | Bytes at EA (first 16) | Stock descriptor occurrence(s) |
|---|---|---|---|
| +0x00 | `0xE1BC` | `08 10 18 20 28 30 38 40 48 50 58 60 68 70 78 80` (ramp continues `08 0C 10…`) | `0x463FC` (`dword_E19C+0x20`, stock L109570), also `0x485B4`, `0x4A9BC` |
| +0x04 | `0xE1CC` | `08 0C 10 18 20 28 34 38 40 48 50 60 68 70 78 80` | `0x463F8` (`dword_E19C+0x30`, stock L109569) — pair stored E1CC,E1BC |
| +0x08 | `0xDD52` | `40 50 58 60 68 70 80 88 14 16 1A 28 2D…` | `0x51628` (`dword_DD50+2`, stock L137623) — pair stored DF5D,DD52 |
| +0x0C | `0xDF5D` | `28 30 40 50 58 60 70 78` + zeros | `0x51624` (`dword_DF28+0x35`, stock L137622) |
| +0x10 | `0xE049` | `10 20 30 40 50 60 70 80 90 A0 B0 C0 D0 D7 D9 DD` (named `byte_E049`) | `0x2CE88`, `0x3B7F0` (`byte_E049`, via `sub_28926`) — pair stored DFA1,E049 |
| +0x14 | `0xDFA1` | `08 10 18 20 28 30 34 38 40 48 50 58 60 70 78 80` (named `byte_DFA1`) | `0x2CE84`, `0x3B7EC` (`byte_DFA1`, via `sub_28926`) |
| +0x18 | `0xFAEC` | U16 ramp `0000 0800 1000 2000 3000 4000 6000 8000…` | `0x68AE4` (`dword_FA6C+0x80`) + 6 more — pair stored DFD9,FAEC |
| +0x1C | `0xDFD9` | `00 10 18 20 28 30 38 40 48 50 58 60 68 70 78 80` | `0x68AE0` (`dword_DFA4+0x35`) + 6 more |

Confirmed classification: **data-table EAs** (not routines, not RAM slots).
The consumers are stock descriptor tables; which calibration axes each ramp
serves is **bounded** (descriptor decoding out of scope). For the patch,
only the verbatim 32-byte copy-out by Op3 record selector 1 matters (§6 of
the consolidated note).

### `01229A16` records at `0xBFFC0` / `0xBFFE0`

Field parse (tuned; stock all `0xFF`):

```
0BFFC0: 01 22 | 9A 16 | 01 90 | 00 F0 | FF FF …
0BFFE0: 01 22 | 9A 16 | 02 58 | 00 F0 | 00 04 | FF …
```

BE32 view: `[0x01229A16, 0x019000F0, 0xFFFFFFFF, …]` and
`[0x01229A16, 0x025800F0, 0x0004FFFF, …]`. Shared 4-byte prefix (tag-like),
then a varying BE32 (`0x019000F0` / `0x025800F0`: share low half `00F0`,
differ in `0190` vs `0258`), then `00 04` in record 2 only. Relation to the
22 Cluster-A pointers: the A slots reference individual fields at
unaligned offsets — record 1 via `@007960→+0, @007964→+2, @007968→+3,
@00796C→+4, @007970→+6`; record 2 via `@007914→+0, @007918→+2, @00791C→+3,
@007920→+4, @007928→+6, @00792C→+8`. Surrounding tail (65 diff bytes vs
stock): `BFF90/BFFA0` hold two copies of the same 16-byte ramp
`08 10 18 … 80` (compare BE6F0 targets), `BFFB0: 74 FF 00 A0`, and
`BFFF0` fragment `16 FF 6E 9B 02 F8 FF 1E 01 00 01 00 FF FA AD FF`
(referenced by 9 A slots at +0..+14). **Bounded:** tag/field semantics of
`01229A16` records and the `BFFF0` fragment remain unestablished; structurally
they are small descriptor records in dead Cluster-A-referenced data, with no
code consumer traced in either ROM.

## 5. TX drain: interrupt-primary, polled fallback (`sub_2F042`)

Both mechanisms exist and are complementary; stock == tuned throughout
(byte-compared: `INT_SCI1_TXI1`, `INT_SCI1_TEI1` head, `sub_2F042` via
`sub_2ED8C` range).

**Interrupt drain (primary).** `sub_2FAF0` (kick) sets SCR
`@(2,SCI) |= 0x84` (TIE bit7 + RE bit4) after loading the first byte to TDR
`@(3,SCI)` (`0xFFFFF00B`). `INT_SCI1_TXI1` @ `0x2F45C` (tuned L50950–L50999;
vector `0x2033C`) then handles each TDRE interrupt: idx =
`U16[FFFF8210]`; if `idx < U16[FFFF820E]` (total), stores
`U8[FFFF810A+idx] → TDR`, clears SSR TDRE (`mov #0x7F, @(4,SCI)`), idx++;
else clears SCR TIE (`& 0x7F`). `INT_SCI1_TEI1` @ `0x2F4B0` (L51005+; vector
`0x20340`) handles transmit-end: clears SCR bit2 (`& 0xFB`), runs the
`FFFF8212` state logic / next-frame kick via `sub_2FACE`.

**Polled drain (fallback).** `sub_2F042` (tuned L50250–L50282) sends the same
queue byte-by-byte (`@(3,SCI)` TDR, SSR `& 0x7F`) and is called only from
`sub_2ED8C` at `loc_2EEAC` (L49960) — notably on the `loc_2ECA4` entry path
where SR is raised to level 7 (interrupts masked), i.e. a manual drain while
masked, and from `sub_2ED8C`'s state polls. On completion it writes
`U8[FFFF82E7] := 0x1E` and sets SCR bit2 (`|= 4`, TEIE) at L50274–L50277.
Note the asymmetry: the polled path sets TEIE and relies on TEI1 for
completion; the interrupt path clears TIE itself. Neither path busy-polls
SSR TDRE in a spin loop — `sub_2F042` is called once per `sub_2ED8C`
iteration when `U8[FFFF82DC+8]` bit7 indicates TDRE-ready (L49985–L49994).

## 6. Confirmed vs bounded stops

Confirmed (binary + listing evidence, both ROMs):

- RX fill: `INT_SCI1_RXI1 → sub_2F288` paths A–D; RDR = `SCI+5` register
  reads (4 sites); destinations `FFFF8000`/`FFFF8003`/`FFFF8005` indexed by
  `U8[FFFF8109]`; state dword `U32[FFFF8218]`; mode-2 bypass via
  `sub_3797C`; why named `SCI_RDR1_B` has zero refs (base+displacement
  addressing throughout).
- `U8[FFFF8105]` sole setter `sub_2F1E0` (2 readback sites in `sub_2F288`
  path A, 1 in `sub_2ED8C loc_2EF14`); value derived from first RX byte and
  mode word `U32[FFFF8220]`; `8106/8107/8108` setters in `sub_2F1E0` +
  `sub_2F288` path B.
- `IVECT1` immediate = 0 (encoding-verified); checksum seed = 0; vector
  tables byte-identical stock/tuned; SCI1 patch-table entries at
  `0x20334–0x20340`.
- `BE6F0` eight values = calibration ramp-table EAs (stock descriptor pairs,
  pair order swapped in record); `01229A16` two records field-parsed, with
  exact A-pointer field mapping; tail ramps/fragments dumped.
- TX drain = TXI1 interrupt primary + `sub_2F042` polled fallback under
  SR-masked/`sub_2ED8C` calls; TEI1 completion handling.

Bounded stops (remaining):

- Init site that installs the `0x20300` patch table into the active vector
  area / final VBR (RAM vector area existence inferred from temp-VBR swaps;
  copier not pinned).
- `sub_3797C` mode-2 RX path internals (alternate fill when
  `U32[FFFF8220] == 2`); not traced here.
- Calibration-axis assignment of the eight `BE6F0` ramp tables (descriptor
  tables at `0x2CE84/0x3B7EC/0x463F8/0x51624/0x68AE0…` not decoded).
- Semantics of `01229A16` tag/fields and the `BFFF0` fragment; Cluster-A
  readers remain unlocated (inherited inert classification).
- Third `IVECT1` census-delta occurrence (3823 vs 3820) not isolated;
  immaterial since all encode 0.
- `sub_2F16E`'s exact ERI-vs-RXI demux conditions (same handler serves
  `0x20334` ERI1 and `0x20338` RXI1) described functionally, not bit-proven.
  (Bit-proven subsequently in `EM43A_VBRINSTALL_MODE2RX_BE6F0_TAIL_2F16E_FINAL_2026-12-11.md` §5.)

**Erratum (2026-12-11, audit `EM43A_CONSOLIDATED_AUDIT_2026-12-11.md` M5):** §1 originally inverted the `*FFFF8212` SCR-mask condition (`!=6` → actually `==6`/bit3-set error arm) and misstated the `FFFF82E3` fill-skip qualifier (fill iff `(FFFF82E3&0x09)==0`); both corrected above to the listing (L50414–50483), consistent with VBRINSTALL §5.
