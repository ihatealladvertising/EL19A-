# WO90275 — ETC, torque, airflow and IVT signal-path checkpoint V1 (shared-RAM correction)

**Status:** IN_PROGRESS. **Authority:** RECORD_ONLY. M4R physical-curve interpretations remain hypothesis-only.

## 0x0FEE0: MAF interpretation disproved
EL19A reads 0x0FEE0 through sub_22E98 at 0x369EA, with query U16[FFFF184C]<<4. Output flows through FFFF84A6, clamp FFFF1840 and first-order lag sub_36A26 into FFFF1810. sub_36E02 compares FFFF1810 with actual TPS feedback FFFF1820. This is an ETC throttle-target conditioning path, not MAF linearization. There is no exact payload/geometry counterpart in the eight MR20 comparison images. Juke mQTBL (r=0.999932) and V6 mPAMBCOV are rejected as target MAF semantics.

## APS progression and pedal demand
0x10206 and alternate 0x10CC2 are 16×U16 curves called at 0x6F778 and 0x6F6FE through sub_22F80, axis 0x109B4. Query U16[FFFF9860+0x18] is the normalized APS domain from sub_65174. FFFF1D99+0x7A.bit3 selects the branch; the non-bypass path uses blend map 0x0C3D6 for Q15 weighting. Results pass through FFFF2150 state and form an internal pedal-demand value at FFFF1000. This is pedal progression/blending, not a directly proven throttle-motor command. Exact MR20 payload matches are absent; mTBASPDL1 and 0.125% donor scale remain provisional.

