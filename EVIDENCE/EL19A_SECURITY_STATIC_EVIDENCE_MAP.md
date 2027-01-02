# EL19A security block — static evidence map

Date: 2026-12-29
Target: `VERSA f501.bin` (SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)
Listing: `EL19A-/out/wo90063/el19a.lst` (SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`, 509,428 lines)
Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst` (same SHA-256)

This map is static evidence only. No ECU, bench or bus test was run.
"Lnnnnn" means a line number in the plain listing above.

---

## 1. Handler boundaries

| Function / entry | PC range (inclusive start, exclusive end) | Role | Key anchors |
|---|---|---|---|
| `sub_2B4A4` | `0x2B4A4`–`0x2B734` | Transport/message state machine. State 5 -> `sub_2C220` (`0x2B6F6`), state 6 -> `sub_2C2C0` (`0x2B716`), state 8 -> `sub_2B268` or, when `U32[FFFF8440]` is 3 or 4, state 7 (`0x2B6C0`–`0x2B6D4`) -> `sub_31354` (`0x2B726`). | L48320; L48582, L48618, L48661, L48696, L48716 |
| `sub_2B268` | `0x2B268`–`0x2B306` | Transport state cleanup used for state 8 without halt. | L47950 |
| `sub_2C004` | `0x2C004`–`0x2C00E` | `bsr sub_2C18A`; `bra loc_2C1C0` (L50191). Called from `sub_25A08` (`0x25A48`, literal pool `0x25A98`). | L50191; L33339, L33365 |
| `sub_2C164` | `0x2C164`–`0x2C18A` | `bra loc_2C00E` (`0x2C16A`, L50385). Called from `sub_2B4A4` state 1 (`0x2B66E`) and from `sub_33E90` (`0x33ECC`, literal pool `0x33F4C`). | L50385; L48598; L70212 |
| `loc_2C00E` | `0x2C00E`–`0x2C164` | Entry reached through `sub_2C164`. Session reset of the security block: clears `FFFF8440`, `FFFF8444/45`, `FFFF844C..8454` (`0x2C070`–`0x2C086`). | L50198 |
| `sub_2C220` | `0x2C220`–`0x2C574` | State-5 SID dispatcher (`r5=FFFF8003`). SID 0x34 -> `sub_2C574` (`0x2C246`). | L50531 |
| `sub_2C2C0` | `0x2C2C0`–`0x2C574` | State-6 SID dispatcher (security block). Loads `GBR=FFFF8440`, `r5=FFFF8000`, `r4=U8[FFFF8003]`. Dispatches 0x81/0x82/0x3E, 0x27, 0x34, 0x36, 0x37, 0xBF and the normal SID table. Table at `0x2C4A0`–`0x2C4F4` (22 entries). | L50645; table L50940–L50969 |
| `sub_2C574` | `0x2C574`–`0x2C5B6`+ | Separate state-5 0x34 handler. | L51096 |
| `sub_2FC6C` | `0x2FC6C`–`0x2FE6C` | SID 0x27 handler. Subfunc 1 entry `0x2FC88`, subfunc 2 entry `0x2FD90`, shared compare/tail `0x2FDCE`–`0x2FE52`; literals `0x2FDC0`–`0x2FE68`. | L59704 |
| `sub_30B2C` | `0x30B2C`–`0x30D04` | SID 0x34 gate. Entry gate `0x30B2C`–`0x30B56`; main path `loc_30B58` (`0x30B58`–`0x30C08`); alternate entry `loc_30C08` (`0x30C08`–`0x30CE8`); literals `0x30CE8`–`0x30D04`. | L61976 |
| `sub_30D04` | `0x30D04`–`0x30D9A` | SID 0x36 data handler; block decode through `sub_313D4` at `0x30D62`. | L62274 |
| `sub_30DAC` | `0x30DAC`–`0x30E6C` | SID 0x37 handler; sets state 4 at `0x30DE6`. | L62383 |
| `sub_30E6C` | `0x30E6C`–`0x30EF4` | SID 0xBF handler; sets state 5 at `0x30ED2` when `U8[FFFF8004]==1`. | L62500 |
| `sub_30EF4` | `0x30EF4`–`0x30F48` | SID 0x11 handler. | L62582 |
| `sub_30F48` | `0x30F48`–`0x31070` | GBR=`FFFF845A` routine (not in the FFFF8440 block). | L62638 |
| `sub_31070` | `0x31070`–`0x312BC` | 0x34-related routine called from `sub_30B2C`. Clears `FFFF8444/45` at `0x31130`–`0x31132`; reads `U32[FFFF8440]` at `0x31134`; calls `sub_2B4A4` at `0x31280`. | L62828 |
| `sub_312BC` | `0x312BC`–`0x31354` | Word/checksum routine over buffer `*(0x13B00)`; uses `FFFF8444/45`, `FFFF8450/52/54`; literal list at `0x3134E`. | L63193 |
| `sub_31354` | `0x31354`–`0x31366` | Halt trap: masks SR (`0x31356`–`0x3135C`) then `bra` self at `0x3135E`. | L63286 |
| `sub_31366` | `0x31366`–`0x31382` | Seed source helper: if `FFFF99F1` bit7 and `+2` bit7 are set, copies `U32[FFFFF420+0x10]` to `U32[FFFFB2E0+0x30]`. | L63299 |
| `sub_31382` | `0x31382`–`0x313D4` | 0x27 expected-key generator; output `U32[FFFF8448]`. | L63317 |
| `sub_313D4` | `0x313D4`–`0x3146C` | 64-byte decoder; reads `FFFF8008..FFFF8047`, writes 32 big-endian words to `r4`; code `0x685B:0xFBBA`. | L63360 |
| `sub_3146C` / `sub_3148E` / `sub_31498` | `0x3146C`–`0x314C8` | `mess1`, swap, `mess2` helpers; constants `0x314C8`–`0x314DC`. | L63440 |

### 1.1 `sub_2C2C0` dispatch order (state/gate view)

1. `0x2C2CE`: `r4 = U8[FFFF8003]`.
2. SID 0x81 -> `sub_2FE6C` (`0x2C2E8`), SID 0x82 -> `sub_30688` (`0x2C306`), SID 0x3E -> `sub_30884` (`0x2C324`). Each is entered only when `U8[FFFF8444]` has neither 0x80 nor 0x40 set (`0x2C2D6`, `0x2C2F6`, `0x2C314`).
3. `0x2C32C`: if `U8[FFFF8001]==0xFE` -> NRC path `sub_30830` (`0x2C550`).
4. `0x2C33C`: `r0 = U32[FFFF8440]`.
   - `r0 < 2` (`0x2C34A`–`0x2C47C`): table dispatch: 0xA3->2F324, 0x12->2F6E8, 0x14->2D0B4, 0x21->2EF6C, 0x22->2E97C, 0xA4->2F864, 0xAC->2FEFC, 0x3B->308B0, 0x27->2FC6C (`0x2C3CC`), 0x34 with `U8[FFFF8004]==0x83`->30B2C (`0x2C3D6`–`0x2C3E8`), 0x11->30EF4, 0x1A->2F470, 0x30->2D450, 0x02->2DE04, 0x06->2DE10, 0x0B->2DE1C, 0x31->306D0, 0x32->30540, 0x33->2FB8C, 0xA0->2D104; default NRC 0x11 (`0x2C540`).
   - `r0 >= 2` (`loc_2C47E`):
     - `r0 == 4`: SID 0xBF -> `sub_30E6C` (`0x2C48C`); SID 0x37 -> `sub_30DAC` (`loc_2C496` -> `loc_2C528`); else `loc_2C4F8`.
     - `r0 != 4` (`loc_2C4F8`): SID 0x34 -> `sub_30B2C` (`0x2C546`); if `U8[FFFF8444]` has 0x80 or 0x40 set -> `sub_30B2C` (`0x2C4FE`–`0x2C50A`); if `r0 == 3`: SID 0x36 -> `sub_30D04` (`0x2C518`), SID 0x37 -> `sub_30DAC` (`0x2C528`); SID 0x27 -> `sub_2FC6C` (`0x2C532` -> `0x2C536`); else NRC 0x11 (`0x2C540`).

---

## 2. State flag `FFFF8440` (U32)

GBR bases that reach it: `FFFF8440` (`sub_2C2C0`, `sub_30DAC`), `FFFF8104 + 0x33C` (`sub_2FC6C`, `sub_30B2C`), `FFFF82E0 + 0x160` (`sub_31070`), `FFFF82D4 + 0x16C` (`sub_2C00E` reset path).

### 2.1 Write sites

| PC | Instruction effect | Value | Function |
|---|---|---|---|
| `0x2C070` | `mov.l r0,@((dword_843C+4 - 82D4),gbr)` (r2=0) | 0 | `loc_2C00E` reset path |
| `0x2FD84` | `mov.l r0,@(h'33C,gbr)` (r0=1) | 1 | `sub_2FC6C` subfunc 1 after seed + `sub_31382` |
| `0x2FE12` | `mov.l r0,@(h'33C,gbr)` (r0=0 in delay slot) | 0 | `sub_2FC6C` subfunc 2 fail path |
| `0x2FE44` | `mov.l r0,@(h'33C,gbr)` (r0=2) | 2 | `sub_2FC6C` subfunc 2 success path |
| `0x30BF6` | `mov.l r0,@(h'33C,gbr)` (r0=3) | 3 | `sub_30B2C` main path when old value < 3 |
| `0x30DE6` | `mov.l r0,@(0,gbr)` (r0=4) | 4 | `sub_30DAC` (SID 0x37) |
| `0x30ED2` | `mov.l r0,@(h'33C,gbr)` (r0=5, delay slot) | 5 | `sub_30E6C` (SID 0xBF, subfunc 1) |

### 2.2 Read sites

| PC | Condition | Use |
|---|---|---|
| `0x2C33C` | `cmp/ge #2,r0` | `sub_2C2C0` switches to restricted dispatch when state >= 2 |
| `0x2C480` | `cmp/eq #4` | restricted dispatch branch (state 4 vs other) |
| `0x2C50C` | `cmp/eq #3` | allows SID 0x36/0x37 only in state 3 |
| `0x2FD98` | `cmp/eq #2` / `cmp/eq #1` | 0x27/02: state 2 returns success directly; not 1 -> NRC 0x22 |
| `0x30B64`, `0x30BEC`, `0x30CC6` | `cmp/eq #3`, `cmp/eq #2`, `cmp/ge #3` | `sub_30B2C` main/alt gates |
| `0x2B6C2` | `cmp/eq #3`, `cmp/eq #4` | `sub_2B4A4`: with transport state 8, sets state 7 -> `sub_31354` halt (`0x2B6D4`) |
| `0x31134` | `cmp/eq #5` | `sub_31070` after clearing `FFFF8444/45` |

No other writer of `U32[FFFF8440]` was found in the listing.

---

## 3. Flags `FFFF8444` and `FFFF8445` (2 bytes, GBR=`FFFF8440` or `FFFF8444`)

Byte order: `FFFF8444` low byte, `FFFF8445` high byte. Masks are given in hex.

### 3.1 Write sites

| Address | PC | Operation | Function / branch |
|---|---|---|---|
| `FFFF8444` | `0x2C076`, `0x2C07A` | store 0 to both bytes | `loc_2C00E` reset path |
| `FFFF8444` | `0x31130` (delay slot), `0x31132` | store 0 to both bytes (`r11=0`) | `sub_31070` |
| `FFFF8444` | `0x30B88` | `or #0x80` | `sub_30B2C` main path, old state == 2 (`loc_30B80`) |
| `FFFF8444` | `0x30C86` | `or #0x40` | `sub_30B2C` alt path (`loc_30C7E`), only when ROM word `0x94C6` == word `[FFFFB36C+2]` and `U8[FFFF1D12+0x36]==0` |
| `FFFF8444` | `0x30DF0` | clear mask `0x02` (`and #0xFD`) | `sub_30DAC` |
| `FFFF8444` | `0x30E44` | set mask `0x02` on saved old byte | `sub_30DAC` (`loc_30E24` path) |
| `FFFF8445` | `0x30E1E`/`0x30E22` | clear mask `0x02` | `sub_30DAC` (`loc_30DF8` path) |
| `FFFF8445` | `0x30E3E` | clear mask `0x01` | `sub_30DAC` (`loc_30E24` path) |
| `FFFF8445` | `0x3133E` | set mask `0x01` or `0x02` | `sub_312BC` after comparing accumulated word with `FFFF8454` |

### 3.2 Read sites

| PC | Address / mask | Use |
|---|---|---|
| `0x2B65C`, `0x2B68C` | `FFFF8444` masks `0xC0` | `sub_2B4A4`: branches on either 0x80 or 0x40 |
| `0x2C2D6`, `0x2C2F6`, `0x2C314` | `FFFF8444` masks 0x80 then 0x40 | `sub_2C2C0`: SID 0x81/0x82/0x3E allowed only when both are clear |
| `0x2C4FE` | `FFFF8444` masks 0x80 then 0x40 | restricted dispatch: any set routes SID 0x34 to `sub_30B2C` |
| `0x30B2E`, `0x30B34` | `FFFF8444` masks 0x80, 0x40 | entry gate: 0x80 -> main `loc_30B58`, 0x40 -> alt `loc_30C08` |
| `0x30DB6` | `FFFF8444` mask 0x02 | `sub_30DAC` first branch |
| `0x30DBE`, `0x30DFA` | `FFFF8445` masks 0x02, 0x01 | `sub_30DAC` next branches |
| `0x312C6`, `0x312CC`, `0x312D2` | `FFFF8444` mask 0x02; `FFFF8445` masks 0x02, 0x01 | `sub_312BC` gate (all must match to run the sum) |
| `0x3F4C6` | `FFFF8444` byte | `sub_3F478` (GBR=`FFFF8444`): byte feeds `mul.l` arithmetic; not a bit test |

---

## 4. `FFFF8448`–`FFFF8458` block layout

| Address | Width | Observed role | Writers (PC) | Readers (PC) |
|---|---|---|---|---|
| `FFFF8448` | U32 | expected 0x27 key | `sub_31382` `0x313C8` | `sub_2FC6C` `0x2FDEC` |
| `FFFF844C` | U32 | 0x27 attempt counter / limit | reset `0x2C07E`=0; fail `0x2FDFA`=old+1 | `0x2FCF2` (subfunc 1, >=2 -> NRC 0x36), `0x2FDAC` (subfunc 2, >=2 -> NRC 0x36) |
| `FFFF844E` | U16 | block index (0x34/0x36/0x37 path), upper half of the `FFFF844C` slot | reset `0x2C080`=0; `sub_30B2C` delay slot `0x30BFC`=0; `sub_30D04` `0x30D60`=n | `sub_30D04` `0x30D20`, `0x30D28`; `sub_312BC` `0x312DE` |
| `FFFF8450` | U16 | word accumulator (sum over 16 bytes) | reset `0x2C082`=0; `sub_30DAC` `0x30E28`=0; `sub_312BC` `0x31324` | `sub_312BC` `0x312E6` |
| `FFFF8452` | U16 | index/counter | reset `0x2C084`=0; `sub_30DAC` `0x30E2C`=0; `sub_312BC` `0x31346`=old+1 | `sub_312BC` `0x312D6`, `0x31340` |
| `FFFF8454` | U16 | expected word | reset `0x2C086`=0; `sub_30DAC` `0x30E38`=BE word from `FFFF8005/8006` | `sub_312BC` `0x31326`; `sub_30DAC` `0x30E2E`-`0x30E38` |
| `FFFF8456` | U16 | `mess1` constant (`x`) | `sub_31382` `0x313A4`=0xC6E1; `sub_313D4` `0x313FA`=0x685B | `sub_3146C` `0x31470` |
| `FFFF8458` | U16 | `mess2` constant (`x`) | `sub_31382` `0x313AA`=0x9CF0; `sub_313D4` `0x31432`=0xFBBA | `sub_31498` `0x3149C` |

`FFFF844C` note: the fail path at `0x2FDB4` copies the current value to `r7`, adds 1 at `0x2FDF4`, and stores it at `0x2FDFA`. Success never stores it. A value >= 2 makes both 0x27 subfunctions return NRC 0x36 before any key work (`0x2FCF2`, `0x2FDAC`). Reset clears it at `0x2C07E`.

Initial RAM values of this block are not given in the listing (`FFFF8440`–`FFFF845B` are `UNDEFINED .res.b`). ROM bytes at `0x8444`–`0x845B` are a separate ROM-resident block (see WO65178), not a proven RAM init image.

---

## 5. `0x165F0` vs `0x163A4`

`0x165F0` is **inside** the block that starts at `0x163A4`. It is not a second, independent table.

| Offset | Range | Contents |
|---|---|---|
| `0x163A4` | `0x163A4`–`0x163B0` (12 B) | Header: three 32-bit RAM pointers: `FFFF3BA4`, `FFFF3DBC`, `FFFF3D9D` |
| `0x163B0` | `0x163B0`–`0x165F0` (24 x 24 B = 576 B) | 24 descriptor records. First byte of record 0 is `0x50`; record 23 starts at `0x165D8` with `0xE0` |
| `0x165F0` | `0x165F0`–`0x16630` (64 B) | LUT0: byte map for SID `0x00`–`0x3F` (base+`0x24C`) |
| `0x16630` | `0x16630`–`0x16670` (64 B) | LUT1: byte map for SID `0x80`–`0xBF` (base+`0x28C`) |

Block size = `0x2CC` bytes, ending at `0x16670`.

### 5.1 Code references (literal-pool sites found in ROM)

| Literal value | Pool site | Code use |
|---|---|---|
| `0x163A4` | `0xB4C1C` | `0xB493E` (long lookup `*(r0*4 + base)`), `0xB49E6` (`r9` base in `sub_B49D0`) |
| `0x163A4` | `0xB5418` | `0xB51AE` (`r12` base); `0xB53CE` loads `r2=0x163A4` and `mov.l @(4,r2),r6` reads header pointer `0x163A8` |
| `0x163AC` (`base+8`) | `0xB5164` | `0xB4FE2`, `0xB501E`, `0xB504C` |
| `0x163B0` (`base+12`) | `0xB4EA0` | `0xB4C56` (`r11` descriptor base) |
| `0x165F0` | `0xB4C38` | `0xB4A28`: `mov.b @(r0,r5),r6` with `r0=U8[r10]` for SID 0x00–0x3F |
| `0x16630` | `0xB4C34` | `0xB4A1A`: `r2=0x165F0` then SID 0x80–0xBF -> `@(-0x80 + SID, r2)` (i.e. LUT1) |

### 5.2 LUT contents (ROM bytes)

LUT0 non-`FF` entries (SID -> descriptor index):

| SID | Value | SID | Value | SID | Value |
|---|---|---|---|---|---|
| 0x01 | 0x0F | 0x02 | 0x10 | 0x03 | 0x11 |
| 0x04 | 0x12 | 0x06 | 0x13 | 0x07 | 0x14 |
| 0x08 | 0x15 | 0x09 | 0x16 | 0x10 | 0x00 |
| 0x12 | 0x02 | 0x14 | 0x03 | 0x17 | 0x04 |
| 0x21 | 0x05 | 0x22 | 0x06 | 0x23 | 0x07 |
| 0x27 | 0x08 | 0x2C | 0x09 | 0x30 | 0x0A |
| 0x31 | 0x0B | 0x32 | 0x0C | 0x3B | 0x0D |
| 0x3E | 0x0E | | | | |

LUT1 non-`FF` entry: SID `0xA0` -> `0x17`. All other entries in both LUTs are `0xFF`.

Notes:
- SID `0x34` has LUT0 value `0xFF` (not a table-managed CAN SID here).
- SID `0x27` is LUT0 index `0x08` here, but this table is consumed by `sub_B49D0`/`sub_B4C..`/`sub_B51..`, not by the `sub_2C2C0` dispatcher. The 0x27 handler that uses `FFFF8448` and `sub_31382` is reached through `sub_2C2C0`.
- Descriptor record fields beyond "first byte" and the slot tests in `uprev_live_sci_port.py::_find_can_sid_hooks` are not mapped here.

---

## 6. `loc_400` RAM gate (`sub_3A0`)

Flow in `sub_3A0` (GBR=`FFFF826E`, set at `0x3AE`):

| PC | Code | Effect |
|---|---|---|
| `0x26BE`–`0x26C8` | `Poweron_Reset`: `bsr sub_2AA4`; `jsr sub_3A0` | Normal entry to `sub_3A0` |
| `0x2708`–`0x2740` | reset alternate path: `sub_2AA4`, `sub_3E54`, `sub_3B64`, `sub_2A2C`, `sub_42DA`, `jmp sub_3A0` | Alternate entry |
| `0x400` | `mov.b @(h'F,gbr),r0` | Reads gate byte `FFFF827D` |
| `0x402`–`0x404` | `cmp/eq #1,r0`; `bf loc_460` | Gate: only value 1 enters the digest path |
| `0x406`–`0x42A` | assemble length from `FFFF8500..8503`, `r5=GBR+0x10 (FFFF827E)` | Digest length is read from RAM |
| `0x42C` | `bsr ripemd160_calculate_digest` (`r4=FFFF8500`, `r5=FFFF827E`, `r6=len`) | Digest over `FFFF8500` for `len` bytes |
| `0x432`–`0x446` | compare 20 bytes at `FFFF8500+len` (`FFFFAB4C` when len=`0x264C`) with `FFFF827E..8291` | Digest compare |
| `0x44A` | `mov #8,r14` on mismatch | Sets failure code 8 |
| `0x452`–`0x45E` | store `r14` to `FFFF827D`; if 1 store 2 | Stage result: 1 -> 2 (pass), 8 (fail) |
| `0x460`–`0x466` | `jsr sub_54EA`; loop to `0x3CC` | Main loop continues |

Writers and readers of the gate byte:

| PC | Access | Function / condition |
|---|---|---|
| `0x1516`–`0x151C` | write 1 to `FFFF827D` | `sub_14DE`: `r5==2`, `r4[0]==0x82`, `r4[1]==0` |
| `0x151E`–`0x152A` | read `FFFF827D`, copy to `r4[1]` and `FFFF83D3`, `r14=2` | `sub_14DE` reply path for `0x82 00/01` |
| `0x2A70`–`0x2A76` | write 0 to `FFFF827D` | `sub_2A2C` path (`loc_2A5C` branch) |
| `0x400` | read `FFFF827D` | `sub_3A0` gate |
| `0x454`/`0x45E` | write 1/8 then 2 | `sub_3A0` digest result |
| `0x155C`–`0x155E` | read `FFFF83D3`, compare 2 | `loc_154E` (mirror of the gate byte) |

Upstream of `sub_14DE`:

- `sub_14DE` is called only from `loc_1586` at `0x159E` (L3380/`bsr sub_14DE`).
- `loc_1586` is entry 0 of the 3-entry pointer list at `0x4DD8`: `loc_1586, loc_154E, 0` (L12138).
- For comparison, `sub_1DA8` also handles bytes `0x81`, `0x82`, `0x83` (`0x1DAE`–`0x1DD8`) and is called from `sub_226E` at `0x22CC`; it is a separate dispatcher from `sub_14DE`.

Earlier pass did not establish which transport/frame reaches the `0x4DD8` table entry `loc_1586`, or the runtime condition that lets `sub_2AA4` leave the gate byte at 1. Sections 6.1–6.3 add the static trace (2026-12-29): frame `31 82 00` reaches `loc_1586` and sets gate `FFFF827D=1`; runtime state values stay unresolved. Section 6.4 adds the Path B reset-chain trace (2026-12-30).

---

## 6.1 What writes the digest length at `FFFF8500..8503`

| Item | Static result |
|---|---|
| Reader | `sub_3A0` `0x406`–`0x426`: reads four bytes at `FFFF8500..8503`, builds big-endian U32 in `r14`/`r6`. `r4=FFFF8500`, `r5=FFFF827E`, `r6=len` for `ripemd160_calculate_digest` (`0x42C`). |
| Startup write | Path A: `Poweron_Reset` `0x26C6` calls `sub_2AA4` → `sub_275C` (`0x2AC2`). Loop `0x27DA`–`0x27F2` stores longword `0x0000264C` (from word `0x288E`) to `FFFF8500 + 4*i`, `i=0..0xE7` (232 longwords), ending at `FFFF889C..FFFF889F`. Therefore `U32[FFFF8500]=0x0000264C` after `sub_275C`. |
| Side effect | Same `sub_275C` zeroes `FFFF8260..FFFF83CD` (`0x27A4`–`0x27D8`). That clears gate byte `FFFF827D` and the digest output buffer `FFFF827E..8291`. `FFFF83D3` is outside that zero range. |
| Path B | TRAPA / alternate reset goes to `alt_Poweron_Reset` → `INT_TRAPA62` and does not run `sub_275C`. `INT_TRAPA62` calls `sub_20DCE` (`0x250A8`), which copies `0x60` bytes from `FFFF8534` to `FFFF84D4` (`0x20EEA`–`0x20EF2`, `copy_longwords_by_size`). That overwrites `FFFF8500..8503` with `FFFF8560..8563`. Initial content of `FFFF8560..8563` is not established (retained RAM or app writes). |
| Path B gate access | `INT_TRAPA62` does not call `sub_2AA4` or `sub_3A0`. The only `sub_3A0` call sites are `0x26C8` and `0x2740`, both after `sub_2AA4`. |
| After startup | Only `0x34 80` RAM write (`sub_1C5C`) can change `FFFF8500..8503`. Its destination must satisfy `dest >= FFFF8500` and `dest+len <= FFFFBD00`, `len <= 255`. Runtime gate `sub_33FE() == 0x40` still applies. |
| Excluded writer | `0x36` block decode `sub_313D4` writes 32-byte blocks at `*(0x13B00)+idx*0x20` with base `FFFF8478`. `FFFF8500-FFFF8478 = 0x88`, not a multiple of `0x20`, so `0x36` cannot hit `FFFF8500..8503`. |

## 6.2 Where the stored 20-byte digest at `FFFF8500+len` comes from

| Item | Static result |
|---|---|
| Compare address | With `len=0x264C`, `FFFF8500+0x264C = FFFFAB4C..FFFFAB5F` (`0x432`–`0x448`). Compare is byte-wise `FFFFAB4C+i` against `FFFF827E+i` for `i=0..0x13`. |
| Startup fill | The `sub_275C` fill ends at `FFFF889C..FFFF889F`. It does not cover `FFFFAB4C..FFFFAB5F`. |
| ROM source | No literal reference to `FFFFAB4C` was found in the listing, and no ROM-to-RAM copy targeting it was found. The startup table copy in `sub_275C` copies `0x4A7C..0x4D70` to `FFFF0800..`, not to `FFFF8500+len`. |
| Writable path | The only found writer that can reach `FFFFAB4C..FFFFAB5F` is `0x34 80` (`sub_1C5C`, destination window `FFFF8500..FFFFBD00`, one frame can write the 20 bytes with `dest=FFFFAB4C`, `len=0x14`). |
| Excluded writer | `0x36` blocks cannot hit it: `FFFFAB4C-FFFF8478 = 0x26D4`, not a multiple of `0x20`; block addresses are congruent to `FFFF8478` mod `0x20` (`0x18`), while `FFFFAB4C` mod `0x20` is `0x0C`. |
| Path B chain | No code literal and no block copy in the Path B chain (`alt_Poweron_Reset` → `INT_TRAPA62` → `sub_20DCE`) overlaps `FFFFAB4C..AB5F`. Nearest `sub_20DCE` copy destinations are `FFFF9860..9915`, `FFFF99CC..99D1`, `FFFFA324..A34B` and `FFFFB374..B4A7`. |
| Residual | `WO65115_fuelcut_readers_unresolved.tsv` lists dynamic-index word writes at `0x8F46A`/`0x8F5A0` (base `FFFFAB38`) and `0x8FBC2`/`0x8FD5E` (base `FFFFAB58`) in `sub_8D510`. Base `FFFFAB38` + index `0x14` would hit `FFFFAB4C`; the index range and Path B reachability are not proven. No code literal reference to `FFFFAB4C` exists in the listing. |
| Conclusion | Static evidence gives no automatic source for the stored digest in the Path A startup or the Path B chain. It must be placed by `0x34 80` RAM writes, come from retained RAM / boot loader, or come from the unresolved `sub_8D510` index path. Loader behavior is not proven. |

## 6.3 Frame that reaches `loc_1586` through table `0x4DD8`

| Step | PC / data | Result |
|---|---|---|
| Caller | `sub_36A6` `0x37E8` (`r4=1`) and `0x381A` (`r4=0`) call `sub_3458`. | Two receive buffers from table `0x4D70`: index 0 → `FFFF801C`, index 1 → `FFFF8234`. Which physical transport fills each buffer is not established here. |
| SID map | `sub_3458` `0x348C`–`0x349E` (GBR=`FFFF821C`): if first byte & `0xC0` == 0, index = `0x4E2C[first byte]`; index stored at `FFFF821D`. | `0x4E2C[0x31] = 3`. Bytes with `0xC0` set give index `0xFF` → NRC `0x11`. |
| Record | Base = `0x4D84 + 3*0x18 = 0x4DCC`. Word at record+4 = `0xA200`. `0x3590`–`0x35A2`: test `(U16[FFFF8230]>>7) & (0xA200>>7)`; `0xA200>>7 = 0x144` (bits 15, 13, 9 of the word). | Handler is called only if `U16[FFFF8230]` has any of bits 15, 13, 9 set. Otherwise the reply path at `0x35A4` is taken. |
| Handler pointer | Record+12 = `0x4DD8` = `loc_1586`; record+16 = `0x4DDC` = `loc_154E`; record+20 = 0. `0x35DE`–`0x35FA` calls record+12 with `r4` = buffer pointer after the SID byte, `r5` = frame length − 1. | SID `0x31` frames reach `loc_1586`. The second pointer `loc_154E` is not called from this `sub_3458` site; its caller was not traced. |
| Gate inside `loc_1586` | `0x158C` calls `sub_33FE` (`U16[FFFF8230]>>7`). If result != `0x40` → `sub_139C` (general `0x31` path). If result == `0x40` → `sub_14DE`. | `U16[FFFF8230]>>7 == 0x40`, i.e. word bits 7..15 = `0x40` (`U16 & 0xFF80 == 0x2000`). |
| Accepted frame | `sub_14DE` `0x14F0`–`0x152C`: requires `r5==2`, `r4[0]==0x82`, `r4[1]` in `{0,1}`. | `31 82 00` writes gate `FFFF827D=1`, mirrors to `FFFF83D3`, sets response `r14=2`. `31 82 01` returns the current gate byte and mirror without writing. Other bytes fall to the NRC path (`sub_3446` / `sub_3B90`). |

**Proven static arming chain:** request `31 82 00` → `sub_3458` (record 3) → `loc_1586` → `sub_14DE` → `FFFF827D=1`. On the next `sub_3A0` pass at `0x400`, the gate byte equals 1, so the RIPEMD-160 check runs: pass sets gate to 2 (`0x45C`–`0x45E`), mismatch sets gate to 8 (`0x44A`, `0x454`).

**Still unresolved:**

- Which transport/channel fills `FFFF801C` versus `FFFF8234`, and the runtime value of `U16[FFFF8230]` when a frame arrives (bits 15/13/9 for dispatch, and `>>7 == 0x40` for `loc_1586` → `sub_14DE`).
- Path A versus Path B selection at reset, and whether retained RAM or a boot loader preloads `FFFF8500..` or `FFFFAB4C..`. Section 6.4 adds the static Path B trace: Path B writes `FFFF8500..8503` from `FFFF8560..8563` via `sub_20DCE` and does not run the digest gate; source of `FFFF8560..8563`, retained RAM, and loader preload stay unresolved.
- No runtime proof that a given image passes the digest, or what any override activity does beyond gate values 1, 2 and 8.
- Caller of the second record pointer `loc_154E` at `0x4DDC`; its behavior is traced in section 6.4.

---

## 6.4 Path B reset-chain trace (2026-12-30)

| Step | PC / data | Result |
|---|---|---|
| Alt reset entry | `alt_Poweron_Reset` `0x21A9C`–`0x21AB4` | Sets SP=`FFFF7FFC`, VBR=`0x20004`, jumps to `INT_TRAPA62` (`0x25004`). No write to `FFFF8500..8503` or `FFFFAB4C..AB5F`. |
| Main init | `INT_TRAPA62` `0x25004`–`0x250C6` | Sets GBR=`FFFFB638`, sets up peripherals, calls `sub_2598E`, `sub_24DA2`, `sub_24C70`, `sub_24EA8`, `sub_24E42`, `sub_24F42`, `sub_24D98`, `sub_20DCE` (`0x250A8`), `sub_24C56`; then loops at `loc_2508E` through the `0x13AD8` table. No call to `sub_2AA4` or `sub_3A0`. |
| Gate reachability | `sub_3A0` references | Only `0x26C8` (`Poweron_Reset`) and `0x2740` (`loc_26F8`), both after `sub_2AA4` → `sub_275C`. Path B does not run the digest gate. |
| `FFFF8500..8503` write | `sub_20DCE` `0x20EEA`–`0x20EF2` → `copy_longwords_by_size` (`0x21F3C`) | Call sets `r0=0x60`, `r1` (destination)=`FFFF84D4`, `r2` (source)=`FFFF8534`. Copies `FFFF8534..8593` to `FFFF84D4..8533`, which overwrites `FFFF8500..8503` with `FFFF8560..8563`. Runs on the first `sub_20DCE` call at `0x250A8` and again in the main loop. |
| Source `FFFF8560..8563` | No direct address literal found | The region is inside the shared RAM block referenced as `FFFF8534`/`FFFF8594`/`FFFF8596`/`FFFF85C4` by many functions. Its initial value (retained RAM or app write) is not proven. |
| `FFFFAB4C..AB5F` write | No direct writer in Path B chain | No code literal reference to `FFFFAB4C` exists. `sub_20DCE` copies do not cover it. Indirect candidate remains `sub_8D510` indexed writes (`FFFFAB38`/`FFFFAB58` bases). |
| Retained RAM | No clear loop on Path B | Path B does not zero either range. Path A `sub_275C` overwrites `FFFF8500..889C` (digest length=`0x264C`) and clears `FFFF8260..83CD`, but leaves `FFFFAB4C`. Retained RAM could therefore matter for `FFFFAB4C` (and `FFFF8560` before app writes). Hardware RAM retention across reset is assumed, not proven from the listing. |
| Boot loader | Pinned listing is flash contents only | The only reset entries are vector tables at `0x00000000` and `0x00020000`. No boot-loader code is identified. Mask-ROM boot behavior is outside the listing and unproven. |
| `loc_154E` reset note | `loc_154E` `0x154E`–`0x1582` | If `sub_33FE()==0x40` and `U8[FFFF83D3]==2`, sets VBR=`FFFF8504` and `TRAPA #0x3E`; vector address is `FFFF85FC`. After `sub_275C`, `FFFF85FC` holds `0x264C` = `Poweron_Reset`. This is a static route back to Path A. Caller of `loc_154E` and runtime content of `FFFF85FC` after app writes remain unresolved. |

**Proven static result:** Path B overwrites the digest length bytes `FFFF8500..8503` from `FFFF8560..8563` through `sub_20DCE`, but does not run the digest gate and does not write `FFFFAB4C..AB5F`. On Path A, `sub_275C` fixes `FFFF8500` to `0x264C` before `sub_3A0`.

**Still unresolved:** source of `FFFF8560..8563`, retained RAM state at reset, boot-loader behavior (not in listing), `sub_8D510` index range and reachability, and the runtime condition/caller for `loc_154E`.

---

## 6.5 Phase-1 static closure pass (2026-12-30)

| Item | Static result |
|---|---|
| `FFFF8562..8563` writer (low half of Path B length source) | Three site groups, all via GBR=`FFFF8534`. `loc_697F4` `0x69820`: when ROM[0x8CD3].bit7 is set, reads `U16[FFFF85D4]`, computes `min((U16[FFFF85D4] * 0x32) >> 4, 0xFFFF)` and stores the word at `FFFF8562`. `sub_B3864` `0xB389E`, `sub_B38B2` `0xB38DA` and `loc_B3A74` `0xB3A82` store 0 to `FFFF8562` (gated by ROM[0x8CD3].bit7 and/or ROM[0x87C8].bit7 and `U8[FFFF3616+6]` bit 2). |
| `FFFF8560..8561` writer (high half of Path B length source) | None found. A store sweep over all literal/GBR references to the `FFFF8534`/`FFFF84D4` bases found no write at block offset `0x2C`. Written block offsets in the sweep: 0x01, 0x0A, 0x0B, 0x0C, 0x0E, 0x16, 0x19, 0x28, 0x29, 0x2A, 0x2E, 0x36, 0x38, 0x3C, 0x43, 0x44, 0x4A, 0x4B, 0x4C, 0x50, 0x52, 0x53, 0x54, 0x55, 0x56, 0x58, 0x5D. So on Path B the high half `U16[FFFF8500]` has no ROM code producer; only `34 80` RAM write can set it. The `sub_275C` startup fill writes `0x264C` to both `FFFF8500` and `FFFF8560..8593`. |
| `U8[FFFF82E0]` bit 1 writer | `INT_SCI1_TEI1` (starts `0x2BBCC`, sets GBR=`FFFF82E0` at `0x2BBE2`): `or.b #2,@(0,gbr)` at `0x2BC16` (when `U8[FFFF8212]==0`) and `0x2BC42` (when `U8[FFFF8212]==4` and the incremented `U8[FFFF8213]` does not exceed `U8[FFFF8214]`). Both sites call `sub_2C0EA` (`0x2BC18`/`0x2BC44`; clears bits 2/3 via `and.b #0xF3` at `0x2C0F2`) and clear bit 0 at `0x2BC1A`/`0x2BC46`. No direct GBR=`FFFF82E0` store that clears bit 1 was found in the sweep. `sub_275C` zeroes `FFFF82E0` through the `FFFF8260..83CD` clear on Path A. |
| `sub_31070` kernel call gates | `0x31134` reads `U32[FFFF8440]` (GBR=`FFFF82E0` + `0x160`); if not 5, branch to `loc_311B4`. If 5, `0x3113A`–`0x3113E` reads `U8[FFFF82E0]` and tests bit 1; if clear, branch to `loc_311B4`. Only when both pass does it build the context and execute `jsr @r4` at `0x31196`, with `r4 = U32[0x13AE8+0x18] = U32[0x13B00]` (`FFFF8478`). |
| Message state dispatch | `sub_2B4A4` stores a message state in `U32[FFFF821C]` (GBR=`FFFF8000`, `@(h'21C,gbr)`). Value 5 calls `sub_2C220` (`0x2B6F0`–`0x2B6F8`); value 6 calls `sub_2C2C0` (`0x2B710`–`0x2B718`). In `sub_2C2C0`, SID `0x34` (`U8[FFFF8003]`) with `U8[FFFF8004]==0x83` branches to `loc_2C546` → `sub_30B2C` (`0x2C3D6`–`0x2C3E8`, `0x2C546`–`0x2C548`). |
| `sub_30B2C` → `loc_30C08` → `sub_31070` | `sub_30B2C` tests `U8[FFFF8444]` bit 7 → `loc_30B58`, bit 6 → `loc_30C08`; else `U8[FFFF8004]==0x83` → `loc_30C08` (`0x30B54`). `loc_30C08` requires `U8[FFFF99F1]` bit 7 set (`0x30C10`–`0x30C16`) and `U8[FFFF8602+0xB]` bit 5 clear (`0x30C20`–`0x30C26`), then reads `U8[FFFF858A]` (`FFFF8534+0x56`) and compares it with ROM[0x8F22]. After the reply setup, `0x30CC6` reads `U32[FFFF8440]` (GBR=`FFFF8104`) and calls `sub_31070` at `0x30CCE` only when `U32[FFFF8440] < 3`. |
| `34 83` route correction | `sub_2C574` (the `sub_2C220` route for SID `0x34` in message state 5) calls `sub_2BD74`, `sub_2BDA6`, `sub_2BDEA` and then `sub_2CE70` or `sub_2CEDA`. It does not call `sub_31070` and does not reach the kernel. The kernel call is only through the `sub_2C2C0` → `sub_30B2C` → `loc_30C08` → `sub_31070` route. |
| `loc_154E` caller | `sub_36A6` sets `r11=0x4D84` and `r13=0x4D94` (record base + `0x10`, slot +16) at `0x36B8`–`0x36C0`. Its loop `r14=1,0` (`0x371C`–`0x3722`) checks `U8[FFFF8220+r14*4]` bit 2. When the bit is set, it clears the bit (`0x36E8`–`0x36EC`), reads the record index from `U8[FFFF8221+r14*4]`, computes `index*0x18`, loads `*(0x4D94+index*0x18)` and calls it if nonzero at `0x3718`. For index 3 that slot is `0x4DDC = loc_154E`. After the loop, `sub_36A6` calls `sub_3458` at `0x37E8` (channel 1, when `FFFF8224` bit 6 is set) and `0x381A` (channel 0, when `FFFF8220` bit 6 is set); `sub_3458` calls slot +12 (`loc_1586`). |
| `sub_2C004` / `sub_2C164` callers | `sub_2C004` only at `0x25A48` inside the `sub_25A08` init sequence. `sub_2C164` at `0x2B670` (when `U32[FFFF821C]==1`; then state is set to 2) and at `0x33ECC` inside the `sub_33E90` init path. |
| Flash primitive RAM entry call sites | `0x4BB0` `jsr FFFF1820` (`r4=0xFA0`, `r5=0`); `0x4C28` `jsr FFFF1020` (`r4=0xFA0`, `r5=0`); `0x4C74` `jsr FFFF1810` (`r4=FFFF8328`, `r5=arg`); `0x4CBC`, `0x4CD4`, `0x4CFC` `jsr FFFF1010` (`r4=7`, `8`, or loop `8..0x10`). Entry addresses come from pointer literals `off_4D54`/`off_4D5C`/`off_4D64`/`off_4D6C`. Still no ROM writer found for code at `FFFF1010`/`FFFF1020`. |

**Closed or narrowed in this pass:** the writer of `FFFF8562..8563`; the writer of `U8[FFFF82E0]` bit 1; the two `sub_31070` call gates; the message-state dispatch split (`U32[FFFF821C]` 5 vs 6); the corrected `34 83` route; the `loc_154E` caller slot and call site; the `sub_2C004`/`sub_2C164` call sites; the flash primitive RAM entry call sites.

**Still open:** writer of `FFFF8560..8561`; runtime values of `U32[FFFF8440]`/`U32[FFFF821C]`; code provisioning for `FFFF1010`/`FFFF1020`; boot loader; runtime state values. The clear path for `U8[FFFF82E0]` bit 1 is refined in section 6.6.

---

## 6.6 Phase-1 static follow-up (2026-12-30, pass 2)

### 6.6.1 Writer of `FFFF8560..8561` (Path B length high half)

| Item | Static result |
|---|---|
| ROM fill that covers the word | `sub_275C` at `0x27DA`–`0x27F2` writes the longword `0x0000264C` to `FFFF8500 + 4*i` for `i = 0..0xE7` (last store `0x27F2` at `FFFF889C..889F`). This covers `FFFF8500..8503`, `FFFF8560..8563` and both banks. It runs on the Path A startup fill. |
| Copy that reads the word | `sub_20DCE` loads `r2=FFFF8534` (source), `r1=FFFF84D4` (destination) at `0x20EEA`/`0x20EEC` and calls `copy_longwords_by_size` (`sub_21FFC`) at `0x20EF0` with `r0=0x60`. This copies source to snapshot, so `FFFF8560` feeds `FFFF8500`; it does not write the source bank. |
| Direct store scan (pass 2; superseded by 6.7.2) | Pass-2 scan found no store in the listing that writes `FFFF8560` or `FFFF8561`: no literal base, no `GBR` base, no displacement-index store, and no dynamic-index store with a base in `FFFF84D4..8593`. No literal pointer to `FFFF8560` was found in the listing; the symbol `FFFF8560` has only its `UNDEFINED` definition. Section 6.7.2 corrects this: `sub_B0C1A` `0xB0D72` writes `FFFF8560`. |
| Helper-call scan | No call passes the block base as a destination pointer except `sub_20DCE` at `0x20EF0` (destination `FFFF84D4`, snapshot bank). Calls that pass block-base plus field offset write fields at offsets other than `0x2C` (section 6.5 offset list). |
| Status | **PARTIAL (updated in 6.7.2)**: a ROM writer is now proven for `FFFF8560` (`sub_B0C1A` `0xB0D72`, value 0..7). No ROM writer is found for `FFFF8561`. The full word `FFFF8560..8561` still has no single complete ROM producer. DMA and pointers loaded from RAM/stack were not tracked statically. |

### 6.6.2 Clear path for `U8[FFFF82E0]` bit 1

| Item | Static result |
|---|---|
| All `GBR=FFFF82E0` stores to byte 0 (offset 0) | `INT_SCI1_TEI1`: sets bit 1 at `0x2BC16` and `0x2BC42`; clears bit 0 at `0x2BC1A` and `0x2BC46`. `sub_2B88A`: sets bit 7 at `0x2B89E`; sets bit 6 at `0x2B8B8`; clears bit 0 at `0x2B8D6`; clears bit 7 at `0x2B8E6` (whole-byte write after `and #0x7F` at `0x2B8E4`). `sub_2C0EA`: clears bits 2 and 3 at `0x2C0F2` (`and.b #0xF3`). `message_update_state`: sets bit 0 at `0x2C132`. `sub_2C74E`: sets bit 4 at `0x2C79C` and `0x2C7FE`. `off_2CF2C`: sets bit 0 at `0x2CF88` and `0x2CFB2`. |
| Direct GBR=`FFFF82E0` whole-byte writer | `sub_2B88A` (`0x2B88A`): at `0x2B894`–`0x2B89E` it reads `U8[SCI_SMR1_B+4]`, and if any of bits `0x38` is set it ORs `0x80` into `FFFF82E0`. If that test is zero, `loc_2B8E4` (`0x2B8E4`–`0x2B8E6`) ANDs the byte with `0x7F` and writes it back. Both paths preserve bit 1. |
| Other `and.b #0xFD` candidates | The fixed-register candidates target other bytes: `sub_31B88` `0x31BC2` (GBR=`FFFF8464` at `0x31B8E`/`0x31B90`), `sub_BD7B6` `0xBD884`/`0xBD88E` (GBR=`FFFF2D2C` at `0xBD7BC`), `sub_BDC78` `0xBDD08` (GBR=`FFFF99E4` at `0xBDC80`), `sub_A9E30` block `0xA9EBE` (GBR=`FFFFB5DC` at `0xA9E36`). The remaining `and.b #0xFD, @(r0,gbr)` sites had non-constant `r0` and/or inherited `GBR` in pass 2; they are resolved in 6.7.1. |
| Startup clear | `sub_275C` zero fill over `FFFF8260..83CD` clears the whole byte, including bit 1, on Path A startup (section 6.5). |
| Status | **RESOLVED (static, see 6.7.1)**: `loc_2C00E` at `0x2C022` runs `and.b #0xDC,@(r0,gbr)` with `GBR=FFFF82D4` and `r0=0xC`; the target is `FFFF82E0` and bit 1 is cleared. `INT_SCI1_TEI1` still sets bit 1, so retained bit 1 across a Path B reset is possible if `loc_2C00E` does not run. Runtime values are not verified. |

### 6.6.3 Writers of `U32[FFFF8440]`

| PC | Value written | Path and gate |
|---|---|---|
| `0x2FD84` | `1` | `sub_2FC6C`, after its gate chain (`0x2FC72`–`0x2FD06`, including `U8[FFFF858A]` vs ROM[0x8F22] at `0x2FCAE`–`0x2FCBA`); called from `sub_2C2C0` at `0x2C538` on the SID `0x27` branch `loc_2C532`→`loc_2C536`. That branch is reached when SID is not `0x34`, `U8[FFFF8444]` bits 7 and 6 are clear, and `r6` (`U32[FFFF8440]`) is not 3. |
| `0x30BF6` | `3` | `sub_30B2C`, after SID `0x34` handling in `sub_2C2C0` (`loc_2C546`). It reads `U32[FFFF8440]` at `0x30BEC` (GBR=`FFFF8104`, offset `h'33C`) and stores `3` only when the old value is below 3 (`0x30BEE`–`0x30BF0`); then it calls `sub_31070` at `0x30BFA`. |
| `0x30DE8` | `4` | `sub_30DAC`, called from `sub_2C2C0` at `0x2C52A` (`loc_2C528`) when `U32[FFFF8440]==4` and SID `0x37`. The store executes when `U8[FFFF8444]` bit 1 and `U8[FFFF8445]` bit 1 are both set (`0x30DB6`–`0x30DE8`). |
| `0x30ED2` | `5` | `sub_30E6C`, called from `sub_2C2C0` at `0x2C48E` (`loc_2C47E`) when `U32[FFFF8440]==4` and SID `0xBF`. The store executes when `U8[FFFF8004]==1` (`0x30E76`–`0x30EA6` to `0x30ED2`). |

No byte or word store to `FFFF8440..8443` was found. Byte-write sites near the field write only the flag bytes at `FFFF8444`/`FFFF8445` (`sub_2C004` `0x2C076`/`0x2C07A`; `sub_30B2C` `0x30B8A`; `sub_30DAC` `0x30DF0`/`0x30E18`/`0x30E22`; `sub_31070` `0x31130`/`0x31132`).

### 6.6.4 Writers of `U32[FFFF821C]`

All full-long stores are in `sub_2B4A4` with GBR=`FFFF8000` at offset `h'21C`:

| PC | Value(s) written | Note |
|---|---|---|
| `0x2B504` | `3` | State-2 path; needs `U8[FFFF8001]` in `{0x10,0x11,0x01}`, `U8[FFFF8002]==0xFD`, `U8[FFFF8003]==0x81` (`0x2B4D8`–`0x2B500`). |
| `0x2B556` | `0` | Failure/abort path that sets the state back to 0 (`loc_2B552`). |
| `0x2B676` | `2`, `3`, `8` | `2` at `0x2B674` after `sub_2C164` (state 1→2); `3` at `0x2B664` (`loc_2B662`); `8` at `0x2B668` (`loc_2B666`). |
| `0x2B6B8` | `5`, `6`, `8` | `loc_2B6B6`; `5` from `0x2B688`, `8` from `0x2B6A4` (delay slot of `0x2B6A2`), `6` from `0x2B6B4`. |
| `0x2B6D8` | `0`, `7` | `loc_2B6D6`; `7` at `0x2B6D4` when `U32[FFFF8440]` is 3 or 4, otherwise `0` at `0x2B6D2`. |
| `0x2B70E` | `0`, `4` | After the state-5 call `sub_2C220` (`0x2B6F8`); writes `4` at `0x2B708` when `U8[FFFF8003]` is not `0xA1`, otherwise `0` at `0x2B70A`. |
| `0x2B71A` | `4` | Delay slot of the state-6 call `sub_2C2C0` (`0x2B718`); value set at `0x2B714`. |

Overlapping byte stores (GBR=`FFFF821C`):

- `sub_3458` at `0x34AE` writes a byte to `FFFF821D` (the top-area second byte of the longword). The value is the table byte at `0x4E2C + U8[@r9]`, or `0xFF` when `U8[@r9] & 0xC0` is nonzero or the table entry is `0xFF` (`0x348C`–`0x34AE`). At `0x3574` that byte is read back and used as the record index into table `0x4D84`; `0x35F8` calls record slot `+0xC`.
- `loc_3EC6` at `0x3F24` writes a byte to `FFFF821C` (the top byte of the longword) when its `r5==1` and the byte at `@r4` matches one of `0x81, 0xC0, 0x85, 0xC4, 0xC8, 0xD1, 0xFA, 0xFB, 0x86` (`0x3ED4`–`0x3F24`). `loc_3EC6` is table `0x4D84` record 0 slot `+0xC` (`0x4D90`), reached from `sub_3458` at `0x35F8` when the index byte at `FFFF821D` is 0; `loc_3F44` is record 0 slot `+0x10` (`0x4D94`).
- These byte stores overlap the big-endian longword at `FFFF821C..821F`. The static listing does not show how the firmware prevents conflict between these byte writes and the full-long state values. Runtime order and values remain **UNRESOLVED**.

### 6.6.5 Still unresolved after pass 2

- `FFFF8560` writer is resolved in 6.7.2; `FFFF8561` still has no ROM writer. Path B length source remains open for `FFFF8561` and the full word.
- 6.7.1 proves the `loc_2C00E` clear of `U8[FFFF82E0]` bit 1 at `0x2C022`. Runtime use and retained state remain unproven.
- Initial values and runtime values of `U32[FFFF8440]` and `U32[FFFF821C]` are not verified; the overlap with byte writes at `0x34AE` and `0x3F24` is unresolved.
- Boot loader, retained RAM state, DMA writes, code at `FFFF1010`/`FFFF1020`, `sub_8D510` index reachability, and indirect/stack-loaded pointer writes remain open. Inherited-GBR helpers and non-constant-index stores near the two targets are resolved in 6.7.

---

## 6.7 Inherited-GBR and non-constant-index resolution (2026-12-30, pass 3)

Scope: static scan of all CODE lines in `el19a.lst`. No ECU or bench test. This pass resolves the inherited-GBR helper and non-constant-index questions left open in 6.6.1 and 6.6.2.

### 6.7.1 `U8[FFFF82E0]` bit 1 clear path — PROVEN (static)

| Item | Static result |
|---|---|
| Entry | `sub_2C164` (`0x2C164`–`0x2C16C`) has `bra loc_2C00E` at `0x2C16A`. |
| GBR setup in `loc_2C00E` | `0x2C014` loads `word_2C16E = h'FFFF82D4`; `0x2C016` `ldc r0,gbr`. |
| Bit-1 clear | `0x2C01E` `mov #h'C,r0`; `0x2C022` `and.b #h'DC,@(r0,gbr)`. Target = `FFFF82D4+0xC = FFFF82E0`. Mask `0xDC` clears bits 0, 1 and 5. |
| Other write in same block | `0x2C036` `or.b #h'10,@(r0,gbr)` (r0=0xC) sets bit 4 at `FFFF82E0`; bit 1 stays clear. |
| Callers of `sub_2C164` | `sub_2B4A4` `0x2B670` (after `cmp/eq #1,r0` at `0x2B66A`; state 1 -> 2, then `0x2B674`/`0x2B676` writes state 2) and `sub_33E90` `0x33ECE`. `sub_33E90` is called from `sub_3188C` `0x318B6`; `sub_3188C` is called from `sub_2B306` `0x2B3E8`. |
| Sites that preserve bit 1 | `sub_2B4A4` `0x2B560` (AND #0xDF), `0x2B5A4`/`0x2B64E` (OR #0x10) via base `FFFF82DC`+4; `sub_2B88A` `0x2B89E`/`0x2B8E6` (OR #0x80 or AND #0x7F); `sub_2B9A4` (INT_SCI1_TEI1) `0x2BC16`/`0x2BC42` (OR #2 sets bit 1), `0x2BC1A`/`0x2BC46` (AND #0xFE clears bit 0); `sub_2BEAC` `0x2BEEA` (whole-byte old&0xBF), `0x2BF12` (AND #0xBF); `sub_2C0EA` `0x2C0F2` (AND #0xF3), `0x2C132` (OR #1); `sub_2C1E8` `0x2C1FC`–`0x2C202` (OR #0x10); `sub_2C74E` `0x2C79C`/`0x2C7FE` (OR #0x10); `sub_2CFB8` `0x2D030`/`0x2D08C` (AND #0xDF/#0xEF). |
| Other AND.B candidates | `sub_3458` `0x362E`/`0x368E` target `FFFF8231` (r0=0x15, GBR=FFFF821C); `sub_31910` `0x3195E`/`0x319B2` target `FFFF8463` (r0=1, GBR=FFFF8462); `sub_33E90` `0x33ED0` target `FFFF8462` (r0=2); `sub_33EDA` `0x33F02`/`0x33F06`/`0x33F0E` target `FFFF8462..8464`; `sub_31B88` `0x31BC2` target `FFFF8A7A` (r0=0x416, GBR=FFFF8464). Other `and.b` bit-1-clear sites have resolved GBR bases in `FFFF1Dxx`, `FFFF34xx`, `FFFF35xx`, `FFFF36xx`, `FFFF72xx`, `FFFF99xx`, `FFFFB5xx` and cannot reach `FFFF82E0` with non-negative offsets. |
| Status | **PROVEN static clear at `0x2C022`**. Runtime entry into `loc_2C00E` and order against `INT_SCI1_TEI1` are not verified. |

### 6.7.2 `FFFF8560..8561` writers — PARTIAL (static)

| Item | Static result |
|---|---|
| Proven writer of `FFFF8560` | `sub_B0C1A` at `0xB0D72`: `mov.b r0, @((byte_8560 - h'84C8),gbr)`. GBR is loaded to `FFFF84C8` at `0xB0C26`/`0xB0C28`; disp `0x98` gives `FFFF84C8+0x98 = FFFF8560`. |
| Value written | `0xB0D60`–`0xB0D70` reads `U8[r14+r4+2]`, does `extu.b`, `shlr2`, and `and #7` twice; therefore `U8[FFFF8560] = (byte >> 2) & 7` (values 0..7). |
| ROM gates in `sub_B0C1A` | `0xB0C2A`–`0xB0C34`: if `ROM[0x8CD3].bit7` is clear, branch to `loc_B0E40` (skip body). `0xB0C38`–`0xB0C40`: if `ROM[0x87C8].bit7` is set, branch to `loc_B0E18`. For f501, `ROM[0x8CD3]=0x80` and `ROM[0x87C8]=0x00`, so the main body at `0xB0C44` is entered. No branch between `0xB0C44` and `0xB0D72` skips this store. |
| Call site | `sub_AFE5A` `0xB0484` `bsr sub_B0C1A` (`r4=r13`). Path to `loc_B0484`: `0xB029C` `cmp/eq r10,r5`; `0xB02A0` `bra loc_B0484`. `sub_AFE5A` is called from `loc_AFFCE` `0xAFFFC` for dispatch entries whose byte equals 3. Runtime occurrence not verified. |
| Writers of `FFFF8561` | None found. No literal base, GBR base, GBR-indexed store, register-indexed store, or inherited-GBR helper resolves to `FFFF8561`. |
| Excluded candidates | `sub_B13BC` `0xB13FA` `mov.w r0,@(h'16,r2)` with `r2=FFFF8534` targets `FFFF854A`, not `FFFF8560`. `sub_31910` indices give `FFFF8463`; `sub_333D4` `0x3384A` gives `FFFF8465` (r0=0); `sub_34200` `0x342BA`/`0x342D2` gives `FFFF861B` (r0=0xE7); `sub_346E0` `0x34CE2` gives `FFFF860D` (r0=0xD9); `sub_380CC` `0x3842A` gives `FFFF861F` (r0=0xEB); `sub_33E90` `0x33ED0` gives `FFFF8462` (r0=2). |
| Inherited-GBR helpers checked | `sub_36012` (GBR=`FFFF8534`; targets `FFFF856C`/`FFFF857C`), `sub_35CA8` (GBR=`FFFF8534`; offsets `0xC5`/`0x12`), `sub_346E0` (GBR=`FFFF8534`; no offset `0x2C`/`0x2D`), `sub_3459C`/`sub_34680` (GBR=`FFFF8594`; base above target), `sub_355B6`..`sub_35B64` (GBR=`FFFF84B8`; fixed offsets/index values outside `FFFF8560..8561`), `sub_4A3C4`..`sub_4B498` (GBR=`FFFF8494`; fixed offsets/index values outside `FFFF8560..8561`), `sub_7D30E`/`sub_85E34` (GBR=`FFFF84B4`; no hit), `sub_B86C0` (GBR=`FFFF3E02`; no hit), `sub_361D0` (sets GBR=`FFFFB2E0`; offsets `0x54/0x4C/0x50/0x20/0x24/0x26`; no hit). |
| Status | **PARTIAL**: `FFFF8560` has one proven ROM writer at `0xB0D72`; `FFFF8561` has no ROM writer found. Path B still needs the low byte `FFFF8561` from `34 80`, `sub_275C` fill, retained RAM, or boot loader. |

### 6.7.3 Still unresolved after pass 3

- Runtime execution of `loc_2C00E` (`0x2C022` clear) and `sub_B0C1A` (`0xB0D72` write) is not verified. The static paths exist, but no live or bench test was run.
- No ROM writer was found for `FFFF8561`. Possible sources remain `34 80` RAM write, Path A `sub_275C` fill (`0x264C` sets both bytes), retained RAM, boot loader, DMA, or untracked indirect/stack-loaded pointer writes.
- 753 inherited-GBR helper functions still have no resolved entry GBR in the direct-call propagation. Indirect calls through RAM/table function pointers, pointers loaded from RAM/stack, and DMA were not fully tracked. None of these unresolved sites was shown to reach `FFFF82E0` or `FFFF8560..8561`; this remains unproven rather than excluded.
- Initial/runtime values of `U32[FFFF8440]` and `U32[FFFF821C]`, and the byte-store overlap at `0x34AE`/`0x3F24`, remain unresolved.
- Code provisioning for `FFFF1010`/`FFFF1020`, boot-loader behavior, retained RAM at reset, and `sub_8D510` index reachability remain open.

---

## 6.8 Bridge sweep into `0x4B34` (2026-12-30, pass 4)

Scope: wider static check for any bridge into `0x4B34` in `EL19A-/out/wo90063/el19a.lst` and `EL19A-/VERSA f501.bin`: direct branches, literal and pointer tables, indirect calls, interrupt vectors, and RAM/staged-code paths. No ECU or bench test was run.

### 6.8.1 Direct branches and ROM data scans

| Item | Static result |
|---|---|
| Entry context | `0x4B34` has no label or symbol. The previous code ends at `0x4B30` `rte` plus `0x4B32` `nop` (delay slot); no fallthrough. The body `0x4B34..0x4C94` ends with `rts` at `0x4C92` and delay slot at `0x4C94`. |
| Direct branches | No `bra/bsr/bf/bt/bf/s/bt/s` target is `0x4B34`. The only branches into `0x4B34..0x4C94` are internal: `0x4B9A`→`0x4BAA`, `0x4BB6`→`0x4BC6`, `0x4C00`→`0x4C22`, `0x4C0A`→`0x4C1E`, `0x4C2E`→`0x4C3E`, `0x4C7A`→`0x4C8C`. |
| Exact pointer bytes | No `00 00 4B 34` or `34 4B 00 00` at any offset in the 1 MiB ROM (big-endian and little-endian checks). No aligned `.data.w` word `4B34` exists. The only `4B 34` byte pair is at `0x41093`, an unaligned overlap of the `mov.w` bytes at `0x41092` (`90 4B`) and the `sub` opcode at `0x41094` (`34 28`); it is not data. |
| Other code-range bytes | The only 4-byte window with value in `0x4B34..0x4C94` is `0x00004B4B` at `0xE826`, inside `.sdata` text `"KKKX]]]]"` (not a pointer). |
| Literal pools and MOVA | No `CODE` literal comment has value in `0x4B00..0x4D00`; no `DATA` value in that range. All 11 `mova` targets are `0x5878`, `0x42112`, `0xAB3B4`, `0xAB3BC`, `0xAB42C`, `0xAB430`, `0xABCD0`; none is `0x4B34`. |
| Status | **PROVEN static**: no direct branch, fallthrough, ROM pointer, or literal address `0x4B34` exists in f501. |

### 6.8.2 Indirect calls and pointer tables

| Item | Static result |
|---|---|
| Scan size | `4,620` `jsr @rN` / `jmp @rN` sites in the listing. |
| Fixed targets | `4,379` sites resolve through listing target-symbol comments; `38` more resolve through a literal register load. None of the `4,417` fixed targets is `0x4B34` or lies in `0x4B00..0x4D00`. |
| Pointer tables | No ROM table entry holds `0x4B34` because the 4-byte value does not exist in ROM. Tables named in comments include callback table `0x2187C` (122 entries) and copy-stub table `0x2205C`; neither contains `0x4B34`. |
| Dynamic sites | `203` sites do not resolve to a fixed target by local register tracing: `184` load the target from memory or stack slots (mostly `@r15` or indexed tables), `12` have no local write, `4` branch on a test before the call, and `3` compute the target with `add`. None has a ROM literal source `0x4B34`. Runtime pointer values at these sites remain **UNRESOLVED**. |
| Status | **PROVEN static** for fixed targets and ROM tables; **UNRESOLVED** for the `203` dynamic sites. |

### 6.8.3 Interrupt and exception vectors

| Item | Static result |
|---|---|
| ROM vector tables | Both ROM vector tables (`0x0` and VBR base `0x20004`; 256 entries checked at each base) contain no entry equal to `0x4B34` or in `0x4B34..0x4C94`. |
| VBR writes | Code sets VBR=`0x20004` at `0x26BA` and `0x21AAE`; VBR=`0` at `0x26C4` and `0xB8764`; VBR=`FFFF8500` temporarily at `0x982`/`0xC4A`; VBR=`FFFF8504` at `0x157C`; inside `0x4B34` VBR=`0` at `0x4B78` and is restored at `0x4C3E`. |
| ROM trap entries | `TRAPA #0x3E` at `0x26BC` with VBR=`0x20004` reads `U32[0x200FC]=0x00025004` (`INT_TRAPA62`), not `0x4B34`. `TRAPA #0x3E` at `0xB8766` with VBR=`0` reads `U32[0xF8]=0x000026F8`, not `0x4B34`. |
| RAM vector path | `0x157C` sets VBR=`FFFF8504`; `TRAPA #0x3E` at `0x157E` reads handler pointer `U32[FFFF85FC]`. Path A fill `sub_275C` writes `0x0000264C` there (Poweron_Reset). On Path B the slot is not filled by `sub_275C`; runtime content is unverified. No ROM constant or ROM writer puts `0x4B34` into `FFFF85FC`. `0x34 80` can write RAM window `FFFF8500..FFFFBD00`; if runtime data writes `0x00004B34` to `FFFF85FC` and the `loc_154E` gate holds, the TRAPA would enter `0x4B34`. This is a runtime-dependent path, **not proven**. |
| Temporary RAM VBR | VBR=`FFFF8500` windows at `0x982`/`0xC4A` contain no `TRAPA` and run with interrupts masked; their RAM vector contents are not statically linked to `0x4B34`. |
| Status | **PROVEN static**: no ROM vector entry points to `0x4B34`. **UNRESOLVED**: runtime content of RAM vector slot `U32[FFFF85FC]` and whether external RAM staging writes `0x4B34` there. |

### 6.8.4 RAM and staged-code paths

| Item | Static result |
|---|---|
| ROM constant writes | No code literal, data pointer, or store found that writes `0x4B34` to RAM. The 753 inherited-GBR helper functions without resolved entry GBR from 6.7.3 were not shown to write `0x4B34`; this remains unproven, not excluded. |
| Outbound RAM calls from `0x4B34` | `0x4B34` calls RAM entries `FFFF1820` (`0x4BB0`), `FFFF1810` (`0x4C74`) and `FFFF1010` (`0x4CBC`, `0x4CD4`, `0x4CFC`). These are calls from `0x4B34`, not bridges into it. Provisioning of `FFFF1010`/`FFFF1020` remains open. |
| Staged code | External `0x34 80` data, retained RAM, boot loader, DMA, and RAM-staged code could contain a call or pointer to `0x4B34`; the static ROM evidence cannot exclude this. No static ROM path was found that creates such a call or pointer. |
| Status | **UNRESOLVED** for runtime/staged paths; no static ROM bridge found. |

### 6.8.5 Summary

- **Proven static:** `0x4B34` has no direct branch/call target, no fallthrough from `0x4B30 rte`, no ROM pointer or literal bytes, no ROM vector-table entry, and no fixed indirect target among 4,417 resolved calls.
- **Unresolved:** 203 dynamic indirect call sites (mostly stack/memory pointers), runtime RAM vector slot `U32[FFFF85FC]`, external RAM writes via `0x34 80`, retained RAM/loader/DMA, and 753 inherited-GBR helpers. No live or bench test was run.

---

## 6.9 SCI2 serial memory path and `0x4D44..0x4D7C` literal pool (2026-12-30, pass 5)

Scope: static check of the reported SCI2/EEPROM path and of `0x4D44..0x4D7C` in `EL19A-/out/wo90063/el19a.lst`. No ECU or bench test was run.

### 6.9.1 `0x4D44..0x4D7C` is a pointer pool, not a routine or zero-fill table

| Item | Static result |
|---|---|
| Region contents | `0x4D44..0x4D7B` holds fourteen `.data.l` pointers, each to a RAM address: `FFFF83D0` (`0x4D44`), `FFFF83AE` (`0x4D48`), `FFFF1800` (`0x4D4C`), `FFFF826F` (`0x4D50`), `FFFF1820` (`0x4D54`), `FFFF1000` (`0x4D58`), `FFFF1020` (`0x4D5C`), `FFFF8328` (`0x4D60`), `FFFF1810` (`0x4D64`), `FFFF8271` (`0x4D68`), `FFFF1010` (`0x4D6C`), `FFFF801C` (`0x4D70`), `FFFF8234` (`0x4D74`), `FFFF8215` (`0x4D78`). `0x4D7C` starts unrelated data. There is no code in this region. |
| `0x4D54` | `off_4D54` holds the pointer `FFFF1820`. It is not a routine entry. `0x4BAE` loads it into `r6` and `0x4BB0` does `jsr @r6`. Both sites are inside the `0x4B34..0x4C94` routine. |
| Other uses | `0x4D44` is read at `0x4AC6` and `0x4AD0` in the handler that ends at `0x4B30 rte`. `0x4D48..0x4D6C` are read across the `0x4B34` body (`0x4B42`, `0x4B48`, `0x4B9E`, `0x4BC8`, `0x4C04`, `0x4C26`, `0x4C6A`, `0x4C6E`, `0x4C7C`, `0x4C84`, `0x4CA6`, `0x4CB4`, `0x4CB8`, `0x4CDC`, `0x4CF0`, `0x4D04`). `0x4D70` is referenced as a data pointer at `0x2A0C`. |
| Status | The claim of a startup RAM initialization routine or zero-fill/diagnostic table at `0x4D44..0x4D7C` is **NOT SUPPORTED**. The region is the shared literal pool for the `0x4A7C..0x4B32` handler and the `0x4B34` routine. The call to `FFFF1820` at `0x4BB0` is already listed in 6.8.4; provisioning of `FFFF1820` stays **UNRESOLVED**. |

### 6.9.2 SCI2 clocked-synchronous command path

| Item | Static result |
|---|---|
| `0x05CBFE` call | Inside `sub_5CBEC`: `0x5CBFA bsr sub_5D79E`; `0x5CBFE mov.l off_5CD84,r2` with `off_5CD84 = 0x5F116`; `0x5CC00 jsr @r2`. **Confirmed**. |
| 0x06 write | `sci_write_control_06_and_poll` (`0x5F116`): `0x5F148` loads `SCI_SMR2_B` (`FFFFF010`) into `r5`; `0x5F156 mov #6,r0`; `0x5F15A mov.b r0,@(3,r5)` writes `0x06` to `FFFFF013` (SCI2 TDR). |
| 0x04 write | `sci_write_control_04_and_poll` (`0x5F070`): writes `0x04` to `FFFFF013` at `0x5F0B4`. `sub_5CBEC` calls it at `0x5CD6A`/`0x5CD6C` before `sub_5D828`. |
| 0x02 write | `sub_5CBEC` `0x5CC42`/`0x5CC46`; `sub_5D0D6` `0x5D132`/`0x5D136`; `sub_5CF44` `0x5CF98`/`0x5CF9C`. All target `SCI_SMR2_B+3` (`FFFFF013`). |
| 0x03 write | `sub_5D2AC` `0x5D312`/`0x5D314`; `sub_5D460` `0x5D4AE`/`0x5D4B2`. Both target `FFFFF013`. |
| RDR2 read | `sub_5D2AC` loads `SCI_SMR2_B` into `r14` at `0x5D2CE` and reads `@(5,r14)` at `0x5D3EA` and `0x5D402`; target `FFFFF015` (SCI2 RDR). This closes the V22 textual gap that found no executable RDR2 read. |
| Serial mode | `sub_5D79E` writes `0x80` to `@r7` (`SCI_SMR2_B`) at `0x5D7DC`/`0x5D7DE`. SCI `SMR` bit 7 is `C/A`; value `0x80` selects clocked synchronous mode, 8-bit. |
| Command pattern | The same SCI2 channel writes bytes `0x06`, `0x02`, `0x03`, `0x04` to TDR, with `0x06` before a data phase and `0x04` after it in `sub_5CBEC`, and reads data from RDR. This matches the common SPI serial EEPROM opcode set: `06` write-enable, `04` write-disable, `02` write, `03` read. |
| ETC exclusion | The inspected bodies of `sub_5CBEC`, `sub_5CF44`, `sub_5D0D6`, `sub_5D27E`, `sub_5D2AC`, `sub_5D460`, `sub_5D5D8`, `sub_5D776`, `sub_5D79E`, `sub_5D828`, `sub_5F070` and `sub_5F116` use the SCI2 register block, port-control words and RAM state. No ETC register reference was seen in these bodies. |
| Status | **SUPPORTED, static:** SCI2 runs in clocked synchronous mode and carries an SPI-style EEPROM command set, including the `06` write-enable sequence at `0x5CBFE`. The physical part, pin wiring, and the full command semantics are **NOT PROVEN** by software evidence alone. No live or bench capture was done. |

---

## 6.10 `h'62,gbr` target in `sub_5FA70` and SCI3/SCI4 init paths (2026-12-31, pass 6)

Scope: static check in `EL19A-/out/wo90063/el19a.lst`. No ECU or bench test was run.

### 6.10.1 `mov.b r0,@(h'62,gbr)` and GBR setup

| Item | Static result |
|---|---|
| `0x62` byte access | The write `mov.b r0,@(h'62,gbr)` is at `0x6423A` (`C0 62`). Two matching reads `mov.b @(h'62,gbr),r0` are at `0x60820` and `0x6091E` (`C4 62`). All three sites are inside `sub_5FA70` (`0x5FA70`..`0x644B0`). |
| GBR configuration | `sub_5FA70` saves GBR at `0x5FA82`, loads `word_5FBD8` (`0x8E54`, sign-extended to `0xFFFF8E54`) into r0 at `0x5FA84`, and executes `ldc r0,gbr` at `0x5FA86`. It restores GBR at `0x6449C`. No other `ldc r0,gbr` occurs inside this routine. |
| Effective target | `GBR + 0x62 = 0xFFFF8E54 + 0x62 = 0xFFFF8EB6`. The same routine reads and writes that byte. |
| `0x641D0` | Not a subroutine entry. `off_641D0` is `.data.l 0xFFFF2150`, loaded into r3 at `0x63F32` and `0x640C4` inside `sub_5FA70`. It does not configure GBR. |
| Status | **PROVEN static** for the instruction and GBR setup. Runtime value at `0xFFFF8EB6` and its semantic role are **NOT PROVEN**. |

### 6.10.2 SCI3 and SCI4 init paths

| Item | Static result |
|---|---|
| SCI4 init `sub_25A08` | r14 starts at `0xFFFFF000` (`mov #-16` then `shll8`) and the code writes SCI0 registers at `FFFFF000..FFFFF006`. `0x25A48` calls `sub_2C004`; `0x25A4A add #0x10,r14` moves to `0xFFFFF010` (SCI2 block, writes `0x25A50..0x25A60`). `0x25A6A` loads `word_25A96=0xF020` (sign-extended to `0xFFFFF020`, SCI4) into r6 and writes `SMR4`, `BRR4`, `SCR4`, `TDR4`, `SSR4`, `SDCR4` at `0x25A70..0x25A8A`. |
| SCI4 caller chain | `sub_25A08` is called at `0x24708` from `sub_246EC`; `sub_246EC` is called at `0x24D9A` from `sub_24D98`; `sub_24D98` is called at `0x2508A` from `INT_TRAPA62` (`0x25004`..`0x250DA`). A static call path exists. |
| SCI3 init block | Code at `0x250EC`..`0x25200` has no symbol label. It sets bit 7 of SMR3 at `0x25134/0x25138`, `SDCR3=0xF0` at `0x2513C`, `BRR3=9` at `0x25140`, clears SSR3 at `0x25142/0x25146`, writes `SCR3=0x21` at `0x2514A`, and configures port B/PF/PL pin control registers (`PBDR`, `PBIOR`, `PBCR`, `PBIR`, `PFDR`, `PFIOR`, `PFCRH`, `PFCRL`, `PLDR`, `PLIOR`, `PLCRH`, `PLIR`). |
| SCI3 caller | No static `bsr`/`jsr`/branch or ROM pointer to `0x250EC` was found. `sub_24F42` (`0x24F42`) is a jump stub to `loc_28C5A` (`0x28C5A`), called at `0x24E5C` and `0x2506E`; it does not execute `0x250EC`. Census labels that attribute SCI3 accesses to `sub_24F42` are misleading. |
| HCAN mailbox init | `loc_24C2` initializes mailboxes MB0..MB26 at `0xFFFFD900` with stride `0x20`, writing ID `0x0000` and MBC `0x0700`; it is reached from `sub_2562` (`0x2570`), which is called at `0x2ABE`. This agrees with WO64836. |
| Status | **PROVEN static** for the register writes and call chains. Runtime entry into `0x250EC` is **UNRESOLVED** (no static caller). |

---

## 6.11 `FFFF83D6` state chain, `FFFFB14C`, and RAM entry provisioning (2026-12-31, pass 7)

Scope: static check in `EL19A-/out/wo90063/el19a.lst`. No ECU or bench test was run.

### 6.11.1 State byte `FFFF83D6` and the `0x30` entry

| Item | Static result |
|---|---|
| State writers | `sub_54EA` sets GBR to `FFFF83D6` at `0x54EE`–`0x54F0` (`word_5584 = 0x83D6`, sign-extended). It writes `0x20` to `@(0,gbr)` at `0x5540`–`0x5542` and `0x22` to `@(0,gbr)` at `0x5568`–`0x556A`. |
| Caller and condition | `sub_3A0` calls `sub_54EA` at `0x460`–`0x466`, then loops to `0x3CC`. This site is reached both when gate `FFFF827D != 1` (`0x402`–`0x404`) and after the digest compare. `sub_54EA` acts only when `U8[FFFF83D6] == 0x10` (`0x54F2`–`0x54F6`); it calls `sub_4FF4` and `sub_50F4`. If `sub_50F4` returns 1, it copies 10 bytes `FFFF8403..840C` to `FFFF83D7..83E0` and stores `0x20`; else it stores `0x22`. |
| Handler that enters `0x30` | `loc_1F74` inside `sub_1DA8` sets GBR=`FFFF83AC` (`word_2036`, `0x1F7C`–`0x1F7E`). `sub_1DA8` is called from `loc_22AC` at `0x22CC` when `sub_33FE()` is not `0x40`. It branches to `loc_1F74` when the first record byte is `0x83` (`0x1DD0`–`0x1DDE`). `loc_1F74` requires caller length `0x0B` (`0x1F86`), `U8[FFFF83AC]` bit `0x20` set (`0x1F96`–`0x1F9A`), `U8[FFFF83D6] != 0x10`, and `U16[FFFF83D4] == 0` (`0x1F9E`–`0x1FAC`). |
| Transitions | State `0x22`: clear bit `0x20` of `FFFF83AC` and store `0x30` at `FFFF83D6` (`0x1FB8`, `0x1FBC`). State `0x20`: copy 10 bytes from `FFFF83D7..83E0` to the caller buffer and store `0x30` (`0x1FE2`–`0x1FE6`). State `0x30`: store `0x0BB8` to `U16[FFFF83D4]` (`0x1FEE`–`0x1FF0`). Then the handler copies 10 bytes from the caller buffer to `FFFF83D7..83E0`, stores `0x10` at `0x200E`, and returns. |
| Status | **PROVEN static:** `0x30` is entered only from state `0x20` or `0x22` in `loc_1F74`; `0x10` is written at `0x200E` after the 10-byte copy. The writer of bit `0x20` of `FFFF83AC` is traced in section 6.11.5 (`loc_1EAA`). Runtime state values are **UNRESOLVED**. |

### 6.11.2 `FFFFB14C`

No code xref and no 32-bit literal in ROM (section 7). `FFFFB14C` lies inside `FFFF8500..FFFFBD00`, the destination window accepted by the `0x34 80` copy `sub_1C5C` (`dest >= FFFF8500`, `dest + len <= FFFFBD00`, `len <= 255`). The only static writer candidate is a `0x34 80` record via `loc_1D64` -> `sub_1C5C`. It does not overlap the digest compare range `FFFFAB4C..FFFFAB5F`. No packet evidence exists, and no link to the security block is shown.

### 6.11.3 Provisioning of RAM entry points `FFFF1000` / `FFFF1800`

| Item | Static result |
|---|---|
| Entry pointers | The RAM entry addresses `FFFF1800`, `FFFF1820`, `FFFF1000`, `FFFF1020`, `FFFF1810` and `FFFF1010` appear as call-target literals only in the pool `0x4D4C..0x4D6C` (section 6.9.1) and at the call sites in `0x4A7C..0x4C94`. `FFFF1000` is also used as a data base pointer in literals at `0x13B08`, `0x211BC`, `0x28E34` and other sites. |
| Data use of `FFFF1810` / `FFFF1820` | `sub_36A26` (GBR=`FFFF180C`) reads `U16[FFFF1810]` at `0x36A42` and writes `U16[FFFF1810]` at `0x36A76`. Another routine reads `U16[FFFF1810]` at `0x36E52` and `U16[FFFF1820]` at `0x36E58`. These addresses are used as RAM data words, not only as call targets. |
| Writes | No ROM code copy to these addresses was found. `FFFF1810` has a data word writer at `0x36A76`, which is not a code copy. `0x34 80` cannot reach them because its window starts at `FFFF8500`. Boot loader, retained RAM and DMA remain outside static proof. |
| Status | **UNRESOLVED**: no static ROM provisioning of the RAM entry points. |

### 6.11.4 Static sweep of the `0x34 80` copy and `0x83` record paths (2026-12-31, pass 8)

Scope: static check of `loc_1D64`, `sub_1C5C`, `loc_22AC`, `sub_1DA8`, the record table `0x4D84..0x4E2C`, the SID lookup `0x4E2C`, `sub_3458`, `sub_36A6`, the HCAN1 mailbox receive paths, and buffers `FFFF801C`/`FFFF8234`. No ECU or bench test was run.

| Item | Static result |
|---|---|
| Record table | Records are 0x18 bytes from `0x4D84`. `U8[SID]` in `0x4E2C` maps only SIDs with `SID & 0xC0 == 0`: `0x10` -> index 0, `0x21` -> 1, `0x27` -> 2, `0x31` -> 3, `0x34` -> 4, `0x35` -> 5, `0x3E` -> 6. Other SIDs return `0xFF` (error). |
| SID `0x27` / `loc_22AC` | SID `0x27` -> record 2 at `0x4DB4` (id byte `0x67`, mask `0xA200`), handler `loc_22AC` at `0x4DC0`. `loc_22AC` calls `sub_1DA8` at `0x22CC` only when `sub_33FE() != 0x40`; when equal it calls `sub_226E` at `0x22C4`. `sub_1DA8` goes to `loc_1F74` when buffer byte 1 is `0x83` and caller `r5 == 0x0B`, i.e. the whole frame is 12 bytes: `27 83` + 10 bytes. `loc_1F74` also needs `U8[FFFF83AC]` bit `0x20` set and `U16[FFFF83D4] == 0`. No other caller of `sub_1DA8` or `loc_22AC` was found. |
| SID `0x34` / `loc_1D64` | SID `0x34` -> record 4 at `0x4DE4` (id byte `0x74`, mask `0xA200`), handler `loc_1D64` at `0x4DF0`. `loc_1D64` calls `sub_1C5C` at `0x1D7C` only when `sub_33FE() == 0x40`; when not equal it calls `sub_16FC` at `0x1D84`. Frame layout from `sub_1C5C`: P1=`0x80`, P2..P4 = destination bytes (`dest = 0xFF000000 | P2<<16 | P3<<8 | P4`), P5 = length, P6.. = payload. `sub_1C5C` requires `U8[FFFF83AD]` bit 3 set (`0x1CA2`–`0x1CAC`), CRC-16 over the whole frame from byte 0 (`sub_15CC`) == `0xF0B8` (`0x1CBA`–`0x1CC4`), `dest >= FFFF8500`, and `dest + length <= FFFFBD00`; it then copies P5 bytes from P6.. to `dest` (`0x1D08`–`0x1D26`). |
| `0x71/A2` note | The record with id byte `0x71` and mask `0xA200` is record 3 at `0x4DCC`, used by SID `0x31`, with handlers `loc_1586` (`0x4DD8`) and `loc_154E` (`0x4DDC`). `loc_22AC` is the record 2 handler (id byte `0x67`, mask `0xA200`), used by SID `0x27`. |
| Dispatch buffer writers | `FFFF801C` is written only by (a) `sub_3458` channel 1 at `0x3504`–`0x3526`, a 7-byte copy from `FFFF8234`, and (b) `sub_2DE2` (`loc_310E`, `loc_30CE`, `loc_2FAA` paths), which copies bytes from an 8-byte record supplied by `sub_42DA`. `sub_3458` is called only by `sub_36A6` at `0x37E8` (channel 1) and `0x381A` (channel 0). `sub_36A6` is called at `0xE76` from the timer interrupt routine around `0xE1C`. |
| HCAN1 MB30 path (`0xDCC8`) | `loc_4304` copies 8 bytes from `HCAN1_MB30` (`0xDCC8`) to the stack. It calls `sub_3DDE` only when `RXPR1` bit `0x4000` is set and `sub_33FE() != 0x40` (`0x4354`–`0x435A`). `sub_3DDE` requires `FFFF8224` bit `0x20` clear, record byte 8 == 8, byte 0 high nibble 0, byte 0 in 1..7; it copies 7 bytes to `FFFF8234`, sets `U16[FFFF822A]` = byte 0 (1..7), and sets `FFFF8224` bits `0x20` and `0x40`. `sub_36A6` then calls `sub_3458(channel=1)`; that path copies 7 bytes `FFFF8234` -> `FFFF801C`, then calls `sub_3DA6` at `0x3536` with length 1..7, which sets `U16[FFFF8228]` and `FFFF8220` bit `0x40`; `sub_36A6` then calls `sub_3458(channel=0)` to dispatch. This path can deliver only 1..7 bytes. |
| HCAN1 MB29 path (`0xDCA8`) | `loc_4304` calls `sub_42DA` at `0x437C` when `RXPR1` bit `0x2000` is set and `U8[FFFF8279] != 1`. `sub_42DA` copies 8 bytes from `HCAN1_MB29` (`0xDCA8`), appends byte 8 = low nibble of the byte at `0xDCA5`, and calls `sub_2DE2`. `sub_2DE2` requires byte 8 == 8. Command byte high nibble: `0x0` = single frame 1..7 bytes (`loc_310E`); `0x1` = first frame, 12-bit length 8..0x200 (`loc_3074`/`loc_30CE`); `0x2` = continuation, appends 7 bytes each (`loc_2F0A`); `0x3` = end/abort (`loc_2E26`). When the cursor reaches the stored length, `loc_314E` calls `sub_3DA6` at `0x315E` with the total length; `sub_3458(channel=0)` then dispatches. This path can assemble frames of 1..0x200 bytes, including a 12-byte `27 83` record and a `34 80` record. |
| Other `FFFF8234` writer | `loc_2C97C` (reached from `sub_2C220` at `0x2C26A` for SID `0xA0`) writes 4-byte values from `sub_2BD74` (bytes at `FFFF8005`) into `FFFF8234 + 4*i`. It sets no `FFFF8224` bit `0x40` and no `FFFF8220` bit `0x40`, so it does not trigger `sub_3458`; MB30 receive also overwrites `FFFF8234..823A` before the channel-1 copy. |
| ROM-synthesized `0x83` record | **None found.** No ROM write places the `27 83` byte pair, or any frame bytes, into `FFFF801C` or `FFFF8234` from ROM constants. All frame bytes in both paths trace to HCAN1 mailbox data (`0xDCA8` or `0xDCC8`). A 12-byte `27 83` record can therefore only arrive from outside the ECU through MB29 reassembly; the MB30 path (max 7 bytes) cannot carry it. |
| Reach `FFFFB14C` | No ROM literal or direct writer to `FFFFB14C` exists (`FF FF B1` has zero occurrences in the ROM). The only writer path is `sub_1C5C`, with destination `FFFFB14C` supplied by the record: P2..P4 = `FF B1 4C`, P5 = 1..255. This record can come from MB29 reassembly (full length) or, for P5=1, from a 7-byte MB30 frame (`34 80 FF B1 4C 01 <byte>`). All copy gates still apply: `U16[FFFF8230]` mask test, `sub_33FE() == 0x40`, `U8[FFFF83AD]` bit 3, CRC-16 == `0xF0B8`, and the destination bounds. No packet or live state has confirmed these gates. |

### 6.11.5 Writer of `U8[FFFF83AC]` bit `0x20` (2026-12-31, pass 9)

Scope: static sweep of direct and pointer writes to `FFFF83AC`, plus the routines that set or clear bit `0x20`. No ECU or bench test was run.

| Item | Static result |
|---|---|
| Setter (PROVEN) | The only instruction that sets bit `0x20` of `U8[FFFF83AC]` is `0x1F5C` inside `loc_1EAA`: `mov r14,r0; or #h'20,r0; mov.b r0,@r13`, with `r13 = FFFF83AC` (`0x1EB8`) and `r14` = the old byte (`0x1EBC`). |
| Entry path | `loc_1EAA` has one entry: `sub_1DA8` at `0x1DCC` when frame byte 1 (`P1`) is `0x82`. `sub_1DA8` is called from `loc_22AC` at `0x22CC` when `sub_33FE() != 0x40`; `loc_22AC` is the SID `0x27` record 2 handler (section 6.11.4). So the setter needs a `27 82` frame from outside (HCAN1 MB29 reassembly; section 6.11.4). No other caller of `loc_1EAA` or `sub_1DA8` was found. |
| Gate at `loc_1EAA` | `loc_1EAA` first requires bit `0x40` of `U8[FFFF83AC]` set (`0x1EBE`–`0x1EC2`); if clear it calls error `0x22` and returns without touching bit `0x20`. When set, it clears `U16[FFFF83AA]` (`0x1EE2`), sets bit `0x80` of `U8[FFFF83AD]` (`0x1EE4`–`0x1EE8`), and builds a big-endian 32-bit value from frame bytes P2..P5 (`@(1..4,r4)`, `0x1EEA`–`0x1F08`). |
| Set condition | At `0x1F0A`–`0x1F18` the handler sets bit `0x20` if either (a) `P2..P5 == U32[FFFF8298]` (`0x1F06`, `0x1F0A`–`0x1F0C`), or (b) `U16[FFFF8294] == 0xFFFF` (`0x1F0E`–`0x1F18`). If neither holds, it does not set bit `0x20`; it clears bit `0x40` of `FFFF83AC` at `0x1F56` (preserving bit `0x20` if already set) and returns through `loc_1F68`. If it sets bit `0x20`, it returns through `sub_3B90` at `0x1F5E`–`0x1F66`. No frame length check was found in `loc_1EAA`. |
| Source of `U32[FFFF8298]` | Only writer found: `loc_1DF8` at `0x1E6E` (SID `0x27`, P1=`0x81` path). `loc_1DF8` calls `sub_12FC(0xF1)`, takes a 16-bit value from bytes at offsets `0x16`/`0x17` of the returned data, calls `sub_2040`, stores the 32-bit result at `FFFF8298`, sets bit `0x40` of `FFFF83AC` at `0x1E5C`, and sets bit `0x20` of `FFFF83AD` at `0x1E62`. `loc_1DF8` proceeds only when bit `0x40` of `FFFF83AC` is clear and (bit `0x80` of `FFFF83AD` is clear or `U16[FFFF83AA] > 1000`) (`0x1E0E`–`0x1E28`). |
| `sub_2040` value | `sub_2040` reads a live 32-bit word from `0xFFFFF430` (`word_2198 = 0xF420` sign-extended, offset `0x10`; `0x2046`–`0x204E`) and returns a 32-bit value formed from two CRC-16 calls to `sub_15CC` over the 4-byte stack buffers `{input16, low16(word)}` and `{low16(word), input16}` (`0x205A`–`0x207E`). Thus `U32[FFFF8298]` is runtime-dependent; no fixed value is proven. |
| Source of `U16[FFFF8294]` | Two writers found. (a) `sub_28EE` at `0x2946` writes it during init; `sub_28EE` is called from `sub_2AA4` at `0x2AC6`, which is called at `0x26BE` and `0x270A`. The value comes from `U16[FFFF6280]`, `U16[FFFF6300]`, `U16[FFFF6380]` with selection at `0x291E`–`0x293E`: if `U16[FFFF6280] == 0xFFFF` the result is `0xFFFF`; otherwise `0xFFFF` in the next source skips it in favour of the previous source. These sources are runtime state, not proven constants. (b) `sub_1AF6` at `0x1B68` writes a 16-bit value built from frame bytes `@(5,r4)`/`@(6,r4)` (P6/P7) after further checks (`0x1B06`–`0x1B68`). `sub_1AF6` is reached only from `sub_16FC` at `0x1916` (SID `0x34` alternate path, P1=`0x88`); `sub_16FC` itself tests bit `0x20` of `FFFF83AC` at `0x171A` and fails with error `0x33` if clear. So this writer cannot set bit `0x20` for the first time. |
| Other writers of `FFFF83AC` | Clear bit `0x20`: `loc_1F74` at `0x1FB8` in state `0x22` (`and #0xDF`; section 6.11.1), and `sub_2A2C` at `0x2A7C` (`and.b #0xDF` with `GBR=FFFF83A8`, offset 4). `sub_2A2C` runs from the timer interrupt at `0xE7A`–`0xE7C`; its reset block runs when `sub_33FE()` is `4` or `0x40` and bit 2 of `FFFF83AD` is clear. That block also clears bit 6 of `FFFF83AC` at `0x2A6C`, sets `U16[FFFF83D4]=0` (`0x2A88`), and sets `U8[FFFF83D6]=0` (`0x2A92`). Other bit writers: bit 1 set at `0x1490` (`sub_139C`), bit 3 set at `0xCE6` and bit 4 set at `0xCFA` (`sub_BEC`), bit 6 set at `0x1E5C` (`loc_1DF8`), bit 1 cleared at `0xA5A`, and bit 6 cleared at `0x1F56` (`loc_1EAA`). No other ROM write to `FFFF83AC` was found in this sweep. |
| Status | **PROVEN static:** the only setter of bit `0x20` is `loc_1EAA` at `0x1F5C`, reached by the SID `0x27` / P1=`0x82` path; its two unlock values are `U32[FFFF8298]` and `U16[FFFF8294]`. **UNRESOLVED:** runtime `U32[FFFF8298]` (live register input to `sub_2040`), runtime `U16[FFFF8294]` (init sources `FFFF6280`/`6300`/`6380`), runtime bit `0x40` of `FFFF83AC`, runtime `sub_33FE()` and mask gates, and whether any real packet sequence drives `27 81` then `27 82`. |

---

## 7. Open points

- `FFFFB14C`: no code xref in the listing (only the `UNDEFINED .res.b` definition) and no `FF FF B1 4C` literal in the ROM; the two `B1 4C` byte pairs in ROM (`0x660DA`, `0x7BC28`) are `bsr` opcodes. Section 6.11.2 places it inside the `0x34 80` destination window `FFFF8500..FFFFBD00`, but gives no packet evidence. No static evidence ties it to the security block.
- `FFFF827D` / `FFFF83D3` gate: the inbound frame (`31 82 00` via record 3 / `loc_1586` / `sub_14DE`) is now traced in section 6.3. Runtime values of `FFFF827D`, `FFFF83D3`, `FFFF8230` and `FFFF8440`–`FFFF8458` are still not verified.
- Boot digest gate: length source on Path A (`sub_275C` → `U32[FFFF8500]=0x264C`) is recorded in section 6.1. Path B writes `FFFF8500..8503` from `FFFF8560..8563` via `sub_20DCE`, does not run `sub_3A0`, and does not write `FFFFAB4C..AB5F` (section 6.4). Section 6.5 adds the `FFFF8562..8563` writers and records the `loc_154E` caller. Section 6.7.2 proves one writer for `FFFF8560` (`sub_B0C1A` `0xB0D72`); `FFFF8561` still has no ROM writer. Still open: `FFFF8561` source, retained RAM state, loader preload, `sub_8D510` index reachability, and runtime gate state.
- `U8[FFFF82E0]` bit 1 clear: section 6.7.1 proves the static clear at `0x2C022` in `loc_2C00E` (`and.b #0xDC` at `FFFF82E0`). Runtime entry into `loc_2C00E`, order with `INT_SCI1_TEI1`, and retained bit 1 across a Path B reset remain open.
- `sub_2C004` (from `sub_25A08` at `0x25A14`/`0x25A48`) and `sub_2C164` (from `0x2B670` and `0x33ECC`) call sites are listed in section 6.5. Runtime values of `U32[FFFF8440]`, `U32[FFFF821C]` and `U8[FFFF82E0]` are not verified.
- `0x4B34` bridge sweep: section 6.8 records no static direct branch, ROM pointer/literal, ROM vector entry, or fixed indirect target. Dynamic paths stay open: 203 unresolved indirect calls, RAM vector slot `U32[FFFF85FC]` (`TRAPA` at `0x157E` with VBR=`FFFF8504`), and external/staged RAM writes (`0x34 80`). No runtime test was done.
- SCI2 serial memory path: section 6.9 proves `FFFFF013` writes `0x06/0x04/0x02/0x03`, an `FFFFF015` read, clocked-synchronous mode, and the `0x5CBFE` call to `0x5F116`. This supports "SCI2 = external SPI-style EEPROM". The physical device and bus behavior remain unverified. The `0x4D44..0x4D7C` region is a literal pointer pool, not an init or zero-fill table; `off_4D54 = FFFF1820` is a RAM call target used by `0x4B34`.
- `h'62,gbr` / SCI3 / SCI4: section 6.10 resolves `mov.b r0,@(h'62,gbr)` in `sub_5FA70` to `U8[FFFF8EB6]` (`GBR=FFFF8E54`) and shows `0x641D0` is the literal pointer `FFFF2150`. `sub_25A08` writes the SCI0, SCI2 and SCI4 blocks and is reachable from `INT_TRAPA62` via `sub_24D98` -> `sub_246EC`. The SCI3 setup at `0x250EC` has no static caller or pointer; `sub_24F42` is a jump stub to `0x28C5A`, not to `0x250EC`.
- `FFFF83D6` state chain: section 6.11.1 proves `sub_54EA` writes state `0x20` (`0x5542`) or `0x22` (`0x556A`) when the state is `0x10`; `loc_1F74` enters `0x30` from `0x20` or `0x22` and writes `0x10` at `0x200E` after a 10-byte copy. Section 6.11.3 finds no static provisioning of the RAM entry points `FFFF1000`/`FFFF1800`. Section 6.11.5 proves the only setter of `FFFF83AC` bit `0x20` is `loc_1EAA` at `0x1F5C` (SID `0x27`, P1=`0x82`), which needs bit `0x40` of `FFFF83AC` set and either `P2..P5 == U32[FFFF8298]` or `U16[FFFF8294] == 0xFFFF`. Runtime values of `FFFF8298` and `FFFF8294`, and the runtime state, remain open.
- `0x34 80` / `0x83` record sweep: section 6.11.4 corrects the record mapping (`loc_22AC` is the SID `0x27` record 2 handler; the `0x71/A2` record is SID `0x31`). No ROM code builds a `27 83` record. HCAN1 MB29 (`0xDCA8`) reassembly can deliver frames up to `0x200` bytes to `FFFF801C`; HCAN1 MB30 (`0xDCC8`) can deliver only 1..7 bytes. `FFFFB14C` is reachable only through the `34 80` copy `sub_1C5C` with record-supplied destination `FF B1 4C`, subject to the checksum and runtime gates. No packet or live state is confirmed.
- `FFFF83AC` bit `0x20`: section 6.11.5 proves the only setter is `loc_1EAA` (`0x1F5C`) on the SID `0x27` P1=`0x82` path; the `27 81` path must first set bit `0x40` and write `U32[FFFF8298]`. The setter also fires when `U16[FFFF8294] == 0xFFFF`. No static constant for `FFFF8298` or `FFFF8294` is proven. The only clears are `loc_1F74` (`0x1FB8`) and `sub_2A2C` (`0x2A7C`).
- No claim is made about whether any of these paths run during normal flashing, normal ECU operation, or a diagnostic session. No runtime test was done.
## 6.12 Handler-body closure, flash-control lines, and DMA/SCI2 writer for B3 and B1/B5 (2026-12-31, pass 10)

Scope: static check of `EL19A-/out/wo90063/el19a.lst` and `EL19A-/VERSA f501.bin` (SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`). No ECU, bench or bus test was run. This section is append-only; it adds evidence for B3 and B1/B5 and resolves the S-items where static proof exists.

### 6.12.1 B3 handler-body closure (Z04 and HCAN1)

Method: direct call/branch graph parsed from the listing from each handler entry to all reachable `sub_`/`loc_` labels inside the ROM. Dynamic `jsr @rN` sites in a closure are listed as a residual caveat. Address scan over each closure covers the RAM entry points `FFFF1000/1010/1020/1800/1810/1820`, the flash primitive `0x4B34`/`FFFF08B8`, and the flash-control register page `FFFFE800..FFFFE8FF`.

| Domain | SID | Handler | Direct callees | Reachable closure | Flash RAM entry or `FFFFE800` write |
|---|---|---|---|---|---|
| Z04 | `0x81` | `sub_2FE6C` | `sub_2B734` | `sub_2FE6C`, `sub_2B734` | None |
| Z04 | `0x82` | `sub_30688` | `sub_2B734`, `sub_30830` | `sub_30688`, `sub_2B734`, `sub_30830` | None |
| Z04 | `0x31` | `sub_306D0` | `sub_2B734`, `sub_30830` | `sub_306D0`, `sub_2B734`, `sub_30830` | None |
| Z04 | `0x32` | `sub_30540` | `sub_2B734`, `sub_2B792`, `sub_30830` | 14 functions (includes `sub_2B792` path `sub_2B88A`/`sub_2B8EC`/`sub_2B9A4`/`sub_2C0EA`/`sub_2C1E8`/`sub_2C204`, `sub_33D30`, `sub_33E3C`, `sub_33EDA`) | None |
| Z04 | `0x33` | `sub_2FB8C` | `sub_2B734`, `sub_30830` | `sub_2FB8C`, `sub_2B734`, `sub_30830` | None |
| Z04 | `0x34` (`33 83` gate) | `sub_30B2C` | `sub_2B734`, `sub_2B792`, `sub_30830`, `sub_31070` | `sub_31070` and its callees; address scan finds `FFFF1000` only as a data base pointer (`sub_42838`, `sub_4B94E`, `sub_4C43C`, `sub_4C752`, `sub_4CB18`, `sub_4DAB0`, `sub_4E24C`, `sub_4F6DE`, `sub_541A0`, `sub_C1F78`), never `FFFF1010/1020/1810/1820` | No `FFFFE800` write; the only indirect call `jsr @r4` at `0x31196` is statically unreachable (6.12.2) |
| Z04 | `0x36` | `sub_30D04` | `sub_2B734`, `sub_30830`, `sub_313D4`; `sub_313D4` calls `sub_3146C`/`sub_3148E`/`sub_31498` | 7 functions | No entry-point/`FFFFE800` write; decoded 32-byte blocks are written to `FFFF8478 + index*0x20` (6.12.3) |
| Z04 | `0x37` | `sub_30DAC` | `sub_2B734`, `sub_2B792`, `sub_30830` | Same helper closure as `0x32`; sets `U32[FFFF8440]=4` at `0x30DE8` | None |
| Z04 | `0xA3` | `sub_2F324` | `sub_21BE4`, `sub_2B734` | `sub_2F324`, `sub_21BE4`, `sub_2B734` | None |
| Z04 | `0x85` | (no handler) | — | Not in the `sub_2C2C0` table (`0x2C4A0`..); default NRC `0x11` | None |
| Z04 | `0x10` | (no handler) | — | No top-level `0x10` case in `sub_2C2C0`; default NRC `0x11` | None |
| HCAN1 | `0x31` | `sub_B7E24` (`0xB7E24`, unlabeled entry) | `sub_B49BE`, `sub_B512A`, `sub_B80CE`, `sub_B8188`, `sub_B8220` | `sub_B7E24`, `sub_B80CE`, `sub_B8188`, `sub_B8220`, `sub_B49BE`, `sub_B512A`, `sub_B5104`, `sub_B52CE` | None; dynamic `jsr @r6` at `0xB5280` in `sub_B512A` (6.12.1 note) |
| HCAN1 | `0x32` | `sub_B7B88` (`0xB7B88`, unlabeled entry) | `sub_B49BE`, `sub_B512A`, `sub_B7DE0` | `sub_B7B88`, `sub_B7DE0`, `sub_B49BE`, `sub_B512A`, `sub_B5104`, `sub_B52CE`, `sub_B8188`, `sub_B8220` | None; same `0xB5280` dynamic call |
| HCAN1 | `0x33/34/36/37/81/82/85/A3` | (no handler) | — | SID lookup table `0x165F0`/`0x16630` returns `0xFF` for these SIDs, NRC `0x11` (mainport `EL19A_Z04_Z21_BLOCKER_SCAN_REPORT_2026-12-30.md` 2.1) | None |

Note on the one dynamic call in the HCAN1 `0x31`/`0x32` closure: `sub_B512A` executes `jsr @r6` at `0xB5280`; `r6` is loaded at `0xB5270`/`0xB5276` from a table entry at `r12` (a RAM descriptor/queue area; `r12` is advanced by `0x20` at `0xB524A`). The target is runtime data, not a ROM constant. No ROM literal links that table entry to a flash entry point or to `FFFFE800`, but the target value is **UNRESOLVED**. The 203 dynamic indirect sites of section 6.8.2 remain open.

Status: **PROVEN static** for the direct-call closures in the table above: no handler path reaches `0xFFFFE800` write instructions, `0x4B34`, `FFFF08B8`, or the RAM entry points `FFFF1010`/`FFFF1020`/`FFFF1810`/`FFFF1820`. **UNRESOLVED**: dynamic call at `0xB5280` (HCAN1 `0x31`/`0x32`), the 203 dynamic sites of 6.8.2, and runtime state gates. [handoff to mainport lane]

### 6.12.2 Contradiction to section 6.5: `sub_31070` gate polarity and the dead `jsr @r4` at `0x31196`

Exact instructions:

- `sub_30B2C` main path `loc_30B58`: `0x30BEC mov.l @(h'33C,gbr),r0` (GBR=`FFFF8104`, target `FFFF8440`); `0x30BEE cmp/ge r13,r0` with `r13=3`; `0x30BF0 bt loc_30BFE`. If `U32[FFFF8440] >= 3` the code returns; if it is below 3, `0x30BF6` stores `3` and `0x30BFA bsr sub_31070` runs with `U32[FFFF8440] == 3`.
- `sub_30B2C` alternate path `loc_30C08`: `0x30CC6 mov.l @(h'33C,gbr),r0`; `0x30CC8 mov #3,r3`; `0x30CCA cmp/ge r3,r0`; `0x30CCC bt loc_30CE0`; `0x30CCE bsr sub_31070`. The `bt` skips the call when `r0 >= 3`; the call runs only when `U32[FFFF8440] < 3`.
- `sub_31070`: `0x31080`–`0x31082` loads `GBR = FFFF82E0` (the caller's `GBR=FFFF8104` is not used); `0x31134 mov.l @(h'160,gbr),r0` reads `FFFF8440`; `0x31136 cmp/eq #5,r0`; `0x31138 bf loc_311B4`. The body from `0x3113A` to `0x31198` (including the `tst #2,@(0,gbr)` bit-1 test on `FFFF82E0`, the `0x311B0`/`0x311B2` marker words `0x124D`/`0xCA1B`, and `0x31196 jsr @r4` with `r4 = U32[0x13B00] = FFFF8478`) runs only when `U32[FFFF8440] == 5`.

The only two call sites of `sub_31070` are `0x30BFA` (state set to 3 just before) and `0x30CCE` (state < 3). It cannot be entered with state 5 from either site. Therefore the whole body after `0x31138` is **statically unreachable in stock ROM**.

Impact: this contradicted the section 6.5 sentence "calls `sub_31070` at `0x30CCE` only when `U32[FFFF8440] > 3`"; the correct condition is `< 3`. The section 6.5 table entry is corrected to `< 3` in this pass. The section 6.5 description of `0x31134` (requires state 5, then `FFFF82E0` bit 1 via mask `0x02`) is correct. Consequences: the marker-word write and the computed call to `FFFF8478` at `0x31196` are dead in stock ROM; the `0x34` route cannot execute RAM at `FFFF8478` through this site. Recorded as a contradiction to the map and flagged for the mainport lane. [handoff to mainport lane]

### 6.12.3 Flash-control register page `FFFFE800` and `0x36` block destination

| Item | Static result |
|---|---|
| Base | `mov #unk_FFFFFFE8,rX` followed by `shll8 rX` produces `0xFFFFE800`. All such sequences in the listing are at `0x1224`, `0x124C`, `0x4B44`, `0x4C68`, `0x4CA4`, `0x2C8D2`, `0x2C8F2`. |
| Writes | Only the flash primitive region `0x4B34..0x4C94` (first routine, base set at `0x4B44`; byte stores at `0x4B56`..`0x4C8C` offsets 0..6 of `0xFFFFE800`) and the second routine `0x4C96..0x4D2A` (base set at `0x4CA4`; byte store `0x4CAC` at `0xFFFFE804`). No other instruction writes the `FFFFE800` page. |
| Reads | `sub_1082` reads byte `0xFFFFE800` and tests bit `0x80` at `0x122A`–`0x122E` and `0x1252`–`0x1256`; `sub_2C74E` reads the same byte and tests bit `0x80` at `0x2C8D6`–`0x2C8D8` and `0x2C8F6`–`0x2C8F8`. These are status reads only. |
| `0x36` decoded block destination | `sub_30D04` at `0x30D3C`–`0x30D64`: `r4=0x13B00`; `r7=U32[0x13B00]=FFFF8478` (ROM dump `0x13B00 = 0xFFFF8478`); block index from frame bytes `FFFF8005`/`FFFF8006`; `r4 = index*0x20 + r7` passed to `sub_313D4`, which writes 32 decoded bytes per block. Destination is `FFFF8478 + index*0x20`. |
| Link to `0x31196` | The dead `jsr @r4` at `0x31196` also uses `r4 = U32[0x13B00] = FFFF8478`. With 6.12.2 the call is unreachable, so stock ROM does not execute the `0x36`-written blocks. |
| Status | **PROVEN static** for the `FFFFE800` write census and the `0x36` destination. **UNRESOLVED/BENCH-GATED**: runtime gates into `0x36` (state 3) and the serial/flash device behavior. [handoff to mainport lane] |

### 6.12.4 B5: DMAC channel 1 / SCI2 transfer writes `FFFFA324..FFFFB613`, covering `FFFFAB4C..AB5F` and `FFFFB14C`

| Item | Static result |
|---|---|
| DMA programming routine | `sub_5E90E` (`0x5E90E`): `0x5E926` loads `r12 = DMAC_DMAOR_W = FFFFECB0`; `0x5E93A` writes `1` to DMAOR; `0x5E93C` writes `SAR1 = r2 = SCI_SMR2_B+5 = FFFF F015` (SCI2 RDR, `r13=FFFFF010` from `word_5EA74`); `0x5E93E` writes `DAR1 = r4`; `0x5E940` writes `DMATCR1 = r5`; `0x5E944` loads `r1=0x60100`; `0x5E94E` writes `CHCR1 = 0x60100`. |
| Caller `sub_2391A` | `0x239E4`: `r7 = 0x13B18`; `0x239EC mov.l @r7,r4` → `r4 = U32[0x13B18] = FFFF A324`; `0x239EE mov.l @(4,r7),r5` → `r5 = U32[0x13B1C] = FFFF B614`; delay slot `0x239F4 sub r4,r5` → `r5 = 0x12F0`; `0x239F2 jsr @r2` (`sub_5E90E`). Destination range is `FFFF A324..FFFF B613`, length `0x12F0`. `FFFFAB4C..AB5F` is offset `0x828..0x83B`; `FFFFB14C` is offset `0xE28`. Both lie inside the destination range. |
| Callers of `sub_2391A` | (a) `sub_238A4` `bsr sub_2391A` at `0x238CC`; `sub_238A4` is called only from `sub_24C70` at `0x24C84`; `sub_24C70` is called only from `INT_TRAPA62` at `0x25062`. This is the Path B boot init chain. (b) `sub_BE352` `jsr @r2` at `0xBF044`, gated by bit `0x40` of the byte at `r12+0x21` (`0xBF03C`–`0xBF040`). |
| Other `sub_5E90E` callers | `sub_23B50` at `0x23D58`: destination `r4 = r15+0x20` (stack), length `0x32`; `sub_240D4` at `0x2413E`: `r4 = U32[0x13B10] = FFFF A074`, `r5 = U32[0x13B14]-r4 = 0x2AF`, destination `FFFF A074..FFFF A322`. Neither reaches `FFFFAB4C` or `FFFFB14C`. |
| Path A | No call to `sub_238A4`/`sub_2391A` was found outside `0x24C84` and `0xBF044`; Path A (`Poweron_Reset`) does not run this DMA chain statically. |
| Status | **PROVEN static**: a DMAC channel 1 transfer exists in code and writes a range that covers `FFFFAB4C..AB5F` and `FFFFB14C`, with the destination and length fixed by ROM constants. **UNRESOLVED**: runtime execution of `sub_2391A`/`sub_5E90E`, whether the external SCI2 device returns data (the content comes from `FFFF F015` read with DMA), and the value written. Also contradicts the earlier mainport `EL19A_DMAC_AND_COMMAND34_BOUNDARY_V18.md` statement that only register-map declarations reference DMAC; the code references at `0x24DB2`, `0x24FD8`, `0x25898`, `0x5E926`, `0x7BFC2`, `0x80E78`, `0xBE588` exist (`0x24DB2` clears CHCR bits, `0x24FD8`/`0x25898` touch DMAOR, `0x7BFC2`/`0x80E78`/`0xBE588` test CHCR busy bits). [handoff to mainport lane] |

### 6.12.5 B1/B5 bounded writer audit (non-DMA)

| Item | Static result |
|---|---|
| Entry-point literal census | `FFFF1010`, `FFFF1020`, `FFFF1810`, `FFFF1820`, `FFFF1800` appear in CODE only inside `0x4B34..0x4D2A` (loads from pool `0x4D4C..0x4D6C` at `0x4B48`, `0x4BAE`, `0x4BC8`, `0x4C26`, `0x4C6E`, `0x4CB8`, `0x4CD0`, `0x4CF0`). No other CODE literal loads these addresses. `FFFF1810`/`FFFF1820` also appear as GBR-relative data words (`0x36A42`, `0x36A76`, `0x36E52`, `0x36E58`, `0x37026`); `FFFF1000` is used as a data base pointer in many functions (for example `0x20F0E`, `0x28C44`, `0x3DBBE`, `0x3DCC6`, `0x3DF7A`, `0x3E89A`, `0x3F332`, `0x40574`). None of these is a proven code copy. |
| `sub_8D510` | Single direct call site in the listing: `0x8C100` (`jsr @r3`) inside `sub_8B98C`. The four indexed word stores `0x8F46A`, `0x8F5A0`, `0x8FBC2`, `0x8FD5E` use base registers built from `FFFF96xx`/`FFFFABxx` values (`word_8F5A4=0xFFFF9690`, `word_8F5CA=0xFFFF968C`, plus `0xFFFFAB38`/`0xFFFFAB58` bases recorded in WO65115); the index used is `(r11 << 1)` at `0x8F474`, `0x8F56A`, `0x8FBBE`, `0x8FD54`. No target of these stores is `FFFF1000/1010/1020/1800/1810/1820`; `FFFFABxx` could touch `FFFFAB4C`, not `FFFFB14C`; the index origin remains unresolved. `sub_8D510` is not in any 6.12.1 handler closure. |
| Inherited-GBR helpers, non-constant-index stores | The 753 unresolved helper functions from 6.7.3 remain unresolved. No new site was found that resolves to an entry point or to `FFFF83AC` bit `0x20`/bit `0x10`. |
| Boot loader, retained RAM | Boot-loader code is not in the pinned flash listing; retained RAM state is not observable statically. Both remain **BENCH-GATED** (BT-00/BT-10/BT-11). |
| `FFFF83AC` bit `0x10` setter (`sub_139C` S1) | `sub_139C` has one caller: `loc_1586` at `0x159E` (SID `0x31` record 3 path, `sub_3458`). Its main path requires `U8[FFFF83AC]` bit `0x20` set at `0x13EC`–`0x13F0`; no static setter of that bit exists (mainport 2.1), so the main path and the `0x1490` bit-1 set are statically unreachable in stock ROM. The main path also needs `U8[FFFF83AC]` bit 2 set (`0x147E`–`0x1480`) and `U8[FFFF826E+0xC]==2` (`0x1486`–`0x148A`); both are behind the same dead gate. **UNRESOLVED/BENCH-GATED** only for runtime state. |
| Status | **PROVEN static** for the literal census, `sub_8D510` call site and store bases, and the dead `sub_139C` gate. **UNRESOLVED**: `sub_8D510` index range, 753 inherited-GBR helpers, boot loader, retained RAM, runtime values. [handoff to mainport lane] |

### 6.12.6 Backlog S-item status after pass 10

| ID | Status | Evidence |
|---|---|---|
| S1 | **Narrowed / closed for stock ROM** | `sub_139C` caller is `loc_1586@0x159E` on the SID `0x31` record 3 path; its bit-1 set is behind the `FFFF83AC` bit `0x20` gate, which has no static setter (mainport 2.1). Runtime trigger conditions remain bench-gated. |
| S2 | **UNRESOLVED** | No new PC-level evidence for the runtime ordering of `U32[FFFF8440]`/`U32[FFFF821C]` or the byte overlap at `0x34AE`/`0x3F24`; the writer list in sections 2.1, 6.6.3 and 6.6.4 stands. |
| S3 | **Narrowed, semantics UNRESOLVED** | Direct symbol-referenced `U16[FFFF3DCE]` accesses are eight word stores: `0xB4B94` (`0`), `0xB5368` (`0`), `0xB53C0` (`0`), `0xB54F4`/`0xB54FC`/`0xB5504`/`0xB550C` (`0x1313`, from `word_B556E` at `0xB54EC`/`0xB54F6`) and `0xB5510` (`1`). No separate read instruction with the `word_FFFF3DCE` symbol was found. The `0x1313` value is only written by `sub_B54B8` branches; no check after `sub_B54B8` was found in this scan. Whether it is a counter, session marker or status remains unproven. |
| S5 | **Partial (unchanged)** | `FFFF8560` has the proven writer `sub_B0C1A@0xB0D72`; `FFFF8561` has no ROM writer found. |
| S6 | **Closed (section 6.7.1)** | `U8[FFFF82E0]` bit 1 clear at `0x2C022` (`and.b #0xDC`, GBR=`FFFF82D4`, `r0=0xC`). |
| S9 | **Closed, confirmed** | `sub_2C2C0` has no top-level `0x85` case and no `0x10` case; the table `0x2C4A0..` and restricted dispatch return NRC `0x11` by default. |

Bench requests: none new. Existing bench cards BT-00, BT-02, BT-04, BT-08, BT-09, BT-10, BT-11 remain the observation points; add observation of `FFFFAB4C..AB5F`, `FFFFB14C`, and the `FFFFA324..FFFFB613` window for the DMA/SCI2 chain (`sub_24C70` -> `sub_238A4` -> `sub_2391A` -> `sub_5E90E`). No live or ECU transaction was performed. RECORD_ONLY.

## 6.13 Re-verification of pass-10 backlog items (2026-12-31, pass 11)

Scope: static check of `EL19A-/out/wo90063/el19a.lst` and `EL19A-/VERSA f501.bin` (SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`). Method: address greps of the listing for the cited PCs. No ECU, bench or bus test was run. This section is append-only.

### 6.13.1 sub_8D510 index origin

Facts verified in the listing:

| Item | Static result |
|---|---|
| Single direct call site | `jsr @r3` at `0x8C100`, inside `sub_8B98C`; target `sub_8D510`. |
| Word accesses in `sub_8D510` | `0x8F46A` `mov.w r4, @(r0,r14)`; `0x8F5A0` `mov.w r4, @(r0,r14)`; `0x8FBC2` `mov.w r12, @(r0,r14)`; `0x8FD5E` `mov.w r12, @(r0,r14)`. |
| Index register | `r14` in all four accesses; no constant index is used. |
| Loop index construction | `shll` on loop counter registers at `0x8F474` (`shll r5`), `0x8F56A` (`shll r5`), `0x8FBBE` (`shll r2`), `0x8FD54` (`shll r7`). |
| Base registers | Bases come from ROM table words: `FFFF9690` (`word_8F5A4`), `FFFF968C` (`word_8F5CA`, `word_8FD2E`), plus `FFFFAB38` and `FFFFAB58` base values (WO65115). |

Conclusion: the index origin (what sets `r14` in each loop iteration) is not statically resolved. The four word accesses are bounded to the base windows above for runtime indices. Whether they hit `FFFFAB4C..AB5F` or `FFFFB14C` is not excluded and not proven.

### 6.13.2 S2 writer/reader table for `U32[FFFF8440]` and `U32[FFFF821C]`

Writers of `U32[FFFF8440]`:

| PC | Value | Function / branch |
|---|---|---|
| `0x2C070` | 0 | `loc_2C00E` reset path |
| `0x2FD84` | 1 | `sub_2FC6C` subfunc 1 |
| `0x2FE12` | 0 | `sub_2FC6C` subfunc 2 fail path |
| `0x2FE44` | 2 | `sub_2FC6C` subfunc 2 success path |
| `0x30BF6` | 3 | `sub_30B2C` main path (old value below 3) |
| `0x30DE8` | 4 | `sub_30DAC` (SID 0x37) |
| `0x30ED2` | 5 | `sub_30E6C` (SID 0xBF subfunc 1) |
| `0x2B65A`, `0x2B68A` | r4 value | `sub_2B4A4` state stores (`word_2B6AC`) |
| `0x2B6C0` | r4 value | `sub_2B4A4` state stores (`word_2B7B8`) |
| `0x2C2C4` | r0 value | reset path (`word_2C3C8`) |
| `0x30DB0` | r0 value | delay slot of `0x30DE8` (`word_30E5A`) |

Readers of `U32[FFFF8440]`:

| PC | Use |
|---|---|
| `0x2C33C` | `sub_2C2C0` dispatch: state < 2 vs >= 2 |
| `0x2C480` | restricted dispatch: state == 4 |
| `0x2C50C` | SID 0x36/0x37 only in state 3 |
| `0x2FD98` | 0x27/0x02 gates |
| `0x30B64`, `0x30BEC`, `0x30CC6` | `sub_30B2C` gates |
| `0x2B6C2` | message state 8: state 7 when value 3 or 4 |
| `0x31134` | `sub_31070`: state == 5 check |

Writers of `U32[FFFF821C]`:

| PC | Value | Note |
|---|---|---|
| `0x2B504` | 3 | state-2 path |
| `0x2B556` | 0 | failure/abort |
| `0x2B676` | 2/3/8 | after `sub_2C164` route |
| `0x2B6B8` | 5/6/8 | `loc_2B6B6` |
| `0x2B6D8` | 0/7 | `loc_2B6D6` |
| `0x2B70E` | 0/4 | after state-5 call |
| `0x2B71A` | 4 | delay slot of state-6 call |
| `0x3466` | r0 value | full word store (`word_354C`) |
| `0x3614` | r0 value | full word store (`word_36A4`) |
| `0x3ECA`, `0x3F48` | r0 value | full word store (`word_3FD0`) |

Byte stores overlapping the `U32[FFFF821C]` word:

| PC | Target | Function |
|---|---|---|
| `0x34AE` | `FFFF821D` (byte 1) | `sub_3458` (record index path) |
| `0x3F24` | `FFFF821C` (byte 0) | `loc_3EC6` (record 0 slot) |

The byte stores touch byte 1 and byte 0 of the same word as the full-word stores. The static listing shows no control-flow order between the byte stores and the full-word stores, so runtime ordering remains unresolved.

Readers of `U32[FFFF821C]`: `0x348C` (index selection in `sub_3458`), `0x3574` (read of `FFFF821D` as index), `0x3ED4`–`0x3F24` (`loc_3EC6` gate).

### 6.13.3 753 inherited-GBR helpers

- The list of 753 helper names is not preserved in the worktree; this pass does not re-derive the list.
- Address scan re-check: no new constant store/load targeting the watch list was found beyond the sites recorded in sections 2, 6.2 and 6.7:
  - `FFFF8440..8443`: the writer list in 6.13.2 only.
  - `FFFF821C..821F`: the writer list in 6.13.2 and the byte stores at `0x34AE`/`0x3F24` only.
  - CODE literal loads of `FFFF1010/1020/1810/1820/1800`: only inside `0x4B34..0x4D2A` (pool sites `0x4B48`, `0x4BAE`, `0x4BC8`, `0x4C26`, `0x4C6E`, `0x4CB8`, `0x4CD0`, `0x4CF0`).
  - `FFFFE800` page writes: only in `0x4B34..0x4C94` and `0x4C96..0x4D2A`.
- `sub_8D510` index origin remains unresolved (6.13.1).
- Result: the 753 classification and the closed/shortlist split remain as recorded in section 6.7.3; no helper was shown to reach the watch list.

Status: **PROVEN static** for the writer/reader tables in 6.13.2 and the no-new-site scan in 6.13.3. **UNRESOLVED**: runtime ordering of the byte stores vs the full-word stores, the `sub_8D510` index range, and the re-derivation of the 753 helper list.
