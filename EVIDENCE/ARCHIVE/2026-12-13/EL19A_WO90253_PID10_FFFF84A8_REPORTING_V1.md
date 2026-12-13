# WO90253 — PID-10 reporting path and FFFF84A8 / scalar 0x08438 source audit (bounded)

## Scope / constraints
- Bounded local trace only; RECORD_ONLY; no XML/ROM/LST/scanner/donor-definition edits.
- Target ROM: `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` (1048576).
- Pinned Stage-16 listing: `C:\Users\Vivian\AppData\Local\Temp\opencode\wo90076\stage16.lst` SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- No runtime evidence / no RAM dump.

## Method / denominator
- Pinned listing symbol/literal search for `FFFF84A8`, `84A8`, `08438/8438`, `PID10`, and OBD-mode dispatch (`cmp/eq #h'10` clusters) around RAM 0xFFFF83D6/0xFFFF84xx.
- ROM 32-bit BE pattern scan for `FF FF 84 A8` and `00 00 84 38`.
- Direct context-window reads in pinned listing.
- Denominator: pinned-listing symbol/literal hits + ROM 32-bit BE pointer-pattern scan + direct block reads. Not a global computed-pointer/callback/alt-base proof.

## Finding A — FFFF84A8 (target RAM byte)
- **Definition:** `FFFF84A8` is defined in pinned Stage-16 listing at line 475075 as `FFFF84A8  FF  UNDEFINED .res.b 1` (RAM slot; adjacent context shows surrounding 0xFFFF85xx/0xFFFF84xx RAM-resident symbols).
- **Direct ROM code refs:** NONE found in pinned listing by symbol name (`FFFF84A8`/`byte_FFFF84A8`/`word_FFFF84A8`/`unk_FFFF84A8`) and no 32-bit BE ROM pointer literal `FF FF 84 A8` found in `VERSA f501.bin`.
- **ROM data byte at 0x000084A8:** listing shows `byte_84A8` at ROM file offset 0x000084A8 (line 14620) value `0x00` (`.data.b 0`), within a calibration/data table neighborhood (`word_84A6` 0x0420 at 0x84A6, `byte_84A9` bytes 00 1E 32, `dword_84AC` 0x64FF2819 etc.). It is referenced as a ROM data pointer literal by `off_5A664 = 00 00 84 A8` (listing line 169893) used by `sub_5A494` at 0x5A514 (`mov.l off_5A664,r5; mov.b @r5,r2`) — this reads ROM byte 0x84A8 (a calibration constant), NOT RAM FFFF84A8.
- **Producer trace (FFFF84A8 RAM):** NO ROM producer/write site identified (static negative). No GBR/indexed/base+disp proof to this exact RAM address found in this bounded pass.
- **PID-10 relation:** NO direct evidence linking RAM FFFF84A8 to PID-10/MAF reporting in pinned listing. The only 0x84A8 use found is ROM calibration constant consumption in sub_5A494 (see Finding C).

## Finding B — scalar 0x00008438 (target ROM scalar/address)
- **Listing location:** `00008438` is labeled `loc_8438` (line 14536) containing bytes `5C 00` disassembled as `mov.l @(0,r0), r12` (line 14537), followed by `word_843A = FF 00` and `dword_843C = 00 28 00 1E 00 0D 08 00`. This sits inside a data/odd-code region (not a clean scalar word).
- **32-bit BE pointer refs in ROM:** `00 00 84 38` found at ROM offsets `0x323C4, 0x37EE0, 0x73124, 0x738C0, 0x964D4, 0xAC6A0, 0xB93C4` (7 hits). Listing resolves these as `.data.l loc_8438` pointer entries (e.g. off_37EE0 line 80656, off_73124 line 235345, off_738C0 line 236611, off_964D4 line 325164, off_AC6A0 line 382886, off_B93C4 line 415469). One hit (`0x323C4`) maps into an instruction-byte window near 0x323C2 (not a standalone literal pool label in that view) — treated as bounded/possible coincidence unless separately resolved.
- **Producer/consumer meaning:** No evidence that 0x08438 is a runtime scalar read as "PID-10 source value". It is used as an address/pointer constant (`loc_8438`) in data tables. No formula/producer chain for a scalar value at 0x08438 was established.
- **PID-10 relation:** UNPROVEN. No direct request-to-output path from 0x08438 to PID-10 response payload identified.

