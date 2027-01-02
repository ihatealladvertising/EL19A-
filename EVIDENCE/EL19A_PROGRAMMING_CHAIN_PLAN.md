# EL19A Active Programming / Flash-Protection Chain Plan

Scope: `VERSA f501.bin` (SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)
and `EL19A-/out/wo90063/el19a.lst`. Offline static analysis only. No ECU, CAN or bench test was done.

Tool for all offline checks: `wo90361_62_worktree/tools/el19a_security_bypass.py`
(commands: `selftest`, `chain-test`, `key`, `chain`, `scode`, `stub-decode`, `stage-kernel`, `patch`, `gates`).

## 1. Verdict

- The f501 flash hardware primitive at `0x4B34` is real. It drives the FLMCR/EBR-like block
  `FFFFE800..07`, sets `FFFF1800=0xFF`, switches `VBR=0`, and calls RAM addresses
  `FFFF1820` (`0x4BB0`) and `FFFF1810` (`0x4C74`) directly with `jsr @r6`.
- Its invocation chain and the RAM micro-ROM provisioning are NOT resolved:
  no static caller of `0x4B34` exists in the ROM (0 hits for big-endian long `00 00 4B 34`);
  `FFFF1800..FFFF1848` is dual-use data RAM with no ROM writer for the entry words.
- Section 6.6 (2026-12-30, pass 2) proves the exact value set and gate for every writer of
  `U32[FFFF8440]` (only `1`, `3`, `4`, `5`) and shows that every full-long store to
  `U32[FFFF821C]` is in `sub_2B4A4`. Byte stores at `0x34AE` (`FFFF821D`) and `0x3F24`
  (`FFFF821C`) overlap the longword state field; conflict handling is not shown. No byte or
  word store to `FFFF8440..8443` was found; nearby byte writes touch only the flag bytes
  `FFFF8444`/`FFFF8445`.
- Section 6.7 (2026-12-30, pass 3) proves the static clear of `U8[FFFF82E0]` bit 1 at
  `0x2C022` in `loc_2C00E` (`GBR=FFFF82D4`, `r0=0xC`, `and.b #0xDC`) and one ROM writer for
  `FFFF8560` (`sub_B0C1A` `0xB0D72`, value `(byte>>2)&7`). It finds no ROM writer for
  `FFFF8561`; that byte and the full word stay UNRESOLVED. Runtime entry into `loc_2C00E` and
  `sub_B0C1A` is not verified. 753 inherited-GBR helpers have no resolved entry GBR; none is
  shown to reach `FFFF82E0` or `FFFF8560..8561`, but none is excluded.
- Section 6.8 (2026-12-30, pass 4) widens the `0x4B34` sweep: no direct branch or fallthrough,
  no ROM pointer or literal address, no ROM vector-table entry, and no fixed indirect target
  among 4,417 resolved sites. No static ROM bridge into `0x4B34` exists. Still UNRESOLVED:
  203 dynamic indirect call sites, runtime RAM vector slot `U32[FFFF85FC]` via `TRAPA #0x3E`
  at `0x157E` (`VBR=FFFF8504`), external `34 80` RAM writes, retained RAM, boot loader, DMA,
  and staged code.
- Requested UDS-style stages `10 85`, `31 81` erase, `31 82` and `34 83` are NOT proven handlers
  of the serial security dispatcher. Keep them UNESTABLISHED.
- Offline 0x27 key computation is established and executable. The oracle is
  `sub_2FC6C -> sub_31382`: `key = NcsCoDec.encode(seed, 0xC6E19CF0)`, seed from
  `U32[FFFFB2E0+0x30]`. Two failures increment `U32[FFFF844C]` and give NRC `0x36`;
  transport state 7 calls `sub_31354` (SR mask + infinite branch = hard halt).

Go/No-Go for live programming: **NO-GO**. The chain cannot be run on an ECU until a live
session entry, an erase path and RAM-kernel provisioning are demonstrated on hardware.

## 2. Stage Table

| Stage | Requested frame | Static status | Evidence / handler | Gate to next |
|---|---|---|---|---|
| S0 Session entry | `10 85` | **UNESTABLISHED** | `sub_2FE6C` (SID 0x10) compares only `0x10`, `0x11`, `0xFE`; no `0x85` branch. Serial SID map `0x4E2C[0x10]=0` routes to record `0x4D84` (hdr `50`), handler slot `0x3EC6`. | No static path to a programming session. Test on bench only with logging. |
| S1 Security access | `27 01`, `27 02 <key>` | **ESTABLISHED OFFLINE** | `sub_2FC6C` builds seed, `sub_31382` compares key at `FFFF8005..08`; success sets `U32[FFFF8440]=1` at `0x2FD84` (after its gate chain, `0x2FD06`); 2 fails -> NRC 0x36; state 7 -> `sub_2B4A4` `0x2B726` -> `sub_31354` halt. Section 6.6.3: the SID `0x27` branch from `sub_2C2C0` reaches this store only when SID is not `0x34`, `U8[FFFF8444]` bits 7/6 are clear, and `U32[FFFF8440]` is not 3. | Send correct key; avoid a second bad key. |
| S2 Erase | `31 81` | **UNESTABLISHED** | `sub_306D0` (SID 0x31) reads the subfunction byte at `FFFF8005`. Subfunction 0 replies `71 00`; subfunctions `1..8` look up a 16-bit word from ROM table `0x14612 + 2*n` and stop when the word is the `0xFFFF` sentinel (`0x30782`–`0x30788`). Stock `VERSA f501.bin` at `0x14610`: `0000 E417 0001 0002 0004 0008 0010 0020 0040 0080 FFFF...` — the table is not all `0xFF`; only the unused slots hold `0xFFFF`. No flash-register writes. CAN path `0x4A86..0x4B30` (HCAN1 MB29) matches `03 31 81 01` and returns fixed `03 71 81 01 00 00 00 00` via MB28. No erase routine exists in ROM. | Do not expect erase from `31 81`. Only `0x4B34` touches flash control registers, and it has no caller. |
| S3 RAM write transfer | `34 80 d2 d1 d0 len data` | **ESTABLISHED STATIC** (runtime gate unproven) | Serial map `0x4E2C[0x34]=4` -> record `0x4DE4` -> handler `0x1D64` -> `sub_1C5C`. Dest = `FF000000\|d2d1d0`, requires `dest>=FFFF8500`, `dest+len<=FFFFBD00`, `len<=255`; frame CRC16 residue `0xF0B8`. Runtime gate `sub_33FE() == 0x40` (`U16[FFFF8230]>>7`). | Runtime `FFFF8230` value not verified. Frame builder tested offline. |
| S4 0x34 state 2 | `34 80` | **ESTABLISHED STATIC** | `sub_30B2C`: if state 2, sets `FFFF8444` bit `0x80`, replies `74 80`, reads `U32[FFFF8440]` at `0x30BEC` and stores `3` at `0x30BF6` only when the old value is below 3 (`0x30BEE`–`0x30BF0`), then calls `sub_31070` (`0x30BFA`). | `sub_31070` clears windows for 0x34 non-0x83 and skips kernel call unless `U8[FFFF82E0]` bit1 is set. |
| S5 Block transfer | `36 <idx_hi><idx_lo> <32 B encoded>` | **STATIC HANDLER + BOUNDS DEFECT** | Actual decoder route is `sub_2C2C0` -> state-3/`FFFF8444.bit7&bit6` gate -> `sub_30D04` (`0x2C518`–`0x2C51A`). `sub_30D04` uses `U16[FFFF844E]` as the sequential cursor (reset `0x2C080` / `0x30BFC`, update `0x30D60`) and decodes 32 B via `sub_313D4` to `FFFF8478 + idx*32`. The separate state-5 `sub_2C220` 0x36 branch goes to `loc_2CC1C`, not this decoder. Its upper-bound calculation uses `FFFF8478<<2` rather than the unscaled destination base; index 396 passes while writing four bytes beyond `FFFFB614`, and following sequential indices pass further out of range. | 0x36 is absent from serial SID map; do not treat as normal serial-map handler. Frames/runtime route unverified. Full correction: `EL19A_FFFF8478_BLOCK_LOADER_AND_CALL_REACHABILITY_AUDIT_V2_2027-01-02.md`. |
| S6 Checksum arm | `37 <expected word>` | **ESTABLISHED STATIC** | `sub_30DAC` sets `U32[FFFF8440]=4` at `0x30DE8` (from `sub_2C2C0` `0x2C52A`, when `U32[FFFF8440]==4` and SID `0x37`) and stores expected word at `FFFF8454`. The store runs only when `U8[FFFF8444]` bit 1 and `U8[FFFF8445]` bit 1 are both set (`0x30DB6`–`0x30DE8`, section 6.6.3). `sub_312BC` sums 16-byte blocks over `*(0x13B00)` and sets `FFFF8445` bits. | Runtime block count/sum not verified. |
| S7 Arm kernel call | `BF 01` | **ESTABLISHED STATIC** | `sub_30E6C` sets `U32[FFFF8440]=5` at `0x30ED2` (from `sub_2C2C0` `0x2C48E`, when `U32[FFFF8440]==4` and SID `0xBF`), replies `FF 01`; subfunction 0 replies `FF 00`. The store runs only when `U8[FFFF8004]==1` (`0x30E76`–`0x30EA6` to `0x30ED2`, section 6.6.3). | State 5 dispatch `sub_2C220` (from `sub_2B4A4` `0x2B6F8`, after `U32[FFFF821C]=5` at `0x2B688`/`0x2B6B8`): `34 -> sub_2C574`, `36 -> loc_2CC1C`, `3E -> loc_2C978`, `80 xx` handlers. After the call `sub_2B4A4` writes `U32[FFFF821C]=4` at `0x2B70E` when `U8[FFFF8003]` is not `0xA1`, else `0` (`0x2B70A`). |
| S8 Signature/verify | `31 82` | **UNESTABLISHED** | No `31 82` handler in `sub_306D0`; the `sub_312BC` checksum compare is internal, not a 0x31 service. | Keep UNESTABLISHED. |
| S9 Finalize/invoke | `34 83` | **PARTIAL** | `sub_31070` builds context at `FFFF8000..800B` (flag word, `0x0020`, SCode words `124D CA1B`, pointer `FFFFF75E`) and calls `U32[0x13B00]=FFFF8478` (`jsr @r4`, `0x31196`) only when `U32[FFFF8440]==5` (`0x31134`) and `U8[FFFF82E0]` bit1 is set (`0x3113A`–`0x3113E`). Clear loop over `FFFF8478..FFFFB614`/`FFFF1000..FFFF3B86` is skipped for subfunction `0x83`. `34 83` reaches `sub_31070` through the message-state-6 dispatcher: `U32[FFFF821C]==6` → `sub_2C2C0` → SID `0x34`/byte `0x83` at `FFFF8003`/`FFFF8004` → `sub_30B2C` → `loc_30C08` → `sub_31070` (`0x30CCE`, when `U32[FFFF8440] < 3`). The state-5 route `sub_2C574` does not call `sub_31070`. **Pass-10 contradiction (see §2.3):** security map §6.12.2 proves the only two call sites enter `sub_31070` with state 3 or state `< 3`, so the `state == 5` body and `jsr @r4` at `0x31196` are statically unreachable in stock ROM. Section 6.6.4: every full-long store to `U32[FFFF821C]` is in `sub_2B4A4` (GBR=`FFFF8000`, offset `h'21C`); `6` is written at `0x2B6B8` from `0x2B6B4`, and the state-6 call `sub_2C2C0` at `0x2B718` writes `4` to `U32[FFFF821C]` in its delay slot (`0x2B71A`). |
| S9a Bit1 source | internal | **ESTABLISHED STATIC** | `INT_SCI1_TEI1` sets GBR=`FFFF82E0` at `0x2BBE2` and `or.b #2,@(0,gbr)` at `0x2BC16` (when `U8[FFFF8212]==0`) and `0x2BC42` (when `U8[FFFF8212]==4` and incremented `U8[FFFF8213]` ≤ `U8[FFFF8214]`). Clear path for bit1 is **PROVEN STATIC** in section 6.7.1: `loc_2C00E` `0x2C022` runs `and.b #0xDC,@(r0,gbr)` with `GBR=FFFF82D4` and `r0=0xC`, target `FFFF82E0`; mask clears bits 0, 1 and 5. Callers of `sub_2C164` (`bra loc_2C00E`): `sub_2B4A4` `0x2B670` and `sub_33E90` `0x33ECE`. `sub_275C` zeroes `FFFF82E0` on Path A startup only. | Runtime entry into `loc_2C00E`, order with `INT_SCI1_TEI1`, and state `FFFF8440`/`FFFF821C` values not verified. |
| S10 Flash primitive | internal | **STATIC ONLY** | `0x4B34` calls `FFFF1820` (`0x4BB0`, `r4=0xFA0,r5=0`) then `FFFF1020` (`0x4C28`, `r4=0xFA0,r5=0`); `0x4C62` calls `FFFF1810` (`0x4C74`, `r4=FFFF8328,r5=arg`); `0x4C96` calls `FFFF1010` (`0x4CBC`, `0x4CD4`, `0x4CFC`; `r4=7`, `8`, or loop `8..0x10`). Entry pointers come from literals `off_4D54`/`off_4D5C`/`off_4D64`/`off_4D6C`. Still no ROM writer found for code at `FFFF1010`/`FFFF1020`. Section 6.8: no static ROM bridge into `0x4B34` (no direct branch/fallthrough, no ROM pointer/literal, no ROM vector entry, no fixed indirect target). | Requires RAM code at exact addresses; see staging. Runtime entry via 203 dynamic indirect call sites or RAM vector slot `U32[FFFF85FC]` is UNRESOLVED. |