## Torque ceiling and envelope
- 0x10954 is read at 0x6FC18 by sub_22F80, axis 0x0F912, under a U8[0x8405].bit0 gate. Values 34341..35009 represent a positive offset of 1573..2241 over 0x8000. sub_6FADC uses this as a peak torque request ceiling before inverse lookup 0x0CD56. Target arithmetic establishes a torque-ceiling role; no Nm conversion is established. Copies appear in Qashqai, BB13D, 9AH3E and 3HN8A only.
- 0x10ECA and 0x10EAA are lower/upper 16×U16 curves read at 0x7006C/0x7007C on shared axis 0x105DC and query U16[FFFF8534+0x16]=FFFF854A. Target arithmetic subtracts lower from upper, adds 0x8000, clamps nonnegative and feeds later envelope normalization in sub_7004E/sub_6FF48, producing U16[FFFF345E]. This is a target envelope value, not a direct motor compare output or proven physical Nm curve. Exact payload copies occur in all eight MR20 images, often duplicated.
- **0x104EC / shared input FFFF84EA:** sub_703A8 at 0x703A8 uses GBR=FFFF3454. It separately reads FFFF345E at 0x703C8 and sends it to a distinct 0x0BB56/sub_22D30 lookup, whose result is staged at FFFF2150+0x310. In the same routine, U16[FFFF84D4+0x16] = FFFF84EA is read at 0x703EA and passed as the query to 0x104EC/sub_22F54 at 0x703EE (axis 0x0F932). The 0x104EC return is stored at FFFF2150+0x398 at 0x703FA. Therefore FFFF345E and FFFF84EA are separate inputs; do not conflate the two branches.
- **New upstream proof for FFFF84EA / FFFF854A:** WO90232 V21 identifies the 0x60-byte periodic snapshot copy FFFF8534 (source) -> FFFF84D4 (destination); the +0x16 field therefore maps source U16[FFFF854A] to destination U16[FFFF84EA]. Three direct target writers to U16[FFFF854A] were found in the pinned LST:
  - sub_B133A: dispatch key 0x5080; when U8[FFFF8399].bit3 is clear, U8[FFFF839E] == 2 and ROM byte [0x8AF5] is nonzero, forms a big-endian UWORD from work-buffer bytes FFFF2FE3/FFFF2FE4. If it equals 0xFFFF, it stores zero; otherwise it calls sub_21AC0 with R1=input and R0=0x0A, then stores the returned quotient at PC 0xB1380 to FFFF8534+0x16 = FFFF854A.
  - sub_B13BC: dispatch key 0x5000; when U8[FFFF8399].bit3 is clear, U8[FFFF839E] == 1 and ROM byte [0x8AF5] is nonzero, forms a UWORD from FFFF3029/FFFF302A, calls sub_21AC0 with R0=0x0A and stores the result at PC 0xB13FA to FFFF854A. This path does not test the assembled input for the 0xFFFF sentinel before division.
  - sub_B1CA4: dispatch key 0x6A80; when U8[FFFF8399].bit3 is clear, U8[FFFF839E] == 2 and ROM byte [0x8AF5] == 1, forms a UWORD from FFFF30BB/FFFF30BC (the routine's word_B1D9A constant is 0x01BB). 0xFFFF input is converted to zero; otherwise sub_21AC0 with R0=0x0A is called and the result is stored at PC 0xB1CE8 to FFFF854A.
  sub_21AC0 is the shared target signed division helper; in these calls both input word and divisor are nonnegative, so its result is the integer quotient of input by ten. This establishes three guarded service-handler producer paths and the exact query provenance of FFFF84EA. It does **not** identify the physical meaning, units or originating sensor/service field of the three source byte-pairs. It also does not establish that the periodic copy is fresh at each 0x104EC consumer. No donor thermal/oil identity is promoted.
- 0x10AF4 and 0x10B14 are separate target lookups at 0x8E112/0x8E17C (plus sibling calls 0x8E24E/0x8E2B4), sub_22F80, axis 0x0FC10. Each result multiplies a query/state word and saturates at 0x7FFF80 into GBR+0x374. Their EL19A payloads equal each other but their calls differ; neither matches any MR20 image. M4R Ctp_tco_dec_sta_fim and mg/stk remain quarantined.
- 0x10A84/0x10AA4 have contexts around 0x372A2/0x767BC, but exact reader/query/consumer closure is incomplete. Juke mTQH0H/L are donor candidates only.

## IVT and hardware interface gaps
0x1109A is read at 0x6AF50 through sub_22E7C. Its query is created by sub_21BE4 multiply/divide arithmetic using ROM constant U16[0x93F4] and frame state; result is stored at frame+0x5D0. The later consumer is not followed to commanded IVT phase, measured cam phase or an output solenoid. M4R ip_tia_mes is quarantined. No complete throttle H-bridge/PWM/driver/pin path or feedback pin/PFC configuration is established. The table 0x10266 remains untraced.

## Cross-loop RAM findings
- FFFF85A4 is a known-path floor RPM/400 byte, copied periodically from FFFF85CC by sub_20DCE; complete 85CC writer provenance and freshness remain bounded/open.
- FFFF85B2 is the periodic UWORD mirror of FFFF85DA. The PID0C serializer gives 12.5 RPM/LSB for source FFFF85DA; each consumer's helper conversion remains caller-specific.
- FFFF84B8 and FFFF84BA are distinct snapshot values from the same AN27 acquisition: B8 is the rescaled query (°C=byte*0.625−40), BA is the direct 0x0F406 curve byte (°C=byte−50). They are not interchangeable.
- FFFF345E is produced by lower/upper 0x10ECA/0x10EAA envelope normalization and later consumed through the separate 0x0BB56/sub_22D30 path in sub_703A8. FFFF84EA is the independent 0x104EC query; its upstream source is now proven as a mirror of FFFF854A, with three guarded service-handler writers. The meaning and physical domain of the source byte-pairs remain unresolved.

## Cohort and compatibility boundaries
All source/member/decoded image hashes, raw FIDs and CPU tags stay separate in the ledger. Qashqai 1TRKH1HN6 is not conflated with historical 1TRKH1HN; the two 14ME6B FID-equal decoded images remain distinct. Qashqai and 14ME6B ZIP hashes are unresolved where not supplied. Exact payload agreement does not establish per-image code parity, electrical hardware equivalence or operational vehicle compatibility.

Sources: ETC batch report SHA 2d8658d80f75ae593d82a2616873e5c9cdafe28b and TSV SHA 38199a7cfa18bc5150c5fd255366b48524ae374f; pinned EL19A LST SHA 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; WO90232 axis/query report SHA e5c23d359b57ce4aaa12108e787f064b3c5e6826; WO90245 writer precedence SHA baa89ddbeff270488e1e03583b610c247c6abac1; WO90233 injector sink SHA effc6f006c1e4a52389a4fb3567aa313d6ea9d05; joint rail SHA d3779964d24619ab07508d51dfa142cd4bfbda30; Juke leads SHA 8b5db0067e1551eeb6d977523a4c7bfd5e591385; MR anchor SHA ef0650a9d6e095724553d66b24d041f6713abf29; WO90270 artifact SHA adc0393dd80717d7e149204bd39d9a96a2bc066d8967e7ea806bddd5f370787c.

WO90275 remains IN_PROGRESS pending 10A84/10AA4/10266/1109A consumers, MR20 code-side traces, throttle driver path and IVT command/measurement endpoint. The FFFF84EA query lineage is now proven to a bounded set of writers; its physical input meaning is not.

## FFFF854A control-side consumer path
A separate target routine at sub_35E28 calls sub_360C8 at PC 0x35E3E. With FFFF8399.bit3 clear, sub_360C8 reads U16[FFFF854A] at PC 0x360DA. If the source word is below 0x14, it writes zero to U16[FFFF856A] at PC 0x360EA. Otherwise it combines the current source with the previous U16[FFFF856A] value: the arithmetic implements a 15:1 history filter, approximately floor((FFFF854A + 15*previous_856A)/16), followed by a one-count adjustment when integer rounding leaves the state unchanged while input differs. The filtered state is stored back at FFFF856A. The routine then forms a scaled return from the filtered value using sub_21BE4 with R1=10*filtered and R0=0x19 (25), returning that value to sub_35E28.

sub_35E28 stores this returned value through sub_3615A at U16[FFFF8492]. It also passes U16[FFFF856A] to sub_36166; that helper divides by 0x14 (20), caps the result to 0xFF, and stores the resulting byte at FFFF8490 and FFFF8591. The same caller then invokes sub_35F38 and sub_3661A: sub_35F38 reads FFFF8591 and the auxiliary byte FFFF2F00+0x448, derives a signed difference/rate, writes monitor bytes FFFF9916+0x59/+0x5A, and (under its separate state gates) accumulates into U32 FFFFA350 (FFFFA34C+0x04) and FFFFA364 (+0x18). It also calls sub_361D0 once under its own FFFF1E3C+0x16.bit2 gate; sub_361D0 is the separate writer to FFFFA36C (+0x20). sub_3661A is not the +0x20 writer: it accumulates directly into U32 FFFFA34C (+0x00).

This proves an active target software-consumer path from the service-fed FFFF854A source through filtered RAM state and local accumulators. It does not identify the external/source field's physical meaning, and the path is not joined to a direct injector, spark, throttle-motor or IVT output. The separate 0x104EC query path still reads the periodic FFFF84EA mirror; no causal connection from its lookup result at FFFF2150+0x398 to the FFFF854A consumer chain is asserted.

The periodic scheduler reference table at 0x217A4 points to loc_35CBC; that routine calls sub_35E28 at 0x35CF8. The exact runtime cadence and freshness relative to the 0x703EE lookup have not been established.

## FFFF854A-derived state reaches two distinct OBD distance accumulators

The bounded downstream chain is more specific than the earlier generic local monitor accumulator wording. It reaches two different Mode 01 PID state accumulators through separate consumers; this is a diagnostic/reporting relationship, not proof that the source byte itself is a distance or speed measurement.

**Common source shaping**
1. sub_35E28 runs only when FFFF8399.bit3 is clear. It calls sub_360C8, which reads U16[FFFF854A]. Values below 0x14 reset U16[FFFF856A] to zero; otherwise it applies the 15:1 history filter and one-count step adjustment, storing the filtered word at FFFF856A.
2. The filtered value is passed to sub_3615A and stored at U16[FFFF8492] as the sub_21BE4(10*filtered,25) result.
3. sub_36166 independently converts U16[FFFF856A] by divisor 0x14 (20), caps to U8 0xFF, and writes the derived byte to FFFF8490 and FFFF8591. It returns without performing this conversion if FFFF8399.bit3 is set.

**PID 0x31 — distance travelled since codes cleared**
- sub_3661A is called from sub_35E28 after sub_35F38. It reads U8[FFFF8591] and accumulates it into U32[FFFFA34C] at PC 0x36656, with saturating addition.
- Its gates are: FFFF35CB+0x3F.bit5 must be clear; FFFF860D.bit5 must be set; and FFFF8591 must be greater than or equal to ROM U8[0x876C].
- The Mode 01 PID 0x31 formatter in sub_B89FE reads U32[FFFFA34C] at PC 0xB9798, applies a 0x9F3F60C upper bound, otherwise divides by 0x09F4 through sub_21BE4, and emits the two-byte response. The repository PID map labels this PID Distance traveled since codes cleared (km), with formula 256*A+B.
- Correction: the previous V1 wording that attributed FFFFA34C+0x20 to sub_3661A was incorrect. sub_3661A updates the base U32 field FFFFA34C (+0x00), which is the PID 0x31 accumulator.

**PID 0x21 — distance travelled with MIL on**
- sub_361D0 is called from sub_35F38 under its FFFF1E3C+0x16.bit2 one-shot/update gate. It sets GBR=FFFFB2E0 and reads U8[FFFFB374+0x7E]. It maintains status byte U8[FFFFB5FE+2], deriving bit6 from whether that source byte is zero.
- The routine sets U32[FFFFA36C] to the 0xFFFFFFFF invalid/sentinel state when the status byte has bit5 clear and the derived bit6 is set. Its accumulation path additionally requires FFFF860D.bit5 set, U8[FFFFB374+0x7E] nonzero, and U8[FFFF8591] >= ROM U8[0x876C]. It then adds the derived byte to U32[FFFFA36C] with saturation.
- The Mode 01 PID 0x21 formatter in sub_B89FE reads U32[FFFFA34C+0x20] = FFFFA36C at PC 0xB93B4, bounds it at 0x9F3F60C, otherwise divides by 0x09F4 through sub_21BE4, and emits the two-byte response. The repository PID map labels PID 0x21 Distance traveled with MIL on (km), formula 256*A+B.
- FFFF B374+0x7E is a raw state gate in this trace; no gear, speed, MIL lamp pin or sensor identity is assigned to it.

**Independent sub_35F38 accumulators**
sub_35F38 also adds its separately derived signed difference/rate (from FFFF8591 and U8[FFFF2F00+0x448]) into FFFFA350 (+0x04) and FFFFA364 (+0x18), subject to FFFF1E3C+2.bit4 clear, FFFF12844+0x17.bit5 clear and FFFF3616+8.bit5 clear. These are not the PID 0x31 or PID 0x21 accumulators described above; their protocol meaning remains unassigned in this pass.

**Disposition:** the software chain from the three service records through FFFF854A -> FFFF856A -> FFFF8591 -> the two OBD distance accumulator fields is established at the target-code level. This makes the service-fed quantity a contributor to OBD distance bookkeeping, but it does not prove the physical meaning or units of the source byte pairs, the conversion to true road distance, the update cadence, or a vehicle-speed source. Do not label the source as VSS, vehicle speed, odometer pulses, or km/count without the upstream source and timing contract.
