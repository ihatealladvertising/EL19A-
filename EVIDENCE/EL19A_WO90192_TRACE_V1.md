# WO90192 — Trace 0x10266 / 0x10D42 in V7 unresolved dynamic surfaces

Date: 2026-12-06
Target: EL19A / 8CMCKRN5 / SH7058
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90192.

## Roots

Both roots are read by one caller function, `sub_66CDC` (entry `0x00066CDC`), through the shared resolver helper `sub_22E7C` (`0x00022E7C`), which is the same helper established in WO90191 (gate constant `0xF000`, interpolation tail `loc_234EC`).

### 0x10266 — 32 bytes / 16 big-endian uint16

```
00 00 00 33 00 66 00 99 00 cc 00 ff 01 32 01 65
01 98 01 cb 01 fe 02 31 02 64 02 97 02 fd 02 fd
```

Values: `0, 51, 102, 153, 204, 255, 306, 357, 408, 459, 510, 561, 612, 663, 765, 765`.
Uniform ramp with step `0x33` (51); entries 14 and 15 are both `0x02FD` (765), i.e. the ramp is flattened at the top.
Extent/width/endian match the resolver's `uint16 16x1`; no padding. All 16 entries are reachable through the helper.

### 0x10D42 — 32 bytes / 16 big-endian uint16 (reachable window)

```
00 00 00 33 00 66 00 99 00 cc 00 ff 01 32 01 65
01 98 01 cb 01 fe 02 31 02 64 02 97 02 fd 02 fd
```

The 32-byte reachable window is **byte-identical** to 0x10266. Data continues into a following structure that the helper never indexes:

```
01 2c 01 2c 01 2c 01 2c 00 00 00 00 00 00
13 33 26 66 39 9a 4c cd 4c cd 00 10 00 10 00 10 00 10
```

Treated as unresolved adjacent data: `0x012C` ×4 (index 16–19), `0x0000` ×3 (20–22), `0x1333, 0x2666, 0x399A, 0x4CCD, 0x4CCD` (23–27), `0x0010` ×4 (28–31). The helper's maximum reachable index is 15 (`query >= 0xF000` clamps to entry 15; interpolation reads at most entries 14 and 15), so these entries are **out of reach of this callsite** — bounded negative, not donor data.

## Caller sub_66CDC — control flow and argument setup

```
0x66CE4  mov.l off_66EA4,r0    ; gbr = 0xFFFF1054
0x66CEA  mov.l off_66EA8,r6    ; r6 = 0x8CCA
0x66CEC  mov.b @r6,r0          ; flag byte
0x66CEE  mov.l off_66EAC,r6    ; r6 = 0xFFFF1000
0x66CF0  tst #2,r0
0x66CF2  bt  loc_66DA0         ; flag bit1 clear -> skip both reads
```

- **Flag gate (new):** if bit 1 of the byte at `0x8CCA` is clear, the function takes `loc_66DA0` — `r0 = word @0xFFFF1000` at `0x66DA0`, then the single store at `loc_66DA2`. Both table reads are skipped on that path (branch-bounded no-read path).
- Query read: `0x66CF4 mov.w @r6,r2` → `r2 = word @0xFFFF1000`. Confirms the resolver pre-read `{pc:"0x66CF4", ram:"0xFFFF1000", width:"w"}`.
- Scaling: `0x66CFA mul.l r2,r6` with `r6 = 0x51` (81), then `0x66D02 cmp/hi 0xFFFF,r2` / `0x66D04 bf` / `0x66D06 mov r6,r2` — product **saturates at `0xFFFF`**.
- `0x66D0A extu.w r2,r5` → `r5` = clamped query, zero-extended.
- `0x66D0E jsr @r6` (`sub_22E7C`) with `r4 = 0x10266` (`0x66D08`), delay slot `0x66D10 mov r2,r14`.
- `0x66D12 mov.l off_66EB8,r4` → `r4 = 0x10D42`; `0x66D14 extu.w r14,r5`; `0x66D18 jsr @r6` — second call uses **the same clamped query**, not the first result.
- Delay slot `0x66D1A mov.w r0,@(0xA2,gbr)` stores the **first** call's result to `0xFFFF10F6` (`0xFFFF1054 + 0xA2`).
- `0x66D1C extu.w r0,r6`; `0x66D20 mov.w word_66DB6,r0` → `0x432`; `0x66D24 mov.w r6,@(r0,r2)` with `r2 = 0xFFFF1054` stores the **second** result to `0xFFFF1486`.