## 2.1 Section 6.6 alignment (2026-12-30, pass 2)

This section mirrors section 6.6 of `EVIDENCE/EL19A_SECURITY_STATIC_EVIDENCE_MAP.md`. Source: `EL19A-/out/wo90063/el19a.lst` only. No live test.

### Proven (static)

| Item | Result |
|---|---|
| Writer of `FFFF8560..8561` | **None found** in pass 2. Superseded by section 6.7.2: `FFFF8560` writer found at `sub_B0C1A` `0xB0D72`; `FFFF8561` still none. See 2.2.1. |
| Startup fill covering `FFFF8560..8561` | `sub_275C` (`0x27DA`–`0x27F2`) writes longword `0x0000264C` to `FFFF8500 + 4*i`, `i=0..0xE7` (last store `0x27F2` at `FFFF889C..889F`). Runs on Path A startup. |
| `FFFF8560..8561` read path | `sub_20DCE` loads `r2=FFFF8534` (source), `r1=FFFF84D4` (dest) at `0x20EEA`/`0x20EEC` and calls `sub_21FFC` (`0x20EF0`) with `r0=0x60`. It copies `FFFF8560` into `FFFF8500`; it does not write the source bank. |
| `U32[FFFF8440]` writers (long stores only) | `sub_2FC6C` `0x2FD84`=`1`; `sub_30B2C` `0x30BF6`=`3` (only when old value `<3`); `sub_30DAC` `0x30DE8`=`4`; `sub_30E6C` `0x30ED2`=`5`. Gates are in the stage table (S1, S4, S6, S7). No byte or word store to `FFFF8440..8443` was found. |
| `U32[FFFF821C]` writers | All full-long stores are in `sub_2B4A4` with GBR=`FFFF8000`, offset `h'21C`: `0x2B504`=`3`; `0x2B556`=`0`; `0x2B676`=`2` (after `sub_2C164`); `0x2B664`/`0x2B668`=`3`/`8`; `0x2B688`=`5`; `0x2B6B4`=`6`; `0x2B6A4`=`8`; `0x2B6D2`/`0x2B6D4`=`0`/`7` (7 when `U32[FFFF8440]` is 3 or 4); `0x2B70A`/`0x2B70E`=`0`/`4`; `0x2B71A`=`4`. |
| `U8[FFFF82E0]` bit 1 set path | `INT_SCI1_TEI1` sets bit 1 at `0x2BC16` and `0x2BC42` (see S9a). |

### Unresolved (static)

| Item | What stays open |
|---|---|
| Writer of `FFFF8561` (pass-2 row kept for history) | **PARTIAL, see 2.2.1**: section 6.7.2 proves a ROM writer for `FFFF8560` (`sub_B0C1A` `0xB0D72`). No literal base, GBR base, displacement-index store, dynamic-index store, or inherited-GBR helper writes `FFFF8561`. No literal pointer to `FFFF8560` exists; the symbol has only its `UNDEFINED` definition. On Path B the low byte `U16[FFFF8500]` has no ROM producer; only a `34 80` RAM write, Path A fill, retained RAM, boot loader, or DMA can set it. |
| Clear path for `U8[FFFF82E0]` bit 1 (pass-2 row kept for history) | **RESOLVED static in 6.7.1, see 2.2.1**: `loc_2C00E` `0x2C022` runs `and.b #0xDC,@(r0,gbr)` with `GBR=FFFF82D4`, `r0=0xC`, target `FFFF82E0`; bit 1 is cleared. The clear is outside the direct `GBR=FFFF82E0` stores because `loc_2C00E` uses `GBR=FFFF82D4` with `r0=0xC`. Direct `GBR=FFFF82E0` stores touch only bits 0, 2, 3, 4, 6, 7; `sub_2B88A` preserves bit 1. Only runtime entry into `loc_2C00E`, order with `INT_SCI1_TEI1`, and retained bit 1 across a Path B reset stay open. |
| Byte stores over `FFFF821C..821F` | `sub_3458` `0x34AE` writes `FFFF821D` (table byte at `0x4E2C + U8[@r9]`, or `0xFF` when `U8[@r9]&0xC0` is nonzero or the entry is `0xFF`; read back at `0x3574` as index into table `0x4D84`; slot `+0xC` called at `0x35F8`). `loc_3EC6` `0x3F24` writes `FFFF821C` when `r5==1` and byte `@r4` matches `{0x81,0xC0,0x85,0xC4,0xC8,0xD1,0xFA,0xFB,0x86}`; `loc_3EC6` is table `0x4D84` record 0 slot `+0xC` (`0x4D90`), reached from `sub_3458` `0x35F8` when index byte `FFFF821D` is 0; `loc_3F44` is slot `+0x10` (`0x4D94`). The listing does not show how the firmware prevents conflict between these byte writes and the full-long state values. Runtime order and values are open. |
| Initial/runtime values | Initial and runtime values of `U32[FFFF8440]` and `U32[FFFF821C]` are not verified. |
| Other open items | Boot loader, retained RAM state, DMA writes, code at `FFFF1010`/`FFFF1020`, and `sub_8D510` index reachability remain open. Section 6.7 resolves the inherited-GBR helpers for `FFFF82E0` and `FFFF8560..8561` as not reaching those bytes (unproven, not excluded); see 2.2.1. |

## 2.2 Section 6.7 and 6.8 alignment (2026-12-30, pass 3 and pass 4)

