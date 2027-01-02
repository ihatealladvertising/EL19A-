# EL19A f501 live test plan — green / yellow / red

Date: 2026-12-30
Target: `VERSA f501.bin` (SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)
Static basis: `EVIDENCE/EL19A_SECURITY_STATIC_EVIDENCE_MAP.md` (sections 6.1–6.8) and
`EVIDENCE/EL19A_PROGRAMMING_CHAIN_PLAN.md` (sections 2.2.1, 2.2.2).

This is a plan only. No ECU, CAN or bench test was done. Live programming stays NO-GO.
Do not run these scripts live until the local pro tuner is present, a battery maintainer
is connected, and the session procedure below is agreed.

## 0. Live session procedure (before any frame)

1. Local pro tuner present. Battery maintainer connected. Stable 12 V supply.
2. Confirm the ECU is the f501 target with the established 0x23 read path (GREEN G1–G2).
3. Record the baseline GREEN snapshot to the JSON log before any yellow request.
4. One script at a time. One operator. Log every request and response.
5. Stop on the first unexpected response, timeout, or NRC 0x36. Do not retry.
6. Power cycle is the recovery for any yellow state change. Do not send red frames to recover.

## 1. Risk classes

| Class | Meaning | Rule |
|---|---|---|
| GREEN | Read-only. No ECU state change. SID 0x23 reads only. | Safe default probe. |
| YELLOW | Small state change with known handler and a recovery path (power cycle). One shot only, gated by read preconditions. | Only after GREEN passes, with tuner present. |
| RED | Flash/RAM transfer, kernel call, erase, 0x4B34 entry, or a second key attempt. Can write flash, crash the ECU, or hard halt it. | Not implemented in the green/yellow scripts. Needs separate review and explicit go. |

## 2. GREEN probes (implemented)

Script: `python tools/el19a_live_probe.py green --live`
(add `--scan-ram` for the pointer scan; default preview without `--live`).

Mechanism: SID 0x23 memory reads through the executed WO90386 reader transport
(`tools/el19a_flash/reader_adapter.py`). No state-changing frame is sent.

| ID | What is read | Blockers addressed / evidence recorded |
|---|---|---|
| G1 | ROM identity fields: reset vector `0x0`, SCode `0x5FE0`, part number `0x8204`, chip marker `0x4FD2`, FID `0x13A98`, `TRAPA #0x3E` vector `0x200FC`, ROM gates `0x8CD3`, `0x87C8`, `0x8F22`, `0x94C6` | Confirms target identity and transport before any yellow probe. |
| G2 | State block: `U32[FFFF8440]`, flags `FFFF8444/8445`, expected key `FFFF8448`, attempt counter `FFFF844C`, expected word `FFFF8454`, `U32[FFFF821C]`, gate word `FFFF8230` | Closes "runtime values not verified": diag state, message state, attempt counter, `sub_33FE()==0x40`, dispatch bits. |
| G3 | Security/gate bytes: `U8[FFFF82E0]` bit 1, `U8[FFFF827D]`, `U8[FFFF83D3]`, `U8[FFFF83AD]` bit 3, seed source `U32[FFFFB310]`, `U8[FFFF858A]`, `U8[FFFF99F1]` bit 7, `U8[FFFF860D]` bit 5, `U8[FFFF1D48]`, `U16[FFFFB36E]` | Baseline for 6.7.1 bit 1 clear, 6.3 gate, and S4/S9 gate preconditions. |
| G4 | Digest data: `U32[FFFF8500]` length, 20 bytes at `FFFFAB4C`, `U32[FFFF8560]` path B length source | Closes 6.1/6.2/6.4/6.7.2 runtime values. |
| G5 | RAM vector slot `U32[FFFF85FC]` | Closes 6.8.3: is the `TRAPA #0x3E` slot `0x264C` (Poweron_Reset), `0x4B34`, or other? |
| G6 | Staging entries: `FFFF1800`, `FFFF1810` (12 B), `FFFF1820` (12 B), `FFFF1830`, `FFFF1000`, `FFFF1010` (12 B), `FFFF1020` (12 B), `FFFF8478` (16 B) | Closes 6.8.4: is RAM code present at the `0x4B34` outbound entries? Flags SH trampoline prefix `D001 402B 0009`. |
| G7 | Optional `--scan-ram`: byte scan of `FFFF8500..FFFFBD00` and `FFFF1000..FFFF1848` for `00 00 4B 34` | Closes 6.8 RAM/staged pointer question: does any RAM word hold `0x00004B34`? |

GREEN does not close: boot-loader behavior, retained-RAM state before reads, the 203
dynamic indirect call sites, or 753 inherited-GBR helpers.

## 3. YELLOW probes (implemented, gated)

Script: `python tools/el19a_live_probe.py yellow --live --confirm-yellow`
Options: `--no-key`, `--arm-gate`, `--probe-unestablished`, `--no-crc`, `--gate-settle-s`.
Run GREEN first. The yellow script reads a full baseline and aborts before sending if it fails.

