# WO90234 — Downstream State Follow-through Correction V2

**Date:** 2026-12-08  
**Work order:** CONTROL/WO90234.md — IN_PROGRESS  
**Target ROM:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Annotated listing SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## 1. Correction scope

Checkpoint V1 correctly recorded the first downstream state paths, but its 0x11FC4 description was incomplete: there is a **second, separate target reader** at PC 0x6A6F2. The earlier reader at 0x6978E is not the only use of 0x11FC4. This addendum supersedes any V1 wording that could imply a single reader/query contract.

No semantic transfer from 0x0CD56 is authorized. WO90231's signed-offset-binary evidence remains specific to 0x0CD56; 0x11FC4 remains Raw_UWORD pending its own complete conversion proof.

## 2. Second 0x11FC4 reader: PC 0x6A6F2

The block at 0x6A6DA–0x6A712:
- reads a query word from the structure based at FFFF1860, offset 0x10C (0x43 * 4);
- supplies ROM map base 0x11FC4 in R4;
- supplies query/breakpoint vectors 0x128AE and 0x129EE in R5/R6;
- calls sub_230E8 at PC 0x6A6F2 with R14 = FFFF2150;
- sign-centres the returned UWORD by adding -0x8000;
- compares the result with UWORD FFFF2150+0xB4E and caps/selects the lower value;
- stores the result at FFFF1054+0x73C at 0x6A710–0x6A712.

This reader is distinct from the earlier 0x11FC4 lookup at PC 0x6978E, which stages a result at FFFF1054+0x732. It has a different helper (sub_230E8), different query source, different axis vectors and different destination. Both readers must remain separate rows in the reader/consumer inventory.

The presence of -0x8000 in this second path is a real signed-centering operation. It does **not** prove the same cell conversion convention or reversible RomRaider scaling as 0x0CD56: the full stored-cell interpretation, query selection, downstream arithmetic and range semantics remain to be independently established. Do not promote 0x11FC4 to the CD56 scaling on this evidence.

## 3. Follow-through from +0x73C

The second 0x11FC4 reader's result at FFFF1054+0x73C has at least two target-side downstream uses.

### 3.1 State/qualification path at sub_704D0

At 0x704D0, under a FFFF8405.bit1 gate, the routine reads FFFF1054+0x73C and copies it to FFFF2150+0xB2E. Other branches select alternative values from FFFF2150+0xB38 or FFFF3454+0x1C according to FFFF34C1+0xEA / related bits. The result is part of a branch-dependent state/qualification calculation, not a physical actuator write.

### 3.2 Difference / transition path at sub_82D82

At 0x82D82, the routine:
- selects either a status-derived value (when FFFF99F0.bit7, FFFF3614.bit6 and FFFF860B.bit5 conditions allow) or a neutral value;
- reads FFFF1054+0x73C;
- subtracts it from U16 FFFF1D12+0x60 (or uses the absolute sign-equivalent difference);
- stages the magnitude at FFFF2150+0x2D4;
- if the magnitude exceeds 0x64 and the FFFF38DF+0x12C gate is clear, branches to sub_71F74; otherwise it sets FFFF38DF+0x12C to 0x14.

This is a consequential state/transition gate, but the target path followed in this pass does not identify a spark-angle, VTC actuator, torque or throttle physical sink. The downstream effects of sub_71F74 and later reads of FFFF2150+0x2D4 remain open.

## 4. Follow-through of the 0x119C4/0x11BC4 and 0x11FC4 blended state

The wider state manager around sub_6A1B0 confirms:
- it conditionally invokes sub_6A268, sub_6A282, sub_6A42C, sub_6A2A4 and sub_6A326 according to GBR state and FFFF1D83 / FFFF1D99 flags;
- sub_6A282 selects FFFF1054+0x70E or +0x718 according to the sentinel state in FFFF1D12+0x52 and stores the choice at +0x71A;
- sub_6A2A4 uses +0x72E and the Knock-derived +0x6E8 value, reads ROM word 0x11722 and +0x71C, performs multiply/helper arithmetic through sub_21AC0, clamps, and stores a result at +0x73A;
- sub_6A326 selects +0x732 or +0x73A according to FFFF1D83+0xA.bit2 and ROM/state gates such as 0x8CBE; selected value is staged at FFFF2150+0xB4C. Its bypass/skip branch can copy +0x732 directly to the same staging cell;
- sub_6A200 also copies +0x732 to FFFF2150+0xB4C in its skip path and copies FFFF2150+0x926 to FFFF1054+0x712, before calling sub_6A376 and sub_6A616.