This section mirrors sections 6.7 and 6.8 of `EVIDENCE/EL19A_SECURITY_STATIC_EVIDENCE_MAP.md`. Source: `EL19A-/out/wo90063/el19a.lst` and `EL19A-/VERSA f501.bin` only. No live test.

### 2.2.1 Section 6.7 alignment (pass 3)

Proven (static):

| Item | Result |
|---|---|
| `U8[FFFF82E0]` bit 1 clear | `sub_2C164` `0x2C16A` `bra loc_2C00E`. `loc_2C00E` `0x2C014`/`0x2C016` loads `GBR=FFFF82D4`; `0x2C01E` `mov #0xC,r0`; `0x2C022` `and.b #0xDC,@(r0,gbr)` -> target `FFFF82E0`, mask clears bits 0, 1, 5. `0x2C036` sets bit 4. Callers: `sub_2B4A4` `0x2B670` (state 1->2) and `sub_33E90` `0x33ECE`. |
| `FFFF8560` writer | `sub_B0C1A` `0xB0D72` `mov.b r0,@((byte_8560 - h'84C8),gbr)`; `GBR=FFFF84C8` from `0xB0C26`/`0xB0C28`, disp `0x98` -> `FFFF8560`. Value `(byte >> 2) & 7` from `0xB0D60`–`0xB0D70`. For f501 `ROM[0x8CD3]=0x80` and `ROM[0x87C8]=0x00`, so main body at `0xB0C44` runs and no branch skips the store. Call site `sub_AFE5A` `0xB0484`. |
| `U8[FFFF82E0]` bit 1 set path | `INT_SCI1_TEI1` sets bit 1 at `0x2BC16` and `0x2BC42` (unchanged from 6.6.2). |

Unresolved (static):

| Item | What stays open |
|---|---|
| Runtime entry into the proven writers | Runtime execution of `loc_2C00E` (`0x2C022` clear) and `sub_B0C1A` (`0xB0D72` write) is not verified. No live or bench test was run. |
| `FFFF8561` | No ROM writer found. Possible sources: `34 80` RAM write, Path A `sub_275C` fill (`0x264C` sets both bytes), retained RAM, boot loader, DMA, or untracked indirect/stack-loaded pointer writes. Path B still needs the low byte `FFFF8561` from one of these. |
| 753 inherited-GBR helpers | No resolved entry GBR in direct-call propagation. None is shown to reach `FFFF82E0` or `FFFF8560..8561`; this is unproven, not excluded. Indirect calls through RAM/table function pointers, pointers loaded from RAM/stack, and DMA were not fully tracked. |
| State fields and overlap | Initial and runtime values of `U32[FFFF8440]` and `U32[FFFF821C]`; byte-store overlap at `0x34AE`/`0x3F24` remains unresolved. |
| Other open items | Code provisioning for `FFFF1010`/`FFFF1020`, boot-loader behavior, retained RAM at reset, and `sub_8D510` index reachability. |

### 2.2.2 Section 6.8 alignment (pass 4)

Scope: wider static sweep for any bridge into `0x4B34` (direct branches, literal and pointer tables, indirect calls, interrupt vectors, RAM/staged-code paths). No live test.

Proven (static):

| Item | Result |
|---|---|
| Entry context | `0x4B34` has no label. Previous code ends at `0x4B30` `rte` + `0x4B32` `nop` (delay slot); no fallthrough. Body `0x4B34..0x4C94` ends with `rts` `0x4C92` and delay slot `0x4C94`. |
| Direct branches | No `bra/bsr/bf/bt/bf/s/bt/s` target is `0x4B34`. Only internal branches inside `0x4B34..0x4C94`: `0x4B9A`→`0x4BAA`, `0x4BB6`→`0x4BC6`, `0x4C00`→`0x4C22`, `0x4C0A`→`0x4C1E`, `0x4C2E`→`0x4C3E`, `0x4C7A`→`0x4C8C`. |
| Exact pointer bytes | No `00 00 4B 34` or `34 4B 00 00` at any offset in the 1 MiB ROM. No aligned `.data.w` word `4B34`. Only `4B 34` byte pair at `0x41093` is an unaligned overlap of the `mov.w` bytes at `0x41092` and `sub` opcode at `0x41094`; not data. Only 4-byte window in `0x4B34..0x4C94` is `0x00004B4B` at `0xE826` inside `.sdata` text `"KKKX]]]]"`. |
| Literal pools and MOVA | No `CODE` literal comment in `0x4B00..0x4D00`; no `DATA` value in that range. All 11 `mova` targets avoid `0x4B34`. |
| Indirect calls | 4,620 `jsr @rN`/`jmp @rN` sites. 4,417 fixed targets resolved (4,379 via listing target-symbol comments, 38 via literal register load). None is `0x4B34` or in `0x4B00..0x4D00`. |
| Pointer tables | No ROM table entry holds `0x4B34` (the 4-byte value does not exist in ROM). Callback table `0x2187C` (122 entries) and copy-stub table `0x2205C` contain no `0x4B34`. |
| ROM vector tables | Both ROM vector tables (`0x0` and VBR base `0x20004`, 256 entries each) have no entry equal to `0x4B34` or in `0x4B34..0x4C94`. VBR writes: `0x20004` at `0x26BA`/`0x21AAE`; `0` at `0x26C4`/`0xB8764`; `FFFF8500` temporarily at `0x982`/`0xC4A`; `FFFF8504` at `0x157C`; inside `0x4B34`, VBR=`0` at `0x4B78`, restored at `0x4C3E`. |
| ROM trap entries | `TRAPA #0x3E` at `0x26BC` with VBR=`0x20004` reads `U32[0x200FC]=0x00025004` (`INT_TRAPA62`), not `0x4B34`. `TRAPA #0x3E` at `0xB8766` with VBR=`0` reads `U32[0xF8]=0x000026F8`, not `0x4B34`. |
| ROM constants to RAM | No code literal, data pointer, or store found that writes `0x4B34` to RAM. |
| Outbound RAM calls from `0x4B34` | `FFFF1820` (`0x4BB0`), `FFFF1810` (`0x4C74`), `FFFF1010` (`0x4CBC`, `0x4CD4`, `0x4CFC`). These are calls from `0x4B34`, not bridges into it. |

Unresolved (static):

| Item | What stays open |
|---|---|
| 203 dynamic indirect calls | 184 load the target from memory/stack slots, 12 have no local write, 4 branch on a test before the call, 3 compute the target with `add`. None has a ROM literal source `0x4B34`. Runtime pointer values are unknown. |
| RAM vector slot `U32[FFFF85FC]` | `loc_154E` `0x157C` sets VBR=`FFFF8504`; `TRAPA #0x3E` at `0x157E` reads `U32[FFFF85FC]`. Path A fill `sub_275C` writes `0x0000264C` there; Path B does not fill it. No ROM constant or ROM writer puts `0x4B34` there. If runtime data writes `0x00004B34` to `FFFF85FC` and the `loc_154E` gate holds (`sub_33FE()==0x40`, `U8[FFFF83D3]==2`), the TRAPA would enter `0x4B34`. Runtime-dependent path, not proven. |
| Temporary RAM VBR | VBR=`FFFF8500` windows at `0x982`/`0xC4A` run with interrupts masked; no `TRAPA` and no static link to `0x4B34`. |
| External/staged paths | `34 80` writes to `FFFF8500..FFFFBD00`, retained RAM, boot loader, DMA, and RAM-staged code could contain a call or pointer to `0x4B34`. Static ROM evidence cannot exclude this. |
| 753 inherited-GBR helpers | Not shown to write `0x4B34` to RAM; unproven, not excluded. |
| Code provisioning | Provisioning of `FFFF1010`/`FFFF1020` remains open. |

## 2.3 2027-01-01 ATU31-chain / addendum alignment (W-9)

Source: `EVIDENCE/EL19A_PATH_B_ATU31_FIRST_SLOT41_GATE_AUDIT_V1_2027-01-01.md`, `CONTROL/WO90391.md`, and `EVIDENCE/EL19A_SECURITY_STATIC_EVIDENCE_MAP.md` pass 10/11. Static only.

### Folded ATU31-chain facts

