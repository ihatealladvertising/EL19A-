# WO90234 Knock Slice / UWORD Correction Sink-Graph Checkpoint V1

**Date:** 2026-12-08  
**Work order:** CONTROL/WO90234.md — IN_PROGRESS  
**Target ROM:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Annotated listing:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst; SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Working XML:** CALIBRATIONS/EL19A_SH7058_tunable_v16.xml; blob 5a6da00a23d96820f6fed34569925f075b8dcf15  
**Reader source:** CALIBRATIONS/EL19A_SH7058_tunable_v16_reader_source.json; blob e4f0c28933aedbc7805ee0f6f8cf060fcb9aa1cd

## 1. Scope, method and claim boundary

This checkpoint traces the three Knock Slice UBYTE maps and eleven 16x16 UWORD_BE surfaces from their target lookup callsites into the first confirmed downstream state consumers. It deliberately distinguishes:
- lookup/read existence;
- first RAM store;
- subsequent consumer or blend;
- consequential physical sink.

The first three milestones are established for most of the listed surfaces. A physical spark, knock-retard, VTC, torque-request or throttle-target endpoint has **not** been established by this checkpoint. Therefore the current disposition is bounded consumer-path progress, not full physical sink closure.

Discovery started from the code paths that consume table results and worked back to the lookup calls and any other contributing maps. The target address list remains a finite audit roster for this WO, not a claim that it is the complete universe of calibration inputs to the broader engine-control state machines. Additional shared/non-differing source dependencies discovered along the path are recorded below.

## 2. Reused evidence and no-repeat boundaries

- WO90232 is IN_PROGRESS and has published the corrected Knock Slice query interpretation. Reuse its result: X uses highbyte(U16 FFFF8494), Y uses U8 FFFF85A4; neither is established as physical Load/RPM. Do not repeat axis work.
  - EVIDENCE/EL19A_WO90232_AXIS_QUERY_DEPENDENCY_V1.md, latest blob 31747eeb5dc1c6f659973359025a6bec7facb411.
  - EVIDENCE/EL19A_WO90232_AXIS_DOMAIN_MATRIX_V1.tsv, latest blob dd3a70156877d03922f08362b55aadb494314f70.
- WO90231 is CLOSED. Reuse its exact Q15 and paired-surface conclusions:
  - No general x/32768, x*100/32768, x*0.00305 or torque-percent cell scaling is justified for these UWORD maps.
  - 0x0CD56 has a target-proven signed-offset-binary display: raw value minus 0x8000, inverse plus 0x8000. This conclusion belongs to 0x0CD56 only.
  - 0x11FC4 remains Raw_UWORD because its corresponding consumer conversion has not independently been verified.
  - 0x0D456/0x0D656 are sequential weighted contributions, not exclusive mode banks.
  - 0x119C4/0x11BC4 are a selector/blend pair; do not infer mirror identity merely from paired naming or byte similarity.
  - CONTROL/WO90231.md blob 3678f9b648a53301b5797549ea24f47e9a18bf97.
- WO90221 is CLOSED. Its 0x0C0D6 reader / first-store boundary is reused. Do not repeat its bounded direct-reader census.
  - CONTROL/WO90221.md blob 000b9a1cdd0363b1a4c36fa661e482bf0b8293a1.
  - EVIDENCE/EL19A_WO90221_FUEL_RESIDUAL_RECONCILIATION_V1.md blob 7d04c1e636b58cff7486ad7357c0acea89eef126.
- Prior 0x0C0D6 checks in WO90132, WO65338 and WO111 are bounded negatives only. They do not prove global non-use.
- WO90228 remains IN_PROGRESS. It was not modified, claimed or closed.

## 3. Knock Slice maps — query and downstream state

### 3.1 Shared reader/selector topology