This confirms the catalog row: reader `0x66D18 (sub_66CDC:sub_22E7C)`, destination `FFFF1486:w@66D24`.

Literal pool verified: `off_66EA4 = 0xFFFF1054`, `off_66EA8 = 0x8CCA`, `off_66EAC = 0xFFFF1000`, `off_66EB0 = 0x10266`, `off_66EB4 = sub_22E7C`, `off_66EB8 = 0x10D42`, `off_66EBC = 0x91AC`, `off_66EC0 = sub_21AC0`, `word_66DB0 = 0xFFFF929C`, `word_66DB6 = 0x432`, `word_66DB8 = 0xFFFF9860`.

## Helper geometry (reused, not re-derived)

`sub_22E7C`: `extu.w r5`; `cmp/hs 0xF000`; if `r5 >= 0xF000` → `rts` with delay `mov.w @(0x1E,r4),r0` (entry 15). Otherwise tail-jumps `loc_234EC` with `r3 = 1`, which indexes by the top nibble and interpolates the low 12 bits as fraction through `sub_231C8`.

Therefore, for both roots:
- reachable entry index = `query >> 12`, 0..14 with fraction, or entry 15 on the `>= 0xF000` gate;
- entries 14 and 15 of both tables are equal (`0x02FD`), so the top of the ramp is flat in the reachable window;
- **the two tables are numerically identical over every reachable index** — the new `0x10D42` root is a duplicate ramp for this callsite, and the post-index-15 data at `0x10D42` is never read here.

With `query = min(raw * 0x51, 0xFFFF)` and `value(i) = 51 * i`, the composed result is approximately unity gain in `raw` and saturates at `raw ≈ 810` (where `raw * 81` crosses `0xFFFF`). No physical unit is inferred.

## Result routing, governors and interpolation

```
0x66D26 mov.w @(0xDA,gbr),r0   ; r4 = word @0xFFFF112E (position)
0x66D2A mov.w @(2,r7),r0       ; r7 = word @0xFFFF929E (upper)
0x66D2E cmp/gt r7,r4
0x66D30 bt  loc_66D9A
```

Path table (all PCs confirmed against the target):

| Condition | Path | FFFF10C4 written |
|---|---|---|
| `FFFF112E > FFFF929E` | `0x66D9A` → `loc_66DA2` | first result (`FFFF10F6`) |
| `word @0xFFFF9876 > word @0x91AC` | `0x66D32`–`0x66D3C` → `0x66D9A` | first result |
| `FFFF112E <= FFFF929C` | `0x66D48 bra loc_66DA2`, delay `0x66D4A mov r6,r0` | second result (`FFFF1486`) |
| `FFFF929C < FFFF112E <= FFFF929E` | `0x66D4C` → `0x66D56`–`0x66D96` | interpolated |
| `FFFF112E > FFFF929E` re-tested at `0x66D52` | `0x66D54 bt loc_66DA4` | **no store** (dead branch) |

Interpolation body `0x66D56`–`0x66D96`:
- `r0 = word @(0xA2,gbr)` (first result); `r4 = FFFF112E − FFFF929C`; `r5 = first − second` (u16); `r0 = FFFF929E − FFFF929C` (span);
- `0x66D64 mul.l r5,r4`, delay `0x66D70 sts macl,r1`;
- `0x66D6E jsr @r5` → `sub_21AC0` with `r0 = span`, `r1 = product` — `sub_21AC0` is a `div0s`/`div1` divide helper, so this yields `(pos − lower) × (first − second) / span`;
- `0x66D74 add r0,r6` → `second + quotient`, then `cmp/pz` / `0xFFFF` clamp at `0x66D76`–`0x66D94`;
- `loc_66DA2 0x66DA2 mov.w r0,@(0x70,gbr)` → `0xFFFF10C4`.

The `0x66D46 bt loc_66D4C` / `0x66D52 cmp/gt` re-test is unreachable on the `pos <= upper` path already established at `0x66D2E`, so `loc_66DA4` is a dead no-store exit for this dataflow. `sub_21AC0` with `r0 == 0` (span zero) returns `0` and writes `0x44E` to `0xFFFF983C` at `loc_21B74`; that divide-by-zero path is recorded but not assigned a physical consequence.

## Producers

