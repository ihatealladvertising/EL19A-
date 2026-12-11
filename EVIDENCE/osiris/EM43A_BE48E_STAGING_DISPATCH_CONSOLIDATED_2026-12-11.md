# EM43A Osiris — `sub_BE48E` staging/dispatch, `BE6F0`/`01229A16`/`BFF90`, `BE64C` orphan audit (consolidated)

Date: 2026-12-11. Scope: EM43A tuned vs stock Osiris ROMs. This note consolidates
findings previously split across `EM43A_OSIRIS_PATCH_ISOLATION_2026-12-10.md`,
`EM43A_6500_SCI_CAN_DIAG_TRACE_2026-12-10.md`, and
`EM43A_6500_PATCH_XLINK_2026-12-10.md`, and reconciles them with
`OSIRIS_UPREV_RESIDENT_PROTOCOL_2026-12-01.md` (the file named as
`UPREV_RESIDENT_PROTOCOL` in the tasking). No ROM, listing, XML, WO, or
pre-existing evidence file is modified by this note.

## 0. Artifacts and method

| Artifact | SHA-256 |
|---|---|
| Tuned ROM `EM43A.OsirisROM.romdata.bin` (1,048,576 B) | `a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca` |
| Stock ROM `EM43A Back To Stock.OsirisROM.romdata.bin` (1,048,576 B) | `cabefd4be7cf13cfb8c81753cee830e0713a156d39487e3ab11f2636b885692c` |
| Tuned listing `EM43A.OsirisROM.romdata.bin.lst` (477,416 lines) | — |
| Stock listing `EM43A.bin.lst` (476,185 lines) | — |

Binary diff (authoritative enumeration) is in
`EM43A_OSIRIS_PATCH_ISOLATION_2026-12-10.tsv`: 166 contiguous ranges,
12,341 diff bytes, all ≥ `0x6500`. Patch envelope: banner
`BE3F0–BE423` (`MK-Ultra ROM Patch v 1.03 Copyright UpRev, LLC 2007\0`, 52 B incl. NUL — 51 B text),
code `BE424–BE70F` (748 B / 374 words). All listing citations below are tuned
unless marked stock. Byte-equality claims were verified directly against both
ROM images in this pass.

## 1. `sub_BE48E` staging map

Sole entry: slot `ROM[0x2FF50]`, tuned BE32 `0x000BE48E` (stock `0x00034214`),
loaded at `loc_2FF24`/`loc_2FF34` in OEM dispatcher `sub_2FCA4` and called at
`0x2FF38: jsr @r2` (tuned L52843–L52862). Aligned BE32 census, tuned ROM:
`BE424: [0x28880]`, `BE48E: [0x2FF50]`, `BE5DC: [0xBAA84]`, `BE6D0: [0xBE574]`
(patch-internal); `BE4D8/BE51E/BE578/BE64C/BE674/BE6F0/BE6E4`: none.
Unaligned census identical (1 occurrence each where present). Stock aligned
census for all four patch entry labels: none (region is `0xFF` filler).

Entry gates (`0xBE48E`, tuned L410696–L410746):

1. `r5 == 0x11` required, else tail-jump `jmp sub_34214` (stock default
   handler) with `r5` unchanged. Consequence: the `r5 = 0x10` dispatch path
   (§4) is a pure passthrough to stock behavior.
2. `U8[FFFF8003] == 0xA1` required (compare against literal `off_BE6E8 =
   0xFFFFFFA1`), else `r5 := 0x11; jmp sub_34214`.
3. Static enable byte `ROM[0xBE6E4] != 0` required (loaded via
   `BE6D0 + 0x14`), else `r5 := 0x12; jmp sub_34214`. Tuned `ROM[0xBE6E4] =
   0xFF`.

Op selector: `U8[FFFF8005]` (`r2 = FFFF8000`, `@(5,r2)`).

### Op1 (`FFFF8005 == 1`) — copy-out from caller pointer (`loc_BE4D8`, L410752–L410789)

- `slot = U8[FFFF8105]` (`GBR = FFFF8105` via `off_BE6C8`).
- Marker `0xE1` stored at `FFFF810A + slot`; payload base `FFFF810B + slot`.
- Source: BE32 assembled from `U16[FFFF8006]<<16 | U16[FFFF8008]`
  (L410767–L410771).
- Copies exactly 32 bytes (`r14 = 0x20`, loop L410775–L410782):
  `U32[FFFF8006] → FFFF810B+slot`.