| Item | Static fact |
|---|---|
| Selected startup timer setup | `sub_24D98 -> sub_246EC` calls `sub_243AE` at `0x246F2` and `sub_246B4` at `0x24718`. `sub_243AE` writes `TIER3=0x000B` at `0x24496` (sets IME3A bit0, IME3B bit1, IME3D bit3), `TMDR3=0`, `TCNT3=0`, `GR3A=0`, `TIOR3A=0x12`, `TCR3=0x05`. `sub_246B4` writes `PSCR1=0x01` and `TSTR1=0x73` at `0x246C8` (STR3 bit4 starts channel 3); `TSTR3=1` at `0x246D0` starts channel 11. |
| Earliest slot-41 eligibility | Startup zero/copy initializes the ATU31 counters and `FFFF8641` status. On the tenth actual `INT_ATU31_IMI3A` handler entry, the `+0x0E` counter reaches `0x0A` and sets `FFFF8641.bit4` (and bit0). The bit4 group runs the 62-entry table `off_21760`; entry index 41 at `0x21804` holds `loc_2B380`. Timing is ten handler entries, not a wall-clock value. |
| Slot-41 / `sub_2BEAC` / `sub_31070` direct-call root | `loc_2B380` calls `sub_2BEAC` first at `0x2B39E`, then `sub_2B4A4` at `0x2B3F0`. Known chain: `loc_2B380 -> sub_2B4A4 -> sub_2C220 -> loc_2C4F8 -> sub_30B2C -> sub_31070 -> sub_2BEAC`; `sub_31070` also calls `sub_2B4A4` at `0x31280`. `sub_31070` is downstream of slot 41 in the known direct-call graph; its `sub_2BEAC` call at `0x31274` is not an independent pre-slot-41 root. Computed pointers are not excluded. |
| Progression / PCDR sequence | Progression 0 reads `PCDR_W` at `FFFFF73E` bit1 (`0x2BEBE`–`0x2BEC2`, `PCIOR_W=FFFFF73A` +4) and advances `U32[FFFF8224]` to 1 when bit1 is SET (`0x2BFDA`–`0x2BFDE`); bit1 clear returns without advancing. Progression 1 tests/clears `FFFF82E0.bit6` (`0x2BEDA`–`0x2BEEA`) without reading `PCDR_W`, then advances to 2. `sub_2B88A` sets `FFFF82E0.bit6` at `0x2B8B8` when SSR1.FER (SSR1 bit4) is set and its own `PCDR_W.bit1` sample is CLEAR, after clearing `FFFF82E3.bit0` at `0x2B8B4`. Progression 2 samples `PCDR_W` again. PCDR bit1 must be SET at progression 0 and CLEAR at the FER setter. No live event is observed. |
| PCDR_W.bit1 pin identity | `PCDR_W.bit1` (`FFFFF73E`) is `PC1DR`, the `PC1/RxD1` pin. `PCCR_W` bit2 (`PC1MD`)=1 selects RxD1; selected startup writes `PCCR_W=0x0055`, `PCIOR_W=0x0015`, `PCDR_W=0x0015` from `sub_258A4` (`0x258E2`/`0x258E4`/`0x258E8`) and `loc_25966` (`0x25984`/`0x25986`/`0x2598C`). PCDR read returns the pin state for non-general-output. `loc_3B740` (62-entry ATU31 bit4 index 7) does read-back writes at `0x3B796`/`0x3B8D8` only. The startup latch write does not force bit1 reads to zero. |
| Phase-1 branches | In `sub_2BEAC` progression 2: low range `FFFF82E5` `2..3` reaches the phase-1 store at `0x2BF36` only when `ROM[0x8405].bit2` is CLEAR; stock byte `0x0C` has bit2 SET, so the branch is taken to `loc_2BF38` (`SCI_SMR1_B=0x00`, `SCI_BRR1_B=0x3B`, sets `FFFF82E3.bit0`). The `0x30..0x34` range writes phase 1 at `0x2BF92` without a `0x8405` test and stays statically open. Both need `U32[FFFF8224]==2` and `PCDR_W.bit1` SET. |
| SID 0x31 table | `sub_306D0` word table is at `0x14612` (pointer `0x14610`), entries `n=1..8` = `0x0001..0x0080`, `n=9..0xC` = `0xFFFF` sentinel (`0x3077E`–`0x30788`). HCAN1 MB29 path replies via MB28 with `03 71 81 01 00 00 00 00`; bytes 4..7 are zero (`0x4B12`–`0x4B1A`). |

### Pass-10 / pass-11 contradictions flagged

- **S9 finalize vs security map §6.12.2:** S9 lists the `34 83 -> sub_31070` route and the `jsr @r4` at `0x31196`. Map §6.12.2 shows the only two direct calls to `sub_31070` enter with `U32[FFFF8440] == 3` (`0x30BFA`) or `< 3` (`0x30CCE`), while the body after `0x31138` requires `U32[FFFF8440] == 5`. The context build, marker writes and `jsr @r4` are therefore statically unreachable in stock ROM. Do not read S9 as a live kernel-invocation path. Map §6.12.3 repeats this consequence for the `0x36`-written blocks at `FFFF8478`.
- **S4 gate text:** S4 says `sub_31070` skips the kernel call unless `U8[FFFF82E0] bit1` is set. That bit1 gate is inside the unreachable state-5 body; the direct-call reachability limit above applies first.
- **WO90391 phase-1 wording:** the earlier WO90391 sentence that a set `0x8405.bit2` falls through to the `0x2BF36` phase-1 store was inverted; it is corrected in both WO90391 copies (bit2 SET branches to `loc_2BF38`; bit2 CLEAR falls through).
- **WO90391 `FFFF860D.bit5` polarity:** the §9 statement was superseded by §10: bit5 CLEAR enters the full state-6 setup/poller; bit5 SET takes the short `sub_2C6DA` response path.
- **S2 erase row:** corrected to the word table at `0x14612` with `0xFFFF` sentinel; subfunctions `9..0xC` are sentinel slots and do not handle erase.
- Map §6.12.1 handler closure, §6.12.3 `FFFFE800` write census, §6.12.4 DMA/SCI2 and §6.13.2 writer/reader tables introduce no further contradiction with this plan. Map §6.12.2/6.12.3 do limit the S9 credibility to static dead-code status.

## 3. RAM Kernel Staging Contract (`FFFF1800..FFFF1848`)

Calls are direct (`mov.l literal,rN; jsr @rN`), not pointer dereferences, so code must sit at
`FFFF1810` and `FFFF1820`. `stage-kernel` builds the 0x48-byte image:

| Address | Size | Use | Source |
|---|---|---|---|
| `FFFF1800` | 1 B | Handshake byte, `0xFF` written by `0x4B34` at `0x4B60`, read at `0x4B96`/`0x4BFC` | ROM |
| `FFFF1810` | 12 B | Entry for `0x4C74` call (`r4=FFFF8328`, `r5=arg`); SH trampoline: `mov.l @(4,pc),r0; jmp @r0; nop; .long target` | Staged |
| `FFFF181C` | 4 B | Padding | Staged |
| `FFFF1820` | 12 B | Entry for `0x4BB0` call (`r4=0xFA0`, `r5=0`); same trampoline to target | Staged |
| `FFFF182C` | 0x14 B | Free padding/kernel data area inside block | Staged |
| `FFFF1840` | 8 B | MAF/ETC data field; do not overwrite unless staged | Existing |

Targets must lie in `FFFF8478..FFFFBCFF` (0x36 decode buffer or 34 80 write window), even and
4-byte aligned. Kernel body is placed by `0x36` blocks (32 B encoded with `0x685BFBBA` at
`FFFF8478+idx*32`) or by `34 80` writes to `FFFF8500..FFFFBCFF`.

Not covered by this block and still UNPROVISIONED:
`FFFF1000`, `FFFF1010`, `FFFF1020` entries used by `0x4B34` and the `0x4C96` routine;
`VBR=FFFF8504` / `TRAPA #0x3E` slot `FFFF85FC` live vector install (no complete handler write proven).
Section 6.8: `sub_275C` fills `FFFF85FC` with `0x0000264C` on Path A. On Path B the slot is not
filled. No ROM constant or ROM writer puts `0x4B34` there. Only a runtime `34 80` write can
place `0x00004B34` at `FFFF85FC`; that path is UNRESOLVED.

## 4. Offline Live Key / SCode / Transfer Chain

1. Send `27 01`; read `67 01 <seed4>` (seed = `U32[FFFFB2E0+0x30]` at the ECU).
2. Compute `key = NcsCoDec.encode(seed, 0xC6E19CF0)`; send `27 02 <key4>`. Never send a second bad key.
3. For RAM write: build `34 80 d2 d1 d0 len data` frames (dest within `FFFF8500..FFFFBD00`).
4. For 0x36 blocks: encode 32-byte blocks with `0x685BFBBA` and give the 2-byte big-endian index;
   `sub_313D4` decodes them to `FFFF8478 + idx*32`.
5. `sub_312BC` verifies the 16-byte-block sum against `FFFF8454`; kernel call expects context at `FFFF8000`.
6. SCode for data: `0x124DCA1B` at ROM `0x5FE0` and copy `0x311B0`; `scode encode|decode` uses NcsCoDec.

## 5. Test Gates and Evidence

Offline (run now, against `VERSA f501.bin`):
- `python tools/el19a_security_bypass.py selftest` - codec vectors, key model, 32 B stub decode, ROM anchors.
- `python tools/el19a_security_bypass.py chain-test` - ROM anchors, SID map/handler, 0x36 round-trip,
  34 80 frame bounds, staging image, stage status summary.
- `python tools/el19a_security_bypass.py stage-kernel --entry-1810 0xFFFF8500 --entry-1820 0xFFFF8500`
- `python tools/el19a_security_bypass.py key --seed 0x12345678`
- `python tools/el19a_security_bypass.py stub-decode in.bin out.bin` (input must be 32 bytes)

Bench gates (not done, need ECU + CAN/serial log):
1. Confirm live `27 01/02` seed and positive response; stop on any NRC 0x36.
2. Confirm whether any session request reaches a programming state; record all NRCs for `10 85`.
3. Confirm `34 80` reaches `sub_1C5C` (`U16[FFFF8230]` gate) and returns positive.
4. Confirm `36` block decode writes `FFFF8478` and `37`/`BF 01` advance state to 5.
5. Confirm whether `loc_2C00E` runs (static clear of `U8[FFFF82E0]` bit 1 at `0x2C022`,
   section 6.7.1) and whether it runs before or after `INT_SCI1_TEI1`. Check whether bit 1
   persists across a Path B reset. Confirm that `34 83` reaches `sub_31070` / `jsr FFFF8478`.
   Do not expect erase until a flash routine caller is found.
6. Confirm the source of `FFFF8561` on Path B. Section 6.7.2 proves a ROM writer for `FFFF8560`
   (`sub_B0C1A` `0xB0D72`) but no writer for `FFFF8561`. A `34 80` RAM write, Path A fill,
   retained RAM, or the boot loader is possible. Also watch for the byte stores at `0x34AE` and
   `0x3F24` near the `U32[FFFF821C]` state field.
