# WO90272 — NTC and sensor signal-path checkpoint V1 (shared-RAM correction)

**Status:** IN_PROGRESS. **Authority:** RECORD_ONLY. No ROM, XML, calibration or source changes.

## Target and image identity
Pinned target: VERSA f501.bin / EL19A / SH705822N / FID 8CMCKRN5, 1MiB, source/container/decoded SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a. Annotated listing SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549. The companion TSV preserves per-image container/member/decoded hashes, raw FID, offset, CPU and coverage. Qashqai and both 14ME6B source ZIP hashes remain unresolved because they are absent from the WO90270 artifact; EE310 is a 512KiB source-only candidate and is excluded from code-semantic voting.

## AN27 NTC path and the two RAM representations
At 0x28B20, target code selects ADC channel 0x1B / AN27 with sub_253C0. The raw 10-bit result is stored at U16[FFFF17B4], shifted right two to U8[FFFF8588], and passed to sub_22E28 with curve 0x0F406 at 0x28B38. The curve result is staged at FFFF8589 and FFFF84C1. This direct curve byte is the raw-minus-50°C representation (equivalently encoded byte = °C+50); it is not the final filtered/normalized query representation.

The same AN27 chain then passes through the FFFF84B8-based conditioning path (loc_353EC / sub_3548A, sub_35550, sub_354C0 or sub_354E6). The filtered, slew-limited or failsafe-managed byte is stored back to FFFF84C1. sub_35570 reads FFFF84C1, clamps values below 0x0A to zero and values at/above 0xAA to 0xFF, and rescales the interval [0x0A,0xAA] to [0,255], writing FFFF84BF.

A seven-byte block copy at 0x20ECC (sub_2245C) copies FFFF84BB..FFFF84C1 to FFFF84B4..FFFF84BA. Therefore:
- FFFF84B8 is a snapshot of FFFF84BF, the rescaled AN27 temperature byte. Its established axis conversion is °C = byte*0.625−40.
- FFFF84BA is a snapshot of FFFF84C1, the direct 0x0F406 curve byte. Its established conversion is °C = byte−50.
These are related values from the same AN27 acquisition, not interchangeable aliases: one is the normalized/rescaled representation and the other is the direct curve output. A second seven-byte history copy to FFFF84C2..FFFF84C8 preserves the source window for slew/history state.

## Correction: 0x0E9BC reads AN27-derived FFFF84BF, not AN31/IAT
Target readers at 0x37F2E, 0x37F74 and 0x28BBC use U8[FFFF84BF] before sub_22DF8 reads table 0x0E9BC. FFFF84BF is the rescaled AN27 ECT byte described above and is mirrored to FFFF84B8 by the seven-byte snapshot. The earlier V1 wording calling this an AN31/IAT-side query was incorrect and is superseded. The lookup output enters branch/local state including GBR+0x7E; its final calibration function and actuator sink remain unproven. Juke mTINWFT and 1TV1B naming/scaling remain donor-only.

AN31 is a separate ADC acquisition: sub_28B0C selects channel 0x1F at 0x28B5E, and sub_22E28 reads 0x0F406 at 0x28B6E to stage FFFF84BC. The later AN31 conditioning path at loc_3567C/sub_366A4 has separate state; it is not the FFFF84BF query used by 0x0E9BC. The separate OBD PID-0F path involving U16[FFFF17B0] and 0x0F406 at 0x38D6C also remains a distinct acquisition/readout path. Physical sensor/connector identity for each ADC channel still requires pin/wiring evidence.

## 0x0A452 — temperature/RPM scheduler inputs, generic sink only
At 0xAEE4C, sub_22C00 reads 0x0A452 with Y/R5 = U8[FFFF85A4] (RPM floor-bin x400) and X/R6 = U8[FFFF84BA] (direct AN27 curve byte, °C = raw−50). The return is staged at FFFF130B and enters generic multi-curve scheduler state through FFFF16FC / FFFF16DC / FFFF16F0 / FFFF1700. This does not prove an idle, spark, ignition or coil-output function.

## FFFF85A4 shared RPM query provenance
U8[FFFF85A4] is FFFF859C+8. The bounded target path derives FFFF85CC from U16[FFFF85CE] by shifting right five and saturating at 0xFF; FFFF85CE is derived from U16[FFFF8596] in loc_3470C/sub_3470C. The 0x28-byte periodic mirror in sub_20DCE copies FFFF85C4..FFFF85EB to FFFF859C..FFFF85C3, so FFFF85CC becomes FFFF85A4. Target Mode 01 PID 0x0C uses U16[FFFF85DA] at 12.5 RPM/LSB on its unsaturated response path. Combining these two bounded paths gives U8[FFFF85A4] = min(U16[FFFF85DA]>>5,255) = floor(RPM/400), saturated at 255. This is a known-path result, not a global single-writer/freshness claim: FFFF85CC's full producer set is not closed, and the periodic copy is not guaranteed simultaneous with every reader.