- Then `sub_2F01E(r5 = 0x22)` (L410783–L410785), with `r4 = slot` preserved
  into the call (see §2 mode dispatch).

### Op3 (`FFFF8005 == 3`) — copy-out from static records (`loc_BE51E`, L410792–L410832)

- Same slot/marker staging as Op1.
- `rec = (U8[FFFF8006] & 3) << 5` (L410808–L410814); source =
  `0xBE6D0 + rec`, i.e. one of four 32-byte records at
  `BE6D0/BE6F0/BE710/BE730`.
- Copies exactly 32 bytes → `FFFF810B+slot`, then `sub_2F01E(r5 = 0x22)`.

### Op2 (`FFFF8005 == 2`) — copy-in from RX frame (`loc_BE578`, L410842–L410887)

- Same slot/marker staging.
- Destination: BE32 caller pointer assembled from `U16[FFFF8006]/U16[FFFF8008]`
  (unlike Op1/Op3, the pointer is the *destination*).
- Length `L = (U8[FFFF8000] & 0x3F) - 6` (L410862–L410865); if `L <= 0`
  (`cmp/pl` → `bf loc_BE5BC`) the copy is skipped.
- Else copies `L` bytes from `FFFF800A` (RX frame payload) to the caller
  pointer (loop L410871–L410878).
- Then unconditionally `sub_2F01E(r5 = 2)`.

Invalid selector (`FFFF8005 ∉ {1,2,3}`): `r5 := 0x12; jmp sub_34214`.

## 2. Downstream path `sub_2F01E → SCI TDR` (all outside the 166 diff ranges)

Verified in this pass by direct byte comparison: tuned == stock over
`sub_2F01E` (`0x2F01E–0x2F042`), `sub_2F042` drain, `sub_2F5DC`, `sub_2F700`,
`sub_2FAF0` (`0x2FAF0–0x2FB46`), `sub_2FC04`, and `sub_2FCA4` except the single
BE32 slot at `0x2FF50`. None of these addresses lies in any TSV diff range.

Frame builder `sub_2F01E(r5 = len)` (tuned L50224–L50244):

1. `r14 = extu.b(len)`; call `sub_2F700` (header writer, below) with
   `r5 = len`, `r4` = caller's value (for BE48E ops, `r4 = slot`).
2. Call `sub_2F5DC(r4 = len)`: sums bytes `FFFF810A[0..len-1]`, seeded with
   the listing immediate displayed as `IVECT1` (numeric value not separately
   verified in this pass), returns `extu.b(sum)` (L51195–L51216).
3. Appends checksum byte at `FFFF810A + len`; stores `len + 1` as
   `U16[FFFF820E]` (total frame length); calls `sub_2FAF0` to kick TX.

Header writer `sub_2F700` modes on `extu.b(r4)` (tuned L51419–L51503) —
this is why the BE48E `slot` byte behaves as a 1/2/3 mode:

- `r4 == 1`: `U8[FFFF810A] := len - 1` (delay-slot store at `loc_2F716`).
- `r4 == 2`: `U8[FFFF810A] := IVECT1`, `U8[FFFF810B] := len - 2`.
- `r4 == 3`: three-byte header at `FFFF810A..C` derived from RX frame bytes
  `U8[FFFF8000]/U8[FFFF8001]`, `U32[FFFF8220]`, and `U8[FFFF82DF]`
  (L51456–L51498); also stores `U8[FFFF8001]` to `FFFF2068+0x6DA`
  (L51499–L51502).
- other `r4`: no header bytes written.

Observed consequence (bounded — static only): for Op1/Op3 with `len = 0x22`,
the checksum lands at `FFFF810A+34`. With `slot = 1` the 32 payload bytes end
exactly at `+33`, so the checksum follows the payload. With `slot = 2/3` the
staging writes payload bytes up to `+34/+35`, and the appended checksum at
`+34` overwrites the last staged byte(s). The 35-byte TX frame sent from
`FFFF810A` is what the drain logic transmits regardless.

TX kick `sub_2FAF0` (tuned L52089–L52142): loads first queued byte
`U8[FFFF810A]`, stores it to `SCI_SMR1_B + 3` — with SCI1 base `0xFFFFF008`
(word `F008`, sign-extended), i.e. **TDR1 at `0xFFFFF00B`** (L52118:
`mov.b r0, @(3,r13)`). It then sets `U16[FFFF8210] := 1` (sent index),
clears SSR bit 7 (`@(4,r13) &= 0xFFFFFF7F`), and sets SCR bits
(`@(2,r13) |= 0x84`).