## Finding C — nearest OBD/request-to-output evidence (bounded, mode/response context)
- `sub_54EA` (0x000054EA, line 12921): sets GBR=`FFFF83D6` (word_5584). If `byte @(gbr)` (byte_83D6 / 0xFFFF83D6) `cmp/eq #h'10` is true (line 12927), it calls `sub_4FF4`, `sub_50F4`, then `sub_51FE/sub_5240/sub_52E2` and copies 10 bytes from `gbr+0x2D+index` to `gbr+1+index` (loop 0x552A..0x553E), sets `gbr+0` to 0x20, then restores SR mask from r4 nibble. This is a bounded request/response buffer formatting path (response built in FFFF83D7.. region). **Not labeled PID-10 (MAF) in listing; it is a mode/value==0x10 gate on 83D6.**
- `sub_4FF4` (0x4FF4, gbr=FFFF83D7): computes differences between received buffer bytes and ROM table `word_5150/h'5588` (per-byte subtract loop).
- `sub_50F4` (0x50F4, gbr=FFFF83E4): transforms/accumulates buffer bytes using ROM table at 0x559C and stores results into 83E4+ offsets.
- `sub_51FE` (0x51FE): formats nibbles from byte at FFFF83E8 into 83F6/83F7 using ROM table 0x55E0.
- `sub_5240` / `sub_52E2`: further response-field formatting into FFFF83F6+/FFFF83EE+ regions using ROM tables 0x5FE0/ATUII table etc.
- **PID-10 (MAF, Mode 01 PID 0x10) specific path:** NOT identified by name/evidence in this bounded pass. The 0x10 compare above is on request/mode byte 0xFFFF83D6, not a proven PID-10 MAF response source.

## Finding D — sub_5A494 ROM-constant use of 0x84A8 (NOT RAM FFFF84A8)
- `sub_5A494` (0x5A494, lines 169601+): computes a scaled word from `FFFF84C8+0x1E` and table `0x10BA4` indexed by `FFFF84C8+1` (clamped to 4), stores to `FFFF1054+0x124` (0x49<<2). Guarded by `FFFF99F4+0xA` bit 0x02 and `sub_228F0(0x59)` result.
- Then compares `(FFFF1054+0x63C)` vs ROM byte `@0x84A8` (0x00) and selects/stores a byte from ROM table `0x84EE/0x84EF` into `FFFF1054+0x134` (0x4D<<2). This is a ROM calibration constant path; no RAM FFFF84A8 producer/consumer.

## Conclusion / boundaries
- **FFFF84A8 RAM producer/consumer:** UNPROVEN / no ROM code refs found (static negative). RAM def exists only.
- **0x00008438 scalar source:** UNPROVEN as scalar. Address is used as pointer literal `loc_8438` in several data tables; not a proven PID-10 reporting source.
- **PID-10 reporting path:** only bounded OBD-mode/request-buffer formatting path around sub_54EA (83D6==0x10 gate) was evidenced; it is NOT proven to be SAE PID 0x10 MAF output. No injector hypothesis supported.
- **Injector hypotheses remain unproven:** no evidence connects FFFF84A8/0x8438 to injector pulsewidth, dead-time, flow, or MAF scaling.

## Evidence files
- `EVIDENCE/EL19A_WO90253_PID10_FFFF84A8_REPORTING_V1.md` (this report)
- `EVIDENCE/EL19A_WO90253_PID10_SOURCE_MATRIX_V1.tsv`