The reader block around 0x77C90 uses sub_22DA8 with the V16 / WO90232 axis contract:
- X vector 0x0E0E2; query is the high byte of U16 FFFF8494.
- Y vector 0x0E0BE; query is U8 FFFF859C+8, numerically FFFF85A4.
- Both query dimensions remain raw. FFFF8494 is a periodic shadow of A552-derived FFFF8496; it is not a generic Load alias. FFFF85A4 has evidence of a fixed-0xFF writer, but alternate writers and runtime precedence remain unresolved.

The three data lookups are not a three-way common output:
- 0x0B212 has a separate lookup callsite at 0x77CAA. Its UBYTE result is stored at FFFF2150+0x720 (numeric FFFF2870). This checkpoint establishes the callsite and destination, not that every runtime execution reaches it.
- A selector at GBR+0xFC.bit1 chooses 0x0B012 at 0x77CC8 or 0x0B112 at 0x77CE2. These alternative UBYTE results share FFFF2150+0x721 (numeric FFFF2871).
- Thus B012 and B112 are selector alternatives; B212 has its own result slot and path.

### 3.2 B212 path

The result at FFFF2870 is consumed numerically, multiplied by the coefficient at ROM 0x8880 and passed through sub_223FC / saturation and centring arithmetic. It is not treated as a Boolean bit. The result then participates in later state/qualification logic, including the four 16-point curve lookups at ROM 0x0ECEE, 0x0ECFE, 0x0ED0E and 0x0ED1E in the block around 0x77F6C. Those calls use sub_22E10 and a transformed query byte. Their outputs are compared against the high-byte FFFF8494 state and influence selector/state bytes rather than yielding a proven spark-angle or retard quantity.

Additional branch-qualified 16-point lookup calls at ROM 0x0E598 and 0x0E5A8 use U8[FFFF84B4+5] and feed further state checks. The same larger routine invokes sub_22DF8 against ROM 0x0E64C using U8[FFFF84B4+5], and gates subsequent state updates on FFFF860B, FFFF99F0 and other flags. These are discovered shared dependencies of the Knock Slice consumer path; their physical meanings remain unassigned.

### 3.3 B012/B112 path

B012 and B112 share FFFF2871 by selector. Their result then participates in coefficient-based processing (including the nearby ROM coefficient region around 0x887C..0x887F and sub_223FC) and feeds internal byte/state fields in the FFFF1054 / FFFF2150 working area. No target evidence here proves a final spark-angle value, a knock-retard degree value, or a direct actuator write.

### 3.4 Knock Slice disposition

The three maps are target-reachable, and their reader, raw query domains, result destinations and several later state/qualification consumers are now explicit. They remain provisional Knock Slice / indexed correction inputs. A more specific knock-window/retard/ignition label requires a traced relationship to the spark timing command or another clearly defined physical endpoint. No such endpoint is claimed here.

## 4. UWORD correction surfaces — sink-side trace results

### 4.1 0x0C756 / 0x0C956 — signed-centred alternatives and runtime blend

The routine sub_6BAD8 invokes sub_22D30 twice:
- 0x0C756 call at 0x6BB24.
- 0x0C956 call at 0x6BB40.
Both use the same axis vectors at 0x0FCBC / 0x0FCDC and the same runtime query preparation from the FFFF84D4 bank / caller state. The exact physical domain of this query is unresolved.

Each UWORD result is interpreted as signed-centred by adding the 0x8000 offset and stored separately:
- 0x0C756 result → FFFF1054+0x51C.
- 0x0C956 result → FFFF1054+0x51E.

The following state logic uses FFFF1D62 and sentinel/state values to choose or interpolate these two values. sub_6BB9C writes the selected/blended signed result to FFFF1054+0x516. The dispatch block at 0x6C450 calls this blend function together with other correction and state routines. The path proves a runtime selector/blend relationship, not two mutually exclusive ROM variants and not a physical torque or throttle unit.

### 4.2 0x0C0D6 — EL13A-diff map, stage confirmed, downstream unresolved

