# WO90246 — FFFF83FA / 0x0F226 transient Y-axis runtime-producer trace (bounded)

## Scope / constraints
- Bounded local trace only; RECORD_ONLY; no XML/ROM/LST/scanner/donor-definition edits.
- Target ROM: `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` (1048576).
- Pinned Stage-16 listing: `C:\Users\Vivian\AppData\Local\Temp\opencode\wo90076\stage16.lst` SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- No runtime evidence / no RAM dump.

## Question (WO)
Trace how Y-axis vector at FFFF83FA is populated/refreshed (extent, width, value domain, runtime gates). WO states "ROM label 0x0F226 is not itself a ROM-resident axis" and "Y dynamically supplied from RAM FFFF83FA; do not treat 0x0F226 as a ROM breakpoint array."

## Method / denominator
- Pinned listing search for `FFFF83FA`, `F226`, `off_964C0/off_AC68C`, and disassembly around all 83FA refs.
- Direct ROM byte read at 0xF226/0xF22E.
- Consumer callsite context reads (0x962F0/9631E/AC4BE/AC4EC).
- Denominator: pinned-listing symbol/literal hits + ROM byte read + direct block reads. Not a global computed-pointer/callback/alt-base proof.

## Key finding (premise correction, evidence-backed)

**The Y axis consumed by the four transient maps is ROM-resident at 0x0000F226 (8 bytes), not a RAM vector at FFFF83FA.**

- `sub_962B8` loads `r5 = [off_964C0] = 0x0000F226` (0x962F0) and passes r5 as Y-axis pointer to `sub_22C00` for AC62 (0x96300) and ACE2 (0x9632E, same r5). It sets `r6 = r5+8 = 0x0000F22E` as X-axis pointer.
- `sub_AC488` loads `r5 = [off_AC68C] = 0x0000F226` (0xAC4BE) and passes to `sub_22C00` for ACA2 (0xAC4CE) and AD22 (0xAC4FC); X = r5+8 = 0xF22E.
- `off_964C0` @0x964C0 = `.data.l dword_F21C+h'A` = literal `0x0000F226`. `off_AC68C` @0xAC68C same literal. These are ROM pointers (SH7058 ROM mapped at 0x00000000).
- `sub_22C00` (0x22C00) uses r5 as 1st-axis base (`mov r5,r0; jsr sub_233CC`) and r6 as 2nd-axis base; 8x8 UBYTE, raw byte axis search (sub_233CC). So it reads axis breakpoint bytes from the pointer passed.
- ROM bytes at 0x0000F226 (8 bytes, Y): `0E 18 20 2A 35 3F 4A 54` (decimal 14,24,32,42,53,63,74,84) — ascending byte breakpoint vector.
- ROM bytes at 0x0000F22E (8 bytes, X): `18 24 2E 38 46 58 68 78` (decimal 24,36,46,56,70,88,104,120) — ascending byte breakpoint vector.
- Therefore the axis vectors for all four callsites are the same ROM-resident constants at 0xF226/0xF22E. No runtime RAM vector is passed to sub_22C00 for these maps.

This contradicts WO90232 V2 text stating "Y breakpoint vector is dynamically supplied from RAM base FFFF83FA..." / "runtime RAM axis vectors, not ROM-resident arrays at 0x0F226/0x0F22E". The listing/ROM evidence shows the opposite for the actual 4 callsites.

## What FFFF83FA actually is (RAM state, not an axis vector)

`FFFF83FA` is referenced as a small RAM state struct (byte-accessed at +0, +1, +2) in `sub_2EF6C` and initialized in `sub_2B268`. It is NOT passed as the 8-element axis pointer to sub_22C00.