TX drain `sub_2F042` (tuned L50250–L50282): called from the SCI poller
`sub_2ED8C` at `loc_2EEAC` (L49960). Loads `U8[FFFF810A + U16[FFFF8210]]`,
stores to TDR (`@(3,r5)`, L50260), increments the sent index, and when the
index reaches `U16[FFFF820E]` sets `U8[FFFF82E7] := 0x1E` and sets the SCR
completion bit (`@(2,r5) |= 4`, L50274–L50277).

SCI register map used here (from listing operand comments, base
`SCI_SMR1_B = 0xFFFFF008`): `+2` SCR, `+3` TDR (`0xFFFFF00B`), `+4` SSR,
`+5` RDR (`SCI_RDR1_B = 0xFFFFF00D`). The named symbol `SCI_RDR1_B` has zero
code references in the tuned listing (RAM declaration only, L473206) — see
the bounded stop in §4.

## 3. `BE6F0–BE710`, `01229A16`, and the `BFF90–BFFFF` tail

### Static records at `BE6D0` (Op3 sources)

Tuned dump `0xBE6D0–0xBE70F` (stock is all `0xFF`):

```
0BE6D0: 55 50 52 56 00 00 00 02 ff ff ff 01 04 ff ff ff   "UPRV"
0BE6E0: ff ff ff ff ff ff ff ff ff ff ff a1 4f 53 52 53   (@BE6E4=FF, @BE6E8=FFFFFFA1, "OSRS")
0BE6F0: 00 00 e1 bc 00 00 e1 cc 00 00 dd 52 00 00 df 5d
0BE700: 00 00 e0 49 00 00 df a1 00 00 fa ec 00 00 df d9
```

Record 0 (`BE6D0–BE6EF`) is the `UPRV…OSRS` record containing the enable byte
at `BE6E4` and the `FFFFFFA1` literal at `BE6E8`. Record 1 (`BE6F0–BE70F`) is
eight aligned BE32s: `0000E1BC, 0000E1CC, 0000DD52, 0000DF5D, 0000E049,
0000DFA1, 0000FAEC, 0000DFD9`. Records 2/3 (`BE710/BE730`) are `0xFF` filler.

All eight record-1 values also occur as aligned BE32 data in the *stock* ROM
(e.g. `E1BC` at `0x463FC`, `E1CC` at `0x463F8`, `DD52` at `0x51628`, `DF5D` at
`0x51624`, `E049` at `0x2CE88/0x3B7F0`, `DFA1` at `0x2CE84/0x3B7EC`, `FAEC`/
`DFD9` at `0x68AE0…0x72510`); in the tuned ROM each gains exactly one extra
occurrence, at `BE6F0+4k`. In the tuned listing, `0x0000DFA1` and `0x0000E049`
resolve to named data (`byte_DFA1` L18033, `byte_E049` L18053, both referenced
from `sub_28926` tables); the other six resolve to unnamed low-ROM offsets.
**Bounded:** record 1 is copied verbatim into the TX payload by Op3 when
`U8[FFFF8006] & 3 == 1`; no consumer of the staged bytes beyond `sub_2F01E`
framing is traced, and the individual EA semantics are not established.

### `01229A16` census

Exactly two occurrences in the tuned ROM, both in the tail, none in stock:
`0xBFFC0` and `0xBFFE0` (unaligned search; aligned count agrees).
Neither occurs inside the patch envelope. Layouts (tuned):

```
0BFFC0: 01 22 9a 16 01 90 00 f0 ff …
0BFFE0: 01 22 9a 16 02 58 00 f0 00 04 ff …
```

i.e. a BE32 tag `0x01229A16` followed by a BE32 (`0x019000F0` /
`0x025800F0`) and, for the second record, `00 04`. This corrects any reading
that places `01229A16` inside `BE6D0` data: the listing's `dword` blob
rendering merges the regions, but byte offsets are unambiguous.
**Bounded:** tag semantics (candidate IDs / CRC fragments) remain unestablished;
the "not CRC-32" prior finding is retained without new evidence.

### Tail `BFF90–BFFFF` and the 22 Cluster-A pointers

Tuned tail (65 diff bytes vs stock; stock `BFF90–BFFFF` is all `0xFF`):