The map is read by sub_22D30 at 0xA95D2 using ROM axes 0x0FBF0 / 0x0FB02. The query is target runtime state; the exact physical axes and function remain unresolved. The UWORD result is stored at FFFF2936.

The prior WO90132 / WO65338 / WO111 reader and bounded consumer work found no ordinary indexed downstream read within their defined search domains. That result is not a system-wide no-read proof. The current sink-side pass has not located a computed-pointer, callback or indirect consumer beyond the FFFF2936 stage. Keep the object as an EL13A-differing raw/provisional surface and keep its consumer state unresolved. Do not call it dead, remove it, or infer function from the variant diff.

### 4.3 0x0CD56 — unique signed-offset-binary correction path

The target path begins in sub_660F2 at 0x660F2 and calls sub_22D68 at 0x66150 with ROM base 0x0CD56 and supporting vectors 0x0E2C9 / 0x0FEC0. The lookup result is offset by 0x8000, sign/limit processed and stored into FFFF1054+0x5EA; a subsequent indexed operation through the vector at 0x05EE and sub_22494 / sub_21BE4 produces UWORD FFFF1054+0x4A6. sub_661B0 then derives additional staged fields, including +0x4A8 and +0x4AC.

This path is consistent with WO90231 / WO65322's specific target-proven signed-offset-binary representation for 0x0CD56. It does not establish a general Q15, percent, torque or cam-phase unit. It also does not establish that 0x11FC4 shares this conversion.

### 4.4 0x0D456 / 0x0D656 — sequential weighted contributions

The routine at 0x66DF6 / subsequent caller sequence reads:
- 0x0D456 at 0x66E26.
- 0x0D656 at 0x66E3C.
Both use sub_22D30, with vectors passed from ROM bases 0x0F6F2 and 0x1133A and runtime query inputs from the FFFF84D4 / FFFF1000 context. Physical query units remain unresolved.

The two lookup results are staged independently in GBR-relative UWORD slots +0x9E and +0xA0 (GBR is set to FFFF1028 in this routine). They are not selected as exclusive map variants. The caller also evaluates ROM table 0x10286 through sub_22F80 with companion vector 0x1072C; WO90227 already identifies 0x10286 as a blend-weight lookup, not injector latency. The sub_22F80 result is stored at FFFF1054+0x538. A separate weighted arithmetic combines the two lookup contributions into a further caller state slot.

This result is a weighted correction/state path. No terminal throttle-target, VTC actuator, torque-request or physical unit has been proven.

### 4.5 0x119C4 / 0x11BC4 — selector/blend pair

The target routine sub_69C5C calls the two lookups:
- 0x11BC4 at 0x69CA8.
- 0x119C4 at 0x69CC4.
Both use sub_230B0 and the same axis vectors 0x1298E / 0x129AE with runtime query values. Their result values are signed-centred and staged separately at FFFF1054+0x714 and +0x716.

A selector/sentinel path uses FFFF1D62 and state to interpolate or choose between these results; sub_69D1C writes the resulting blend at FFFF1054+0x70E. That value is then consumed by sub_6A0D4. This proves a target pair/blend relationship. The query's physical domain and the blended value's functional units remain unresolved.

### 4.6 0x11FC4 — distinct lookup input, not a proven 0x0CD56 mirror

The target reader call at 0x6978E stages the 0x11FC4 result at FFFF1054+0x732. sub_6A0D4 at 0x6A0D4 then consumes:
- FFFF1054+0x6E8, a Knock Slice-derived intermediate;
- FFFF1054+0x72E;
- FFFF1054+0x732, the 0x11FC4 lookup result;
- a further ROM coefficient/value at 0x11722 and helper sub_21AC0.

It clamps and stages the resulting correction at FFFF1054+0x710, then applies status/sentinel gates and combines it with FFFF1054+0x70E using a runtime weight/state in FFFF1D12+0x52, producing FFFF1054+0x718. sub_6A1B0 calls the 0x119C4/11BC4 blend and sub_6A0D4 under runtime and ROM gates.

