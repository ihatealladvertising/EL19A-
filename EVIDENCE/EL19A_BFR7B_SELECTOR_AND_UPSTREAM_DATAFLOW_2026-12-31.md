# EL19A BFR7B selector and upstream dataflow — 2026-12-31

## Scope and identity

This is a bounded continuation of WO90375 against the stock `VERSA f501.bin` (FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`) and pinned annotated SH-2 listing (SHA-256 `148385bbec91f6a491dc403962836f709c2f273df9a17ec51f1dea5f7f4549`). No ROM, calibration, XDF, XML, LST or hardware changes were made.

## Executive result

The stock ROM has a real Channel 7B PWM output path to PB5/TO7B (established in the earlier BFR7B output note). The upstream command path is now better defined:

- `sub_AE6D6` supplies a 0/1 refresh qualification. Its return is captured in R14 at `0xAE67A`, before the separate `sub_AF290` call executes; it is not the array index passed to `sub_AF17A`.
- When the qualification is nonzero and subsequent gates pass, `loc_AE670` runs `sub_AEC4A`, `sub_AEC7C`, `sub_AEE10`, and `sub_AF014` to refresh slot 0; a zero qualification skips that refresh block.
- The scheduler copies `FFFF1D74` to `FFFF1D0A` after the callback sweep. The BFR7B writer consumes `FFFF1D0A`, i.e. the prior completed sweep's slot-0 byte.
- The only direct `sub_AF17A` callsite is `0xAE6C4`; its delay slot sets R4 to `IVECT1` (zero). Thus this callback passes index 0, reads `FFFF16E0`, and writes `FFFF1D74`. Generic index-1 code exists in `sub_AF17A`, but no second direct caller is established; an indirect caller remains possible.
- No measured-cam-angle minus target-angle error, PI integrator or other closed-loop angle calculation is established in this particular BFR7B chain. Its proven contents are environmental conditioning, qualification/state selection, supply-voltage normalization, a rate-presence fallback, and a timer compare write.

**Disposition:** confirmed, state-gated, timer-backed PWM command path; cam/VVT/IVT actuator identity and closed-loop cam-control role remain unproven.

## 1. Refresh qualification producer — `sub_AE6D6`, not `sub_AF290`

Callback `sub_AE670` invokes:

- PC `0xAE674`: `bsr sub_AE6D6`.
- PC `0xAE678`: `bsr sub_AF290`.
- PC `0xAE67A`: `mov r0,r14`, which is in the **BSR delay slot** of the call to `sub_AF290`. The delay-slot instruction executes before the callee; therefore it captures the return value left by `sub_AE6D6`, not a return value from `sub_AF290`.

This corrects the older synthesis statements that credited `sub_AF290` with supplying the refresh qualification. `sub_AF290` is a separate hysteresis/state updater using `U8[FFFF84BA]` (AN27-derived state) and ROM breakpoint `0x8457`; it also updates another rate-related state using `FFFF85A8` / ROM `0x8FCB`. It does not supply the R0 value captured at the call site.

### Return values and qualification

At entry, `sub_AE6D6` initializes a stack-local result to `IVECT1` (numerical zero in this SH-2 listing):

- `0xAE6E8–0xAE6EA`: `mov #IVECT1,r5`; `mov.l r5,@r15`.
- A qualified branch at `0xAE7A0–0xAE7A2` stores `1` instead.
- Later status checks can restore zero at `0xAE7D8–0xAE7DA` or `0xAE80C–0xAE80E`.
- `0xAE81E` returns the final stack-local value in R0.

The return value therefore defaults to **0**; **1** means the refresh qualification passed. The qualification includes:

1. `FFFF99F0.bit6` set (the clear-bit path exits to the default).
2. `sub_22918()` returns zero.
3. `sub_228F0(0xE1)` returns zero.
4. The byte `U8[FFFF84D4+0x56]` (`FFFF852A`, the module-voltage signal) lies within the two ROM byte bounds loaded from `0x8FDD` and `0x8FDC`.
5. `U8[FFFF860B].bit5` is clear and `U8[FFFF34C1+0xEC].bit3` is clear.
6. A second set of status checks involving `FFFF860B`, `FFFF34C1+0x57`, `FFFF34C1+0x36`, and the `FFFF1D83`-relative flags must not reject the branch.

At `0xAE81C`, the routine also records the qualification state in `FFFF1D87.bit2`. This is a refresh/mode qualification, not a measured cam-angle error comparison.

## 2. Generic AF17A slot argument and active callback consumer

`sub_AF17A` copies its caller's R4 argument into R14 and uses that byte as a four-byte index into the U32 array based at `FFFF1054+0x68C`:

- Index 0 reads `U32[FFFF16E0]` and writes the result to `FFFF1D74`.
- Index 1 would read `U32[FFFF16E4]` and write `FFFF1D75` if a caller supplied R4=1.

For the active `loc_AE670` callback, the direct call at `0xAE6C4` sets R4=IVECT1 (zero) in its delay slot. Consequently the callback takes index 0, reads `FFFF16E0`, and writes `FFFF1D74`; it does not consume `FFFF16E4`.

The post-sweep snapshot then copies `FFFF1D74→FFFF1D0A` and `FFFF1D75→FFFF1D0B`; `sub_AF538` consumes `FFFF1D0A`.

## 3. Slot-0 producer — exact temperature-conditioned construction

### Initialization

`sub_AE5C4` uses GBR=`FFFF1028` and initializes:

- `U32[FFFF13C0] = 0x00800000` at PC `0xAE5DC`.
- `U32[FFFF1700] = 0x00800000` via base `FFFF1054`, offset `0x6AC`, at PC `0xAE60C`.

It also writes neighboring fields at offsets `0x688`, `0x69C`, `0x6A0`, `0x6A8`, `0x6B3`, and `0x6B4`. It does **not** initialize either `FFFF16E0` (offset `0x68C`) or `FFFF16E4` (offset `0x690`).

**Runtime writer for this base:** callback `loc_AE670` calls `sub_AEE10` at PC `0xAE6BC`, with its delay slot setting R4 to `IVECT1`. `sub_AEE10` reads `U8[FFFF1000+0x12]` and centers it around `0x80`; it also uses `U8[FFFF84B4+6]` and `U8[FFFF859C+8]` in separate lookup/correction paths (including `sub_22C00` with ROM table `0xA452`, and `sub_22EFC` with ROM data at `0xE12C`). It combines intermediate fields at `FFFF16FC` (`FFFF1054+0x6A8`) and `FFFF16F0` (`FFFF1054+0x69C`), applies additional ROM/state-conditioned corrections, clamps the 24-bit result, and stores `U32[FFFF1054+0x6AC] = FFFF1700` at PC `0xAEFFA`.

Thus `FFFF1700` is a runtime-generated, multi-input base, not merely its `sub_AE5C4` startup seed. Its full physical meaning and the units/roles of the `FFFF1000+0x12`, `FFFF84B4+6`, and `FFFF859C+8` inputs remain unassigned. This closes the producer edge into `sub_AF014` without assigning an unsupported sensor or actuator label.

### Dynamic base at `FFFF13C0`

In `sub_AF014`, the dynamic base is recomputed from `U32[FFFF1700]`:

- Load `W = U32[FFFF1054+0x6AC]` at `0xAF106`.
- Subtract neutral `0x00800000` at `0xAF108`.
- Multiply by 128 through the sequence of shifts at `0xAF10C`, `0xAF110`, `0xAF112), and the `0xAF11A` delay slot.
- Divide by `ROM[0x8FC5] = 0x50 = 80) using `sub_21AC0`.
- Add the neutral `0x00800000`, clamp to unsigned 24-bit range, and store at `FFFF1054+0x36C = FFFF13C0` at `0xAF13A`.

In compact mathematical form (signed division/truncation as implemented by the helper):

`B = clamp24(0x00800000 + trunc(((W - 0x00800000) × 128) / 80))`.

### Temperature lookup and slot-0 result

`sub_AF014` then:

- Queries `U8[FFFF84B4+4] = U8[FFFF84B8]` at PC `0xAF13C`.
- Looks up the 8-byte curve `ROM[0x0F48E..0x0F495]` using `sub_22DF8` at `0xAF142`.
- The ROM bytes are `48 50 57 60 67 6B 71 83` (decimal 72, 80, 87, 96, 103, 107, 113, 131).
- Stores the lookup result byte at `FFFF1054+0x685 = FFFF16D9` at `0xAF14C`.
- Forms `(B - 0x00800000) + (y << 16)`, clamps it to `0..0xFFFFFF`, and writes **U32 slot 0** at `FFFF1054+0x68C = FFFF16E0` at `0xAF16E`.

The exact expression is:

`FFFF16E0 = clamp24((FFFF13C0 - 0x00800000) + (y << 16))`.

This corrects the simplified description in the earlier progress discussion: the implementation is **not** simply `(y-128) << 16`. The upstream base is dynamic and derives from `FFFF1700`; the curve result is added as `y<<16`. The curve is temperature-query-dependent, but its physical output unit and full system-level meaning remain unassigned.

## 4. Voltage normalization and the BFR-consumed byte

`sub_AF17A` uses its generic U32 slot argument together with `U8[FFFF84D4+0x56] = FFFF852A`. Its fixed-point calculations use coefficient `150` and `sub_21BE4` division operations, then saturate the resulting byte before writing the indexed state slot. The active `loc_AE670` caller passes index 0, so its output is `FFFF1D74`.

The existing EL19A signal scaling for `FFFF852A` is 0.08 V/count, so 150 counts correspond to 12.0 V. This is consistent with a nominal-12-V supply compensation of the selected command. It is not proof of a cam-angle sensor or feedback error.

For the active callback (R4=0), the path is therefore:

`FFFF1700 + 0x0F48E(FFFF84B8) → FFFF16E0 → supply-normalized FFFF1D74 → post-sweep FFFF1D0A → BFR7B`.

If another caller supplied R4=1, the generic AF17A branch would follow `FFFF16E4 → FFFF1D75 → FFFF1D0B`; no such caller is established, and BFR7B does not read `FFFF1D0B`.

## 5. Rate gate and separate hysteresis state

The BFR7B fallback still uses `FFFF85D0` as a nonzero/zero gate. Existing target work traces it to a saturating byte derived from the captured timer interval (`min(U16[FFFF8596] >> 6, 255)`). Its physical signal identity and unit remain unproven; do not call it RPM or cam speed. In the BFR fallback, nonzero selects compare `0x0339` and zero selects compare zero.

`sub_AF290` is separately responsible for AN27-based hysteresis and another rate-related state update. It is not the producer of R14's 0/1 refresh qualification.

## 6. Bounded negative results and remaining gaps