This confirms a multi-input internal correction/qualification/state machine. It does not convert the intermediate names or address offsets into physical units. In particular, +0x732 and +0x73C are distinct 0x11FC4 result slots from distinct readers.

## 5. Further consumers of the 0x121C4/0x123C4 blend output

The result of the 0x121C4/0x123C4 weighted blend is staged at FFFF1028. Two additional readers were found:
- sub_41194 reads FFFF1028 and uses ROM byte/limit data around 0x8CB2 to derive/stage a value at FFFF2150+0x5F2 (numeric FFFF2742).
- sub_411FC reads FFFF1028 and ROM UWORD 0x958A to derive U16 FFFF10CA.
- sub_4122C then reads FFFF10CA, combines it with U8 FFFF84B4+4 and ROM 0x100BE, and performs another lookup using ROM 0x100DE with U8[FFFF859C+0x0D] through sub_22E7C. It writes further state at FFFF1860+0x48/+0x4A.

The path is extended beyond the original FFFF1028 blend store, but these later destinations remain internal state until their own downstream physical consumers are traced. This is not evidence for torque-request, torque-limit, VTC-angle or throttle-target units.

## 6. C756/C956 branch follow-through

The C756/C956 signed-centred blend at FFFF1054+0x516 has additional gated consumers:
- sub_6A9E8 uses status gates (including ROM 0x8CD3 and 0x8B51 plus FFFF99E7 / FFFF1D99 / FFFF8613 state) and compares/blends +0x516 and +0x518 using runtime weight FFFF1D12+0x52, storing a result at +0x524.
- sub_6A8C0 is invoked in this path and updates FFFF1D12+0x52 using +0x430, U16 FFFF1000 and ROM coefficient 0x933E via sub_21AC0.
- sub_6B036 chooses +0x516 or +0x524 according to whether FFFF1D12+0x52 is sentinel 0xFFFF, and writes +0x526.
- sub_6B058 performs additional signed/limit handling using +0x5D0 and +0x522 and stages +0x604.

These are further correction/state values, not physical units. Continue the downstream readers of +0x526 and +0x604 before inferring an external control role.

## 7. Updated address-level 0x11FC4 disposition

| Reader PC | Helper | Query / axis inputs | Result slot | Later consumers |
|---|---|---|---|---|
| 0x6978E | prior V16 reader helper; retain its separately captured contract | prior call context | FFFF1054+0x732 | sub_6A0D4; +0xB4C / +0x710 / +0x718 state path |
| 0x6A6F2 | sub_230E8 | U16[FFFF1860+0x10C], vectors 0x128AE / 0x129EE | FFFF1054+0x73C | sub_704D0 -> FFFF2150+0xB2E; sub_82D82 -> FFFF2150+0x2D4 / sub_71F74 gate |

Both rows are for the same ROM data address 0x11FC4 but are separate target reader contexts. Do not deduplicate them into one query contract, one axis pair or one result slot.

## 8. Coverage / remaining boundary

The consumer-side graph now reaches additional state and transition logic from the first result stages, including the second 0x11FC4 reader. None of the new branches proves a physical spark, cam-phasing, torque or throttle output.

Still required:
1. Trace downstream consumers of FFFF2150+0xB2E and +0x2D4, including sub_71F74 and subsequent state transitions.
2. Continue from FFFF1054+0x526 and +0x604 to all later readers.
3. Continue from FFFF2150+0x5F2 / FFFF2742 and FFFF10CA into later sinks.
4. Reconcile whether the two 0x11FC4 reader paths share only map bytes or also a common higher-level functional role; do not assume this from common ROM address.
5. Keep the 0x0C0D6 FFFF2936 callback/computed-pointer/indirect consumer boundary open.
6. Keep all semantic and physical unit claims raw/provisional unless the target arithmetic and sink path prove them.

**Disposition:** WO90234 remains IN_PROGRESS. V2 expands the consumer graph and corrects the incomplete 0x11FC4 reader count; it does not establish full system or physical sink closure.