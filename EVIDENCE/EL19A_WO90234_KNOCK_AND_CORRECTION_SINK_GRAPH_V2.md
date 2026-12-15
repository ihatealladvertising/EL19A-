# WO90234 Knock Slice / UWORD Correction Sink-Graph Checkpoint V2

Date: 2026-12-08  
Work order: CONTROL/WO90234.md — IN_PROGRESS  
Target: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
Annotated listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
V16 XML blob: 5a6da00a23d96820f6fed34569925f075b8dcf15  
V16 reader-source blob: e4f0c28933aedbc7805ee0f6f8cf060fcb9aa1cd

## 1. V2 corrections to V1

V2 explicitly supersedes these V1 statements/rows; the old V1 blobs remain in Git history.

1. Knock Slice B012/B112/B212 result bytes are not merely generic numeric correction values. WO65824 traces them as unsigned threshold/sentinel operands feeding internal status bits and counters. No derived-value subtraction, multiplication, division, shift or timing-style accumulator is applied. This supports a counter/index-threshold software role, not knock-retard degrees or an actuator.
2. D456/D656 do not blend directly to FFFF1028. Their normal-bank results stage at FFFF10C6/FFFF10C8, blend to FFFF1002, pass through slew/delta FFFF10BA/FFFF10BE and gated hold FFFF10C0, then feed later curve/state logic.
3. The separate Trustful 121C4/123C4 pair does blend to UWORD FFFF1028. Its first-stage cells are FFFF1732/FFFF1734, weighted by FFFF158C; later readers produce FFFF2742 and FFFF10CA/10CC/1630/1632/1736. No physical sink is proven.
4. C756/C956 now have later consumers recorded: FFFF156A participates in a second selector blend with FFFF156C into FFFF1578, then FFFF157A and signed/status-gated outputs FFFF156E/FFFF1576; another difference path writes FFFF1176.
5. C0D6 has a direct consumer missed by the earlier no-read summary: FFFF2936 is read at 0xA9266 and passed to sub_A9580, which writes a derived U32 at FFFF2930 plus a UWORD intermediate at FFFF2938. The downstream consumer of FFFF2930 remains unresolved.

## 2. Reused evidence and method boundary

This is a sink-side continuation, not a repeat of map geometry, table payload or helper census.

Reused:
- WO90232 correction V2: Knock Slice X query is highbyte(U16 FFFF8494); Y query is U8 FFFF859C+8 = FFFF85A4. Neither is a Load/RPM alias. EVIDENCE/EL19A_WO90232_AXIS_QUERY_DEPENDENCY_V1.md blob 31747eeb5dc1c6f659973359025a6bec7facb411.
- WO90231: no general Q15 or percent scaling; only 0x0CD56 has target-proven raw minus 0x8000 / inverse plus 0x8000 display. 0x11FC4 remains raw. D456/D656 are sequential weighted contributions, not exclusive variants. CONTROL/WO90231.md blob 3678f9b648a53301b5797549ea24f47e9a18bf97.
- WO65824: exact Knock Slice threshold/sentinel consumers, status and counter effects. CONTROL/WO65824.md blob bd4c50572817d0bd031ecdaec7a54853d51ab065.
- WO65071: C0D6 direct consumer and FFFF2930 output path. Its full control record was fetched from main and the PCs were re-read in the pinned target LST.
- WO65076 / WO65129 / WO65148 / WO65131: C756/C956 downstream blend, selector, signed saturation and status outputs.
- WO65296 / WO65097 / WO65223: D456/D656 normal weighted/slew/hold path and separate Trustful FFFF1028 consumer path.
- WO90228 remains IN_PROGRESS and was not modified, claimed or closed.

No XML or ROM/LST file was changed.

## 3. Knock Slice: internal threshold/index path

The three readers use sub_22DA8 and WO90232 raw query domains:
- X vector 0x0E0E2; X query highbyte(U16 FFFF8494).
- Y vector 0x0E0BE; Y query U8[FFFF859C+8], numeric FFFF85A4.
- FFFF85A4 retains a fixed-0xFF writer candidate, but alternate writers/freshness precedence remain unresolved.

Callsites and first stores:
- B212 at 0x77CAA writes unsigned UBYTE FFFF2870.
- B012 at 0x77CC8 writes unsigned UBYTE FFFF2871 when GBR+0xFC.bit1 is set.
- B112 at 0x77CE2 writes unsigned UBYTE FFFF2871 when that bit is clear.
B012/B112 are alternatives; B212 is a separate result slot.