This establishes that 0x11FC4 participates in a separate internal correction chain alongside Knock-derived and 119C4/11BC4-blended values. It is not evidence that 0x11FC4 is a functional mirror of 0x0CD56. WO90231 explicitly retains 0x11FC4 as Raw_UWORD because the 0x0CD56 signed-offset conversion has not been independently proven for this address. No physical torque/throttle/spark unit is assigned.

### 4.7 0x121C4 / 0x123C4 — second weighted correction pair

The target calls are:
- 0x121C4 at 0x67DCA.
- 0x123C4 at 0x67DE8.
Both use sub_230B0 with shared vectors 0x12E18 / 0x128DE. Results are staged separately at FFFF1054+0x6DE and +0x6E0.

A subsequent branch blends these two values using the runtime UWORD weight at FFFF1054+0x538 (populated by the sub_22F80 weight lookup path) and stages the combined result at FFFF1028. Selector and state gates determine whether the path is active. The code establishes a weighted correction calculation, not a physical torque/throttle target or VTC phase unit.

## 5. Cross-family dependencies discovered from the consumers

The target-side graph contains shared paths that are not obvious from the separate address families:
1. Knock Slice result processing contributes a derived intermediate at FFFF1054+0x6E8.
2. The 0x119C4/0x11BC4 selector/blend produces FFFF1054+0x70E.
3. The 0x11FC4 lookup produces FFFF1054+0x732.
4. sub_6A0D4 combines the Knock-derived +0x6E8 value with +0x732 and a separate coefficient/value, stages +0x710, then combines with +0x70E to +0x718.
5. 0x0D456/0x0D656 are two sequential contributions in a separate runtime calculation; sub_22F80 / 0x10286 provides a weight at FFFF1054+0x538.
6. 0x121C4/0x123C4 use that +0x538 runtime weight to combine their two results before staging to FFFF1028.

These shared dependencies are retained regardless of whether any corresponding table differs across EL19A / EL13A / donor ROMs. The path does not prove the high-level physical identity of the common state calculation.

## 6. Address-level disposition

| Address | Reader / first store | Confirmed later use | Current disposition |
|---|---|---|---|
| 0x0B012 | sub_22DA8 @0x77CC8 → FFFF2871 | selector alternative to B112; coefficient / qualification state path | raw/provisional Knock Slice input; no spark endpoint |
| 0x0B112 | sub_22DA8 @0x77CE2 → FFFF2871 | selector alternative to B012; coefficient / qualification state path | raw/provisional Knock Slice input; no spark endpoint |
| 0x0B212 | sub_22DA8 @0x77CAA → FFFF2870 | coefficient arithmetic, 1D lookup and selector/qualification state | raw/provisional Knock Slice input; no spark endpoint |
| 0x0C0D6 | sub_22D30 @0xA95D2 → FFFF2936 | no later consumer found within the completed bounded searches | keep raw/provisional; indirect downstream unresolved |
| 0x0C756 | sub_22D30 @0x6BB24 → +0x51C | runtime selector blend with +0x51E to +0x516 | signed-centred correction candidate; physical unit unresolved |
| 0x0C956 | sub_22D30 @0x6BB40 → +0x51E | runtime selector blend with +0x51C to +0x516 | signed-centred correction candidate; physical unit unresolved |
| 0x0CD56 | sub_22D68 @0x66150 → +0x5EA / +0x4A6 | indexed post-lookup calculations +0x4A8 / +0x4AC | retain target-proven [P] signed-offset-binary only |
| 0x0D456 | sub_22D30 @0x66E26 → GBR+0x9E | sequential weighted contribution | raw/provisional; no exclusive map/physical role |
| 0x0D656 | sub_22D30 @0x66E3C → GBR+0xA0 | sequential weighted contribution | raw/provisional; no exclusive map/physical role |
| 0x119C4 | sub_230B0 @0x69CC4 → +0x716 | selector/blend with +0x714 to +0x70E | paired blend candidate; physical unit unresolved |
| 0x11BC4 | sub_230B0 @0x69CA8 → +0x714 | selector/blend with +0x716 to +0x70E | paired blend candidate; physical unit unresolved |
| 0x11FC4 | reader @0x6978E → +0x732 | combined with Knock-derived +0x6E8 and +0x70E in sub_6A0D4 | separate raw UWORD correction input; do not inherit CD56 scaling |
| 0x121C4 | sub_230B0 @0x67DCA → +0x6DE | weighted with +0x6E0 using +0x538, staged FFFF1028 | raw/provisional weighted correction |
| 0x123C4 | sub_230B0 @0x67DE8 → +0x6E0 | weighted with +0x6DE using +0x538, staged FFFF1028 | raw/provisional weighted correction |