### Observed accesses
- `sub_2B268` @0x2B2C2: stores `#0` to `FFFF83FA` (byte `mov.b r0,@r6` where r6=FFFF83FA). Also clears `FFFF83FB` (+1) to 0 at 0x2B2C0. Init context: routine sets gbr=FFFF33D4, clears several RAM ranges/fields.
- `sub_2EF6C` @0x2F050: reads `FFFF83FA+0` (byte) into r6/r0, uses as index into `FFFF83BD` table (`mov.b r5,@(r0,r2)` stores FFFF2F00+0x27B into FFFF83BD[index]), increments and stores back to `FFFF83FA+0` (0x2F068) and increments/stores `FFFF83FA+1` (0x2F06A-0x2F06C). Guarded by FFFF9BFF flags (0x2F048/2F04C).
- `sub_2EF6C` @0x2F098: reads `FFFF83FA+1` into r0 (0x2F0A0) and compares to FFFF9B1C count.
- `sub_2EF6C` @0x2F14C: clears `FFFF83FA+1` and `FFFF83FA+0` to 0 (0x2F154/0x2F158). Then builds a byte sequence in `gbr+5+index` area (gbr=FFFF8105, so FFFF810A+index) using values from FFFFA074-related structure / ROM table 0x12E38 and FFFF2150+0x83C; uses `FFFF83FA+2` as a loop-comparison counter (0x2F1A0 reads @(2,r3), 0x2F25C path). Also stores selected bytes into `gbr+5+index` (0x2F1E0/0x2F1EC/0x2F208/0x2F2B6 etc.) and updates `FFFF83FA+0` (0x2F276/0x2F284). At end @0x2F2E4 clears `FFFF83FA+0` to 0.
- `sub_2EF6C` @0x2F276: reads `FFFF83FA+0`, uses as index into FFFF83BD, stores byte to gbr+5+index, increments `FFFF83FA+0`.
- `sub_2EF6C` @0x2F2E4: stores 0 to `FFFF83FA+0`.

### Interpretation (bounded)
- FFFF83FA+0 / +1 appear to be byte counters/indices; +2 is compared as a count/limit. The routine builds/walks an indexed byte list in the FFFF810A.. region (gbr+5), not a ROM-axis vector for sub_22C00. No evidence it is the 8-byte Y breakpoint vector for the 4 transient maps.
- The literal `h'83FA` appears as ROM constant `word_2F226` at ROM 0x2F226 (used to load r6/r3 with FFFF83FA). This is a constant address word in code/data, not an axis table.

## Consumers (actual Y axis pointer used)
- `sub_962B8` @0x962F0: `r5 = 0x0000F226` (ROM). `r6 = r5+8 = 0x0000F22E`. `r7 = extu.b(FFFF859C+8)`. Calls `sub_22C00` @0x96300 (AC62) and @0x9632E (ACE2). Same r5/r6/r7 base for both calls in same routine invocation (r5/r6 reloaded same constants). Results staged to FFFF2150+0x920.
- `sub_AC488` @0xAC4BE: same ROM pointers/constants, calls sub_22C00 @0xAC4CE (ACA2) and @0xAC4FC (AD22). Results staged to FFFF2150+0x921.
- All four callsites use identical ROM axis pointers (0xF226/0xF22E) and identical 1st query source (FFFF859C+8). The axis bytes are ROM constants, so "population/refresh" does not apply to them.

## Answer to WO objective
- **Vector at FFFF83FA is not the transient-map Y axis.** It is a RAM state/counter byte area touched by sub_2B268 (init to 0) and sub_2EF6C (counter/index updates at +0/+1/+2). Extent/width evidenced only for bytes +0,+1,+2 (byte accesses observed). No 8-element breakpoint-vector semantics evidenced.
- **Actual Y axis for AC62/ACE2/ACA2/AD22 is ROM 0x0000F226, length 8 bytes, width 1 byte each, values 0E 18 20 2A 35 3F 4A 54 (ascending).** X axis ROM 0x0000F22E: 18 24 2E 38 46 58 68 78. Static ROM data; no runtime population/refresh.
- No physical-unit claim.

## Evidence files
- `EVIDENCE/EL19A_WO90246_FFFF83FA_RUNTIME_AXIS_V1.md`
- `EVIDENCE/EL19A_WO90246_FFFF83FA_AXIS_PATH_MATRIX_V1.tsv`