- `FFFF16E0` has a direct callback writer in `sub_AF014` at PC `0xAF16E`.
- `sub_AE5C4` does not initialize `FFFF16E0` or `FFFF16E4`; it initializes the upstream `FFFF1700` and neutral `FFFF13C0`.
- The callback functions in the bounded `sub_AE670` path do not show a slot-1 (`FFFF16E4`) producer. A literal-offset audit found no other `0x690` store based on `FFFF1054`; occurrences of `h'690` under other bases (notably `FFFF2150`) are unrelated. This is a bounded negative, not a proof that no computed alias, block copy or indirect writer exists anywhere.
- The BFR state flags `FFFF3620.bit3` and `FFFF1E6C.bit5` still have no established producer. A register-lifetime check disproved the apparent `sub_B3924` write to `FFFF3620`: the base pointer had been overwritten, and its store used a different structure.
- `FFFF1E6C.bit5` is read by `sub_AF484`; the other audited `FFFF1E63+9` occurrences are reads, not stores. An indirect/bulk producer is not ruled out.
- No external ECU board trace, driver-stage connection or controlled load is established.

### Corrected summary statements

1. Correct refresh-qualification producer: `sub_AE6D6`; not `sub_AF290`. The delay-slot move at `0xAE67A` captures the preceding call's return.
2. Correct slot-0 calculation: `clamp24((dynamic FFFF13C0 - 0x800000) + (curve_y << 16))`; not a plain `(curve_y-128)` correction.
3. Correct register-provenance result: `sub_B3924` is **not** an established writer of `FFFF3620`; the apparent offset-`0x0A` operation used a different base after R6 changed.

## Disposition

This closes the bounded upstream meaning of the **default slot-0 feed-forward command construction**, but does not identify the external actuator or establish a closed-loop VVT controller. WO90375 remains OPEN for the slot-1 producer/consumer, the mode-gate writers, the separate 0x0EEDE/0x0ADF2/0x0AF72 questions, and the remaining capture/adaptation and ignition dependencies.


## 7. 2026-12-31 correction — callback argument, refresh qualification and centered request path

This section supersedes the earlier interpretation in §2 that the `sub_AE6D6` 0/1 return is passed as the `sub_AF17A` slot index. The disassembly shows it is a refresh/path qualifier instead.

### Callback argument and active slot

- The callback entry is `loc_AE670`. It calls `sub_AE6D6` at `0xAE674`, then captures that return in `R14` in the delay slot of the following `bsr sub_AF290` at `0xAE67A`.
- At `0xAE69A–0xAE6B2`, the callback tests R14 and other state gates. When R14 is nonzero and the additional gates pass, it enters `loc_AE6B4` and runs `sub_AEC4A`, `sub_AEC7C`, `sub_AEE10`, and `sub_AF014` to refresh the slot-0 construction. When R14 is zero, that refresh block is skipped.
- The sole direct callsite to `sub_AF17A` found in the annotated disassembly is `0xAE6C4`. Its delay slot at `0xAE6C6` explicitly sets `R4=IVECT1` (zero). At `0xAF192`, `sub_AF17A` copies R4 to R14. Therefore this callback invokes `sub_AF17A` with index zero: it reads `U32[FFFF16E0]` and writes `FFFF1D74`. The earlier statement that this callback dynamically chooses `FFFF16E0` or `FFFF16E4` was incorrect.
- `sub_AF17A` contains generic indexed code that can address `FFFF16E4` / `FFFF1D75` when entered with a nonzero R4. However, no second direct callsite was found. An indirect caller is not ruled out. Treat `FFFF16E4` as an unresolved adjacent slot, not as the selector-1 output of this callback.
- The post-sweep copy and BFR consumer relationship remains: `FFFF1D74→FFFF1D0A`, `FFFF1D75→FFFF1D0B`; `sub_AF538` reads `FFFF1D0A`.

### Origin of FFFF1CA5 and FFFF1012

- `sub_AE5C4` startup initialization sets `FFFF1D76=0x80` via `FFFF1D12+0x64` at `0xAE5D8`; sets `FFFF1012` to `0x80` at `0xAE61C`, and initializes `FFFF1CA5` and `FFFF1CA6` to `0x80` at `0xAE624/0xAE626`. It also seeds `FFFF13C0` and `FFFF1700` to `0x00800000`.
- Runtime producer for `FFFF1CA5` is `sub_AE942`, called by `loc_AE670` at `0xAE68E`. It has multiple status/range-dependent paths. One path takes `U16[FFFF847A]`, shifts it right by two, clamps to a byte, and stores it to `FFFF1CA5` at `0xAE99C`. Other paths select or calculate a byte using ROM/RAM reference values, `FFFF859C` bytes, `FFFF84B4+6`, the lookup results at `FFFF1054+0x6B3/+0x6B4`, and associated status/correction inputs; the common store is at `0xAEA92`. The physical meaning and units of this output remain unassigned.
- `sub_AEC4A` is called at `0xAE6B4`; its delay slot at `0xAE6B6` sets `R4=IVECT1` (zero). It reads `U8[FFFF1CA5]`, reads `U8[FFFF1D12+0x64]` (that is `FFFF1D76`), and computes `clamp_u8(0x80 + FFFF1CA5 - FFFF1D76)` at `0xAEC4C–0xAEC72`. The `rts` delay slot at `0xAEC7A` writes the result to `FFFF1000+0x12 = FFFF1012`.
- The audited direct stores through the `FFFF1D12` base show the explicit `FFFF1D76` store in `sub_AE5C4` initialization; no separate runtime store to offset `0x64` was found. Under that bounded writer audit, the reference remains `0x80`, so this callback's `sub_AEC4A` result equals the current `FFFF1CA5` byte. This is not a global alias/bulk-copy absence proof.
- `sub_AEE10` then consumes `FFFF1012` as a centered byte by subtracting `0x80`. It also reads `FFFF84B4+6` and `FFFF859C+8` (not `FFFF84B4+8`) in its separate lookup/correction paths. The `sub_AE8CE` lookups at ROM maps `0xADF2` and `0xAF72` likewise use `FFFF859C+8` and write `FFFF1054+0x6B4/+0x6B3`.
- Corrected upstream path: `sub_AE942 → FFFF1CA5 → sub_AEC4A → FFFF1012 → centered input to sub_AEE10`; `sub_AEE10` also uses `FFFF84B4+6` and `FFFF859C+8` to generate `FFFF1700`, which feeds the already documented `sub_AF014 → FFFF16E0 → sub_AF17A(R4=0) → FFFF1D74 → FFFF1D0A → BFR7B` chain.

### Updated disposition

The `sub_AE6D6` return is a **refresh qualification**, not a slot-array index for this callback. The active direct callback path uses slot 0. The upstream request byte is generated by `sub_AE942`, normalized through the startup-neutral `FFFF1D76=0x80` reference in `sub_AEC4A`, then centered for `sub_AEE10`. This strengthens the feed-forward command lineage but still does not show measured cam angle minus requested angle, a PI accumulator, a named actuator, or a board-level load. The writers of `FFFF3620.bit3` and `FFFF1E6C.bit5` remain unresolved; WO90375 remains OPEN.


## 8. 2026-12-31 indexed-alias audit of the two unresolved gate bytes

A second pass expanded the producer search beyond literal absolute-address references. It examined byte/word/long stores through the known FFFF3614 / FFFF3616 pointer aliases, dynamic indexed forms, GBR-relative accesses, and the FFFF35C8 structure view.

### FFFF3620.bit3

- BFR7B reads the byte through FFFF3616+0x0A at 0xAF540, then tests bit 3.
- sub_C1C24 reads the same byte through FFFF35C8+0x58 at 0xC1D44, but tests bit 4, not bit 3. This is a second consumer of the byte, not a producer.
- sub_3C2FA reads FFFF3614+0x0C and tests bit 5; no write to that location is established in that routine.
- The indexed candidate in the loc_BAE96 diagnostic/status handler is not a write to FFFF3620: its direct FFFF3616 pointer at 0xBB5EE is used for a read at offset 7. Before the later store at 0xBB610, R6 is reloaded with FFFF34C1; the store uses index 0x8D and targets FFFF354E.
- sub_BCCCE initially reads FFFF3614, but its later indexed store uses R6 reloaded with FFFF2D2C; R0 is formed as 0x5D << 2 = 0x174, so the store at 0xBCD22 targets FFFF2EA0, not FFFF3620.
- sub_C1360 writes FFFF3614+0x0B = FFFF361F at 0xC137C; that is the adjacent byte immediately before FFFF3620, not the BFR gate byte.
- The earlier apparent write in sub_B3924 remains a false positive: R6 is overwritten with FFFF9A04 before the store at 0xB39AA, which targets FFFF9A0E. Likewise, the sub_3B2B0 word accesses use an adjusted base at FFFF3634, not FFFF3614, and therefore do not touch FFFF3620.
- No direct, indexed, or GBR-relative store resolving to FFFF3620 was found in the inspected annotated listing. The known reader at sub_C1C24 is explicitly a bit-4 test, so it must not be conflated with BFR7B bit 3.

### FFFF1E6C.bit5

- The BFR countdown routine sub_AF484 reads FFFF1E6C.bit5 as FFFF1E39+0x33 at 0xAF494.
- The alternate known read alias FFFF1E63+9 resolves to the same byte. The wider GBR-base sweep found no store resolving to that byte through the checked neighboring structure bases (including FFFF1E39, FFFF1E3C, FFFF1E44, FFFF1E54, FFFF1E58, FFFF1E5C, FFFF1E63, and FFFF1E6E).
- Other writes through nearby GBR bases in communication/status handlers target distinct bytes such as FFFF1EEF, FFFF1E73, FFFF1E75, or fields in other RAM structures. None of the instruction-resolved stores in this pass reaches FFFF1E6C.

### Disposition

The producer audit is now stronger than a literal-xref-only negative: it includes checked register-base indexed stores, known GBR-relative aliases, and review of the closest dynamic-store candidates. It remains a bounded negative, not proof that no indirect pointer, table-driven bulk copy, DMA-like transfer, or external initialization can ever affect either byte. Both gate-bit producers remain unresolved, and WO90375 remains OPEN.


## 9. 2026-12-31 slot-1 dispatch audit

- A complete text search of the annotated listing finds one direct call to sub_AF17A: the BSR at 0xAE6C4 in loc_AE670. Its delay slot sets R4=IVECT1 (zero).
- No additional BSR/JSR/JMP/BRA/BRAF operand resolves to sub_AF17A, and no named data-table entry to sub_AF17A was found in the listing.
- FFFF16E4 appears as an uninitialized RAM allocation in the data map. The only code path established to read it is the generic index-1 branch inside sub_AF17A, selected only if a caller supplies R4=1. The active direct caller supplies zero and reads FFFF16E0 instead.
- This is a bounded direct-call/reference negative. An opaque indirect dispatch or a relative/computed function pointer not symbolized in the listing cannot be ruled out. There is still no demonstrated producer or live consumer for the slot-1 result FFFF1D75/FFFF1D0B; BFR7B consumes FFFF1D0A.

## 10. 2026-12-31 global byte census, Path-B seed, and packet-directed write boundary for FFFF1E6C

### Global opcode-validated RAM access cross-reference