```
0BFF90: 08 10 18 20 28 30 38 40 48 50 58 60 68 70 78 80
0BFFA0: 08 10 18 20 28 30 78 80   (second copy of the ramp; full 16 B row identical)
0BFFB0: 74 ff 00 a0 ff ff …
0BFFC0: 01 22 9a 16 01 90 00 f0 ff …
0BFFE0: 01 22 9a 16 02 58 00 f0 00 04 ff …
0BFFF0: 16 ff 6e 9b 02 f8 ff 1e 01 00 01 00 ff fa ad ff
```

Cluster A (`0x6500–0x8000`, aligned BE32 slots) pointers into the tail —
22 total, re-verified this pass:

| Slot | → Target | Slot | → Target |
|---|---|---|---|
| `@007520` | `0BFFFD` | `@0078DC` | `0BFFF0` |
| `@007578` | `0BFF90` | `@0078E4` | `0BFFFE` |
| `@00757C` | `0BFFA0` | `@007914` | `0BFFE0` |
| `@0078BC` | `0BFFF2` | `@007918` | `0BFFE2` |
| `@0078C0` | `0BFFF3` | `@00791C` | `0BFFE3` |
| `@0078C8` | `0BFFF4` | `@007920` | `0BFFE4` |
| `@0078CC` | `0BFFF7` | `@007928` | `0BFFE6` |
| `@0078D4` | `0BFFF8` | `@00792C` | `0BFFE8` |
| `@0078D8` | `0BFFFA` | `@007960` | `0BFFC0` |
| | | `@007964` | `0BFFC2` |
| | | `@007968` | `0BFFC3` |
| | | `@00796C` | `0BFFC4` |
| | | `@007970` | `0BFFC6` |

Targets are unaligned byte-computed offsets (+0..+14 into each small record),
consistent with base+index table entries in the dead/inert Cluster-A data
structures (prior branch scans found no code reaching them; those scans are
inherited, not redone here). Cross-links re-verified this pass: Cluster A →
patch (`BE424–BE710`): **0** aligned hits; patch → Cluster A: **0**; patch →
pages `C0000`: exactly 2 (`@0BE480`, `@0BE6C0`, both `0x0C0000`).

## 4. Incoming dispatch census

### Caller chain

`sub_2ED8C` (SCI poller/state machine, tuned L49778–L50218; `GBR = FFFF8000`)
is the sole caller of both dispatchers:

- State `6` → `jsr sub_2FCA4` at `loc_2EFFA` (L50197–L50199), then state := 4.
- State `5` → `jsr sub_2FC04` at `loc_2EFDA` (L50175–L50177); afterwards, if
  `U8[FFFF8003] == 0xA1`, state := 4 (L50178–L50185).
- State `7` → `jsr sub_34F3C` (L50207–L50208).

RX frame validation inside `sub_2ED8C` before dispatch (via validator
`sub_2F5FC`, L51223+): frame checksums/lengths are read from `U8[FFFF8105]`
(RX length 1, summed over `FFFF8000[0..len1-1]`) and `U8[FFFF8106]` (RX
length 2, summed from `FFFF8003`); header checks accept
`U8[FFFF8001] ∈ {0x01, 0x10, 0x11}` with `U8[FFFF8002] == 0xFD` and
`U8[FFFF8003] == 0x81` on one path (L49813–L49836), and
`U8[FFFF8001] ∈ {0x10, 0xFE}` with `U8[FFFF8003] == 0x81` on another
(L49860–L49881); a third path requires `U8[FFFF8105] == 3` and
`U8[FFFF8001] ∈ {0x10, 0xFE}` (L50021–L50034). SCI status bytes are read from
the `FFFF82DC` block (L49868+).

### `sub_2FCA4` paths into `BE48E` (tuned L52442–L52871)

`r4 = U8[FFFF8003]` (service ID), `r5 = FFFF8000`. IDs `0x81`, `0x82`, `0x3E`
are handled early only when `U8[FFFF8444]` bits 7+6 are set. Then:

- **Passthrough:** `U8[FFFF8001] == 0xFE` → `loc_2FF34`: `r5 := 0x10`,
  `jsr BE48E` → immediately tail-jmp `sub_34214` with `r5 = 0x10`
  (stock-identical outcome; §1 gate 1).