## 7. Functional discrimination and no-overclaim

Current target evidence supports these descriptions only:
- Knock Slice: numeric lookup inputs into selector, coefficient, normalization and qualification/state paths.
- C756/C956: signed-centred UWORD lookup outputs selected/blended through runtime state.
- CD56: a specific signed-offset-binary lookup representation and subsequent indexed state calculation.
- D456/D656: sequential UWORD correction contributions in a weighted runtime calculation.
- 119C4/11BC4: paired signed-centred lookup outputs with a runtime selector/blend.
- 11FC4: a distinct correction input combined with a Knock-derived value and another blended result.
- 121C4/123C4: paired values blended with a shared runtime weight and staged in state.

The target code reviewed in this checkpoint does not establish that any of these outputs is directly:
- spark timing in degrees;
- knock retard in degrees;
- VTC/cam angle;
- torque request or torque limit in Nm;
- throttle target in percent/degrees;
- a physical actuator command.

Do not promote those semantics from donor names, table shape, payload values, sister-ROM differences or the names of intermediate RAM fields.

## 8. Coverage and remaining work

**Bounded coverage:** all fourteen addresses in this WO's starting population have an actual reader and first target result store recorded. Thirteen have at least one later internal state/consumer path described here; 0x0C0D6 remains staged at FFFF2936 with the bounded downstream searches still unresolved. This is not a full physical sink closure and is not a global consumer-completeness claim.

Remaining exact work:
1. Continue from FFFF1054+0x516 / selector logic in the C756/C956 blend and identify its consequential downstream consumers.
2. Trace the FFFF1028 output from the D456/D656 branch and the 121C4/123C4 weighted branch to later consumers, keeping the branch and address origins separate.
3. Continue the sub_6A1B0 -> sub_6A0D4 -> subsequent sub_6A268 / sub_6A282 / sub_6A42C / sub_6A2A4 / sub_6A326 state path to determine whether any branch reaches a physical spark, VTC, torque or throttle sink.
4. Continue the 0x0C0D6 FFFF2936 computed-pointer / callback / indirect search only from a new bounded discriminator; reuse WO90132 / WO65338 / WO111 negatives.
5. Reconcile shared and byte-identical ROM sources feeding those consumers, including sources absent from variant-diff inventories.
6. Reuse WO90232 axis/query outcomes; do not redo axis traces.
7. Apply WO90231's no-Q15/no-percent result and CD56-only signed-offset conversion; do not extend that conversion to 11FC4 or another map without direct proof.

**Definition impact:** no XML edit in this checkpoint. The current V16 Raw_UWORD / [P] representations remain correct except for the already established 0x0CD56 signed-offset-binary display. No new physical unit or table function is promoted.

**Disposition:** WO90234 remains IN_PROGRESS. This checkpoint is a durable partial consumer-to-source / sink graph, not a claim that every map's consequential physical sink is closed.