The corrected global byte/bit xref `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv` (blob `2e7771338842e6700874ca00bfafea5fe8f1ceee`, 22,308 rows; pinned-ROM opcode validation reported PASS for every row) contains eight accesses whose corrected effective address is exactly `FFFF1E6C`. All eight are **byte reads**; none is a byte, word, or longword write overlapping this address:

| PC | Function | Addressing / role |
|---|---|---|
| `0x39C38`, `0x39C70` | `sub_39B10` | Read through `FFFF1E63+9`; bit 7 tested |
| `0x65082` | `sub_6502C` | Read through `FFFF1E63+9`; bit 7 tested |
| `0x653F0` | `sub_65376` | Read through `FFFF1E63+9`; bit 6 tested |
| `0x6555C` | `sub_65548` | Read through `FFFF1E63+9`; bit 7 tested |
| `0x68508` | `sub_684DE` | Read through `FFFF1E63+9` |
| `0x68600` | `sub_685A6` | Read through `FFFF1E63+9`; bit 7 tested |
| `0xAF494` | `sub_AF484` | GBR=`FFFF1E39`, displacement `0x33`; same byte, bit-5 condition input; the xref associates the following instruction at `0xAF496` with a `0xDF` mask. That local mask operation is not a proven store-back to this RAM byte |

The adjacent-byte writes in this same cross-reference resolve to different addresses (including `FFFF1E61`, `FFFF1E62`, `FFFF1E6E`, and `FFFF1E6F`); none overlaps `FFFF1E6C`. This is a stronger direct/effective-address negative than the earlier local alias sweep, but it is still a static instruction-access index. It does not enumerate a runtime-computed destination for a generic packet-copy loop, nor does it prove that every opaque helper or transfer mechanism was modeled by the xref.

### Path-B reset seed

The pinned ROM selects Path B. In `sub_24EA8`, the Path-B reset sequence zero-fills the end-exclusive interval `[FFFF1000, FFFF2118)`. `FFFF1E6C` lies within this interval (`FFFF1E6C - FFFF1000 = 0x0E6C); therefore the byte, including bit 5, is **zero on completion of this reset fill**.

Source: `EVIDENCE/EL19A_FFFF1E6F_BIT6_FFFF1E77_BIT7_PATH_B_FIRST_PASS_V3.md`, §3 (Path-B selection and descriptor-driven startup zero-fill). This establishes the reset seed only. It does not imply that `FFFF1E6C` remains zero during later operation.

### Conditional packet-directed writer capability

A separate runtime-capable write path must be kept distinct from ordinary local control-state writers:

1. The Path-B SCI1 receive path stages a message through `sub_2B9A4` when its parser gates pass. The current corrected gate polarity is `FFFF8220 != 2`, `FFFF8212 != 6`, `FFFF82E3.bit3 = 0`, and `FFFF82E3.bit0 = 0`. The pinned Path-B setup and state/dispatcher trace make the route structurally possible; no live packet capture or accepted transaction is established.
2. In the state-5 command dispatcher, `sub_2B4A4` selects state 5 from current state 3 when `U32[FFFF8220] == 0`, then `sub_2C220` dispatches `U8[FFFF8003] == 0x34` to `sub_2C574`. The checksum helper `sub_2BD18` is an additive segmented framing check, not a demonstrated cryptographic/session authorization mechanism.
3. In `sub_2C574`, the delay slot at `0x2C57E` supplies `R4=0` to `sub_2BD74`. The handler therefore assembles a big-endian destination pointer from `FFFF8005..FFFF8008`, reads the byte count from `FFFF8009`, and copies payload beginning at `FFFF800A` through `sub_2BDA6`. The byte-copy helper checks source-index wrap but has no local destination-region/range check; the handler reads the destination back for comparison.
4. Consequently, a packet with destination bytes `FF FF 1E 6C` and count at least one could write its first payload byte to `FFFF1E6C`, including setting or clearing bit 5. This is a **conditional packet-directed write capability**, not a demonstrated accepted packet or a runtime observation.
5. There is a second state-5 `sub_2BDA6` callsite for outer selector `0x80`, subcommand `0x19`: it assembles a packet-supplied destination from `FFFF8006..FFFF8009`, takes length from `FFFF8005` (accepted values 1, 2, or 4), and copies payload from `FFFF800A`. It is another conditional arbitrary-destination capability, not evidence that this byte was selected.

Sources: `CONTROL/WO90391.md` (2026-12-31 caller, parser-gate and dispatch corrections); `EVIDENCE/EL19A_PATH_B_SERIAL_INGRESS_AND_COMMAND34_STAGING_TRACE_V2_2026-12-31.md`, §§2–5; and `EVIDENCE/EL19A_COMMAND34_STATE5_DISPATCH_AND_CHECKSUM_BOUNDARY_V1_2026-12-31.md`, §§2–5. Preserve the distinction between a target-side write capability, a valid/accepted request, and an observed runtime write.

### Updated disposition

- Path-B reset value of `FFFF1E6C`: **0**.
- Direct/effective-address access xref: **8 reads, 0 writes overlapping the target byte**.
- Ordinary local producer of `FFFF1E6C.bit5`: **not located**.
- Packet-directed write capability: **confirmed conditionally** through the state-5 copy handlers, subject to receive/parser/state and request-content conditions.
- Accepted packet naming `FFFF1E6C`, successful destination write, and later runtime value: **not observed / unresolved**.

The remaining producer question is therefore narrowed: do not repeat the fixed-address xref. Resolve whether an accepted Path-B state-5 request can actually supply `FFFF1E6C` as its destination (or whether an opaque copy/indirect path does so). Until then, do not claim that bit 5 is always clear, that it is set by an ordinary VVT routine, or that the conditional packet-copy capability was exercised. No ROM, calibration, XML/XDF, listing, or hardware changes.

## 11. 2026-12-31 sub_3458 phase-word mutation and State-5 reachability boundary

This section follows the timer-side sub_3458 callback because its accesses touch the separate Path-B phase/state word U32[FFFF8220]. It is not a producer for FFFF1E6C and must not be conflated with the State-5 command-copy handler.

### Caller and byte-address facts

- The current direct-call inventory identifies sub_36A6 as the only direct caller of sub_3458. It calls the routine with selector 1 at 0x37E8 (R4=1 in the delay slot) and selector 0 at 0x381A (R4=0 in the delay slot).
- timer1a_interrupt_handler calls sub_36A6 at 0x0E76. Thus the sub_3458 mutation below is in a timer-side callback path; the active relocated vector-slot mapping and live callback delivery are separate questions.
- sub_3458 locally establishes GBR=FFFF821C at 0x3468 and re-establishes the same base at 0x3616. Under that base, byte displacement +4 resolves to FFFF8220.
- Endianness matters: SH7058 is big-endian. FFFF8220 is the most-significant byte of the longword U32[FFFF8220]; it is not the least-significant byte. The same rule applies to byte FFFF821C within U32[FFFF821C].

### Exact linear RMW tail at 0x3630–0x3652

The pinned opcode/xref records and the archived bounded instruction checks establish this sequence when control reaches the tail:

| PC | Instruction | Effective effect on U8[FFFF8220] |
|---|---|---|
| 0x3630 | mov.b @(4,gbr),r0 | Read current most-significant byte |
| 0x3632 | and #0x7F,r0 | Clear bit 7 |
| 0x3634 | mov.b r0,@(4,gbr) | Store the bit-7-cleared byte |
| 0x3636 | mov.b @(4,gbr),r0 | Read updated byte |
| 0x3638 | and #0xBF,r0 | Clear bit 6 |
| 0x363A | mov.b r0,@(4,gbr) | Store the bit-6-cleared byte |
| 0x363C | mov.b @(4,gbr),r0 | Read updated byte |
| 0x363E | and #0xDF,r0 | Clear bit 5 |
| 0x3640 | mov.b r0,@(4,gbr) | Store the bit-5-cleared byte |
| 0x3642 | mov.b @(4,gbr),r0 | Read updated byte |
| 0x3644 | and #0xE7,r0 | Clear bits 4 and 3 |
| 0x3646 | mov.b r0,@(4,gbr) | Store the bits-4/3-cleared byte |
| 0x3648 | mov.b @(4,gbr),r0 | Read updated byte |
| 0x364A | and #0xFB,r0 | Clear bit 2 |
| 0x364C | mov.b r0,@(4,gbr) | Store the bit-2-cleared byte |
| 0x364E | mov.b @(4,gbr),r0 | Read updated byte |
| 0x3650 | or #0x02,r0 | Set bit 1 |
| 0x3652 | mov.b r0,@(4,gbr) | Store the bit-1-set byte |

The net transformation of the most-significant byte is:

U8'[FFFF8220] = (U8[FFFF8220] & 0x01) | 0x02.

Bit 0 is preserved; bits 7–2 are cleared; bit 1 is set. This is not a whole-longword write. If the other three bytes of U32[FFFF8220] remain zero, the resulting big-endian U32 is 0x02000000 or 0x03000000, depending on the preserved bit 0. Do not call this numeric U32 value 2 or 3.

The sequence is supported by the earlier bounded checks:
- CONTROL/ARCHIVE/2026-12-13/WO65728.md: first store at 0x3634 follows AND #0x7F; no intervening bit-7 restoration.
- CONTROL/ARCHIVE/2026-12-13/WO65740.md: the subsequent loads/masks/stores clear bits 5, 4, 3 and 2.
- CONTROL/ARCHIVE/2026-12-13/WO65752.md: OR #2 at 0x3650 is stored at 0x3652; the subsequent accesses widen to FFFF8221 / FFFF8228.
These bounded checks are reused; no new scanner or source modification was performed.

### Consequence for the Path-B State-5 gate

In sub_2B4A4, current U32[FFFF821C]==3 selects the State-5 dispatcher only when U32[FFFF8220]==0. Because the sub_3458 tail writes the first byte of that dword to a value with bit 1 set, the dword is nonzero after this update even when its other three bytes remain zero. Therefore, after this tail executes, the exact zero-phase condition for the State-3 → State-5 branch is false. This is a control-flow consequence of the byte write and big-endian layout; it does not prove that all State-5 entry paths are globally unreachable, because other writers can replace the U32 and the timer callback is conditional.

The distinct early loc_2B380 comparison against exact U32[FFFF8220]==2 is also not established by this byte update: with the other three bytes zero, the result is 0x02000000 or 0x03000000, not numeric 2. Do not conflate byte bit 1 with equality of the 32-bit value to 2.

The adjacent sub_3458 store at 0x3694 is also a byte write to FFFF821C, the most-significant byte of U32[FFFF821C]. Its R0 source is explicitly zero at 0x3690; the store is the delay slot of BSR sub_2C70 at 0x3692. This establishes only that the first byte is written with zero. It does not establish that the entire U32 state word is cleared or overwritten to zero. In particular, if the word is already represented as 00 00 00 03, this store leaves the numeric U32 value unchanged.

### Separation from the FFFF1E6C producer question

- No instruction in this sub_3458 RMW sequence writes FFFF1E6C.
- The associated FFFF8234 / FFFF801C descriptor path and loc_1D64 → sub_1C5C callback copy are a separate mechanism. sub_1C5C validates destination addresses within FFFF8500–FFFFBD00, which excludes FFFF1E6C. It is not the packet-directed State-5 sub_2BDA6 handler.
- This callback therefore contributes a State-5 reachability/phase-word condition, not a normal or service writer for FFFF1E6C.bit5.

### Updated disposition

- FFFF1E6C.bit5: no ordinary producer found; Path-B reset seed remains zero; the separate command-0x34 / selector-0x80-subcommand-0x19 packet-directed write capability remains conditional and not observed.
- sub_3458: conditionally modifies the big-endian MSB of U32[FFFF8220] to (old & 1) | 2, which makes that dword nonzero if the other bytes remain zero.
- State-5 selection: requires the exact U32 phase value zero in the State-3 branch; the sub_3458 byte update falsifies that condition after this callback tail runs, but does not prove global unreachability.
- The zero store to FFFF821C at 0x3694 is an MSB-byte store, not a demonstrated whole-U32 state clear.
- No ROM, calibration, XML/XDF, LST, tooling, or hardware changes. WO90375 remains OPEN.

## 12. 2026-12-31 State-5 selector reachability correction and phase reset writer

The latest Path-B ingress reconciliation supersedes the earlier inference that the existence of the State-5 selector-0x34 branch demonstrates an ordinarily reachable selector-0x34 copy transaction. The branch exists, but the observed ordinary state transition into State 5 carries selector 0x81.

### Corrected ordinary startup and state progression

The controlling source is EVIDENCE/EL19A_FFFF8566_WRITER_REACHABILITY_AND_SCI1_INGRESS_GATES_V2_2026-12-31.md (blob e40fc442e2d470074f0cb2dbe718c7445e96435a), which supersedes its V1 and the earlier interim reset/gate statements.

- Startup sub_275C clears U32[FFFF821C], U32[FFFF8220], FFFF8212, and FFFF82E3 in separate zero-fill spans. The State-6 0x80/0x08 fill starts at FFFF8478 and does not clear those parser fields.
- From outer state 0, sub_2B4A4 calls sub_2C18A and stores state 1 when FFFF82E0.bit5 is clear. State 1 calls sub_2C164, whose loc_2C00E path clears FFFF82E3.bit3 and FFFF8212 while preserving E3.bit0, then the caller advances outer state to 2.
- The ordinary SCI1 RXI1 parser requires U32[FFFF8220] != 2, FFFF8212 != 6, and E3 bits 3 and 0 both clear.
- The observed state-2-to-state-3 transition requires U32[FFFF8220]==0, the additive segmented checksum, and the header values FFFF8001 in {0x10,0x11,0x01}, FFFF8002==0xFD, and FFFF8003==0x81. It writes U32[FFFF821C]=3.
- When outer state is 3 and U32[FFFF8220]==0, the same sub_2B4A4 invocation immediately selects State 5. The command byte is still 0x81; sub_2C220 dispatches that selector to loc_2CBD8, which builds an outgoing response. It does not rewrite FFFF8003 to 0x34. The caller then moves to outer state 4 unless selector 0xA1.
- Therefore the observed ordinary parser path does **not** reach the State-5 0x34 copy arm. No other ordinary producer of outer state 3 paired with State-5 selector 0x34 has been established. The 0x34 arm remains a conditional code capability, not an evidenced normal accepted-session route.

The State-5 packet-copy semantics from §10 remain correct as a description of what the arm would do **if it were reached**: the destination is packet-supplied, payload is copied through sub_2BDA6, and that helper has no local destination whitelist. However, the stronger reachability claim is withdrawn: there is no evidence that an ordinary accepted Path-B request targeting FFFF1E6C reaches that arm. This makes the potential FFFF1E6C write more weakly grounded than a normal runtime writer.

### Whole-dword phase reset and unresolved writers

The corrected global xref EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv (blob 2e7771338842e6700874ca00bfafea5fe8f1ceee) identifies a longword store to U32[FFFF8220] in sub_33E90 at PC 0x33EC4. The register-lifetime evidence in CONTROL/ARCHIVE/2026-12-13/WO65632.md shows R2 loaded as immediate zero at 0x33E98 and retained through the subsequent stores; the effective base at 0x33EC4 is FFFF8220. Thus sub_33E90 contains a whole-dword zero writer for U32[FFFF8220]. The function-call inventory identifies sub_3188C as its caller and sub_2C164 as its callee. The outer loc_2B380/sub_2B306 path calls sub_3188C when U32[FFFF8220] equals exactly 2. This is a conditional phase-reset path, not proof of selector-0x34 reachability or a live reset event.

The same corrected xref identifies three additional longword writes to U32[FFFF8220] inside sub_2BEAC at PCs 0x2BF36, 0x2BF74, and 0x2BF92. Their source values and branch conditions were not resolved in this bounded pass. sub_2BEAC is called by loc_2B380 and separately by sub_31070; do not assign these stores zero, 2, or another phase value without tracing the relevant R0 value and branch path.

### Updated disposition for FFFF1E6C.bit5

- No ordinary local producer for FFFF1E6C.bit5 has been found.
- Path-B reset initializes the byte to zero.
- The fixed-address opcode-validated xref contains eight reads and zero writes overlapping FFFF1E6C.
- The State-5 packet-copy arm could write FFFF1E6C if selected in its packet-supplied destination, but ordinary selector-0x34 reachability is **not established**: the observed state-2-to-state-3-to-state-5 path uses selector 0x81 and returns a response.
- A separate U32[FFFF8220] zero writer exists via sub_33E90; three sub_2BEAC full-dword writes remain unresolved. These are phase/state dataflow questions, not FFFF1E6C writers.
- Do not describe the packet-directed copy as an observed or ordinarily reachable FFFF1E6C producer. Keep it as a conditional capability subject to an unproven alternate state-3/selector-0x34 source and an accepted request.

No ROM, calibration, XML/XDF, LST, tooling, or hardware changes.


## 13. 2027-01-01 — FFFF82E0.bit6 prerequisite and alternate-ingress audit

This section supersedes the unresolved phase-store wording at the end of §12. The phase-value producers are now resolved by `EVIDENCE/EL19A_PATH_B_FFFF8220_PHASE_PRODUCER_RECONCILIATION_V1_2026-12-31.md`: `sub_2BEAC` writes full-width `U32[FFFF8220]` values 1, 0/3, and 1 at PCs `0x2BF36`, `0x2BF74`, and `0x2BF92` respectively. Its phase table requires `U32[FFFF8224] == 2), the `FFFFF73E.bit1` port condition, and the recorded `FFFF82E5` counter bands. The phase-1 branch at `0x2BF36` is disabled in this ROM because `ROM[0x8405]=0x0C`; the later `0x2BF92` phase-1 branch remains conditional on counter `0x30..0x34`.

