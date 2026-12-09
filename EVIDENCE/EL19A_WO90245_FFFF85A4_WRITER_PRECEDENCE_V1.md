# WO90245 — FFFF85A4 alternate-writer, freshness and precedence trace (bounded)

## Scope / constraints
- Bounded local trace only; RECORD_ONLY; no XML/ROM/LST/scanner/donor-definition edits.
- Target ROM: `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` (1048576).
- Pinned Stage-16 listing: `C:\Users\Vivian\AppData\Local\Temp\opencode\wo90076\stage16.lst` SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- No runtime evidence / no RAM dump.

## Question
Does any code path write `FFFF85A4` (RAM) other than the previously-reported `FFFF85CC` snapshot-copy relationship? What is the precedence/freshness at the four named transient-map callsites?

## Method / denominator
- Pinned listing symbol/def search for `FFFF85A4`, `FFFF85CC`.
- Exhaustive listing scan for code refs to `FFFF85A4`/`85A4` and for accesses via `FFFF859C+0x08` (base `h'FFFF859C` loaded then `mov.b @(8,rN)` / store forms), and for `FFFF8534+0x70` / gbr+0x70 with gbr=8534.
- Checked named callsites (0x962FA/0x96328/0xAC4C8/0xAC4F6) and sub_20DCE snapshot copy region.
- Checked previously-misaddressed candidate `sub_36012 @0x3605C` (WO65341 note) and `0x3472C` gbr write.
- Denominator: pinned-listing symbol/disp/index hits + direct block reads. Not a global computed-pointer/callback/alt-base proof.

## RAM defs (pinned listing)
- `FFFF85A4` @ line 475335: `FFFF85A4  FF  UNDEFINED .res.b 1` (no code symbol).
- `FFFF85CC` @ line 475375: `FFFF85CC  FF  UNDEFINED .res.b 1` (no code symbol). (ROM 0x000085CC is a different ROM data label `dword_85CC`.)

## Named callsites (reads of FFFF85A4 = FFFF859C+0x08)
All four load base `r7 = h'FFFF859C` and read `mov.b @(8,r7),r0` (extu.b) as the 1st query (r7 arg) to `sub_22C00` (raw A-1 axis search per WO90232). This is a read/consumer path, not a writer.

- `0x000962FA` (sub_962B8, AC62/0x0AC62 call at 0x96300): `r7=FFFF859C` (word_9636C @0x962EC), `mov.b @(8,r7),r0` @0x962FA -> `r7=extu.b(r0)` passed to `sub_22C00` @0x96300. Table 0xAC62, axes F226/F22E (RAM runtime vectors). Result stored FFFF2150+0x920 @0x96356. 2nd query is caller-derived from FFFF8494 word (see WO90232 V12 note).
- `0x00096328` (sub_962B8, ACE2/0x0ACE2 call at 0x9632E): same pattern, table 0xACE2, result FFFF2150+0x920 @0x9633A.
- `0x000AC4C8` (sub_AC488, ACA2/0x0ACA2 call at 0xAC4CE): same pattern, table 0xACA2, result FFFF2150+0x921 @0xAC52A (r14=FFFF2150).
- `0x000AC4F6` (sub_AC488, AD22/0x0AD22 call at 0xAC4FC): same pattern, table 0xAD22, result FFFF2150+0x921 @0xAC506.

## Writer / precedence findings

### W1 — Snapshot copy in sub_20DCE (INT_TRAPA62 state-update routine) — EVIDENCED
- `sub_20DCE` (0x00020DCE; header comment: "State-update routine called from INT_TRAPA62"). At 0x20F06 it loads `r2=h'FFFF85C4` (source), at 0x20EFA loads `r1=h'FFFF859C` (destination), then calls `sub_21FFC` at 0x20F08 with `r0=0x28` (40 bytes). `sub_21FFC` contract (0x21FFC): `r0=copy length bytes (multiple of 4), r1=destination base, r2=source base`.
- Effect: copies 0x28 bytes from `FFFF85C4..FFFF85EB` to `FFFF859C..FFFF85C3`. This includes source offset +0x08 (`FFFF85C4+8 = FFFF85CC`) -> destination offset +0x08 (`FFFF859C+8 = FFFF85A4`). **So FFFF85A4 is refreshed from FFFF85CC by this snapshot copy.**
- Freshness/precedence implication (bounded): FFFF85A4 value observed by the 4 transient-map callsites is whatever FFFF85CC held at the last `sub_20DCE` execution before the callsite's execution context; no runtime ordering/tick proof here.