- **Active:** fallthrough `loc_2FF24`: `r5 := 0x11`, `jsr BE48E`. Reached when
  the ID matches no handled case (`0xA3, 0x12, 0x14, 0x21, 0x22, 0xA4, 0xAC,
  0x3B, 0x27→sub_33640, 0x34+U8[FFFF8004]==0x83→sub_34510, 0x11, 0x1A, 0x30,
  0x02, 0x06, 0x09, 0x31, 0x32, 0x33, 0xA0→sub_30AE8`, `0xBF`, `0x37`, `0x36`
  all diverted earlier), including the `U32[FFFF8440] >= 2` alternate tail
  (`loc_2FE62`/`loc_2FEDC`). Inside `BE48E` this path additionally requires
  `U8[FFFF8003] == 0xA1`; all other unmatched IDs return via
  `sub_34214` with `r5 = 0x11`.

### Diagnostic ID census (`0xA1 / 0xA2 / 0x83 / 0x84`)

Immediate-compare census over ROM `0x2E000–0x36000` (tuned listing):

- **`0xA1`**: `sub_2FC04` dispatch (L52374: `FFFF8003 == 0xA1 → loc_30448`);
  post-dispatch state check in `sub_2ED8C` (L50179); `BE48E` gate (§1);
  one further site at `0x3511E` (L65662). `0xA1` is the UPREV/resident
  diagnostic service ID on both dispatchers.
- **`0xA2`**: **zero** occurrences in the subsystem range. No `0xA2` service
  dispatch exists in either dispatcher; bounded negative (immediate-operand
  census, both listings share this code byte-for-byte outside the slot).
- **`0x83`**: `sub_2FCA4` sub-ID check `U8[FFFF8004] == 0x83` under service
  `0x34` (L52633); plus sites at `0x2F94A`, `0x33066`, `0x33E76`, `0x3452A`,
  `0x34698`, `0x34CB8` (service-handler internals, not dispatcher entries).
- **`0x84`**: no dispatcher entry; sites at `0x30B6A`, `0x30CC2`, `0x33396`,
  `0x333B2`, `0x333BC`, `0x334AE`, `0x334B8` (handler internals). The `0x84`
  byte also appears as the SCR OR-mask in `sub_2FAF0` (L52134), unrelated to
  service IDs.

### Population of `FFFF8000+` — bounded stop

The RX frame buffer `FFFF8000` (header `8000/8001/8002/8003`, selector
`8005`, pointer `8006`, payload `800A+`) and the length/mode bytes at
`FFFF8105/8106` are consumed by `sub_2ED8C`/`sub_2F5FC`/`sub_2FCA4` as traced
above, but the byte-level RX fill was **not** isolated in this pass: the named
symbol `SCI_RDR1_B (0xFFFFF00D)` has no code references in the tuned listing,
and a register-tracking writer census produced only heuristic candidates
(register reuse across the large SCI subsystem defeated static def-use
tracking). **Bounded stop:** the setter that writes `U8[FFFF8105] ∈ {1,2,3}`
(mode for `sub_2F700`, staging offset for `BE48E`, RX length-1 for
`sub_2F5FC` — dual/triple use across phases) is likewise not isolated; only
the `== 3` consumer test at `loc_2EF14` (L50021–L50024) is cited. This does
not affect the staging/dispatch conclusions, which start from the populated
frame.

### Stock comparison

Stock hooks inside the diff ranges are exactly the three BE32 slots:
`0x28880: 0x81BDC → 0xBE424`, `0x2FF50: 0x34214 → 0xBE48E`,
`0xBAA84: 0x8375E → 0xBE5DC` (byte-verified). Everything around them —
`sub_2FCA4` dispatch logic, `sub_2FC04`, `sub_2F01E`, `sub_2F700`,
`sub_2F5DC`, `sub_2FAF0`, `sub_2F042`, `sub_2ED8C` — is byte-identical tuned
vs stock. In stock, the `r5 = 0x11` fallthrough and `r5 = 0x10` FE-header
paths both call `sub_34214` directly; the tuned patch intercepts only the
`r5 = 0x11 ∧ FFFF8003 == 0xA1 ∧ ROM[0xBE6E4] != 0` subset.

## 5. `sub_BE64C` orphan audit

`sub_BE64C` (tuned L410976–L410980) is a three-instruction getter:
`mov.l off_BE670, r4 ; mov.b @r4, r0 ; rts` (delay `and #2, r0`) — returns
`U8[FFFF2199] & 2`. It has no function header/xref line in the tuned listing.

Audit results:

- Tuned ROM: aligned BE32 refs to `0x000BE64C`: **0**; unaligned occurrences:
  **0**.