7. Section 6.8: no static ROM bridge into `0x4B34` was found. To find a runtime entry, watch
   the 203 dynamic indirect call sites, the RAM vector slot `U32[FFFF85FC]` at the `TRAPA #0x3E`
   in `loc_154E` (`0x157E`), and `34 80` writes to the window `FFFF8500..FFFFBD00`.

Stop conditions: any state 7 transition (hard halt `sub_31354`), any NRC 0x36 after two attempts,
or any write outside `FFFF8500..FFFFBD00` / `FFFF8478..FFFFB614`.

## 6. Hard Limits

- No ECU/bench test was performed. Runtime state bytes, session flags, live routing and flash
  hardware behavior are not verified.
- The active erase and finalize UDS frames (`31 81`, `31 82`, `34 83` as a live service) cannot be
  claimed as working handlers from this binary alone.
- `0x4B34` has no static caller: section 6.8 finds no direct branch, no ROM pointer or literal,
  no ROM vector entry, and no fixed indirect target among 4,417 resolved sites. The
  FFFF8504/TRAPA #0x3E route is a runtime candidate path: no ROM writer puts `0x4B34` into
  `FFFF85FC`, and its complete vector install is not proven from ROM writers.
- Section 6.6 static findings stay static. The byte stores at `0x34AE` and `0x3F24` overlap
  `U32[FFFF821C..821F]`; the listing does not show how conflict is prevented.
- Section 6.7 results stay static: `U8[FFFF82E0]` bit 1 clear at `0x2C022` and `FFFF8560`
  writer at `0xB0D72` are proven in ROM code, but runtime entry into `loc_2C00E` and
  `sub_B0C1A` is not verified. `FFFF8561` still has no ROM writer.
- Still open: initial/runtime values of `U32[FFFF8440]` and `U32[FFFF821C]`; 203 dynamic
  indirect call sites; runtime `U32[FFFF85FC]`; external `34 80` writes; 753 inherited-GBR
  helpers; non-constant-index stores; DMA; retained RAM; boot loader; code provisioning at
  `FFFF1010`/`FFFF1020`; and `sub_8D510` reachability.
- Earlier "64 B sub_313D4" annotation is corrected to 32 B in this plan and in the tool.


## 2027-01-02 — S5 / FFFF8478 correction

The S5 stage-table row is corrected above where present. Use `EVIDENCE/EL19A_FFFF8478_BLOCK_LOADER_AND_CALL_REACHABILITY_AUDIT_V2_2027-01-02.md` as controlling detail: the actual `0x36` block decoder is the state-3/flags-gated `sub_2C2C0` path, not the state-5 `sub_2C220` branch; its target calculation has a proven mismatch and admits index 396 beyond the declared `FFFFB614` end. The `0x31196` invocation is statically unreachable; `0x2C8C6` follows the setup clear of the same region. These facts do not establish executable RAM code or a flash-helper call. RECORD_ONLY; full flash chain NO-GO.

## 2027-01-02 — FFFF844E cursor / FFFF8444 gate addendum

Use `EVIDENCE/EL19A_FFFF8478_BLOCK_CURSOR_AND_FLAG_GATE_RECONCILIATION_V3_2027-01-02.md` to correct V2: block cursor is `FFFF844E`; `FFFF8454` is expected/checksum word. V3 also clarifies that `0x30C86` can first-set bit6 on the `0x34/0x83` alternate route when bit7 is already set, and that packet-directed `sub_2BDA6` could in principle supply bit7. A live state-3 + both-flags sequence is still unobserved. The V2 range arithmetic defect remains: idx396 overruns FFFFB614 by four bytes while passing the scaled-base guard. No valid callback invocation or flash-helper edge established; RECORD_ONLY, full flash chain NO-GO.

## 2027-01-02 — Outer-State-6 / inner-State-3 flag coincidence correction

Use `EVIDENCE/EL19A_FFFF8444_FLAG_INIT_AND_OUTER6_BLOCK_DISPATCH_RECONCILIATION_V4_2027-01-02.md` as controlling. `sub_2C00E` stores zero to `FFFF8444/45`, and `sub_31070` also stores zero to both; neither supplies/reasserts bit7. The only fixed inner-state-3 writer `0x30BF6` immediately calls `sub_31070` and clears both high flags. `0x30C86` adds bit6 only after bit7 is already set. Outer State 6 (`0x2B6B8`) is the caller path into `sub_2C2C0` (`0x2B718`); outer State 5 calls `sub_2C220` and is not the block-decoder route. Hence no fixed-only writer chain establishes inner state3 + FFFF8444 C0; packet-directed or another non-fixed writer remains necessary/unproven. V2 arithmetic defect and V3 cursor correction remain. RECORD_ONLY; full flash chain NO-GO.

## 2027-01-02 — Second sub_2C574 caller ancestry correction

Use `EVIDENCE/EL19A_SUB2C574_SECOND_CALLSITE_STATE5_TAIL_RECONCILIATION_V5_2027-01-02.md` as controlling. The `0x2C90E` selector-0x34 call is in the `sub_2C74E` poller tail, but `sub_2C74E` has a single caller at `0x2C6CC`, reached only through `loc_2C634`, whose single branch-in at `0x2C29A` is in the outer-State-5 `sub_2C220` selector-0x80/subcommand-0x08 route. Thus both `sub_2C574` call sites are State-5 descendants. Outer State 6 separately calls `sub_2C2C0` at `0x2B718` and is still required for the real `0x36 -> sub_30D04` decoder. The second copy call does not bypass the outer-state gate. RECORD_ONLY; full flash chain NO-GO.

## 2027-01-02 — First State-5 entry / E0.bit2 bootstrap barrier

Use `EVIDENCE/EL19A_PATHB_OUTER_STATE5_BOOTSTRAP_GATE_AND_PACKET_COPY_CYCLE_V6_2027-01-02.md` as controlling. Selected boot zeroes `[FFFF8000,FFFF8474)`, including `U32[FFFF821C]` and `FFFF82E0..E3`. Outer State 2 reaches State 3 only when `FFFF82E0.bit2` is set; with it clear the state remains 2. State-4 recovery is downstream of an existing State-4 value (stored after State-5/6 calls) and, when bit2 is clear, requires `FFFF8444 & 0xC0` nonzero. The two explicit `sub_2BDA6` callers are both outer-State-5 `sub_2C220` paths, so the arbitrary packet-copy writer cannot explain the first State-5 admission through its known callers. No ordinary fixed 0-to-1 E0.bit2 writer has been identified; alternate/indirect/external sources remain open. RECORD_ONLY; full flash chain NO-GO.

## 2027-01-02 — E0.bit2 indexed-RMW first-seed audit

Use `EVIDENCE/EL19A_FFFF82E0_BIT2_INDEXED_RMW_AND_FIRST_SEED_AUDIT_V7_2027-01-02.md` as the targeted indexed-RMW supplement to V6. Every recovered GBR=`FFFF82E0` indexed RMW effective address is E0, E1, E3, or E0+4. No positive E0.bit2 setter appears: `sub_2C0EA@0x2C0F2` is the sole listed RMW affecting bit2 and clears it via AND #0xF3; all other operations affect other bits/bytes. The first seed remains unlocated among indirect/computed, external loader/boot, retained RAM, DMA, or alternate contexts. Do not repeat direct/indexed RMW censuses. RECORD_ONLY; full flash chain NO-GO.

## 2027-01-02 — V8 supersession: SCI1 parser supplies FFFF82E0.bit2

Use `EVIDENCE/EL19A_FFFF82E0_BIT2_SCI1_PARSER_FIRST_SEED_AND_STATE5_BOOTSTRAP_RECONCILIATION_V8_2027-01-02.md` as controlling. The V6 fixed-ROM bootstrap-barrier conclusion is withdrawn: `sub_2B9A4` parser state 3, reached after `U8[FFFF8107]==0`, writes `FFFF82E0 |= 0x04` at `0x2BB20` (delay slot of `BF/S`) and advances its internal state to 4. Selected boot zeroes the parser state; state0→1→2 setup enables SCI1 RIE/RE and clears parser gates; `INT_SCI1_RXI1` then calls the parser under the recorded phase/8212/E3 conditions. The outer State-2 handler can subsequently proceed through the E0.bit2 gate and its checksum/header checks. This is static reachability, not an observed receive sequence. V7 remains narrowly accurate for GBR-indexed RMW rows but not a complete bit2 writer census. RECORD_ONLY; full flash chain NO-GO.

## 2027-01-02 — V9: parser E0.bit2 setter / clean-boot RIE dependency

Use `EVIDENCE/EL19A_SCI1_RIE_AND_E0_BIT5_BOOTSTRAP_DEPENDENCY_RECONCILIATION_V9_2027-01-02.md` as controlling. The `sub_2B9A4@0x2BB20` direct E0.bit2 setter remains correct, but V8's claim of a clean-boot path into its parser is withdrawn. Outer State0 enters State1 only with E0.bit5 set; the known E0.bit5 setters in `sub_2BEAC` require progression2; progression2 requires E0.bit6; the known E0.bit6 setter is in the SCI1 ERI/RXI handler. The only reviewed direct SCR1 RIE-bit6 setter is `sub_2C164@0x2C168`; its callers are outer State1 (requires E0.bit5) and `sub_33E90` (phase2 route whose clean-boot source is unknown). Other SCR1 writes do not set RIE. This is a conditional activation loop in reviewed fixed-ROM paths, not global deadlock: initial SFR RIE state and alternate/indirect/loader sources remain unresolved. RECORD_ONLY; full flash chain NO-GO.

## 2027-01-02 — V10: hardware-confirmed SCR1 reset value for clean POR