### W2 — No alternate direct code writer to RAM FFFF85A4 found
- Listing scan: no `byte_FFFF85A4/word_FFFF85A4/unk_FFFF85A4` code symbol refs. No store-form `mov.b rX,@(8,rN)` with base 859C found (the two `@(8,r15)` hits at 0x4733A/0x4D580 are stack stores, not FFFF859C base). No `@(h'70,gbr)` / `@(h'8,gbr)` store under gbr=8534/859C found.
- The 50+ `mov.b @(8,rN)` hits with 859C context are reads (load into r0) including the 4 named callsites and many other consumers (41896, 429D2, 42A3C, 42B3C, 42D7C, 42E88, 42EF4, 451D2, 454EA, 45D88, 45DD2, 4644C, 46532, 47F6C, 481E0, 481F6, 48C54, 48CB8, 48CF4, 4984A, 4B604, 4DB72, 50518, 50736, 50770, 50794, 59E08, 5A1BE, 5BAA0, 663F6, 6647C, 6E6AA, 6E6F0, 77A78, 77E0E, 77F36, 78358, 783BE, 78500, 81FE2, 97C9C, 97E98, AEE40, etc.). These are consumers/reads, not writers.

### W3 — FFFF85CC source status (no direct writer found)
- `FFFF85CC` has no direct code-store ref found in pinned listing. Reads observed: `sub_39B2E` @0x39B40 reads `@((dword_85CC-h'8534),gbr)` (gbr=8534 => FFFF85CC) and copies to FFFF855C (and 855C->855D) under gate `FFFF864A & 0x80` (0x39B36..0x39B3A). This is a consumer of 85CC, not a writer.
- No store to `FFFF85CC` via 8534+0x98 or 859C+0x30 or 8594+0x38 found.
- Misaddressed candidates checked: `sub_36012 @0x3605C` stores to `(dword_856C-h'8534)` = FFFF856C (word) — NOT 85A4/85CC. `0x3472C` (gbr=8594) stores word to `(dword_85CC+2-h'8594)` = FFFF85CE — NOT 85A4/85CC. (Matches WO65341/crosswalk misaddress note for 0x3605C.)
- Therefore 85CC producer remains unresolved (no runtime writer evidenced in pinned listing). Any "fixed 0xFF" value is not proven by a code writer in this trace.

## Precedence / freshness conclusion (bounded)
- **Evidenced writer path for FFFF85A4:** only the `sub_20DCE` snapshot copy of 0x28 bytes from FFFF85C4 base to FFFF859C base at 0x20F08 (INT_TRAPA62 context), which copies FFFF85CC -> FFFF85A4.
- **No alternate direct RAM writer to FFFF85A4 found** in pinned listing scan (bounded by search forms above).
- **FFFF85CC producer unresolved** (no direct writer found; only reads/copy-source observed). Freshness of 85A4 therefore depends on (a) 85CC's value provenance (unresolved) and (b) sub_20DCE having executed.
- The 4 named callsites all read FFFF85A4 as a live byte query input to sub_22C00; they do not write it. No runtime precedence conflict between multiple writers can be demonstrated because only one copy path was found.
- No VSL/rev-limiter/idle/temperature/RPM/Load/physical-unit claim. No FFFF84D7 claim.

## Evidence files
- `EVIDENCE/EL19A_WO90245_FFFF85A4_WRITER_PRECEDENCE_V1.md`
- `EVIDENCE/EL19A_WO90245_FFFF85A4_WRITER_MATRIX_V1.tsv`
