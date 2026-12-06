# WO104 - sub_2AA64 selector mapping (0x07, 0x16)

**WO:** WO104 (IN_PROGRESS, owner `aistudio-sh705x-worker2-wo104-20261206`)
**Target:** VERSA f501.bin, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**Listing:** `C:\Users\Vivian\AppData\Local\Temp\opencode\wo90076\stage16.lst` (SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`)
**Scope:** trace only; no XML/ROM/LST/scanner edits. No physical signal name/unit claimed.

## Existing evidence boundary (not repeated)
- WO90043 §6 already proves the two callsites and stores to `FFFF2CAC`/`FFFF2CAE`.
- WO90092 traces ATU-II channel 0 / PA0/TI0A for a separate capture path; not transferred to selectors 0x07/0x16.

## Callsite facts (verified)

| Call PC (JSR) | delay-slot / arg | selector (R4) | post-call handling | destination store |
|---|---:|---:|---|---|
| `0x0002537A` | `0x0002537C mov #7, r4` | `0x07` | `extu.w r0,r2`; `shlr2` x3; `mov.w r2,@r5` where `r5=FFFF2CAC` (`off_254EC`) | `0xFFFF2CAC` (`0x00025388`) |
| `0x0002538A` | `0x0002538C mov #h'16, r4` | `0x16` | `extu.w r0,r0`; `shlr2` x3; `mov.w r0,@(2,r5)` where `r5=FFFF2CAC` | `0xFFFF2CAE` (`0x00025398`) |

Both calls are in the same routine region (literal pool `off_254EC = 0xFFFF2CAC` at `0x000254EC`). JSR delay-slot supplies selector (SH-2 delay slot executes before JSR target takes effect).

## sub_2AA64 internals (verified)

Entry: `sub_2AA64` at `0x0002AA64` (prologue saves r10-r14/pr; reads SR IMASK, raises IMASK to 0xF, preserves old IMASK in r6).

Selector dispatch (R4, extu.b into R5):
- `0x0002AA86 cmp/gt #0xB,r5` / `bt loc_2AA9A`:
  - **if selector <= 0x0B (branch1, taken for 0x07):** `r10=FFFFF800` (base), `r12=FFFFF819` (`ADCR0_B`), `r14=FFFFF818` (`ADCSR0_B`), `r13=selector` (0x07), `r11=0x13`. BRA `loc_2AAD0`.
- `loc_2AA9A` (`0x0002AA9A`): `cmp/gt #0x17,r5` / `bt loc_2AAB8`:
  - **if 0x0C <= selector <= 0x17 (branch2, taken for 0x16):** `r10=FFFFF820`, `r12=FFFFF839` (`ADCR1_B`), `r14=FFFFF838` (`ADCSR1_B`), `r5 = selector-0x0C` (`0x0A` for 0x16), `r13=adjusted selector (0x0A)`, `r11=0x13`. BRA `loc_2AAD0`.
- **if selector >= 0x18 (branch3):** `r12=FFFFF859` (`ADCR2_B`, `word_2AB36`), `r14=FFFFF858` (`ADCSR2_B`, `r12-1`), `r10=FFFFF840` (`r14-0x58+0x40`), `r13=(selector-0x18)|0x08`, `r11=0x23`.

Common ADC sequence (`loc_2AAD0`..`0x0002AB32`, verified):
1. `0x2AAD0-0x2ADA`: read ADCR byte (`@r12`), clear bit `0x20` (`and #0xDF`), store back.
2. `0x2AADC`: store `r13` (channel/index) to ADCSR (`@r14`).
3. `0x2AADE-0x2AE4`: read ADCSR, clear bit `0x80` (`and #0x7F`), store back.
4. `0x2AAE6-0x2AEA`: read ADCR, set bit `0x20` (`or #0x20`), store back.
5. `0x2AAEC-0x2AAF0`: poll ADCSR (`@r14`) `tst #0x80`; loops while bit7 is 0 (`bt loc_2AAEC`).
6. `0x2AAF2-0x2AAFC`: read ADCSR, clear bit `0x80`, store.
7. `0x2AAFE-0x2AB04`: read ADCR, clear bit `0x20`, store.
8. `0x2AB06`: store `r11` to ADCSR.
9. `0x2AB08-0x2AB0C`: set ADCR bit `0x20`.
10. `0x2AB0E-0x2AB1E`: restore saved SR IMASK bits (`r6`) into SR (keeps other bits via masks `0xFF0F`/0x90/0xF0 path as coded).
11. `0x2AB20-0x2AB26`: compute result address `r10 + (extu.b(selector_original_r5)*2)` and read word `mov.w @(r0,r10),r2`; return `extu.w r2` in r0.

## Selector-to-register mapping (evidence-bound)

| Selector | Branch | ADCSR | ADCR | ADDR base | channel/index written (r13) | result read address | Register name (listing) |
|---:|---|---:|---:|---:|---:|---:|---|
| `0x07` | branch1 (<=0x0B) | `FFFFF818` | `FFFFF819` | `FFFFF800` | `0x07` | `FFFFF800 + 0x07*2 = FFFFF80E` | `ADCSR0_B` / `ADCR0_B` / `ADDR7H_B` |
| `0x16` | branch2 (0x0C..0x17) | `FFFFF838` | `FFFFF839` | `FFFFF820` | `0x0A` (`0x16-0x0C`) | `FFFFF820 + 0x0A*2 = FFFFF834` | `ADCSR1_B` / `ADCR1_B` / `ADDR22H_B` |

## What this proves / does NOT prove
- **Proves:** selectors 0x07 and 0x16 are sampled through the SH7058 on-chip A/D converter register banks (ADCSR/ADCR/ADDR), not ATU input-capture. Selector 0x07 selects ADC0 bank/channel index 0x07 (ADDR7). Selector 0x16 selects ADC1 bank with adjusted channel index 0x0A (ADDR22). Returned 16-bit word is `>>3` by caller before storage to FFFF2CAC/FFFF2CAE.
- **Does NOT prove:** physical signal names, pin mux/package pin, board net, electrical scaling, or sensor identity for ADDR7/ADDR22. No ATU/peripheral interrupt routing was evidenced for this ADC sampling path (it is polled; `tst #0x80` loop). Fitted package/board signal remains unknown.

## Bounded unknowns
- Exact SH7058 ADC channel-to-pin mapping for ADDR7/ADDR22 on the fitted package/board (not in ROM evidence).
- Any higher-level producer/consumer semantic for FFFF2CAC/FFFF2CAE beyond storage sites already bounded by WO90043 §6.
- Branch3 (selector >=0x18, ADCSR2/ADCR2/ADDR24+ path) not required by WO104; not fully characterized here.
