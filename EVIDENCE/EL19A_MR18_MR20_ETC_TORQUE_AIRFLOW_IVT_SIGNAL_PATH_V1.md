# WO90275 — ETC, torque, airflow and IVT signal-path checkpoint V1 (shared-RAM correction)

**Status:** IN_PROGRESS. **Authority:** RECORD_ONLY. M4R physical-curve interpretations remain hypothesis-only.

## 0x0FEE0: MAF interpretation disproved
EL19A reads 0x0FEE0 through sub_22E98 at 0x369EA, with query U16[FFFF184C]<<4. Output flows through FFFF84A6, clamp FFFF1840 and first-order lag sub_36A26 into FFFF1810. sub_36E02 compares FFFF1810 with actual TPS feedback FFFF1820. This is an ETC throttle-target conditioning path, not MAF linearization. There is no exact payload/geometry counterpart in the eight MR20 comparison images. Juke mQTBL (r=0.999932) and V6 mPAMBCOV are rejected as target MAF semantics.

## APS progression and pedal demand
0x10206 and alternate 0x10CC2 are 16×U16 curves called at 0x6F778 and 0x6F6FE through sub_22F80, axis 0x109B4. Query U16[FFFF9860+0x18] is the normalized APS domain from sub_65174. FFFF1D99+0x7A.bit3 selects the branch; the non-bypass path uses blend map 0x0C3D6 for Q15 weighting. Results pass through FFFF2150 state and form an internal pedal-demand value at FFFF1000. This is pedal progression/blending, not a directly proven throttle-motor command. Exact MR20 payload matches are absent; mTBASPDL1 and 0.125% donor scale remain provisional.

## Torque ceiling and envelope
- 0x10954 is read at 0x6FC18 by sub_22F80, axis 0x0F912, under a U8[0x8405].bit0 gate. Values 34341..35009 represent a positive offset of 1573..2241 over 0x8000. sub_6FADC uses this as a peak torque request ceiling before inverse lookup 0x0CD56. Target arithmetic establishes a torque-ceiling role; no Nm conversion is established. Copies appear in Qashqai, BB13D, 9AH3E and 3HN8A only.
- 0x10ECA and 0x10EAA are lower/upper 16×U16 curves read at 0x7006C/0x7007C on shared axis 0x105DC and query U16[FFFF8534+0x16]=FFFF854A. Target arithmetic subtracts lower from upper, adds 0x8000, clamps nonnegative and feeds later envelope normalization in sub_7004E/sub_6FF48, producing U16[FFFF345E]. This is a target envelope value, not a direct motor compare output or proven physical Nm curve. Exact payload copies occur in all eight MR20 images, often duplicated.
- **0x104EC / shared input FFFF84EA:** sub_703A8 at 0x703A8 uses GBR=FFFF3454. It separately reads FFFF345E at 0x703C8 and sends it to a distinct 0x0BB56/sub_22D30 lookup, whose result is staged at FFFF2150+0x310. In the same routine, the UWORD at FFFF84D4+0x16 = FFFF84EA is loaded at 0x703EA and passed as the query to 0x104EC via sub_22F54 at 0x703EE (axis 0x0F932). The 0x104EC return is stored at FFFF2150+0x398 at 0x703FA; subsequent guarded arithmetic uses local workspace values. Thus FFFF345E and FFFF84EA are separate inputs in this routine. The producer and physical domain of FFFF84EA are unresolved. Do not claim 0x104EC writes FFFF3454+0x1E or inherits M4R Ctp_owe_toil.
- 0x10AF4 and 0x10B14 are separate target lookups at 0x8E112/0x8E17C (plus sibling calls 0x8E24E/0x8E2B4), sub_22F80, axis 0x0FC10. Each result multiplies a query/state word and saturates at 0x7FFF80 into GBR+0x374. Their EL19A payloads equal each other but their calls differ; neither matches any MR20 image. M4R Ctp_tco_dec_sta_fim and mg/stk remain quarantined.
- 0x10A84/0x10AA4 have contexts around 0x372A2/0x767BC, but exact reader/query/consumer closure is incomplete. Juke mTQH0H/L are donor candidates only.

## IVT and hardware interface gaps
0x1109A is read at 0x6AF50 through sub_22E7C. Its query is created by sub_21BE4 multiply/divide arithmetic using ROM constant U16[0x93F4] and frame state; result is stored at frame+0x5D0. The later consumer is not followed to commanded IVT phase, measured cam phase or an output solenoid. M4R ip_tia_mes is quarantined. No complete throttle H-bridge/PWM/driver/pin path or feedback pin/PFC configuration is established. The table 0x10266 remains untraced.

## Cross-loop RAM findings
- FFFF85A4 is a known-path floor RPM/400 byte, copied periodically from FFFF85CC by sub_20DCE; complete 85CC writer provenance and freshness remain bounded/open.
- FFFF85B2 is the periodic UWORD mirror of FFFF85DA. The PID0C serializer gives 12.5 RPM/LSB for source FFFF85DA; each consumer's helper conversion remains caller-specific.
- FFFF84B8 and FFFF84BA are distinct snapshot values from the same AN27 acquisition: B8 is the rescaled query (°C=byte*0.625−40), BA is the direct 0x0F406 curve byte (°C=byte−50). They are not interchangeable.
- FFFF345E is produced by lower/upper 0x10ECA/0x10EAA envelope normalization and later consumed by the separate 0x0BB56/sub_22D30 path in sub_703A8. FFFF84EA is the independent 0x104EC query source; its producer/units remain unknown.

## Cohort and compatibility boundaries
All source/member/decoded image hashes, raw FIDs and CPU tags stay separate in the ledger. Qashqai 1TRKH1HN6 is not conflated with historical 1TRKH1HN; the two 14ME6B FID-equal decoded images remain distinct. Qashqai and 14ME6B ZIP hashes are unresolved where not supplied. Exact payload agreement does not establish per-image code parity, electrical hardware equivalence or operational vehicle compatibility.

Sources: ETC batch report SHA 2d8658d80f75ae593d82a2616873e5c9cdafe28b and TSV SHA 38199a7cfa18bc5150c5fd255366b48524ae374f; pinned EL19A LST SHA 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; WO90232 axis/query report SHA e5c23d359b57ce4aaa12108e787f064b3c5e6826; WO90245 writer precedence SHA baa89ddbeff270488e1e03583b610c247c6abac1; joint rail SHA d3779964d24619ab07508d51dfa142cd4bfbda30; Juke leads SHA 8b5db0067e1551eeb6d977523a4c7bfd5e591385; MR anchor SHA ef0650a9d6e095724553d66b24d041f6713abf29; WO90270 artifact SHA adc0393dd80717d7e149204bd39d9a96a2bc066d8967e7ea806bddd5f370787c.

WO90275 remains IN_PROGRESS pending 10A84/10AA4/10266/1109A consumers, MR20 code-side traces, throttle driver path and IVT command/measurement endpoint.