Use `EVIDENCE/EL19A_SH7058_SCR1_POWERON_RESET_AND_PATHB_BOOTSTRAP_RECONCILIATION_V10_2027-01-02.md` as controlling. Official Renesas SH7058 Rev.3 manual §15.2.6 states SCR initializes to H'00 on power-on reset/hardware standby and is not initialized on manual reset/software standby. It defines SCR bit6 RIE as enabling/disabling both RXI/ERI, with zero disabling both. So clean POR establishes SCR1.RIE=0 and the V9 fixed-code dependency loop becomes a clean-POR fixed-code bootstrap loop: RIE needed for ISR→E0.bit6→progression2→E0.bit5→outer State1→sub_2C164 RIE setter. Manual reset/software standby can retain RIE, so do not generalize POR conclusion to all reset classes. E0.bit2 parser setter remains confirmed, but clean POR parser invocation is not established. No global deadlock claim; full flash chain NO-GO; RECORD_ONLY.

## 2027-01-02 — V11 supersession: sub_2BEAC progression 0 sets SCI1 RIE

Use `EVIDENCE/EL19A_SCI1_RIE_EARLY_BOOTSTRAP_VIA_SUB2BEAC_PROGRESS0_V11_2027-01-02.md` as controlling. V9/V10 misclassified SCR `OR #0x50`: SH7058 bit6 RIE + bit4 RE, so this mask enables RXI/ERI and reception. `sub_2BEAC` progression 0 executes this at `0x2BECE` and stores in SCR1 at `0x2BED2` when `U32[FFFF8224]==0` and PCDR_W.bit1 is set. `loc_2B380` calls this helper at `0x2B39E` before phase/outer-state dispatch and is ATU31 callback-table slot41. Earliest eligibility is the tenth actual `INT_ATU31_IMI3A` handler entry. Thus the earlier POR fixed-code RIE bootstrap loop is withdrawn, conditional on the PCDR input and timer callback. Subsequent E0.bit6/E0.bit5 progression gates remain. No live inputs/events observed; RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 V12 — PC1/RxD1 sample and progression-1 latch clarification

See `EL19A_PCDR_PC1_RXD1_FER_QUALIFIER_AND_PROGRESSION1_E0_BIT6_V12_2027-01-02.md`.

- The selected target startup configures `PCIOR_W=0x0015` and `PCCR_W=0x0055`: PC1 remains an input and PC1MD selects RxD1. A PCDR_W.bit1 read at `FFFFF73E` therefore samples the PC1/RxD1 pin; `PCDR_W=0x0015` is only a latch write and does not force that later input sample to zero.
- Progression 0 requires the sample to be 1 and then sets SCR1 RIE+RE (`OR #0x50`) and progression 1.
- The ERI1/RXI1-shared ISR helper requires SSR1.FER=1 and a later PC1/RxD1 sample of 0 before it sets E0.bit6. This is consistent with the SH7058 manual's framing-error / RxD break-detection procedure, but no actual break or pin transition is inferred.
- Progression 1 consumes E0.bit6 and advances to 2; it does not sample PCDR. The later progression-2 PCDR read is a separate branch.
- Exact samples, events, timing, accepted frames, and progression transitions remain unobserved. Full flash chain remains NO-GO; RECORD_ONLY.


## 2027-01-02 V13 — SCI1 FER cleanup and progression-0 pre-emption window

See `EL19A_SCI1_FER_LATCH_CLEAR_AND_PROGRESSION0_PREEMPTION_WINDOW_V13_2027-01-02.md`.

- The progression-0 SCR1 write at `0x2BED2` precedes the progression=1 longword commit at `0x2BFDE`.
- Selected-startup IPRK[SCI1]=9 and callback IMASK=7 make a pending eligible SCI1 ERI/RXI interrupt statically capable of pre-empting within that instruction window.
- Thus the FER/PC1-low ISR may set E0.bit6 while the progression word is still 0; the suspended progression-0 path can then commit 1. If no pre-emption occurs in the window, the FER helper can run after progression 1 has been committed. Both are conditional static schedules.
- The helper clears SSR1 ORER/FER/PER with `0xC7`; the tail clears RDRF with `0xBF`; E0.bit6 persists until progression 1 consumes it. This is a one-bit latch, not a counter; repeated events coalesce.
- The previous claimed requirement that FER must precede the progression-0 call is superseded for the self-contained V11 bootstrap route. No runtime schedule or input transition is inferred. RECORD_ONLY; full flash chain remains NO-GO.

## 2027-01-02 V14 — progression-2 E5 bands and outer-state gate

See `EL19A_PATH_B_PROGRESS2_E5_BRANCHES_E0_BIT5_AND_STOCK_PHASE_AVAILABILITY_V14_2027-01-02.md`.

- Progression2 requires the full `U32[FFFF8224]==2` and a PCDR_W.bit1 SET sample to enter phase decoding. If PC1/RxD1 bit1 is clear, E5 increments on the guarded path through `0x2BFF6` (up to `0x34`); values above the threshold take the SCI/status exit and reset progression.
- E5=`2..3`: phase1/E0.bit5 requires `ROM[0x8405].bit2 CLEAR`. Stock `0x0C` has bit2 SET, so it takes alternate SCI setup, sets E3.bit0, and does not set phase 1/E0.bit5 through this branch.
- E5=`4..6`: sets E0.bit5 at `0x2BF5A` while writing phase zero at `0x2BF74`.
- E5=`7..8`: sets E0.bit5 and phase 3.
- E5=`0x30..0x34`: sets E0.bit5 and phase 1, with progression value 5.
- E0.bit5, not phase nonzero, is the outer State-0→State-1 enable. Thus phase0 plus E0.bit5 in the 4..6 band is a meaningful separate result.

No live branch or transaction is inferred. Full flash chain remains NO-GO; RECORD_ONLY.

## 2027-01-02 V14 — same-callback State-0 gate handoff

The loc_2B380 wrapper calls sub_2BEAC, then sub_2B414, runs sub_2B054 status work, then checks phase and calls sub_2B4A4 unless phase=2. The V14 bounded helper overlay shows:
- sub_2B414 sets E1 bits, not E0.bit5; R0=1 makes its indexed OR targets FFFF82E1.
- sub_2B054's inspected direct helper chain accesses other RAM objects and ends with a word update at FFFF82EE; no E0.bit5 or FFFF8220 clobber was identified in that bounded chain.
- Thus E5=4..6 can set E0.bit5 and phase0, then reach the outer State-0 gate in sub_2B4A4 in the same callback. With outer state0 and E0.bit5 still set, that gate enters sub_2C18A / State1.

This is conditional static reachability, not a runtime callback or State1 transition. Full flash chain remains NO-GO; RECORD_ONLY.


## 2027-01-02 V15 — State-0 handoff and subsequent State-1 SCI1 enable

See `EL19A_PATH_B_STATE0_HANDOFF_SUB2C18A_AND_STATE1_SCI1_SETUP_V15_2027-01-02.md`.

The E0.bit5 State-0 gate at `sub_2B4A4@0x2B6E2/0x2B6E4` calls `sub_2C18A` only when the outer state is zero and E0.bit5 is set. `sub_2C18A` selects SMR1/BRR1 using phase `FFFF8220`, clears SCR1 TE/RE/CKE bits with effective mask `0xCC`, and preserves (does not set) RIE. The caller commits outer State 1.

Receiver enable is a later stage: the next State-1 dispatch calls `sub_2C164`, ORs `0x70` into SCR1, runs `loc_2C00E`, clears E0.bit5 and E0.bit2/bit3, sets E0.bit4, then returns for outer State 2 to be stored. The separate SCI1 TEI path can call `sub_2C1E8` on nonzero phase and also set RIE+RE/E0.bit4. E0.bit4's consumer remains an open discriminator; do not call it a parser gate yet. E0.bit2's known parser setter remains `sub_2B9A4`.

Both `FFFF8220` phase and `FFFF8224` progression are unchanged by this bounded setup chain. Static-only; no event or live transition observed; RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 V16 — E0.bit4 parser reset/re-arm and E0.bit2 State-2 admission

See `EL19A_PATH_B_E0_BIT4_PARSER_RESTART_LATCH_AND_STATE2_DISPATCH_V16_2027-01-02.md`.

The direct E0-byte bit-4 consumer is `sub_2B9A4@0x2B9D0`: when E0.bit7 is clear and E0.bit4 is set, the parser clears E0.bit4, resets `FFFF8109` to zero, and sets `U32[FFFF8218]` to zero. When E0.bit7 is set, the parser takes its internal state-4 route. Four direct E0.bit4 setters are identified: outer-State-4 recovery (`0x2B5A0` and `0x2B64C`), State-1 initialization (`0x2C036`), and phase-nonzero TEI re-arm (`0x2C1FE–0x2C202`). Behavioral description: one-shot receive-parser reinitialization request; not an ingress-enable gate.

The separate message-ready latch E0.bit2 is set on the internal parser-state-3 branch at `0x2BB1C/0x2BB20`. Outer State 2 requires outer-state word 2, E1 mask `0xA0` clear, E0.bit2 set, phase 0/1/3, a matching segmented checksum from `sub_2BD18`, and phase-specific header/selector gates. E0.bit4 is not tested in this State-2 gate. The indexed writer at `0x2BFCA` targets E1.bit4; nearby tests at `0x2BA3E` and `0x2C152` target E2.bit4, not E0.bit4.

Static-only; no events or state transitions observed. RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 V17 — State-3 same-invocation consumer and phase-specific children

See `EL19A_PATH_B_STATE3_IMMEDIATE_CHILD_DISPATCH_PHASE_SPLIT_V17_2027-01-02.md`.