### Bit-6 gate audit

The transition that advances `U32[FFFF8224]` from 1 to 2 tests `FFFF82E0.bit6` at `0x2BEDA–0x2BEDE`. When set, `sub_2BEAC` clears it at `0x2BEEA`, clears the progression counter byte `FFFF82E5), and advances the dword state. The phase table is therefore downstream of a bit-6 activation prerequisite.

The corrected global xref `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv` (blob `2e7771338842e6700874ca00bfafea5fe8f1ceee`) was re-read for all access spans overlapping `FFFF82E0`: 28 rows, all byte-width, with 11 explicit byte stores and no overlapping word/longword access. The store effects reconcile as follows:

- `sub_2B4A4` at `0x2B560`, `0x2B5A4`, `0x2B64E` changes bit5 and/or bit4 while preserving bit6.
- `sub_2B88A` at `0x2B89E`, `0x2B8E6` sets/clears bit7; bit6 is preserved.
- `sub_2B9A4` at `0x2B9D6`, `0x2B9F0`, `0x2B9F6`, `0x2BB5E` changes bits4, 3, or 1, not bit6.
- `sub_2BEAC` at `0x2BEEA` clears bit6; it is not a setter.
- `sub_2C1E8` at `0x2C202` changes bit4, not bit6.
- Two memory-operand RMW instructions are present in the xref as read-classified rows rather than store rows: `AND.B #0xDC` at `0x2C022` and `OR.B #0x10` at `0x2C036`, both resolving to `FFFF82E0` under GBR `FFFF82D4`. The AND mask retains bit6; the OR sets bit4 only. Neither is a bit6 setter.

Two nearby bit-6 writes are to different bytes and must not be conflated with the gate: `0x2BA44–0x2BA46` sets `FFFF82E1.bit6`, and `0x306B0–0x306B6` sets `FFFF82E3.bit6`. Neither writes `FFFF82E0.bit6`.

### Alternate SCI1 branch

When `U32[FFFF8220] == 2`, `INT_SCI1_RXI1` diverts to `sub_33D30` rather than the ordinary `sub_2B9A4` parser. Its only indexed-xref access to `FFFF82E0` is the read at `0x33D3E`, with bit7 tested at `0x33D40`. The call summary shows `sub_33D30 → sub_33E3C → sub_33EDA`; the indexed writes in those functions target the separate `FFFF8460..FFFF846C` status block and other `FFFF3A6C/FFFF3B90` fields. This alternate receive/error branch does not provide the missing `FFFF82E0.bit6` set.

A superficially similar bit-6 setter appears in the separate EM43A/Osiris `sub_2F16E` evidence, but that is not the pinned f501 handler. EL19A's SCI1 RXI1 entry is at `0x2B82C`; the EM43A routine is not transferable evidence for this target.

### Remaining conditional copy boundary

The Path-B `sub_2BDA6` helper remains a packet-destination writer with no local destination whitelist. It could write `FFFF82E0.bit6` if a caller were reached with that destination and a suitable payload. However:

- The `0x34` receive format consumes `U32[FFFF8220]` phase 1 or 3 for its two-byte header; those phases are downstream of the `FFFF82E0.bit6` prerequisite.
- The ordinary observed State-5 entry carries selector `0x81` and dispatches an outgoing response; no ordinary outer-state-3 producer for the State-5 copy selectors `0x34` or `0x80/0x19` has been established.
- The separate service copy `sub_1C5C` is range-limited to `[FFFF8500, FFFFBD00)` (actual upper bound `FFFFBD00`), so it excludes `FFFF82E0`.

Accordingly, no ordinary target-side 0-to-1 producer for `FFFF82E0.bit6` is identified. Packet-directed writing remains a conditional capability requiring an unproven route and an accepted transaction; it is not an observed bootstrap. The `FFFF1E6C.bit5` producer question remains OPEN: no ordinary writer has been found, and the possible packet-copy explanation remains conditional rather than a demonstrated runtime producer.

No ROM, calibration, XML/XDF, A2L, LST, tooling, or hardware changes.


## 14. 2027-01-01 — Corrected FFFF82E0.bit6 producer: sub_2B88A

This section **supersedes the §13 conclusion** that no ordinary fixed-address producer for `FFFF82E0.bit6` had been identified. The previous 28-row exact-effective-address census remains correct for its scope, but it omitted unresolved indexed instructions until their R0 values were resolved from the pinned Stage-16 listing.