- Stock ROM: aligned refs **0**; unaligned **0**; bytes at `BE64C–BE673` are
  all `0xFF` (tuned bytes: `d4 08 60 40 00 0b c9 02 … ff ff 21 99`).
- Tuned listing text search for `BE64C`: only the body lines L410976–L410980
  and the shared literal-pool xref at `off_BE670` (L410989, co-referenced by
  `sub_BE5DC+2E`). No `bsr`/`jsr`/`bra` target, no DATA XREF into the entry.
- `EVIDENCE/osiris/` docs: `BE64C` appears only as an already-recorded orphan
  (isolation/xlink notes); no external caller is documented or found.

**Confirmed orphan** within binary+listing evidence: no direct, indirect,
literal-pool, or computed reference to `0xBE64C` exists in either ROM. A
runtime-computed entry (register arithmetic) cannot be excluded by static
census alone — retained as the standard bounded caveat, with zero supporting
evidence.

## 6. Reconciliation with prior notes

- `EM43A_OSIRIS_PATCH_ISOLATION_2026-12-10.md`: the 166-range/12,341-byte
  enumeration and slot inventory are reused unchanged. Its `BE48E` summary is
  superseded in two details now pinned to listing lines: (a) the `r5 = 0x10`
  (`FFFF8001 == 0xFE`) path reaches `BE48E` but passthrough-jmps to
  `sub_34214` at the `r5 == 0x11` gate; (b) the TX header/checksum framing is
  performed by OEM `sub_2F700`/`sub_2F5DC` inside `sub_2F01E`, keyed on
  `r4 = U8[FFFF8105]`, not by the patch.
- `EM43A_6500_SCI_CAN_DIAG_TRACE_2026-12-10.md`: the zero-hits result for SCI/
  CAN register literals inside diff ranges is consistent with this pass — the
  patch adds no register accesses; it reuses OEM queue/TDR machinery
  (§2) byte-identical outside the diff ranges. No CAN-path evidence exists in
  the diff ranges (retained).
- `EM43A_6500_PATCH_XLINK_2026-12-10.md`: A↔patch zero-link counts are
  re-verified (§3); the 22 tail pointers are re-enumerated with a complete
  slot table. `01229A16` is located exclusively at `0xBFFC0/0xBFFE0`, not in
  patch data.
- `OSIRIS_UPREV_RESIDENT_PROTOCOL_2026-12-01.md`: the resident-extension
  model (host sets up `FFFF8000+` frame, service `0xA1`, op selector at
  `FFFF8005`, staged TX via OEM queue) matches the traced dispatch; the
  present note adds the missing middle: `sub_2ED8C` state machine →
  `sub_2FCA4` fallthrough → `BE48E` ops 1/2/3 → `sub_2F01E` framing →
  TDR `0xFFFFF00B`.

## 7. Confirmed vs bounded stops

Confirmed (binary + listing evidence):

- Sole `BE48E` entry slot, both dispatch paths (`r5=0x10` FE-header
  passthrough; `r5=0x11` fallthrough), entry gates, op staging map with exact
  lengths/sources/destinations, downstream framing and TDR address
  `0xFFFFF00B`, byte-identity of all downstream OEM code.
- `BE6F0` eight BE32 values, record layout, stock co-occurrences; `01229A16`
  exactly two tuned occurrences; tail dump; 22 A→tail pointers; zero
  A↔patch links; `BE64C` zero references in both ROMs/listings.

Bounded stops (not established here):

- Byte-level RX fill into `FFFF8000` and the setter of `U8[FFFF8105]`
  mode/length (named-RDR1 zero refs; heuristic writer census inconclusive).
- `IVECT1` numeric value as used for the `sub_2F5DC` seed (listing immediate
  name only).
- Semantics of the eight `BE6F0` record-1 EAs and of the `01229A16` tag
  records; Cluster-A table readers (inherited inert classification).
- Runtime-computed entry into `BE64C` (no supporting evidence; not excluded
  by static census).
- `sub_2F042` invocation context beyond the `sub_2ED8C` poll site (interrupt
  vs polled delivery not distinguished here).

**Erratum (2026-12-11, audit `EM43A_CONSOLIDATED_AUDIT_2026-12-11.md` M7):** banner count in §0 corrected to 52 B incl. NUL (51 B text); patch span `BE3F0–BE70F` is 800 B with 756 diff bytes.