WO65824 traces the later consumer block:
- FFFF2870/FFFF2871 are read as unsigned bytes and compared against sentinel 0x80; equality suppresses further qualification.
- The bytes are otherwise operands for byte threshold comparisons (cmp/hs, cmp/gt, cmp/ge, cmp/hi) and status/counter updates.
- Inspected result paths update internal fields including FFFF2D44/FFFF2D46/FFFF2D48 and FFFF39F0/FFFF39F1.
- No subtraction, multiplication, division, shift or timing-style accumulation is applied to the derived B-family result byte. No spark-angle, dwell, coil compare, actuator write or physical knock-retard sink is established.

Additional ROM dependencies in that downstream path:
- coefficient 0x8880 and sub_223FC on B212;
- coefficient region 0x887C..0x887F on B012/B112;
- 16-point lookups 0x0ECEE/0x0ECFE/0x0ED0E/0x0ED1E;
- conditional 16-point lookups 0x0E598/0x0E5A8;
- curve source 0x0E64C.
These remain functionally unassigned beyond their target use in qualification/state logic.

Disposition: the best-supported software role is unsigned threshold/sentinel input feeding internal status/counter state. Physical knock detection, retard and spark intervention remain NOT ESTABLISHED.

## 4. C0D6: direct consumer and derived FFFF2930

The lookup and first store remain at sub_22D30 call 0xA95D2 and UWORD store at 0xA95E2 to FFFF2150+0x7E6 = FFFF2936.

WO65071 proves the following direct consumer path:
- Caller sub_A90BA establishes R14=FFFF2150 at 0xA91E6. sub_A95BA saves/restores R14.
- 0xA924A loads offset 0x7E6; 0xA9266 executes mov.w @(r0,r14),r4, reading UWORD FFFF2936.
- 0xA926E calls sub_A9580 with the C0D6-derived UWORD in R4. At 0xA9590 it is zero-extended to R14.
- The first sub_21BE4 result is stored at FFFF2150+0x7E8 = FFFF2938 at 0xA959E.
- The C0D6 value is multiplied into that intermediate at 0xA95A2; a second sub_21BE4 call follows, and 0xA95B0 stores a derived U32 at FFFF2150+0x7E0 = FFFF2930.

This supersedes V1's “no later consumer” line. WO65338/WO65293 indexed-reader negatives and WO90132/WO111 first-store notes are narrower boundaries; they do not invalidate WO65071's direct base-plus-offset read.

Stop boundary: no physical meaning, engineering unit, status sink or later consumer of derived longword FFFF2930 is established here. The map remains raw/provisional and not dead. Next C0D6 work should start from FFFF2930 / its known FFFF2150+0x7E0 staging, not repeat the already-proven FFFF2936 first read.

## 5. C756/C956: secondary blend, handoff and signed-state output

The two lookup calls remain distinct:
- C756 at 0x6BB24 -> FFFF1054+0x51C = FFFF1570.
- C956 at 0x6BB40 -> FFFF1054+0x51E = FFFF1572.
- FFFF1D62 is the selector/weight input; it is not the blend destination.
- sub_6BB9C writes the weighted/selected result at FFFF1054+0x516 = FFFF156A (0x6BBFC).

Later consumers documented by WO65076 / WO65148 / WO65131:
1. sub_6A96C reads FFFF156A and FFFF156C. Selector FFFF1D64 selects an endpoint or computes an interior blend; gate fallback uses FFFF156C. Output is UWORD FFFF1054+0x524 = FFFF1578 at 0x6A9E2.
2. sub_6A85C produces FFFF156C at 0x6A8B2 using FFFF1634, FFFF1624 and ROM coefficient 0x971A through sub_223FE/sub_21AC0, with signed-range clamping.
3. sub_6B036 chooses FFFF156A when FFFF1D64 is 0xFFFF, otherwise FFFF1578, and stores UWORD FFFF1054+0x526 = FFFF157A at 0x6B056.
4. Under ROM 0x8B51.bit2 and status gates, later arithmetic reads signed FFFF156A/FFFF157A, adds a caller input, saturates to signed 16-bit and arbitrates against FFFF2150+0x926 and +0x92A. Results are staged to FFFF1054+0x522 = FFFF1576 and +0x51A = FFFF156E; FFFF1D99+0x70 status is updated.
5. Another coordinator sub_6A9E8 forms FFFF156A−FFFF156C, calls sub_22494 and writes FFFF1176.