### Exact setter and effective address

The original unresolved xref `EVIDENCE/WO65118_ram_byte_bit_xref_unresolved.tsv` (blob `9561c1abb75e213815a2efaab115e1ecf945930b`) contains PC `0x2B8B8` as `index_not_provable`, instruction `or.b #h'40, @(r0,gbr)`, with GBR base `FFFF82E0`. The pinned Stage-16 listing resolves it:

- `sub_2B88A` sets GBR to `FFFF82E0` at `0x2B88C–0x2B88E`.
- At `0x2B8B6`, bytes `E0 00` decode as `MOV #0,R0` (the listing's `IVECT1` immediate-zero alias).
- At `0x2B8B8`, bytes `CF 40` execute `OR.B #0x40,@(R0,GBR)`.
- Therefore the exact effective destination is `FFFF82E0 + 0 = FFFF82E0`, and this instruction sets **bit 6 of the byte at FFFF82E0**.

This is a fixed, instruction-resolved software setter—not a packet-supplied destination hypothesis.

### Setter qualification

The setter is conditional. In the same function:

1. SCI status byte `SCI_SMR1_B+4` is read at `0x2B894`; `TST #0x38` at `0x2B896` and `BT/S loc_2B8E4` at `0x2B898` mean the setter arm requires `(SSR1 & 0x38) != 0`.
2. The function then tests `SSR1 & 0x10` at `0x2B8A2`; `BT loc_2B8D8` means bit `0x10` must be clear to continue to the setter.
3. It reads `PCIOR_W+4` at `0x2B8A8`; `TST #2` followed by `BF loc_2B8D8` at `0x2B8AC–0x2B8AE` means bit `0x0002` must be clear.
4. Before the bit-6 OR, it sets R0=3 and executes `AND.B #0xFE,@(R0,GBR)` at `0x2B8B4`, clearing `FFFF82E3.bit0`. It then sets R0=0 and performs the bit-6 OR at `0x2B8B8`.

The function subsequently consults `FFFF8212` and `FFFF82E3.bit3` to choose whether to perform additional SCI/state cleanup. Do not assign a broader physical or protocol meaning to the status/port conditions beyond these exact tests.

### Caller and phase-generator connection

- `INT_SCI1_RXI1` calls `sub_2B88A` at `0x2B83E`, before its separate `U32[FFFF8220]`, `FFFF8212`, and `FFFF82E3` parser gates at `0x2B842–0x2B86E`. The first ISR instruction also carries the `INT_SCI1_ERI1` vector comment; retain the observed common entry rather than assuming a distinct independent service.
- The current call summary (`EVIDENCE/WO65120_function_call_summary.tsv`, blob `1bd318b15fa540ed5b629723c7f4618517db302f`) lists `INT_SCI1_RXI1` as the direct caller of `sub_2B88A`.
- `sub_2BEAC` tests this exact bit at `0x2BEDA–0x2BEDE` when `U32[FFFF8224] == 1`. If set, it clears bit6 at `0x2BEEA`, writes its associated status/counter bytes, and advances `U32[FFFF8224]` to 2.
- The main wrapper `loc_2B380` calls `sub_2BEAC` at `0x2B39E`; the periodic `sub_31070` route calls it at `0x31274` after its own `FFFF8440==5`, `FFFF82E0.bit1`, and local-counter gates. Thus the SCI1 ISR setter is connected statically to both known opportunities to consume the flag and advance the phase-generation progression.

This resolves the missing **static producer** for the prerequisite to the `sub_2BEAC` phase table. It does not prove that SSR1 and PCIOR conditions occur in a live ECU, that `U32[FFFF8224]` reaches state 1 at the relevant time, that the counter reaches a phase band, or that a selector-0x34 packet is accepted and copied.

### Updated disposition

- `FFFF82E0.bit6`: ordinary target-side producer **FOUND** at `sub_2B88A@0x2B8B8`, with the conditional gates above. The prior no-writer conclusion in §13 is withdrawn.
- `U32[FFFF8220]` phase-1/phase-3 producer: already resolved in the preceding phase-producer report; this section closes its previously missing bit-6 activation prerequisite at the static dataflow level.
- `FFFF1E6C.bit5`: still has no ordinary producer identified. The `sub_2B88A` setter targets `FFFF82E0`, not `FFFF1E6C`; no new BFR7B selector-bit writer is established.
- Packet acceptance, target-specific copy, alternate poller execution, and any flash handoff remain unobserved.

No ROM, calibration, XML/XDF, A2L, LST, tooling, or hardware changes.


## 15. 2027-01-01 — Poller path correction and FFFF1E6C bulk-clear / copy reachability

This section supersedes the remaining unresolved portions of §14 concerning FFFF1E6C.bit5, and corrects the earlier poller description that called the 0x80/0x08 setup a State-6-dispatcher route and reversed the FFFF860D.bit5 branch polarity.

### Exact command-dispatch entry and branch polarity

- The dispatch-index-5 branch at 0x2B6F0–0x2B6F8 calls sub_2C220 when R6==5. The separate dispatch-index-6 branch at 0x2B710–0x2B718 calls sub_2C2C0; it is not the 0x80/0x08 entry.
- sub_2C220 examines FFFF8003. Selector 0x80 enters its two-byte subcommand path; second byte FFFF8004==0x08 branches to loc_2C634 at 0x2C296–0x2C29A.
- At loc_2C634, TST #0x20 / BT loc_2C652 at 0x2C640–0x2C644 means FFFF860D.bit5 SET takes the full setup and polling path. Bit5 clear calls sub_2C6DA with R4=0x80 and returns without entering sub_2C74E.
- The callback-slot-3 writer recorded in the SCI1 ingress-gate report sets FFFF860D.bit5 for selected FFFF2F14 classes 2/3/4 and clears it for other classes. This remains a state-class gate, not established authentication.

### Both exact bulk-clear intervals

The full branch uses the pointer table at ROM 0x13AFC–0x13B1C:

| Loop | Start pointer | End pointer | Store behavior |
|---|---|---|---|
| 0x2C690 loop | MEM[0x13B00] = FFFF8478 | MEM[0x13B1C] = FFFFB614 | MOV.L 0,@R2; add 4 until end |
| 0x2C6A8 loop | MEM[0x13B08] = FFFF1000 | MEM[0x13AFC] = FFFF3B86 | MOV.L 0,@R2; add 4 until end |

Consequences:

- FFFF1E6C is 4-byte aligned and lies inside [FFFF1000, FFFF3B86). The second loop therefore writes a zero longword at FFFF1E6C, clearing FFFF1E6C.bit5 (and its three adjacent bytes) during the full 0x80/0x08 setup.
- FFFF860D is inside the first interval, so the gate byte is itself cleared by the full setup after it has been tested. This is a consumable setup flag.
- FFFF8000 message-buffer storage, FFFF8220/FFFF8224 phase/progression fields, and FFFF82E0 are outside both intervals. This fill therefore does not erase the staged 0x80/0x08 header or the phase/bit6 fields used by the subsequent receive chain.

This is a conditional ordinary software zero-writer to the BFR7B selector byte. It was absent from the fixed-address RAM xref because the destination is produced by a bounded pointer loop.

### Bootstrap framing versus the later selector-0x34 framing

The pinned listing resolves a useful non-circular framing distinction in sub_2B9A4:

- When the first header byte staged at FFFF8003 is 0x80, the state-1 receive path sets the header length to 2 at 0x2BA8E–0x2BAC6 without requiring U32[FFFF8220] to be 1 or 3. Thus the bootstrap 0x80/0x08 command can be framed while the phase word is still at its zero/initial state (provided the general RXI1 gates pass).
- For other two-byte headers, the routine checks U32[FFFF8220]==3 or ==1 and then accepts the special first-byte set including 0x34 at 0x2BA9A–0x2BAB2. The later selector-0x34 payload command therefore still requires the phase-1/phase-3 framing state.

The phase prerequisite is now statically connected to the ISR-side setter found in §14: INT_SCI1_RXI1 calls sub_2B88A before its parser gates; when its status/port conditions pass, sub_2B88A at 0x2B8B8 sets FFFF82E0.bit6. sub_2BEAC consumes that bit when U32[FFFF8224]==1, then its subsequent counter/port-gated progression writes phase values 1 or 3. This removes the apparent selector-header circularity at the static framing level, but does not prove the required live sequence.

### PCDR gate correction and unresolved transition

The earlier shorthand PCIOR_W+4 is clarified to the actual register address: the base literal is FFFFF73A (listing symbol PCIOR_W), and displacement +4 reads FFFFF73E, which the pinned listing labels PCDR_W.

- The sub_2B88A bit6 setter proceeds only when PCDR_W.bit1 is clear.
- The sub_2BEAC U32[FFFF8224]==0 branch advances the progression state to 1 only when PCDR_W.bit1 is set.
- The later U32[FFFF8224]==2 branch also tests this same PCDR bit before its counter-band progression.

Do not relabel this as a port-direction register or assign a physical signal. The direction/configuration and runtime source of PCDR_W.bit1, and the transition between the set and clear conditions required by the progression, remain unresolved. The phase bridge is target-static but gated by this unresolved port-data state.

### Connected second-poller copy route and BFR7B consequence

- The full loc_2C634 path calls sub_2C74E at 0x2C6CC.
- sub_2C74E temporarily enables SCI1 RE/RIE at 0x2C7A2, clears them at 0x2C81C, then validates the received buffer and dispatches selector FFFF8003==0x34 to sub_2C574 at 0x2C90A–0x2C910.
- In this poller call path, sub_2C574 supplies R4=0 to sub_2BD74 via its delay slot. Destination is the big-endian U32 at FFFF8005..FFFF8008, count is FFFF8009, and payload begins at FFFF800A. The byte-copy helper sub_2BDA6 has a source-index wrap guard but no destination-range whitelist.
- Therefore a selector-0x34 message carrying destination FFFF1E6C, count at least one, and a payload byte with bit5 set is a statically supported conditional variable-destination writer to the BFR7B selector bit. The same route can target other RAM. It is not an observed accepted packet or runtime write.

### Updated disposition

- FFFF1E6C.bit5: conditional bulk-clear writer FOUND through loc_2C634; conditional packet-directed 0-to-1 capability FOUND through sub_2C74E → sub_2C574 → sub_2BDA6; no ordinary fixed-address 0-to-1 setter has been identified.
- The selector-0x34 route is no longer only an unconnected hypothetical copy helper: its setup/poller call chain and phase-framing prerequisite are statically connected. It remains conditional on FFFF860D.bit5, RXI1 gates, the SCI status/PCDR state, phase progression/counter bands, checksum and a packet-supplied destination/payload.
- No received transaction, target address FFFF1E6C, payload byte, or live execution is observed. Do not label the bit's physical purpose from this command capability.
- The exact-address direct xref negative (8 byte reads, 0 fixed-address stores) remains correct for its scope; it does not enumerate these range-loop or computed-destination writes.

No ROM, calibration, XML/XDF, A2L, LST, tooling or hardware changes.


## 16. 2027-01-01 — sub_2B88A SSR1 bit-4 polarity correction

This section supersedes the statement in §14 that the sub_2B88A setter requires SSR1.bit4 clear. That polarity was reversed.

The pinned instructions resolve the actual condition:

- At 0x2B896, TST #0x38,R0 followed by BT/S loc_2B8E4 at 0x2B898 exits the setter arm when all bits in mask 0x38 are zero. Reaching the setter arm therefore requires (SSR1 & 0x38) != 0.
- At 0x2B8A2, TST #0x10,R0 followed by BT loc_2B8D8 at 0x2B8A4 exits the setter arm when bit 0x10 is zero. Reaching the setter arm therefore specifically requires SSR1.bit4 == 1.
- At 0x2B8AC, TST #2,R0 followed by BF loc_2B8D8 at 0x2B8AE exits when PCDR_W.bit1 is nonzero. Reaching the setter therefore requires PCDR_W.bit1 == 0.
- Only after those branches does the code clear FFFF82E3.bit0 and execute OR.B #0x40,@(R0,GBR) at 0x2B8B8, setting FFFF82E0.bit6.

Because SSR1.bit4 set also makes the earlier 0x38 mask nonzero, the first condition is logically implied by the second for this path; retain both instruction tests in the evidence trail. Do not infer a specific error category or physical cause from the mask without separate status-register evidence.

The corrected setter gate is therefore: SSR1.bit4 set and PCDR_W.bit1 clear (with the preceding 0x38 test also passing). The ISR call edge, FFFF82E3.bit0 clear and sub_2BEAC progression connection remain unchanged. No live status/port observation is available.


## 17. 2027-01-01 — Explicit FFFF860D.bit5 poller polarity

For the conditional FFFF1E6C bulk-clear described in §15, the full loc_2C634 branch is selected when **FFFF860D.bit5 is clear**. At 0x2C642–0x2C644 the code performs TST #0x20,R0 followed by BT loc_2C652. Since TST sets T on a zero masked result and BT branches when T=1, clear bit5 enters the full two-range fill and SCI1 poller; set bit5 takes the short response path. The full fill clears FFFF860D itself after testing it.

This explicitly supersedes any interpretation elsewhere in this evidence file that bit5 set enables the full branch. The sub_2B88A SSR1.bit4 gate remains **set**, not clear, as corrected in §16.


## 18. 2027-01-01 — Bounded PCDR_W.bit1 writer audit

The phase bootstrap and ISR-side setter read the same port-data bit with opposite prerequisites:

- sub_2BEAC advances progression U32[FFFF8224] from 0 to 1 only when (PCDR_W & 0x0002) is nonzero.
- sub_2B88A reaches its FFFF82E0.bit6 setter only when (PCDR_W & 0x0002) is zero.

A targeted review of the pinned Stage-16 listing's resolved PCIOR_W literal-base population was performed to see whether ordinary software explains the transition.

### Fixed-base inventory

- The listing contains 19 CODE references that load a base literal annotated PCIOR_W=FFFFF73A. The effective PCDR_W word is base+4=FFFFF73E.
- Eleven of those code paths write the PCDR_W word. Each reads the current word, ANDs with immediate 0xEF, then writes the result back. This clears bit4 and preserves bit1; none sets or clears bit1.
- The remaining relevant code references read PCDR_W and test bit1 or other status bits. The Path-B tests at 0x2B8A8, 0x2BEBE, 0x2BF06 and 0x2BFE8 are among these reads. The 0x46B6, 0x48A6 and 0x48F4 contexts also read/test bit1 without writing it.
- The 0x5D79E helper writes a different port register base (PBIOR_W=FFFFF730), not PCDR_W. Do not count that as a PCDR bit1 writer.
- Textual LST searches found no separate h'F73E literal or additional code symbol reference directly named PCDR_W beyond its register-map declaration; the identified code accesses use FFFFF73A plus displacement four.

### Disposition and method limit

No ordinary 0-to-1 or 1-to-0 software writer for PCDR_W.bit1 is found in the resolved FFFFF73A fixed-base population. All 11 identified PCDR_W stores preserve bit1. Consequently, the observed state transition required between the progression-state-0 gate and the sub_2B88A setter remains unexplained by these direct routines.

This is a bounded fixed-literal-base result, not a global absence claim. Computed pointers, opaque transfer/copy paths, peripheral hardware updates and external electrical state are not excluded. Do not infer a physical pin, signal, direction or subsystem from the PCDR_W label alone. No live ECU observation was made.


## 19. 2027-01-01 — SCI1 FER identity of the FFFF82E0.bit6 setter gate

This section refines §14's status-register interpretation using the SH7058 hardware manual.

In sub_2B88A, the listing loads SCI register base FFFFF008 (label SCI_SMR1_B) at 0x2B890. The byte read at 0x2B894 is offset +4, i.e. SSR1 at FFFFF00C. The target then:

- tests SSR1 mask 0x38 at 0x2B896; if zero, BT/S takes the early loc_2B8E4 branch and the bit6 setter is not reached;
- tests SSR1 mask 0x10 at 0x2B8A2; if zero, BT takes loc_2B8D8 and bypasses the setter;
- therefore the setter arm specifically requires SSR1.bit4 set.

The Renesas SH7058 hardware manual identifies SSR1.bit4 as **FER (Framing Error)**. FER=1 means SCI receive detected an invalid stop bit; the manual states that serial receiving cannot continue while FER remains set. The first 0x38 test is redundant once FER is required, but remains an actual instruction-level gate in the trace.

With FER set, the setter still requires PCDR_W.bit1 clear. It clears FFFF82E3.bit0, then sets FFFF82E0.bit6 at 0x2B8B8. The later common cleanup at 0x2B8D8–0x2B8E2 masks SSR1 with 0xC7 and writes it back, clearing FER, PER and ORER while preserving the other masked status bits. Thus the proven semantic is a **FER-gated SCI1 error-recovery/status path** that raises FFFF82E0.bit6 subject to PCDR_W.bit1==0; do not infer why the framing error occurred or what external event changed PCDR_W.

This refines the earlier generic description of the status gate; it does not prove that a particular error occurs during an ordinary session, that the receive state/counter progression reaches the later phase, or that a selector-0x34 packet is accepted.

Hardware reference: Renesas, *SH-2E SH7059 F-ZTAT / SH7058S F-ZTAT Hardware Manual*, SH7058 Rev.3 SSR description, bit 4 FER (official Renesas document):
https://www.renesas.com/en/document/mah/sh-2e-sh7059-f-ztattm-sh7058s-f-ztattm-hardware-manual


## 20. 2027-01-01 — Outer Path-B state reachability of the 0x80/0x08 poller bootstrap

This section narrows §15's phrase "connected second-poller copy route." The 0x80/0x08 subcommand is not merely an isolated internal handler branch: it has a conditional route through the outer Path-B state machine. However, it is not reached automatically from the first ordinary 0x81 command; the return to outer state 3 is separately gated.

### Unique dispatcher caller and entry condition

The pinned call summary `EVIDENCE/WO65120_function_call_summary.tsv` (blob `1bd318b15fa540ed5b629723c7f4618517db302f`) lists `sub_2B4A4` as the only direct caller of `sub_2C220`. The target path is:

- `sub_2B4A4` runs under GBR=`FFFF8000`; it reads outer state `U32[FFFF821C]`.
- When the outer state is 3, the state machine tests `U32[FFFF8220]`. If phase is zero, it selects dispatch index R6=5 at `0x2B686–0x2B688`, calls `sub_2C220` at `0x2B6F6–0x2B6F8`, then reads the staged selector byte `FFFF8003`.
- Within `sub_2C220`, selector `0x80` enters the two-byte subcommand parser and subcommand `0x08` routes to `loc_2C634`. This is distinct from the outer dispatch-index-6 call to `sub_2C2C0`.

### How outer state 3 is first produced

For outer state 2 with phase zero, `sub_2B4A4` validates the staged message checksum and header fields. The accepted state-advance path requires the observed header fields `FFFF8001==0x10/0x11/0x01`, `FFFF8002==0xFD`, and `FFFF8003==0x81`; it writes `U32[FFFF821C]=3` at `0x2B502–0x2B504`. In the same invocation the state-3 branch dispatches the still-staged `0x81` selector, which routes to the response builder, not the `0x80/0x08` poller setup. The subsequent non-`0xA1` state update at `0x2B6FC–0x2B70E` writes outer state 4.

Therefore the first ordinary phase-zero `0x81` transaction does **not** itself invoke `loc_2C634`.

### Conditional outer-state-4 return to state 3

A later `sub_2B4A4` pass with outer state 4 enters the state-4 handler at `0x2B566`, calls `sub_2CFB8` at `0x2B570`, then evaluates the `FFFF82DC` status bytes and packet-validation state. One explicit return-to-state-3 route is:

- `FFFF82DC+4.bit5=0`
- `FFFF82DC+5.bit6=0`, `FFFF82DC+5.bit4=1` and `FFFF82DC+5.bit7=1`
- `FFFF82DC+4.bit0=1`, `FFFF82DC+7.bit6=1` and `FFFF82DC+4.bit2=0`
- `sub_2BD18` checksum returns nonzero, followed by the phase/header checks at `0x2B624–0x2B644`. With phase zero (`U32[FFFF8220]==0`), the branch at `0x2B628` reaches `loc_2B662`, whose delay slot loads R0=3; `0x2B676` stores that value back to `U32[FFFF821C]`.

The state-4 handler has other exits (including state 8 and a response/ack path). The route above is a **conditional state-machine recovery/re-entry path**, not a claim that every 0x81 response returns to state 3. No runtime values for these `FFFF82DC` status bytes or checksum were observed.

### Subsequent 0x80/0x08 dispatch and receive prerequisites

Once outer state 3 is re-established while `U32[FFFF8220]==0`, a later `sub_2B4A4` pass selects dispatch index 5 and calls `sub_2C220`. If the RXI1 staging path has placed `0x80,0x08` at `FFFF8003..FFFF8004`, the handler routes to `loc_2C634`. `sub_2B9A4` gives initial selector `0x80` a two-byte header without requiring phase1/3. This is the non-circular bootstrap framing property recorded in §15.

The receive stage is still independently gated by the RXI1 prerequisites (`U32[FFFF8220]!=2`, `FFFF8212!=6`, and `FFFF82E3.bit3/bit0` set). The `sub_2B88A` FER path may clear `FFFF82E3.bit0` when it sets `FFFF82E0.bit6`; that can suppress parser entry on that same interrupt and remains a separate state-gate interaction, not something to ignore.

### Shared FFFF821C byte use is a different command context

The fixed listing also contains unrelated uses of the same memory region:

- `sub_3458` writes `FFFF821C+1` (byte `FFFF821D`) in its separate `sub_36A6` / timer1a service context. This is not a write to the Path-B outer state dword.
- `loc_3EC6` uses GBR=`FFFF821C`; when its R5 argument equals 1, it may write the incoming byte to `FFFF821C`, but only after matching the whitelist `0x81, 0xC0, 0x85, 0xC4, 0xC8, 0xD1, 0xFA, 0xFB, 0x86`. It does not set value 3 in this branch. `loc_3F44` later reads this byte for a separate command dispatch table. Do not merge that byte-tag context with the Path-B U32 state machine.
- The call summary gives `sub_2C220` only one direct caller, `sub_2B4A4`; no second direct caller was discovered in this pass.

### Updated disposition

The outer route from the Path-B service loop to the `0x80/0x08` bootstrap is **conditionally reachable in static control flow**: phase-zero state 2 + accepted `0x81` state advance, then a qualifying state-4 return-to-state-3 path, then a later selector-`0x80` receive and dispatch. It is not an automatic consequence of a normal `0x81` transaction.

The following remain unobserved: real values of the state-4 `FFFF82DC` flags, the `sub_2BD18` checksum result on that branch, the RXI1 gate-bit restoration after the FER handler, an accepted `0x80/0x08` bootstrap, the full poller execution, a subsequent `0x34` frame naming `FFFF1E6C`, and any runtime bit5-set write.

No ROM, calibration, XML/XDF, A2L, LST, tooling or hardware changes.


## 21. 2027-01-01 — RXI1 gate polarity correction, E3.bit0 writer audit, and PCDR_W input interpretation

This section **supersedes the RXI1 gate-polarity and same-interrupt suppression statements in §20**, including the claim that FFFF82E3.bit3/bit0 must be set or that clearing bit0 in the FER helper suppresses parser entry.

### RXI1 parser polarity — both E3 bits must be clear

The pinned Stage-16 listing at INT_SCI1_RXI1 resolves the gates at 0x2B854–0x2B86E:

- FFFF82E3 is loaded from GBR=FFFF82E0 with MOV.B @(3,R6),R0 at 0x2B85E.
- TST #8,R0 at 0x2B860 is followed by BF/S loc_2B870 at 0x2B862. A nonzero masked result (bit3 set) branches to the parser-skip path. The delay-slot MOV R0,R2 does not change the tested byte.
- TST #1,R0 at 0x2B868 is followed by BF loc_2B870 at 0x2B86A. Bit0 set also branches to the parser-skip path.
- sub_2B9A4 is called only at 0x2B86C when both tests fall through: **FFFF82E3.bit3=0 and FFFF82E3.bit0=0**. The independent gates remain U32[FFFF8220] != 2 and U8[FFFF8212] != 6.

Therefore the sub_2B88A FER arm's clear of FFFF82E3.bit0 at 0x2B8B4 makes the bit-0 parser condition true; it does **not** suppress parser entry. No restoration of bit0 is required for the RXI1 parser gate. The remaining bit-3 state and the phase/8212 gates still determine whether parsing proceeds.

### FFFF82E3.bit0 — bounded direct writer result

A complete occurrence review of the Stage-16 listing's named byte_82E3 references finds:

- sub_2B792 reads and rewrites the byte at 0x2B79E/0x2B7B0 and 0x2B7EA. Its AND #0xF7 / OR #8 operations clear or set **bit3** and preserve bit0.
- sub_2B88A clears bit0 at 0x2B8B4 (R0=3, GBR=FFFF82E0, AND.B #0xFE). It does not set bit0.
- The later AND.B #0xFE at 0x2B8D6 is **not** an E3 write: R0 has been reset to zero at 0x2B8D2, so this operation clears FFFF82E0.bit0.
- The other named E3 occurrences in the listing are reads/tests, not bit0 setters.

No resolved ordinary direct-code 0→1 writer for FFFF82E3.bit0 was found. The already documented selector-0x34 generic destination/payload copy can conditionally address this byte, because its destination is packet-supplied and locally unwhitelisted; that is only a static capability. No accepted frame targeting FFFF82E3 or runtime restoration write is observed. This unknown setter is not a blocker for the parser's bit0 gate, which requires clear.

### PCDR_W.bit1 — Port C data bit PC1, likely an input sample

The 19 resolved Stage-16 code references that load PCIOR_W=FFFFF73A all use displacement +4 for PCDR_W=FFFFF73E. Eleven paths store the PCDR word after AND #0xEF; this clears bit4 and preserves bit1. The other relevant paths read/test PCDR. No ordinary software setter or clearer for PCDR_W.bit1 appears in this fixed-base population.

The Renesas SH7058 Hardware Manual Rev. 3.0 identifies:
- PCIOR at the Port C direction register; bit1 is PC1IOR, initially 0 (input).
- PCCR at FFFFF73C; bit2 is PC1MD, initially 0 (general I/O), with 1 selecting the alternate RxD1 receive function.
- PCDR at FFFFF73E; bit1 is PC1DR. When PC1 is configured as a general input, a PCDR read returns the pin state, not the output-data latch.
- The package pin function is PC1/RxD1 (FP-256H pin 166, U11).

In the pinned target listing, PCCR_W appears only in the register map; no resolved PCCR access or PC1 mode write was found. The 19 PCIOR_W base references use +4 for PCDR; no resolved write to the PCIOR base/direction bit was found in those paths. No separate FFFFF73C constant or PC1MD code reference was found. Thus, **under the SH7058's normal power-on-reset defaults, and absent an unresolved indirect write or a reset mode that preserves these registers, PC1 is configured as general input and PCDR_W.bit1 samples the physical PC1 pad level**. This is the best-supported interpretation of the opposite PCDR bit1 gates—not an ordinary firmware-owned state flag.

The static sequence consequently requires opposite samples of this input: PCDR_W.bit1=0 for the qualifying FER setter and PCDR_W.bit1=1 for the progression-zero arm in sub_2BEAC. The signal connected to PC1, the actual ECU board trace, live voltage/transition, and whether an indirect configuration path changes PC1 mode are not established. Do not assign a vehicle-harness or subsystem name to the pin.

**Hardware reference:** Renesas, *SH-2E SH7058 F-ZTAT Hardware Manual*, Rev. 3.0 (09/04), §§21.3.6–21.3.7 (pp. 757–759) and §22.4.2 (p. 809): https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual

### Updated disposition

- RXI1 parser gates are now settled as phase not 2, FFFF8212 != 6, and E3 bits3/0 both clear. The earlier same-interrupt suppression theory for E3.bit0 is withdrawn.
- No direct E3.bit0 setter is identified; its restoration remains unlocated, but is not required for parser entry.
- PCDR_W.bit1 is most likely a PC1 input-level sample under ordinary POR defaults; the physical signal and live transition remain unobserved.
- No live SCI1 frame, target pin voltage, accepted selector-0x34 transaction, or packet-directed E3 write was observed.

No ROM, calibration, XML/XDF, A2L, LST, tooling, or hardware changes.


## 22. 2027-01-01 — Corrective addendum: direct FFFF82E3.bit0 setter in sub_2BEAC

This section supersedes the §21 disposition stating that no direct FFFF82E3.bit0 setter was identified. A GBR-indexed store in sub_2BEAC was missed by the earlier search based on the named byte_82E3 symbol.

### Setter and effective address

At 0x2BF48, sub_2BEAC executes OR.B #1,@(R0,GBR) in the delay slot of BRA loc_2BF76. The immediately preceding instructions at 0x2BF40–0x2BF46 load R2=0xFFFFFFC3 and execute EXTU.B R2,R0, leaving R0=0xC3. The routine established GBR=FFFF8220 at 0x2BEAE–0x2BEB0. Therefore the delay-slot store targets FFFF8220+0xC3 = FFFF82E3 and sets bit0.

### Exact gates for this setter

The effective path to 0x2BF48 requires:

1. U32[FFFF8224] == 2, selected by the progression comparison at 0x2BF00–0x2BF02.
2. PCDR_W.bit1 == 1. At 0x2BF0A–0x2BF0C, TST #2 followed by BT loc_2BFB2 branches to the alternate path when bit1 is clear; bit1 set falls through.
3. U8[FFFF82E5] is inclusively 2 or 3. The lower comparison at 0x2BF1A–0x2BF1C exits when below 2; the upper comparison at 0x2BF20–0x2BF22 exits when above 3.
4. `ROM[0x8405].bit2 == 1`. TST #4 at 0x2BF28 followed by BF loc_2BF38 branches when bit2 is set, entering the alternate SCI setup and E3.bit0 setter at 0x2BF48. If the ROM bit is clear, BF is not taken; the inline path sets E0.bit5 at 0x2BF30 and phase U32[FFFF8220]=1 at 0x2BF36, without setting E3.bit0.

Before these tests, the state-2 path clears FFFF82E0.bit6 with AND.B #0xBF at 0x2BF12. In the setter branch, the code writes zero to SCI1 SMR1 at 0x2BF3E, writes 0x3B to SCI1 SMR1+1 at 0x2BF42, then the branch delay slot at 0x2BF48 sets E3.bit0. The common tail sets R1=5 in the delay slot at 0x2BF78 and commits U32[FFFF8224]=5 at 0x2BFDE.

### Relationship to the FER-qualified clear and RXI1 parser

The other confirmed direct transition is sub_2B88A@0x2B8B4, which clears E3.bit0 when its FER / PCDR_W.bit1-clear gates pass and then sets FFFF82E0.bit6. The state-2 sub_2BEAC branch above sets E3.bit0 under the opposite PCDR_W.bit1 sample and its E5 / `ROM[0x8405]` ROM-constant conditions. These are two conditional state-machine transitions, not evidence of a single unconditional restore operation.

RXI1 parser polarity remains E3.bit3=0 and E3.bit0=0, together with U32[FFFF8220] != 2 and U8[FFFF8212] != 6. Thus the FER clear can make the bit-0 gate permissive, while the state-2 setter can set the inhibit bit again. The exact runtime ordering, live PC1 level, counter values, and whether a subsequent RXI1 frame is accepted are not observed.

### Updated disposition

- Identified direct E3.bit0 clear: sub_2B88A@0x2B8B4 (FER-qualified, PCDR_W.bit1 clear).
- Identified direct E3.bit0 set: sub_2BEAC@0x2BF48 (progression 2, PCDR_W.bit1 set, E5=2..3, `ROM[0x8405].bit2` set; stock f501 selects this alternate SCI setup branch).
- Do not describe the bit as having no firmware setter or as a one-way clear. Do not claim a normal runtime clear/set cycle without live evidence.
- PCDR_W.bit1 is still best interpreted as PC1 input level under the documented POR-default mode; the external signal and board connection remain unknown.

No ROM, calibration, XML/XDF, A2L, LST, tooling, or hardware changes.


## 23. 2027-01-01 — Progression-state-5 return, FER re-entry, and HCAN1 overlay caveat

This section continues §22 and qualifies the description of the state-5 bridge. It keeps separate the exact local transition, the SCI1 FER event path, and the independent HCAN1 receive path that can overlay the same RAM dword.

### Local progression-5 transition

In sub_2BEAC, the state-2 branch that sets FFFF82E3.bit0 at 0x2BF48 sets R1=5 in the delay slot at 0x2BF78 and stores U32[FFFF8224]=5 at 0x2BFDE. On the next invocation of sub_2BEAC, if the longword still equals exactly 5, the comparison at 0x2BFD6 succeeds; 0x2BFDA sets R1=1 and 0x2BFDE stores U32[FFFF8224]=1. The state-5 value is therefore a one-invocation bridge in the local progression state machine, not a stable wait state.

The normal Path-B service wrapper at sub_2B380 calls sub_2BEAC, then sub_2B414, then (unless phase U32[FFFF8220]==2) sub_2B4A4. A second scheduled wrapper at 0x31272–0x31280 makes the same ordered calls. sub_2B380 raises the SR interrupt mask around this sequence and restores it at 0x2B408. The next callback's progression-5-to-1 transition is local control flow; it is not a guaranteed wall-clock timing or live event.

### Progression 1 waits for the FER latch

When sub_2BEAC enters with U32[FFFF8224]==1, it tests FFFF82E0.bit6 at 0x2BEDA–0x2BEDE. If bit6 is clear, it returns without advancing the progression word. If bit6 is set, it clears that latch at 0x2BEEA, writes the counter byte FFFF82E5=0 at 0x2BEFA, updates the adjacent status bytes, and commits U32[FFFF8224]=2 at 0x2BFDE.

The qualified producer of that latch remains sub_2B88A, called at 0x2B83E by the common SCI1 ERI1/RXI1 vector handler. With SCI1 SSR1.FER set and PCDR_W.bit1 clear, it clears FFFF82E3.bit0 at 0x2B8B4 and sets FFFF82E0.bit6 at 0x2B8B8. Thus the local sequence is: progression 5 -> 1; wait in 1; an eligible FER path raises bit6 and clears E3.bit0; a later sub_2BEAC invocation consumes bit6, resets E5 and advances to 2. E3.bit0 is not cleared by the progression-1 consumer itself.

### How the same interrupt interacts with RXI1 parsing

The SCI1 ERI1 and RXI1 vector slots share the entry at 0x2B82C. The entry calls sub_2B88A before the parser gates. After that helper returns:

- If U32[FFFF8220]==2, the handler diverts to sub_33D30 and does not call the ordinary sub_2B9A4 parser.
- Otherwise it skips the parser when FFFF8212==6, FFFF82E3.bit3 is set, or FFFF82E3.bit0 is set.
- The ordinary parser is eligible only when phase is not 2, FFFF8212 is not 6, and E3 bits3/0 are both clear.

The FER helper's inner branch further conditions the FFFF8212 reset:
- After setting E3.bit0 clear and E0.bit6 set, it checks FFFF8212.
- If FFFF8212==6, it takes the reset path directly.
- Otherwise it tests FFFF82E3.bit3; when bit3 is clear it also takes the reset path, clears SCI1 SCR with mask 0x5B, and writes FFFF8212=0.
- When FFFF8212!=6 and bit3 is set, it exits that inner cleanup without clearing FFFF8212. The subsequent RXI1 gate still rejects parsing on bit3.

Therefore the same FER interrupt can make the bit-0 and FFFF8212 gates permissive, but it does not clear E3.bit3. That bit remains an independent parser inhibit. sub_2B792 has parameterized bit3 set/clear behavior (R4=0 takes the AND #0xF7 clear path); its numerous callers have not been tied to this Path-B progression cycle. Do not infer that the FER event alone guarantees an accepted parser frame.

### Shared FFFF8224 longword is also written by the HCAN1 receive path

A separate receive path at loc_4304 (0x4304–0x43A8) services HCAN1 receive interrupts. Its accepted-message path copies HCAN1 mailbox data, calls sub_33FE at 0x434E to derive a selector, and, unless the result is 0x40, calls sub_3DDE at 0x435A with R4 pointing to the local frame buffer.

sub_3DDE sets GBR=FFFF8220 and treats byte FFFF8224 as a status byte:
- It returns early if FFFF8224.bit5 is already set.
- It also requires frame byte [R4+8]==8, the first frame byte to have a nonzero high nibble, and that byte to be in the range 1..7.
- On acceptance it sets FFFF8224.bit5 at 0x3E0E–0x3E12, copies seven message bytes to the indexed destination pointer from the 0x4D70 table, then masks the status byte with 0xE7 and sets bit4 at 0x3E3E–0x3E44 and bit6 at 0x3E46–0x3E4A.

Because FFFF8224 is the first byte of the longword read by sub_2BEAC, this CAN-side status update overlays the high byte of the Path-B progression word. For example, if it occurs while the low 24 bits still contain 5, the longword no longer equals 5 and the exact state-5 comparison will not succeed. This is a distinct HCAN1 ISR path, not the SCI1 FER path, and it can intervene between Path-B service iterations.

The timer/service routine sub_3458 later clears FFFF8224.bit5 with AND #0xDF at 0x352C–0x352E (and also at 0x3552–0x3556 in its alternate branch). Those shown clears do not clear bits4 or6. The complete consumer/clear lifecycle for the CAN-side bits4/6 and the mutual-exclusion rule, if any, between this HCAN1 status use and the SCI1 progression longword are not yet established. Treat the state-5-to-1 step as exact only when the whole U32[FFFF8224] value remains 5; do not claim the normal sequence is immune to concurrent CAN-side overlay.

### Updated disposition

- Local transition proven: U32[FFFF8224]=5 -> 1 on the next sub_2BEAC invocation, provided the full longword is still exactly 5.
- State 1 waits for E0.bit6; the qualified FER helper clears E3.bit0 and raises E0.bit6; a later scheduled sub_2BEAC call consumes it and commits state 2.
- The FER helper can also reset FFFF8212 when E3.bit3 is clear (or FFFF8212 was 6). It does not clear E3.bit3. RXI1 remains gated by E3 clear/clear and phase not 2.
- HCAN1 sub_3DDE can overlay status bits into the high byte of the same FFFF8224 longword. The CAN-side bit4/bit6 lifecycle remains open; unconditional state-5 transition is not established.
- No accepted CAN message, live SCI1 FER event, live pin state, accepted RXI1 frame, or actual Path-B phase cycle has been observed.

No ROM, calibration, XML/XDF, A2L, LST, tooling, or hardware changes.


## 2027-01-01 — Corrective addendum: HCAN1 FFFF8224 status cleanup and state-5 caveat

This addendum refines the §23 statement that the CAN-side FFFF8224 bits4/5/6 cleanup lifecycle was wholly unknown. Two service-side consumers are now identified; the bit4 reset path remains unconnected.

### Periodic sub_36A6 service consumes FFFF8224.bit6

The timer/service routine sub_36A6 has a direct call at 0x0E76 from the periodic service sequence at loc_E74. In sub_36A6, GBR=FFFF8220. At 0x37BA–0x37BE it reads byte FFFF8224 and tests bit6:
- If bit6 is clear, BT loc_37EC skips this service arm.
- If bit6 is set, the code falls through, clears bit6 with AND #0xBF and stores the byte at 0x37D2–0x37D6.
- It then calls sub_3458 at 0x37E8, with R4=1 in the delay slot at 0x37EA.

This is a resolved periodic service-side clear path for FFFF8224.bit6, not just a hypothetical reset. It does not by itself prove the HCAN1 message is accepted or that this service runs after the CAN write in a particular event ordering.

### sub_3458 has conditional FFFF8224.bit5 clear paths

sub_3458 uses GBR=FFFF821C, so its dword_8224 byte access is FFFF8224. It clears bit5 with AND #0xDF at 0x3528–0x352E or at the alternate branch 0x3552–0x3556. Those are conditional paths; do not claim every call clears bit5. Its demonstrated masks do not clear bit4.

### Separate routine at 0x360E clears bit4, but its caller is unresolved

A separate, unlabeled routine begins at 0x360E. With GBR=FFFF821C, it sequentially masks the FFFF8224 byte:
- 0x365C–0x3660: AND #0x7F (bit7 clear).
- 0x3662–0x3666: AND #0xBF (bit6 clear).
- 0x3668–0x366C: AND #0xDF (bit5 clear).
- 0x366E–0x3672: AND #0xE7 (bits4 and3 clear).
- 0x3674–0x3678: AND #0xFB (bit2 clear).
- 0x367A–0x367E: AND #0xFD (bit1 clear).
Bit0 is preserved by these masks.

This routine supplies an explicit software clear for bit4, which is set by sub_3DDE@0x3E42–0x3E44. However, the pinned listing review did not resolve a direct call site or a fixed ROM function-pointer entry to 0x360E. Do not attribute this reset to sub_36A6 or claim it necessarily runs after an HCAN1 receive. Its activation and timing remain unknown.

### Consequence for Path-B progression

The CAN receive path sub_3DDE can set FFFF8224 bits5,4,6. The periodic sub_36A6 service can clear bit6; sub_3458 can clear bit5 on its qualified branches; the separate routine at 0x360E can clear bit4 if invoked. Since the full 32-bit U32[FFFF8224] is compared by sub_2BEAC, residual bit4 still prevents the exact state-5 comparison (CMP/EQ #5 at 0x2BFD6) from succeeding. Therefore:
- The local 5 -> 1 instruction path is proven only if the entire longword still equals 5 on the next sub_2BEAC call.
- A CAN status overlay is not necessarily permanent: bit6 has a periodic consumer, and bit5 has conditional cleanup.
- Complete high-byte cleanup is not established in a normal sequence because the bit4-clear routine's caller is unresolved. A runtime 5 -> 1 progression after an accepted CAN status frame remains unproven.

No accepted HCAN1 message, executed reset-at-0x360E path, live SCI1 FER event, accepted RXI1 frame, or actual Path-B progression cycle was observed. No ROM/calibration/XML/XDF/A2L/LST/tooling/hardware change.

## 2027-01-02 corrective addendum V14 — stock ROM bit2 branch polarity and E0.bit5 band 4..6

The controlling progression-2 reconciliation is `EL19A_PATH_B_PROGRESS2_E5_BRANCHES_E0_BIT5_AND_STOCK_PHASE_AVAILABILITY_V14_2027-01-02.md`.

- The `0x8405` source is a ROM byte, not RAM `FFFF8405`.
- `TST #4` / `BF loc_2BF38` means ROM bit2 SET branches to the alternate SCI setup, sets E3.bit0 and does not select low-band phase1; bit2 CLEAR falls through and sets E0.bit5/phase1.
- Stock ROM `0x0C` has bit2 SET, so the E5=`2..3` low-band phase1 branch is disabled in f501.
- The E5=`4..6` branch also sets E0.bit5 at `0x2BF5A` before storing phase 0 at `0x2BF74`; E5=`7..8` sets E0.bit5/phase3; E5=`0x30..0x34` sets E0.bit5/phase1 and progression5.
- All phase-selection paths still require progression2 and PCDR_W.bit1 high. No live branch or phase transition is observed. RECORD_ONLY; full flash chain NO-GO.