| ID | Frame | Preconditions (checked by read-back) | What it closes / expected result | Hard stop |
|---|---|---|---|---|
| Y1 | `27 01` | `U32[FFFF844C] < 2` | Seed source `U32[FFFFB310]` returns `67 01 <seed4>`; offline key computed; `U32[FFFF8440]` becomes 1. Confirms 6.6.3 path. | Any NRC/timeout; no retry. |
| Y2 | `27 02 <key4>` (one attempt) | Y1 returned seed; fresh `U32[FFFF8440]==1`; `U32[FFFF844C]<2` | One computed key. Positive `67 02`, state 2, read-back of `U8[FFFF82E0]` before/after (tests 6.7.1 clear at `0x2C022`), expected key `FFFF8448`. | Any negative, including `0x35`; never resend. Second bad key is RED. |
| Y3 | `31 82 01` | `sub_33FE()==0x40`; `U16[FFFF8230] & 0xA200 != 0`; `FFFF827D != 2`; `FFFF83D3 != 2` | Reads digest gate via `loc_1586 -> sub_14DE` (6.3). Records response and gate/mirror read-back. Skipped when preconditions fail. | Any NRC/timeout or unexpected response. |
| Y4 | `31 82 00` (optional, `--arm-gate`) | Same as Y3; gate `FFFF827D != 1` | Sets gate 1, then digest loop compares `FFFF8500 + len` against `FFFFAB4C`; gate becomes 2 (pass) or 8 (fail). Tests 6.1–6.3 live. Skipped without `--arm-gate`. | Any NRC/timeout or unexpected response. |
| Y5 | `10 85` (optional, `--probe-unestablished`) | Last steps only; one frame; no follow-up | Confirms S0 negative response (static expects NRC `0x12`). | Stop on timeout or unexpected positive `50 85`; review before any follow-up. |
| Y6 | `31 81` (optional, `--probe-unestablished`) | Last steps only; one frame; no follow-up | Confirms S2 negative response (static expects NRC `0x12`, no erase routine). | Stop on timeout or unexpected positive `71 81`. |

YELLOW does not send `34 80`, `36`, `37`, `BF`, `34 83`, or any `0x4B34`/vector write.
The `31 82` reply path can copy a gate value of 2 into `FFFF83D3`; that is why Y3/Y4 are
skipped when `FFFF827D == 2` or `FFFF83D3 == 2` (it could arm the `loc_154E` TRAPA path).

Wire framing note: outgoing frames append `~CRC16` little-endian by default, matching
`el19a_j2534_flash.py`. The static map does not prove the physical CRC placement. Use
`--no-crc` if the first live exchange shows the CRC is not on the wire.

## 4. RED tests (not implemented)

Do not run until green/yellow evidence is reviewed and the tuner agrees.

| ID | Test | Why red |
|---|---|---|
| R1 | `34 80` RAM write with real data | Writes RAM window, can advance state 2->3 and call `sub_31070` clear loops. |
| R2 | `36` block transfer | Writes decoded 32 B blocks at `FFFF8478+idx*32`, advances state. |
| R3 | `37` expected word and `BF 01` arm | Moves state to 4/5; state 5 + bit 1 lets `sub_31070` call `FFFF8478`. |
| R4 | `34 83` finalize / kernel call | `sub_31070` runs `jsr @r4` at `0x31196` to `FFFF8478`; unprovisioned RAM can crash the ECU. |
| R5 | RAM kernel staging `FFFF1800/1810/1820`, code at `FFFF1010/1020` | Writes live RAM code entries; can run from `0x4B34`. |
| R6 | Enter `0x4B34` or write `U32[FFFF85FC]=0x4B34` | Flash hardware primitive; drives `FFFFE800..07` and calls RAM entries. |
| R7 | `31 81` erase with parameters, or after a positive probe | No erase routine is established; live flash control is unproven. |
| R8 | `34 82` transfer / NCS block dialect | f501 `34 82` handler is NOT ESTABLISHED. |
| R9 | Second bad `27 02` key | Counter reaches 2 -> NRC `0x36` and transport state 7 hard halt `sub_31354`. |
| R10 | Any write to flash registers `FFFFE800..07` or flash address range | Flash control / erase / program changes ECU ROM. |
| R11 | Any request after an unexpected positive `10 85` response | Session behavior unknown; stop and power cycle first. |

## 5. Blocker closure map

| Open blocker | Closed by |
|---|---|
| Runtime values of `U32[FFFF8440]`, `U32[FFFF821C]`, `U8[FFFF82E0]` bit 1, gate bytes | GREEN G2–G3; yellow read-backs |
| Is `FFFF8560..8561` populated (`sub_B0C1A` live)? | GREEN G4 |
| Is `U8[FFFF82E0]` bit 1 cleared by `loc_2C00E`? | Y2 read-back (state transition observed) |
| Digest length / stored digest source | GREEN G4; Y4 (optional) |
| `sub_33FE()==0x40` and record dispatch gates | GREEN G2; Y3/Y4 preconditions |
| RAM vector slot `U32[FFFF85FC]` content | GREEN G5; G7 scan |
| RAM code at `FFFF1810/1820/1010/1020` | GREEN G6 |
| RAM pointer `0x00004B34` anywhere in staged windows | GREEN G7 (`--scan-ram`) |
| S0 `10 85` / S2 `31 81` negative behavior | Y5 / Y6 (optional, one frame) |
| 203 dynamic indirect call sites, 753 inherited-GBR helpers | Stay unresolved; static only, or red runtime tests |
| Boot loader / retained RAM / DMA | Stay unresolved; not testable from these scripts |
| `FFFF8561` ROM writer | Stay unresolved; runtime read via GREEN G4 only |
| Erase / transfer / kernel / `0x4B34` entry | RED only; stays NO-GO |

## 6. Hard limits

- No live test was run. GREEN/YELLOW scripts are offline-tested with fake transports only.
- A positive yellow result does not establish f501 programming. Programming stages stay
  NOT ESTABLISHED and live programming stays NO-GO.
- No retry logic exists. No firmware payload is staged or sent.
- Keep all work uncommitted per project rule; logs go to `EVIDENCE/EL19A_LIVE_PROBE_LOGS/`
  when `--live` is used without `--log`.