Correct timing: the phase-zero State-3 store at `0x2B502/0x2B504) and phase-1/3 State-3 store at `0x2B662/0x2B676) both fall into `loc_2B678` within the same `sub_2B4A4` invocation.

- Phase zero immediately sets State 5 and calls `sub_2C220`. It dispatches `FFFF8003), with a secondary `FFFF8004) selector for top-level byte `0x80). Explicit top-level handlers include `0x34 → sub_2C574`; that path copies the staged range using `sub_2BDA6`, checks using `sub_2BDEA`, then selects a status/response helper. The parent subsequently chooses State 0 if the byte at `FFFF8003` is `0xA1`, otherwise State 4.
- Phase 1/3 evaluates `FFFF8444 & 0xC0), E2.bit4, `FFFF8224), and `FFFF82E7`. Gate failures select State 6 → `sub_2C2C0`; a progression-2 + `FFFF8440)==3/4 route selects State 7 → `sub_31354` terminal IMASK-15 spin; progression-2 with other `FFFF8440) values calls `sub_2B268` reset and State 0; progression not 2 retains State 3 when `FFFF82E7) is nonzero and selects State 6 otherwise.
- `sub_2C2C0` is a distinct State-6 staged-selector dispatch reading `FFFF8003) under `FFFF8440)/`FFFF8444` conditions, returning an outer-state value in R0.

The State-6 per-selector return contract is the next discriminator. No live transaction or flash operation is observed; RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 V18 — State-6 selector dispatch and child return values

See `EL19A_PATH_B_STATE6_SUB_2C2C0_DISPATCH_AND_RETURN_CONTRACT_V18_2027-01-02.md`.

The State-6 call at `0x2B714–0x2B71A` enters `sub_2C2C0` with `R0=4), dispatches on `FFFF8003` under `FFFF8001` / `FFFF8004` secondary fields and `U32[FFFF8440]` count, while `FFFF8444` provides separate bit7/bit6 gates. Count is at `FFFF8440`; do not mislabel it as `FFFF8444`.

The child common epilogue preserves the selected child's `R0`; the parent stores it to `U32[FFFF821C]`. Generic response routes propagate `message_update_state` output (E2 byte or SCI1 SCR1|0x84), while explicit subroutes can return 1, 2, or 5 and update `FFFF8440` accordingly. This return mixture is not a proven single success/failure convention. Remaining child exit paths are open. No live transaction or flash erase/program chain is observed; RECORD_ONLY; full flash chain NO-GO.


## 2027-01-02 V19 — Outer admission of State-6 return values

See `EL19A_PATH_B_STATE6_RETURN_VALUES_VERSUS_OUTER_STATE_ADMISSION_V19_2027-01-02.md`.

The outer `sub_2B4A4` flow has explicit state handlers/gates for values 0–8. V18's explicit State-6 returns 1, 2 and 5 map to known outer paths. A nonzero raw return outside 0–8 misses the compare chain and exits at `0x2B72A`. Generic response-builder `R0` values and the selector-82 E3 byte are not yet proven to stay within the accepted state domain. This is a static compatibility risk; no runtime lockup or transition is claimed. The next analysis should audit each remaining child return site, prioritizing generic-builder and E3-return paths.


## 2027-01-02 V20 — Generic and selector-82 return-domain closure

See `EL19A_PATH_B_SELECTOR82_AND_GENERIC_RESPONSE_OUT_OF_DOMAIN_RETURN_V20_2027-01-02.md`.

The generic message builder's `R0` is necessarily out of outer-state range: `message_update_state` returns E2 with bit4 set (byte `0x10–0xFF)) or SCI1 SCR1 OR `0x84` (byte `0x84–0xFF)). Dedicated selector `0x82` returns E3 with bit6 set (`0x40–0xFF)) when E2.bit3 is set, otherwise it routes through the same generic helper. These raw returns are stored to `FFFF821C`; the next outer pass has no matching 0–8 branch and exits at `0x2B72A`. Interpret as an out-of-domain/possible sentinel convention, not a proven runtime fault. Remaining child routines still require per-exit review.


## 2027-01-02 V21 — State-6 selector-0x36/count-3 return contract

See `EL19A_PATH_B_SELECTOR36_COUNT3_SUB_30D04_RETURN_CONTRACT_V21_2027-01-02.md`.

The selector-`0x36) / count-3 child `sub_30D04` compares a staged two-byte value with the current `FFFF8454) word and applies range/table checks. Its validated route appends response byte `0x76), calls `sub_2B734`, and returns the generic out-of-domain `message_update_state` value; its failure route appends a generic error response and returns explicit zero. `R2=1) on the first route is not the final return. No live command or response observed.


## 2027-01-02 V22 — State-6 selector-0x37 return contract

See `EL19A_PATH_B_SELECTOR37_SUB_30DAC_RETURN_CONTRACT_V22_2027-01-02.md`.

The selector-`0x37` child `sub_30DAC` branches on FFFF8444/45 bit1-clear tests. The special paths return literal 10 or the FFFF82E4 status byte with bit7 set (via `sub_2B792(R4=0x37,R6=0))); both are out-of-domain. The other paths return FFFF8445 with bit1 cleared, preserving unknown other flag bits. Trace the producer/writers of FFFF8445 next; do not promote it to an outer-state value without that proof.


## 2027-01-02 V23 — FFFF8445 writer and return bound

See `EL19A_PATH_B_FFFF8445_RUNTIME_WRITER_AND_RETURN_BOUND_V23_2027-01-02.md`.

`sub_312BC` is the direct runtime producer identified for `FFFF8445`: under E4/E5 low-bit gates it performs a calculated-sum comparison against `FFFF8454), then sets E5.bit1 on equality or E5.bit0 on mismatch. It preserves E5 bits 2–7. `sub_30DAC` clears selected low bits and preserves the rest. The ROM constant at absolute address `0x8445` is not the runtime byte. Remaining gap: prove the runtime upper-bit initialization or indirect/bulk-copy writers before bounding the E5 return.


## 2027-01-02 V24 — FFFF8445 full-byte reset and conditional selector-37 return bound

See `EL19A_PATH_B_FFFF8445_FULL_BYTE_RESET_AND_CONDITIONAL_STATE_BOUND_V24_2027-01-02.md`.

`sub_31070@0x31130` is a full-byte writer missed by V23's symbolic offset-only scan: it writes R11 to FFFF8445, then FFFF8444. R11 is set to zero at 0x3110E; `sub_5CF44` saves/restores that register in its epilogue (restore at 0x5D0D2), so both bytes are cleared. Its two direct call sites are inside State-6 `sub_30B2C` and are guarded by U32[FFFF8440]<3. After that reset, `sub_312BC` sets only E5.bit0/bit1 and `sub_30DAC` masks selected low bits; the E5-derived selector-0x37 return is consequently 0/1 on the initialized sequence. This is not a universal ordering proof. Special selector-0x37 helper returns 10 / E2|0x80 remain out-of-domain.


## 2027-01-02 V25 — State-6 selector-0x34 sub_30B2C return contract

See `EL19A_PATH_B_SELECTOR34_SUB_30B2C_RETURN_CONTRACT_V25_2027-01-02.md`.