- **Query `0xFFFF1000`** — heavily shared snapshot word (many read sites across the image, e.g. `0x4BC8`, `0x3E89A`, `0x41194`). `0x4BDC` writes a single `0xFF` byte there during initialisation. Producer set for the live value was **not** exhaustively identified; this is a bounded read-provenance statement, not a claim of a single writer.
- **`0xFFFF112E` (gbr+0xDA), position input** — written by `sub_66C8E` in the delay slot of its `rts` at `loc_66CD2` (`0x66CD4 mov #0xFFFFFFDA,r0`, `0x66CD8 rts`, delay slot `0x66CDA mov.w r2,@(r0,r5)` with `r5 = 0xFFFF1054`). `r2` is either `word @0xFFFF84FE` (`0xFFFF84D4 + 0x2A`, when bit 0 of `0x8B51` is set) or `byte @0x8486 × 20` (`0x66CC2`–`0x66CD0`). `sub_66C8E` is called immediately before `sub_66CDC` from `loc_66C80` (`0x66C82 bsr`).
- **`0xFFFF929C` / `0xFFFF929E` (lower/upper governor pair)** — written by the same `sub_66C8E`: `0x66CA4 mov.w r2,@r5` sets `0xFFFF929C = byte @0x8F56 × 20`; `0x66CB2 mov.w r0,@(2,r5)` sets `0xFFFF929E = byte @0x8F59 × 20`. Both are `byte × 20` expressions; no units assigned.
- **`0xFFFF9876` / `0x91AC` gate** — read-only here; producers not traced.

## First consumers

- `sub_66CDC` returns into `loc_66C80`, which branches to `loc_66DBA` (`0x66C8A bra`).
- `loc_66DBA` reads the routing result: `0x66DC8 mov #0x70,r0` / `0x66DCA mov.w @(r0,r2),r6` with `r2 = 0xFFFF1054` → `r6 = 0xFFFF10C4`.
- `0x66DD0 shll8 r1` then `0x66DD2 sub r6,r1` → `r1 = value × 255`; `r5 = word @0x91B4`; `0x66DD6 jsr sub_21BE4` with delay `0x66DD8 mov r5,r0` (divisor).
- Result clamped to `0xFF` at `0x66DDE`–`0x66DE4`, then `0x66DF0 lds.l @r15+,pr` / `0x66DF2 rts`, delay `0x66DF4 mov.b r0,@(4,r5)` with `r5 = 0xFFFF1D12` → byte store at **`0xFFFF1D16`**.
- If `word @0x91B4 <= 0` (`0x66DC2 cmp/pl`, `0x66DC4 bf loc_66DEC`), `r0 = 0xFF` at `0x66DEC` and the same byte store occurs.
- So the first meaningful consumer is a byte-normalised copy: `0xFFFF1D16 = clamp8(value × 255 / word @0x91B4)`.
- `0xFFFF10F6` (first result) has no reader outside this function; `0xFFFF10C4` and `0xFFFF112E` carry no LST symbol (`UNDEFINED .res.b` in the map), so they are reachable only through `gbr`-relative addressing — direct-literal consumer searches are bounded negatives by construction.

## Branch coverage summary

- Flag-bit-1-clear gate: both reads skipped (`loc_66DA0`).
- Always-executed: query read, `×0x51` clamp, first `sub_22E7C` call, store to `0xFFFF10F6`, second `sub_22E7C` call, store to `0xFFFF1486`.
- Helper gate: `query >= 0xF000` → entry 15; else `loc_234EC` interpolation (entries `i`/`i+1`, `i <= 14`).
- Routing: three live exit paths (first, second, interpolated) plus one dead no-store exit (`loc_66DA4`).
- Divide-by-zero inside `sub_21AC0` when `FFFF929E == FFFF929C` (returns 0, writes `0xFFFF983C = 0x44E`).
- No other branch-bounded no-read path exists for either root.

## Disposition

RECORD_ONLY. No XML, ROM, LST or scanner changes.

## Unresolved

- Physical meaning and units of the `0x33`-step ramp, of `0xFFFF112E`, of the `0xFFFF929C`/`0xFFFF929E` governor pair and of the `0xFFFF9876`/`0x91AC` gate. No physical names inferred from shape, scaling or resolver aliases.
- Complete producer set for the shared `0xFFFF1000` snapshot word.
- Semantic distinction between `0x10266` and `0x10D42`: they are byte-identical over all reachable indices at this callsite; whether the `0x10D42` copy is intended for a different reader (its index > 15 data suggests a wider consumer elsewhere) is unproven.
- Readers of `0xFFFF1486` (`0x10D42` store) and of `0xFFFF1D16` beyond the normalising store.
- Exact arithmetic of `sub_21BE4` (only the `×255 / divisor` normalisation shape is established).