This establishes internal signed correction/selector/feedback state. WO65148 leaves the physical meaning of FFFF156A, FFFF156E, FFFF1576, FFFF1578 and FFFF157A unresolved. No torque, throttle, spark or actuator unit is assigned.

## 6. D456/D656 normal pair: blend, slew, hold and curve cascade

Reader calls:
- D456 at 0x66E26 and D656 at 0x66E3C, both sub_22D30.
- X vector 0x1133A; Y vector 0x0F6F2.
- Runtime query words U16 FFFF1000 and U16 FFFF84FE; physical domains unresolved.
- D456 result -> U16 FFFF10C6 (GBR=FFFF1028, +0x9E); D656 result -> U16 FFFF10C8 (GBR+0xA0).

Weight and blend:
- ROM 0x10286 / vector 0x1072C through sub_22F80 generates weight U16 FFFF158C.
- Query cell U16 FFFF16C2 refreshes from U16 FFFF84FE when FFFF99E7.bit0 is clear.
- At 0x66E88 weighted blend is stored at UWORD FFFF1002:
  ((FFFF10C6 × (65536 − FFFF158C)) + (FFFF10C8 × FFFF158C)) >> 16.
This normal-path blend does not write FFFF1028.

Slew and qualification:
- FFFF8B52.bit6 set: direct blend value to U16 FFFF10BE.
- FFFF8B52.bit6 clear: compute and clamp a nonnegative step, stage delta at FFFF10BA, and write adjusted output at FFFF10BE. The step path uses FFFF84E2 and ROM bytes 0x8832/0x8463 through sub_21AC0; physical units unknown.
- A qualification chain with FFFF34C1+0xC8, FFFF34C5, FFFF85FF, FFFF9860 and other flags stores FFFF10C0. Default is hold prior U16 FFFF1000; only when all gates pass does it adopt FFFF10BE.

Later readers:
- WO65097 confirms external readers at 0x6960A and 0x69700. They scale FFFF10C0 by four, saturate to UWORD, and query later 16-point curves including 0x0F712/0x10F8A and Trustful-side 0x128FE/0x12D58.
- The normal follow-on stages include FFFF1610 and FFFF1634, then downstream signed correction/status paths involving FFFF156C/FFFF164A/FFFF156E. WO65131 / WO65148 do not prove a physical actuator endpoint.
- WO65097 / WO65223 leave later FFFF1630/FFFF1632, FFFF1736 and FFFF2742 as internal RAM outputs without verified physical sinks.

Software role: normal-bank weighted correction/qualification with slew and sample/hold. No ignition timing, fuel quantity, torque, airflow or throttle target identity is supported.

## 7. 121C4/123C4 Trustful pair: separate FFFF1028 path

These are separate placements and a separate dispatch from D456/D656:
- 121C4 at 0x67DCA, 123C4 at 0x67DE8, both sub_230B0.
- X vector 0x12E18; Y vector 0x128DE.
- Query U16 FFFF1026 and U16 FFFF84FE.
- First results stage at FFFF1054+0x6DE = FFFF1732 and +0x6E0 = FFFF1734.
- Weight FFFF158C blends them to UWORD FFFF1028:
  ((FFFF1732 × (65536 − FFFF158C)) + (FFFF1734 × FFFF158C)) >> 16.

WO65097 traces the later RAM consumers:
- Reader 0x41196 consumes FFFF1028 and writes FFFF2742 through ROM array bytes starting 0x8CB2, unless FFFF9BC0.bit5 is clear, in which case it copies UBYTE FFFF9B25.
- Reader 0x41204 independently consumes FFFF1028, multiplies by ROM UWORD 0x958A, shifts right 13 and saturates to FFFF10CA.
- Follow-on bounds/selection produce FFFF10CC; path 0x68916..0x68972 writes FFFF1630/FFFF1632. Another FFFF10CA consumer writes FFFF1736.
- WO65223 finds no further verified readers/physical sink for FFFF1630/FFFF1632; WO65097 leaves FFFF2742/FFFF1736 unresolved too.

This is a Trustful-labelled internal correction/qualification route, not proven VTC/torque/throttle/spark delivery. It must remain separate from the D456/D656 normal pair.