The child `sub_30B2C` returns 0 on count-2 validation failure and on the other-count fallback (which overwrites a prior generic-helper R0 with the stack-held zero status). Count-2/3 response-success branches return the generic `message_update_state` result; secondary response paths do likewise. Its nonzero-R4 `sub_2B792) route returns literal 10 or E2|0x80. Only explicit zero is within the outer state domain; all response/status classes described are out-of-domain. The conditional V24 reset does not normalize R0.


## 2027-01-02 V26 — State-6 selector-0x11 return contract

See `EL19A_PATH_B_SELECTOR11_SUB_30EF4_RETURN_CONTRACT_V26_2027-01-02.md`.

Both exits of sub_30EF4 propagate generic message_update_state R0: secondary FFFF8004=0x80 appends response byte 0x51 via sub_2B734; other secondary values use sub_30830 with R4=0x11/R5=0x12. Neither branch normalizes R0 into the 0–8 outer state range.


## 2027-01-02 V27 — State-6 selector-0x14 return contract

See `EL19A_PATH_B_SELECTOR14_SUB_2D0B4_RETURN_CONTRACT_V27_2027-01-02.md`.

`sub_2D0B4` temporarily calls sub_2B734 after appending 0x54, then loads R0=0x3A8 and uses it as the offset for an indexed store under FFFFA378. Its epilogue preserves R0, so the final State-6 return is the fixed literal 0x3A8 (not message_update_state). This is out-of-domain relative to outer states 0–8; its semantic remains unassigned.


## 2027-01-02 V28 — State-6 selector-0x1A return contract

See `EL19A_PATH_B_SELECTOR1A_SUB_2F470_RETURN_CONTRACT_V28_2027-01-02.md`.

The count-below-2 selector-`0x1A` child sub_2F470 has no valid 0–8 return: it returns generic message_state output on data/error response branches, 0x0A or E2|0x80 on the nonzero-R4 helper branch, or FFFF99E9|0x20 on the staged-0x83/status branch. The 845A bit7 branch is taken when the bit is clear (TST/BT/S at 0x2F494–0x2F498).


## 2027-01-02 V29 — State-6 selector-0x09 return contract

See `EL19A_PATH_B_SELECTOR09_SUB_2DE1C_RETURN_CONTRACT_V29_2027-01-02.md`.

The count-below-2 selector-`0x09` child sub_2DE1C has a common return epilogue reached only after sub_2B734 or sub_30830. Both preserve the generic message_update_state output, which is outside outer state values 0–8. No explicit state-valued override was identified.


## 2027-01-02 V30 — State-6 selectors 0x21 / 0x22 return contracts

See `EL19A_PATH_B_SELECTOR21_AND_SELECTOR22_RETURN_CONTRACT_V30_2027-01-02.md`.

Selector 0x21 is mixed: raw FFFF9BFF returns have bit 6 set (0x40–0x7F or 0xC0–0xFF) and are out-of-domain; a validation-error branch returns explicit 1; generic finalizers return out-of-domain message/SCI values. Selector 0x22 is out-of-domain on traced exits: generic message-state returns or the gated fixed 0x5AA override. No live execution or failure is inferred.



## 2027-01-02 V31 — State-6 selector-0xA3 return contract

See `EL19A_PATH_B_SELECTOR_A3_SUB_2F324_RETURN_CONTRACT_V31_2027-01-02.md`.

Selector 0xA3 / sub_2F324 has one completed exit through sub_2B734. The earlier sub_21BE4 call result is overwritten by the delay-slot literal R0=3. The final epilogue preserves generic message-state R0, outside outer states 0–8. No runtime event/failure inferred.



## 2027-01-02 V32 — State-6 selector-0x12 return contract

See `EL19A_PATH_B_SELECTOR12_SUB_2F6E8_RETURN_CONTRACT_V32_2027-01-02.md`.

Selector 0x12 / sub_2F6E8 splits between validation-error sub_30830 and success sub_2B734. Both return generic message-state R0 through one preserving epilogue, outside outer states 0–8. No runtime event/failure inferred.



## 2027-01-02 V33 — State-6 selector-0xA4 return contract

See `EL19A_PATH_B_SELECTOR_A4_SUB_2F864_RETURN_CONTRACT_V33_2027-01-02.md`.

Selector 0xA4 / sub_2F864 has generic message-state returns, the direct sub_2B792(R4=A4,R6=3) class (0x0A or FFFF82E4|0x80), and two fixed store-index returns (0x674 and 0x8D). All traced completed exits are outside outer states 0–8. No runtime event/failure inferred.



## 2027-01-02 V34 — State-6 selector-0xAC return contract

See `EL19A_PATH_B_SELECTOR_AC_SUB_2FEFC_RETURN_CONTRACT_V34_2027-01-02.md`.

Selector 0xAC / sub_2FEFC returns fixed 0x83C, generic sub_30830 message-state output, or fixed 0x372 after its final sub_2B734 response-builder call. All are outside outer states 0–8. No runtime event/failure inferred.



## 2027-01-02 V35 — State-6 selector-0x3B return contract

See `EL19A_PATH_B_SELECTOR_3B_SUB_308B0_RETURN_CONTRACT_V35_2027-01-02.md`.

Selector 0x3B / sub_308B0 routes through direct sub_2B734, nested sub_30AD4→sub_2B734, or sub_30830. The child and nested epilogues preserve R0; all traced completed exits propagate generic message-state output outside outer states 0–8. No runtime event/failure inferred.



## 2027-01-02 V36 — State-6 selector-0x27 return contract

See `EL19A_PATH_B_SELECTOR27_SUB_2FC6C_RETURN_CONTRACT_V36_2027-01-02.md`.

Selector 0x27 is mixed: subcommand 1 generic errors or explicit 1 success; subcommand 2 explicit 0 rejection or `FFFF82E2 | 8` accepted response (may equal 8); unsupported subcommand generic. Values 0, 1, and potentially 8 overlap outer numeric state range. No state semantics or runtime event inferred.



## 2027-01-02 V37 — State-6 selector-0xA0 return contract

See `EL19A_PATH_B_SELECTOR_A0_SUB_2D104_RETURN_CONTRACT_V37_2027-01-02.md`.

Selector 0xA0 / sub_2D104 returns generic sub_30830 output, call-specific sub_2B792 output (0x0A or FFFF82E4|0x80), or fixed 0x90 after response processing. All traced completed exits are outside outer states 0–8. No runtime event/failure inferred.



## 2027-01-02 V38 — State-6 selector-0x30 return contract

See `EL19A_PATH_B_SELECTOR30_SUB_2D450_RETURN_CONTRACT_V38_2027-01-02.md`.

Selector 0x30 / sub_2D450's common cleanup scans FFFF9BC0–FFFF9BCF: any nonzero preserves generic finalizer R0, all-zero forces fixed 0x24A. sub_2B18E error paths clear that scan region and therefore force 0x24A despite the helper's intermediate 0x27. All final classes outside 0–8. No runtime event/failure inferred.



## 2027-01-02 V39 — State-6 selector-0x31 return contract

See `EL19A_PATH_B_SELECTOR31_SUB_306D0_RETURN_CONTRACT_V39_2027-01-02.md`.

Selector 0x31 / sub_306D0 returns generic message-state output on zero/reject routes, raw table-resolved staged byte 2–12 (numeric overlap for 2–8), or fixed 0x41C on staged byte 1. No undocumented state semantics or runtime event inferred.



## 2027-01-02 V40 — State-6 selector-0x32 return contract

See `EL19A_PATH_B_SELECTOR32_SUB_30540_RETURN_CONTRACT_V40_2027-01-02.md`.

Selector 0x32 / sub_30540 returns generic sub_30830 or sub_2B734 output on rejection/response-builder routes, or direct `0x0A` / `U8[FFFF82E4] | 0x80` from nonzero-R4/R6=3 sub_2B792 when its status gates are clear. All traced completed returns are outside outer states 0–8. No state semantics inferred.



## 2027-01-02 V41 — State-6 selector-0x33 return contract

See `EL19A_PATH_B_SELECTOR33_SUB_2FB8C_RETURN_CONTRACT_V41_2027-01-02.md`.

Selector 0x33 / sub_2FB8C tail-routes valid 1–10/table hits to sub_2B734 and zero/range/sentinel failures to sub_30830. Per-value status gates alter a response flag only. Both helpers return generic message-state R0 outside outer states 0–8. No numeric state return identified.



## 2027-01-02 V42 — State-6 selectors 0x02 / 0x06 return contracts

See `EL19A_PATH_B_SELECTOR02_SELECTOR06_SUB_2DE04_SUB_2DE10_RETURN_CONTRACT_V42_2027-01-02.md`.

Both selector wrappers set their respective R4 argument (2 or 6), R5=0x11 in the JMP delay slot, then tail-JMP to sub_30830 without R0 normalization. Generic message-state return, outside outer states 0–8. No runtime event/failure inferred.



## 2027-01-02 V43 — Count-below-2 State-6 return-domain reconciliation

See `EL19A_PATH_B_STATE6_COUNT_LT2_PRIMARY_MAP_RETURN_DOMAIN_RECONCILIATION_V43_2027-01-02.md`.

All 20 direct-map entries and unmatched generic fallback are accounted for. Sixteen direct-map entries return only values outside outer states 0–8. Four have numeric overlap: selectors 0x21, 0x27, 0x34 and 0x31. The next bounded trace should connect only those four producers to their subsequent outer-state handlers; do not assign state meaning from integers alone.



## 2027-01-02 V44 — Outer-state 0–8 consumer map

See EL19A_PATH_B_OUTER_STATE0_TO8_RETURN_CONSUMER_MAP_V44_2027-01-02.md.

Raw child return values 0–8 are consumed by distinct outer branches: 0 State-0 gate; 1 sub_2C164 then 2; 2 parser/phase gates; 3 progression logic; 4 sub_2CFB8; 5 sub_2C220; 6 sub_2C2C0; 7 sub_31354; 8 progression-count gate to 7 or reset 0. This gives downstream control flow only; no semantic naming or live execution inferred.



## 2027-01-02 V45 — Outer State-0/1 handler effects

See `EL19A_PATH_B_OUTER_STATE0_STATE1_HANDLER_SUB_2C18A_SUB_2C164_V45_2027-01-02.md`.

Value 0 enters a gate; the set path calls sub_2C18A and commits 1. sub_2C18A selects SCI BRR 0x0F/0x40/0x3B from U32[FFFF8220]. Value 1 calls sub_2C164, which ORs SCR byte 0x70 and tail-enters shared loc_2C00E parser/progression reset; outer code then commits 2. Static only; no live SCI activity inferred.



## 2027-01-02 V46 — Outer State-4 consumer

See `EL19A_PATH_B_OUTER_STATE4_CONSUMER_SUB_2CFB8_STATUS_GATES_V46_2027-01-02.md`.

State-4 calls sub_2CFB8 but discards its R0; the parent evaluates FFFF82DC status bits. High-priority bits can commit state 8; other bit7/bit0/bit6/bit2 and checksum/progression routes retain 4 or commit 3/8. Selector-31 raw return 4 enters this multi-gate handler; no single outcome inferred.



## 2027-01-02 V47 — Outer State-2 admission gates

See `EL19A_PATH_B_OUTER_STATE2_ADMISSION_AND_CHECKSUM_GATES_V47_2027-01-02.md`.

Incoming numeric state 2 is gated by FFFF82DC status bits, U32[FFFF8220], sub_2BD18, and phase/header values. The path can retain 2, commit 3 for same-invocation State-3 handling, or reset to 0. sub_2BD18 is used as a predicate, not as a state return. Static only; no live transaction inferred.



## 2027-01-02 V48 — Outer State-3 progression fan-out

See `EL19A_PATH_B_OUTER_STATE3_PROGRESSION_FANOUT_V48_2027-01-02.md`.

State 3 selects 5 if U32[FFFF8220]=0; otherwise status bits may select 6, progression word FFFF8224=2 selects 8, and FFFF82DC+0x0B chooses retain-3 vs 6. State 5/6/8 handlers continue in the same outer invocation. Numeric value 3 has no one-to-one terminal meaning.

