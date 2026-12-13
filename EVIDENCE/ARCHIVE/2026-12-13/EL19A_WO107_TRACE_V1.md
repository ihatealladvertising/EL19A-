# WO107 - Bounded sink-first search: injector pulse-width / fuel-quantity endpoint

**WO:** WO107 (IN_PROGRESS, owner `aistudio-sh705x-worker2-wo107-20261206`)
**Target:** VERSA f501.bin, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Listing:** `C:\Users\Vivian\AppData\Local\Temp\opencode\wo90076\stage16.lst` (SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`)
**Scope:** bounded sink-first register/driver/ISR search only. No XML/ROM/LST/scanner edits. No physical endpoint/unit claimed.

## Existing evidence / no-repeat boundary (not repeated)
- WO65813/WO65819/WO65822/WO65831 and WO90041 residual audit: no verified injector-PW endpoint.
- WO90041 residual audit (`EVIDENCE/EL19A_WO90041_RESIDUAL_SCOPE_AUDIT_V1.md`) states K-value/injector dead-time/latency/target AFR/lambda/AFR conversion/STFT-LTFT/cylinder trims NOT LOCATED; voltage-dependent lookup candidates 0x0FC40/0x110DA and 0x0FB32/0x10A74 remain unproven for latency/14V.

## Search performed (bounded)

| Search | Method | Result |
|---|---|---|
| ATU/OC/OCR/TGR/GR register-map symbols in code/data (excluding `.res.b` declarations) | regex over listing for `FFFFF4[4-7A-F]` / `GR1F..GR4D` / `OCR/OSBR/TIOR/TCR/TSR/TIER` symbols outside UNDEFINED map | Only ATU status-register code refs: `ATUII_TSR1B_W` read at `0x000260A` (`INT_ATU02_ICI0A` region per V9/V12 evidence context), and `ATUII_TSR3_W` reads/writes in `INT_ATU31_IMI3A` (`0x0002042C`), `sub_243AE` init (`0x00024354`), `sub_24448` (`0x0002448C`), `sub_27F80` (`0x00027F80`/`0x00027FF2`), `sub_2819E` (`0x0002819E`), `sub_282DA` (`0x000282DA`), `INT_ATU31_IMI3D` (`0x0002A072`), `INT_ATU31_IMI3B` (`0x0005F5FA`/`0x0005F7A0`/`0x0005F7B2`/`0x0005F7D6`). No GR/OCR/OSBR/TGR output-register code refs found. |
| Literal ATU register addresses FFFFF4xx used as code/data operands (excluding register-map `.res.b`) | regex for `\bFFFFF4[0-9A-F]{2}\b` outside labels/res declarations | 2 hits only: `0x0002822 mov.w word_2892,r0 ; h'FFFFF4FF` (sub_281E, BSC BCR2 write context) and `0x000246DC mov.w word_24726,r0 ; h'FFFFF4FF` (sub_246D8, BSC BCR2 write context). Neither is ATU output-compare/injector. |
| Specific GR/OCR/OSBR/ATU compare-register address literals (GR1F/1G/1H/OCR1/OSBR1/GR3A-D/GR4A-D etc.) as data/code operands | targeted regex for those FFFFF4xx addresses outside `.res.b` | **0 hits**. |
| ATU31 IMI3A/B/D handlers (candidate timer-driven output path) | disassembly inspection | `INT_ATU31_IMI3A` (`0x0002040C`): saves regs, sets GBR=`FFFF8634`, reads/clears `TSR3` (`0x0002042C`/`0x2043C`), adjusts timer/counter fields, dispatches callbacks/status bits (per existing annotation). No write to GR/OCR/port output register. `INT_ATU31_IMI3B` (`0x0005F766`): reads/clears `TSR3`, decrements byte counter at `FFFF1054+0x18E`, writes pulse-related timer fields at `TSR3+0x24/+0x2B` offsets (ATU3 register block) and restores SR/IMASK; no external injector port/MMIO output identified. `INT_ATU31_IMI3D` (`0x0002A064`): reads/clears `TSR3`, manipulates FFFF2F00 flags/counters and stores `GR?`-adjacent captured value (`mov.w @(h'28,r6),r2` then stores to RAM), not an injector drive output. |
| ISR vector table entries for ATU21/22/23/41/42 | vector table at 0x201B4..0x20214 | All point to `alt_Poweron_Reset` (`0x00021A9C`) in this image (no dedicated handlers). ATU31 IMI3A/3B/3D have handlers; IMI3C points to alt_Poweron_Reset. |

## Bounded negative result

No verified SH7058 injector pulse-width / fuel-quantity hardware endpoint or software output schedule was identified within this bounded search.

What was *not* found:
- No code/data reference to ATU output-compare/general-register addresses for channel 1/2/3/4 (GR/OCR/OSBR/TGR/GRx families in 0xFFFFF44E+ / 0xFFFFF4A8+ / 0xFFFFF4C0+ / 0xFFFFF600? not evidenced) outside the register map.
- No direct port/MMIO write identifiable as injector coil drive.
- No ISR/handler body writing an output-compare register value that could be traced as injector PW command.

What remains open (explicit boundary):
- Indirect/computed MMIO addressing into ATU register space (not covered by literal-address search).
- Possible output through peripheral blocks not represented by FFFFF4xx literal refs (e.g. port registers / other timer units) — not exhaustively searched here.
- The ATU3 IMI3B path does manipulate ATU3 register-block offsets (`+0x24/+0x2B` from TSR3 base) and a countdown byte; this is a candidate scheduling/control path but **not** proven to be injector PW/fuel-quantity output. A deeper trace of its inputs (`FFFF11E0` source, `FFFF1054+0x18E` producer, ATU3 channel purpose) would be needed.
- Fuel-quantity/PW may be computed but endpoint not located (consistent with prior WO90041/WO65813 negatives).

## Evidence rows
See `EVIDENCE/EL19A_WO107_TRACE_V1.tsv`.