## MAF falsification: 0x0FEE0
EL19A reads 0x0FEE0 at 0x369EA through sub_22E98 using U16[FFFF184C]<<4. The result flows through FFFF84A6, clamp FFFF1840 and sub_36A26 first-order lag to FFFF1810; sub_36E02 compares the target against actual TPS feedback FFFF1820. This is ETC throttle-target conditioning, not MAF linearization. The Juke mQTBL / V6 mPAMBCOV resemblance is rejected as target MAF semantics; no exact payload/geometry match is present in the eight MR20 images.

## Open
0x0F3A6/0x0F3EE retain mTTWISC candidate leads but lack a closed target reader/query/consumer trace. Physical connector/pin, full ADC mux/reference/trigger, complete 85CC writer coverage/freshness and per-MR20 code-side paths remain open. Hardware/control, firmware, calibration and operational compatibility remain separate evidence layers.

Sources: pinned EL19A listing SHA 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; target ROM SHA bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a; WO65056 closed AN27/84B8/84BA pipeline; WO90232 axis/query report SHA e5c23d359b57ce4aaa12108e787f064b3c5e6826 (including V21 corrections); WO90245 85A4 writer precedence SHA baa89ddbeff270488e1e03583b610c247c6abac1; WO90228 V14 SHA 60a105d3f9607301b4f68f6f9f2c0272e4c7db5a; ETC batch report SHA 2d8658d80f75ae593d82a2616873e5c9cdafe28b; MR anchor SHA ef0650a9d6e095724553d66b24d041f6713abf29; WO90270 artifact SHA adc0393dd80717d7e149204bd39d9a96a2bc066d8967e7ea806bddd5f370787c.

WO90272 remains IN_PROGRESS; the shared RAM producer/query facts are now recorded, but the complete sensor inventory and hardware interface are not closed.
## MR20 code-side 32-point curve candidate census — 2026-12-14

The existing WO90272 payload statement says the 32-byte `0x0F406` curve payload occurs in all eight MR20 comparison images. A read of `EVIDENCE/MR18_MR20_V22_LINKED_CFG_CONTEXT_V1.tsv` finds six SH705828N images with a represented `32x1 uint8` candidate curve and callsite records:

| Image | Decoded SHA-256 | Candidate table | Reader PCs in linked context | Query RAMs recorded |
|---|---|---:|---|---|
| Qashqai `1TRKH1HN6` | `6c807348…f8448d2` | `0x1024F` | `0x295C6`, `0x2960C`, `0x35316`, `0x355A8`, `0x35840`, `0x39436`, `0x39594`, `0x864E8` | `FFFF1B0C`, `FFFF1C28`, `FFFF9386`, `FFFF1B04`, `FFFF85F9` |
| BB13D `2TRKHB4N6` | `bdddc14b…a1f1c16` | `0x1047B` | `0x296F8`, `0x2973E`, `0x331B8`, `0x33448`, `0x336E0`, `0x3730E`, `0x37472`, `0x84B2C` | `FFFF1B10`, `FFFF1C2C`, `FFFF93BC`, `FFFF1B08`, `FFFF860F` |
| 9AH3E `2TRKHB4N6` | `c10df3d2…00296aa7` | `0x1047B` | same listed reader PCs as BB13D | same listed RAMs as BB13D |
| 4ME6B `2XHK1Q4DP` | `866c401f…b2dac09fa` | `0x12BEF` | `0x2B300`, `0x35948`, `0x3A36A`, `0x3A498`, `0x97492` | `FFFF3370`, `FFFF8FE8`, `FFFF1B58`, `FFFF9014` |
| 9SA1A `5X11MUNN0` | `e17fe464…ac138d7` | `0x11333` | `0x29650`, `0x29684`, `0x32F7C`, `0x3320E`, `0x334A8`, `0x3726A`, `0x373FE`, `0x8BDE0` | `FFFF1A92`, `FFFF1BB2`, `FFFF90FA`, `FFFF1A8A`, `FFFF85F5` |
| 3HN8A `4XH5EYFT3` | `4bdc3fbd…129eace57` | `0x10F21` | `0x2B8D6`, `0x3601C`, `0x3A1FA`, `0x3A2F8`, `0x9539A` | `FFFF36EE`, `FFFF91E6`, `FFFF1B1A`, `FFFF9214` |

These are **candidate 32x1 UBYTE table callsets**, not yet proven to be the exact `0x0F406` payload instance: the linked CFG register does not carry a payload-hash join from these donor addresses to the target curve. It records several ADC-return expressions, RAM query inputs, branches and staging stores, but does not by itself establish NTC identity, physical sensor, units, connector/pin or hardware parity. The two 14ME6B revision images are present in the image-identity ledger and have the reported payload match, but neither has a code-side row in this linked CFG source.

Six candidate rows and two explicit 14ME6B code-path gaps were appended to the TSV. All donor rows remain donor-only; no target semantics or physical labels were transferred.