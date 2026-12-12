# WO90272 — NTC and sensor signal-path checkpoint V1

**Status:** IN_PROGRESS. **Authority:** RECORD_ONLY. No ROM, XML, calibration or source changes.

## Target and image identity
Pinned target: VERSA f501.bin / EL19A / SH705822N / FID 8CMCKRN5, 1MiB, source/container/decoded SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`. Annotated listing SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`. Ledger includes per-image container/member/decoded hashes, raw FID, offset, CPU and coverage for EL19A, EL13A, 8W83B, EE310, five WO90270 DAT images, Qashqai 1TRKH1HN6 and each separate 14ME6B revision. The ZIP hashes for Qashqai and both 14ME6B references are not available in the WO90270 artifact and are left unresolved. EE310 is a 512KiB source file only, with no decoded/CPU/FID proof; it is excluded from code-semantic voting.

## Proven EL19A paths
**AN27/ECT:** At 0x28B20, channel 0x1B is passed to sub_253C0 and the raw word stored at U16[FFFF17B4]. The value is shifted right two to U8[FFFF8588], then sub_22E28 reads 0x0F406 at 0x28B38. The result is staged at FFFF8589/FFFF84C1. The ECT output chain at 0x75C8E–0x75CB2 queries the same curve, subtracts 10, writes FFFF349E and is copied to FFFF3442; CAN PID-05 at 0xB8EEC exposes this as A−40 °C. The curve representation on that path is therefore °C+50 before the -10 staging adjustment.
**IAT:** A separate input word U16[FFFF17B0] is shifted right two, sent through 0x0F406 at 0x38D6C, adjusted by -10, and stored at FFFF99A4. CAN PID-0F at 0xB9154 and K-line PID-0F at 0x322EC return that state. This is a separate acquisition path from AN27/ECT.
Both exact 0x0F406 payload and geometry are present in all eight MR20 comparison images. This is calibration-byte continuity, not proof of the same physical pin, ADC mux/reference/trigger or sensor wiring.

**AN31/0x0E9BC:** Active sub_22DF8 readers at 0x37F2E, 0x37F74 and 0x28BBC use U8[FFFF84BF] as an AN31/IAT-side query. Results feed branch/state logic including GBR+0x7E. The active lookup is proven, but not its physical conversion or final actuator role. Juke mTINWFT remains donor-only. Exact table bytes occur across all eight MR20 comparisons but do not prove function equivalence.

**FFFF84BA/0x0A452:** At 0xAEE4C, sub_22C00 reads 0x0A452 using X=U8[FFFF84BA] and Y=U8[FFFF85A4] (RPM bucket). It returns a local scheduler value. No downstream actuator sink is proven; do not label idle or spark from query shape.

## MAF falsification: 0x0FEE0
The Juke mQTBL / V6 mPAMBCOV similarity is not target MAF proof. EL19A reads 0x0FEE0 at 0x369EA through sub_22E98 using U16[FFFF184C]<<4. Result flows through FFFF84A6, clamp FFFF1840 and sub_36A26 first-order lag to FFFF1810. sub_36E02 compares FFFF1810 with actual TPS feedback FFFF1820. This is an ETC throttle-target conditioning path. No exact payload/geometry match is present in the eight MR20 images. The donor MAF hypothesis is rejected for the EL19A consumer path.

## Open
0x0F3A6/0x0F3EE retain mTTWISC candidate leads but lack a closed target reader/query/consumer trace. 0x0F3A6 exact copies occur only in 9AH3E and 9SA1A; 0x0F3EE has repeated short-vector matches. Physical connector/pin, full ADC mux/reference/trigger and per-MR20 code-side paths remain open. Hardware/control, firmware, calibration and operational compatibility are separate evidence layers.

Sources: WO90228 V14 SHA 60a105d3f9607301b4f68f6e9f2c0272e4c7db5a; ETC batch report SHA 2d8658d80f75ae593d82a2616873e5c9cdafe28b; MR anchor atlas SHA ef0650a9d6e095724553d66b24d041f6713abf29; rail brackets SHA d3779964d24619ab07508d51dfa142cd4bfbda30; Juke leads SHA 8b5db0067e1551eeb6d977523a4c7bfd5e591385; WO90270 artifact 16584113064 / ZIP SHA adc0393dd80717d7e149204bd39d9a96a2bc066d8967e7ea806bddd5f370787c.

WO90272 remains IN_PROGRESS; this checkpoint does not claim complete sensor inventory or hardware equivalence.