## 8. 119C4/11BC4 and 11FC4 gated correction graph

119C4/11BC4 stage at FFFF1054+0x716/+0x714 and blend/select to +0x70E. 11FC4 at 0x6978E uses sub_230E8 with X=0x129EE and Y=0x128AE, stages at +0x732 and remains Raw_UWORD. It does not inherit CD56 scaling.

Gated supervisor loc_6A1B0 calls sub_69D1C then sub_6A0D4 on its pass path. The reachable state graph includes:
- sub_6A0D4 combines Knock-derived +0x6E8, +0x72E and +0x732 using ROM 0x11722 / sub_223FE / sub_21AC0, clamps into +0x710, then combines with +0x70E under FFFF1D12+0x52 to +0x718.
- sub_6A282 bounds/selects +0x70E/+0x718 into +0x71A under status/sentinel gates.
- sub_6A2A4 computes another bounded +0x73A from +0x72E/+0x6E8 and ROM 0x11722.
- sub_6A326 selects +0x732 or +0x73A into FFFF2150+0xB4C = FFFF2C9C.
- sub_6A376 consumes that state and other curves including 0x128FE, 0x12CBE and 0x12BDE, updating +0x5E4 and FFFF2150+0xB4E.
- sub_6A616 applies 0x8CBE / FFFF99F4 / FFFF1D99 qualification to the B4E state.
These are internal bounded correction/qualification outputs. No physical endpoint is proven.

## 9. Pair and function disposition

- B012/B112 are selector alternatives sharing FFFF2871; B212 is separate at FFFF2870.
- C756/C956 have a target selector/blend to FFFF156A and later signed-state paths; not physical-unit proven.
- CD56 alone retains target-proven signed-offset-binary display.
- D456/D656 are the normal-bank weighted/slew/hold/curve chain through FFFF10C0.
- 119C4/11BC4 are a separate pair blending to +0x70E.
- 11FC4 is a separate Raw_UWORD input to the gated correction graph.
- 121C4/123C4 are the separate Trustful pair blending to FFFF1028.
- C0D6 has direct consumer FFFF2936 -> sub_A9580 -> FFFF2930; downstream still unresolved.

No path is demonstrated as direct spark, knock-retard, VTC/cam angle, torque request/limit, throttle target, airflow, fuel quantity or physical actuator output. No unit is promoted.

## 10. Additional dependencies and exact unresolved boundaries

New or clarified sources:
- Knock: ROM 0x8880, 0x887C..0x887F, lookups 0x0ECEE/0x0ECFE/0x0ED0E/0x0ED1E, 0x0E598/0x0E5A8, 0x0E64C.
- C756/C956: FFFF1D62, FFFF1D64, ROM 0x971A, sub_22494, FFFF1634/FFFF1624, ROM 0x8B51.bit2 / 0x8CBE and FFFF99F4+3.bit2.
- D456/D656 normal path: FFFF1000/FFFF84FE, 0x10286/0x1072C, FFFF158C/FFFF16C2, FFFF99E7, FFFF84E2, ROM 0x8832/0x8463, qualification gates and follow-on curves 0x0F712/0x10F8A/0x128FE/0x12D58.
- Trustful 121C4/123C4: FFFF1026/FFFF84FE, FFFF158C, ROM 0x8CB2 and 0x958A, FFFF2742/10CA/10CC/1630/1632/1736.
- Common 119C4/11BC4/11FC4 graph: Knock-derived +0x6E8, +0x72E, ROM 0x11722, +0x710/+0x718/+0x71A/+0x73A, FFFF2C9C/B4E, ROM 0x128FE/0x12CBE/0x12BDE.
- C0D6: sub_21BE4, intermediate FFFF2938, derived U32 FFFF2930.

Remaining work:
1. Continue C0D6 from U32 FFFF2930 through any later computed/indirect reader or callback; retain unresolved stop absent a concrete next reader.
2. Do not repeat C0D6 reader FFFF2936 already proven at 0xA9266.
3. Resolve upstream producers/physical domains of the important query and state inputs only when this is necessary for a concrete sink discriminator.
4. Any stronger map semantics require target-side evidence to a physical output endpoint. No XML successor is justified by V2.

Coverage: all fourteen starting surfaces have a target reader and first RAM store; downstream RAM consumer paths are now more complete, but physical sink closure and global consumer completeness are not claimed. WO90234 remains IN_PROGRESS.
