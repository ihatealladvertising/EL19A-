# EL19A main application — detailed zone-by-zone inspection (V14)

Date: 2026-12-26  
Disposition: RECORD_ONLY. A target-LST-backed second-pass inspection of all 22 functional envelopes, with deeper reviews of Z13 and Z17 and corrections to two attributions in V13. Existing physical-region and functional-zone boundaries are preserved.

Target: Nissan VERSA `f501.bin`, 1 MiB, FID `8CMCKRN5`, SH7058 / SH705822N.  
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
Pinned listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`; SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Scope and rules

This pass reviewed each current functional zone separately. The focus was on:
- real routine and interrupt entries;
- representative call paths and cross-zone calls;
- RAM blocks, ROM constants/tables and peripheral registers actually referenced;
- where a path enters, leaves, or crosses a zone boundary;
- what remains unknown about physical inputs, outputs, units or OEM subsystem identity.

The zones are executable envelopes, not compiler modules. Interrupt vectors may be in a different zone from their callees; a curve lookup can be initiated in one zone and its result conditioned in another; common helpers can be used by unrelated functions. Functional zones do not replace the separate physical R01–R31 partition.

Confidence is assigned to the specific software mechanics named, not to a broad physical subsystem interpretation. A repeated RAM base or helper call is a convergence clue, not proof of a common sensor or owner.

## 2. Zone-by-zone inspection

### Z01 — interrupt/task dispatch and callback execution
**Span:** `[0x020404,0x021A9C)`

This zone contains two important dispatch implementations, not just generic early service code.

- `INT_ATU31_IMI3A` at `0x2040C` enters `sub_209A6`. The latter checks status at FFFF8641 and conditionally walks grouped callback tables, including the 62-entry group at ROM `0x21760`. Entries 24–28 in that group assemble or derive fields in the FFFF9916 runtime handoff block.
- `sub_20DCE` is also physically in Z01. It copies 0xB7 bytes from FFFF9916 to FFFF9860 and then walks a separate 122-entry callback list at `0x2187C`. It is entered by `INT_TRAPA62` from Z02.
- The 62-entry ATU31 group and 122-entry TRAPA62 callback list are separate schedulers/task layers. Do not merge their table extents, gating conditions or freshness assumptions.

**Pathway:** Z02 `INT_TRAPA62` → Z01 `sub_20DCE` → snapshot copy → 122 callbacks; independently, Z01 `INT_ATU31_IMI3A` → `sub_209A6` → status-gated 62-entry task group → FFFF9916 fields.

**Confidence:** HIGH for dispatch mechanics and memory copy; task names, cadence and same-cycle ordering are only partly understood.

### Z02 — shared arithmetic, status predicates, interrupt entry and initialization
**Span:** `[0x021A9C,0x025D36)`

Z02 is not the home of the 122-entry dispatcher. Its most useful features are shared state/math routines and interrupt/request entry points.

- `INT_TRAPA62` at `0x25004` is the interrupt-side entry. It performs interrupt/setup work, calls acquisition and initialization helpers, then calls Z01 `sub_20DCE` at PC `0x250A6`.
- `sub_21AC0` and `sub_21BE4` are shared software arithmetic/division helpers. A number of later zones use these common numerical services.
- `sub_224EC`, `sub_2272E`, `sub_227E4` and related routines query bits in the 3-byte DTC status slots at FFFFA074 + 3×slot. For example, one helper checks byte+2 bit 0x40 and another uses bit 0x02. These are generic state predicates, not monitor implementations.
- `sub_24EA8` uses the descriptor/control area around `0x13B00` to initialize RAM intervals and copy 274 BE32 longwords from R24 `[0x16CD0,0x17118)` to RAM `[FFFFB61C,FFFFBA64)`. It is a bulk initialization source path, distinct from adjacent Mode $06 reporting definitions.
- Z03 calls into Z02 helper `sub_25B5C` repeatedly. This is a genuine cross-zone shared-helper edge.

**Pathway:** Z02 interrupt/request state → acquisition helper in Z04 → Z01 snapshot/callback implementation; separately, Z02 shared arithmetic/status helpers → multiple monitor/control zones; Z02 initialization descriptor → R24 copy source → RAM initialization block.

**Confidence:** HIGH for the named state/math/copy mechanics; exact meaning of every initialized word and every status predicate remains object-specific.

### Z03 — timer capture, compare programming and engine-event timing
**Span:** `[0x025D36,0x02A000)`

Z03 is a genuine timer/ATU district with multiple interrupt entry points and both ignition and injector command preparation.

- It contains nine ATU interrupt routines, including `INT_ATU02_ICI0A`, `INT_ATU12_IMI1AE`, `INT_ATU11_IMI11A/B`, `INT_ATU51_IMI5A/B` and additional ATU11 events. These are not one homogeneous timer channel; they handle separate capture/compare/event paths.
- `sub_27720` uses GBR FFFF1054 plus timer/event state such as FFFF868D, FFFF1990 and FFFF1E63. It prepares an ignition/event timing value for downstream ATU timer compare service.
- `sub_28794` is a four-channel duration-to-compare conversion routine. It selects ATUII DCNT8A at FFFFF640 and iterates four channel bits, with channel state sourced from FFFF1CA8/FFFF1054 and related RAM. The target timer bank is directly touched.
- `sub_28B0C` and its nearby companion handle another event/state conversion path using the FFFF8534/FFFF1798 and FFFF84BB/FFFF1860 neighbourhood.
- Z03 calls Z02 `sub_25B5C` seven times and calls Z04 `sub_2A024` once. Those calls show that event/timer processing shares common state/acquisition support.

**Pathway:** Z08 spark preparation → Z03 `sub_27720`/ATU event compare; Z09 injector duration → Z03 `sub_28794` → ATUII DCNT8A–D; ATU capture/interrupts → runtime timing/state.

**Confidence:** HIGH for compare-register and software path; physical cylinder/coil mapping, engineering time unit and external pin attribution remain qualified.

### Z04 — ADC selection, SCI1 service and diagnostic request dispatch
**Span:** `[0x02A000,0x031DAA)`

This is a mixed acquisition and request-side service district.

- `INT_ATU31_IMI3D` at `0x2A064` is a separate timer interrupt path.
- `sub_2AA64` is an ADC selector-to-register helper. In the traced branches, selector 7 reaches ADC0 ADDR7 at FFFFF80E and selector 0x16 is remapped to ADC1-group ADDR14 at FFFFF824. The TRAPA62 caller shifts the returned sample and stages it in FFFF2CAC/FFFF2CAE. Register/channel identity is proven; physical connector pin, sensor and voltage conversion are not.
- SCI1 has RXI1/TXI1/TEI1 handlers in this zone. These are request/serial plumbing paths and must not be assumed to be the same external protocol as SCI2.
- `sub_2C2C0` dispatches request-side diagnostic services using FFFF8440 and the FFFF8000 service state. Its service 0x06 branch returns negative response `7F 06 11` (unsupported); that is not OBD Mode $06 reporting.
- Several request-side branches call Z05 response constructors (`sub_31DAA`, `sub_324AC`, `sub_32678`, `sub_327FE`).

**Pathway:** ADC selector → ADC data register → staged RAM sample → Z01 task bundle / Z02 snapshot route; SCI1 request ingress → service dispatcher → Z05 diagnostic response construction.

**Confidence:** HIGH for ADC register mapping and diagnostic dispatch mechanics; MEDIUM for the overall acquisition/service grouping; external SCI1 peer and sample semantics remain open.

### Z05 — DTC record/response readers and airflow-curve lookup caller
**Span:** `[0x031DAA,0x036A26)`

Z05 contains two distinct duties: diagnostic record access/response assembly and a code tail that initiates a normal signal-conditioning lookup.

- `sub_31DAA` sets GBR to ROM `0x12844` and uses the FFFF2F00 service-record state. It indexes the DTC record/pointer structures (record rows at `0x12E38`, pointer index at `0x13780`) and reads runtime status at FFFFA074. It dispatches response fragments through helpers including `sub_33E18`, `sub_33CD4` and `sub_33F14`.
- `sub_33E18` is a byte-append helper: it reads/increments the response count at FFFF2F00+0x416 and writes a payload byte into the service buffer relative to FFFF2F00. The response assembly is distinct from monitor status production.
- At the Z05 tail `0x369D0–0x36A04`, the code calls Z06 helpers and, crucially, initiates the `0x0FEE0` lookup itself: it loads curve base `0x0FEE0`, reads a UWORD query from FFFF182C+0x20, scales the query and calls Z02 interpolation helper `sub_22E98`. The result is staged at FFFF84A4+2 and the code then calls Z06 `sub_36A08`, `sub_36A26`, `sub_36E02` and `sub_37074`.
- Therefore the V13 attribution of the `0x0FEE0` lookup to `sub_36A26` was too far downstream. The lookup caller is the Z05 tail; Z06 receives/stages/conditions the result.

**Pathway:** DTC database + descriptor/status graph → Z05 response assembly → Z04/reporting service; separately, FFFF182C+0x20 → `0x0FEE0` transfer curve → Z02 interpolation → FFFF84A4+2 → Z06 conditioning/feedback helpers.

**Confidence:** HIGH for DTC structure reads, response append and exact lookup callsite; physical interpretation of the query/result is inherited from the existing calibration evidence and should not be strengthened solely by this code tail.

### Z06 — airflow/throttle-related state conditioning and feedback
**Span:** `[0x036A26,0x03B2B0)`

Z06 is the follow-on conditioning/feedback side of the Z05 lookup path, not the initiating curve reader.

- `sub_36A26` installs GBR FFFF180C and computes/updates FFFF1810 from existing FFFF1840/filter state and a coefficient byte at ROM `0x87C6`. The local routine is a state/filter stage.
- `sub_36E02` is more explicitly gated. It tests FFFF85F6, FFFF861A and FFFF38DF state before comparing FFFF1810 against FFFF1820, then performs bounded arithmetic using ROM `0x8304` and state fields around FFFF1838. It updates the local FFFF18xx state family.
- `sub_36A80`, `sub_36D80`, `sub_36A08` and `sub_37074` surround the entry/exit of the Z05 curve call and stage related values in FFFF182C/FFFF84A4.
- A later Z06 path calls the large Z07 routine `sub_3B2B0` at PC `0x3A844`, passing record/state pointers. This is a genuine cross-zone transformation, not proof that all of Z06 and Z07 share an actuator.

**Pathway:** Z05 curve result → Z06 bounded/filter state → compare against FFFF1820 / update FFFF1818/1814/182C → Z07 record/state transform.

**Confidence:** HIGH for the RAM comparison/filter mechanics; MEDIUM for a generic airflow/throttle feedback category; motor-driver and harness identity remain unproven.

### Z07 — large record/state transformation and Port/PFC-adjacent support
**Span:** `[0x03B2B0,0x040000)`

Z07 remains a mixed zone despite containing important transformation/output-support routines.

- `sub_3B2B0` is a large routine that installs GBR FFFF8734 and consumes caller-supplied pointer/selector arguments. It combines state from FFFF2150 offsets and input records, producing multiple fields in a larger scratch/state region. It is not a simple register-write stub.
- Z06 calls `sub_3B2B0` at `0x3A844`. The caller constructs several pointers and state offsets immediately before the call, confirming the routine participates in a structured signal/state transformation path.
- Z07 has a reverse-direction helper boundary with Z08: Z07 calls `sub_40074` and `sub_400E0` at `0x3F522/0x3F526`; Z08 later calls Z07 `sub_3F478` at `0x40120`. `sub_3F478` performs bounded byte interpolation/clamping using GBR FFFF8444 state.
- Port/PFC-related code exists in this region, but its coexistence with state-processing routines does not establish one actuator owner for the zone.

**Pathway:** Z06 signal/state input → Z07 `sub_3B2B0` structured transform → Z08 helper boundary; Z08 → Z07 `sub_3F478` for a bounded byte interpolation/state update.

**Confidence:** MEDIUM for these code boundaries; LOW for a single physical actuator or one-subsystem label.

### Z08 — ignition correction, mode-dependent state and shared transforms
**Span:** `[0x040000,0x04A784)`

Z08 contains a substantial mixed engine-signal population, with a well-supported ignition-preparation subpath.

- `sub_4410E` uses GBR FFFF1054, state bytes at offsets 0x2D0/0x2D1, ROM `0x8CD3`, FFFF859C and FFFF1D12 to construct a bounded state correction. It is one component in the larger ignition-preparation path.
- `sub_470CC` uses FFFF85C4 selector state, FFFF1E60, FFFF1990, ROM constants/lookup bytes and FFFF3628/FFFF1CA8/FFFF1E63. It is another mode/state-dependent correction stage.
- The local routine sequence beginning at `0x47276` calls `sub_471D4`, a bounded-correction routine, a state-dependent correction routine and `sub_470CC`, then rejoins the earlier control flow. The listing does **not** contain named function entries `sub_472DC` or `sub_46E42`; V13's wording that treated those as verified function names/call edges is not supported by this pinned LST. Existing ignition map/trim evidence remains separate and is not withdrawn by this label correction.
- Z08 and Z07 are mutually connected through the helper edge described in Z07. The ignition-preparation route continues onward to Z03 timer/event scheduling via the previously traced `sub_27720` consumer path.
- `INT_DMAC2_DEI2` at `0x439F4` is a separate DMA event source within the zone.

**Pathway:** mode/selector and ignition-related RAM state → bounded/state-dependent correction sequence → `sub_470CC` → Z03 event/timer preparation; Z08 also exchanges bounded interpolation/state helpers with Z07.

**Confidence:** HIGH for the local correction routine's operations and RAM inputs; MEDIUM-HIGH for its role in the ignition-preparation chain; retain the current MBT-relative trim and knock-window qualifications. The missing named labels must not be cited as independent entry points.

### Z09 — four-channel fuel duration calculation
**Span:** `[0x04A784,0x04B498)`

Z09 is compact and has a much clearer functional center than surrounding mixed zones.

- `sub_4A784` installs GBR FFFF1054, uses FFFF1000 channel-enable/state, FFFF8613 mode flags, per-channel values in the FFFF1054 data block and helper `sub_223FE`. It constructs a bounded channel-specific value.
- `sub_4A912` is a companion calculation that also reads FFFF1000, FFFF1054 and FFFF1C6C and uses ROM constants/lookup entries. The routine family operates over the channel selector passed in the argument.
- There are internal calls back into earlier Z08 arithmetic/state helpers and a boundary call to Z10 `sub_4B498` at PC `0x4AD32`.
- The endpoint-side duration conversion is in Z03 `sub_28794`, which writes the four ATUII Timer8 compare channels. Do not equate the calculations' intermediate units with electrical injector pulse width without the timer clock/timebase crosswalk.

**Pathway:** Z11 per-channel state/delta and Z09 channel/mode state → `sub_4A784/sub_4A912` plus shared helpers → Z03 `sub_28794` → ATUII DCNT8A–D.

**Confidence:** HIGH for the four-channel command path; engineering timebase and cylinder/pin mapping remain open.

### Z10 — mixed correction and engine-state transform population
**Span:** `[0x04B498,0x052B6E)`

Z10 should remain a mixed category. It has active arithmetic/lookup paths but no single supported subsystem identity.

- `sub_4B498` consumes channel argument data, FFFF1054 and FFFF1000 state, plus ROM values including `0x85EB`; it performs signed difference, multiplication, interpolation/helper arithmetic and bounded staging into a channel-indexed state field.
- `sub_4B5B0` is larger and more stateful. It uses FFFF84B4, FFFF1054, FFFF8494, FFFF859C, FFFF84D4, FFFF2150 and FFFF99E4 neighborhoods and applies multiple state/threshold conditions.
- A Z10 tail calls the first Z11 routine `sub_52B6E` at PC `0x523AE`, giving an explicit handoff at the next zone boundary.

**Pathway:** Z09 channel result/state → Z10 per-channel transform and bounded staging → Z11 fuel shaping/state; independent engine-state predicates also use shared FFFF1054/FFFF84B4/FFFF2150 neighborhoods.

**Confidence:** LOW for a zone-wide physical label; HIGH only for individual subroutine mechanics where traced.

### Z11 — fuel delta producer, pulse shaping and mixed channel logic
**Span:** `[0x052B6E,0x05D2AC)`

This zone contains the key per-channel fuel delta producer and a broad amount of adjacent channel/timer work.

- `sub_5425C` is the closed producer for FFFF119C+2×channel. It uses FFFF1054, FFFF1D7C, FFFF1F9A, FFFF8613, FFFF1000, FFFF8494 and FFFF1C78, then calculates/stores channel-dependent correction state. This supersedes the old open-edge note for FFFF119C.
- `sub_543CC` is a very large state/qualifier/channel routine using FFFF34B3, FFFF1D83, FFFF849A, FFFF1C78 and FFFF84B4. Its size and state breadth are why the entire zone should not be described as one linear injector algorithm.
- Z11 has serial helper calls into Z12's SCI2 setup/cleanup functions `sub_5D79E` and `sub_5D828`. This is a real Z11→Z12 edge, but it does not make all of the Z11 calculation path part of the SCI2 protocol.
- Z09 consumes channel state from this broader fuel-processing chain and Z03 remains the timer compare endpoint.

**Pathway:** per-channel correction logic → FFFF119C+2×channel → Z09 duration calculation → Z03 timer compare; separate Z11 branches call Z12 serial setup/cleanup.

**Confidence:** HIGH for FFFF119C producer and register/call edges; MEDIUM for the overall fuel shaping grouping; units and per-cylinder physical assignment remain qualified.

### Z12 — SCI2 transaction helpers and separate ATU service
**Span:** `[0x05D2AC,0x05FA70)`

Z12 is a useful example of two different services sharing an executable envelope.

- `sub_5CD8C` performs the guarded SCI2 lookup transaction. It calls `sub_5D79E` setup and the SCI status/control routine, then executes the data/status sequence and cleanup.
- `sub_5D2AC` is the direct-index path. It doubles the selected lookup byte, performs two passes using values 2×byte and 2×byte+1, exchanges each over SCI2 and combines the response bytes into a UWORD written through the caller-supplied pointer.
- Z17 `sub_9908A` supplies one direct-index caller through R22 tables `0x154E0` and `0x15529`. The two phase windows and the separate stale-counter/overrun caveat remain exactly as documented in V5–V8.
- `INT_ATU31_IMI3B` at `0x5F766` is a separate ATU event path in the same zone.
- Z12 calls Z13 `sub_5FA70` at PC `0x5FA28`. This call crosses the zone boundary; it is not the SCI2 lookup routine.

**Pathway:** Z17 state/phase selector → R22 byte sequence → Z12 `sub_5D2AC` / `sub_5CD8C` → response word to caller; separately, Z12 caller at `0x5FA28` → Z13 stateful calculation.

**Confidence:** HIGH for internal SCI2 transactions and the cross-zone call; external peer/protocol/result meaning remains unknown.

### Z13 — stateful calculation with target-proven 8-point 1D lookup
**Span:** `[0x05FA70,0x0644B2)`

Z13 contains one named routine entry, `sub_5FA70`, and it should still be treated as a large stateful calculation body rather than one confidently named physical subsystem.

- The routine begins with GBR FFFF8E54 and a 0x98-byte local workspace. It is entered from Z12 at PC `0x5FA28`.
- It reads/writes shared state including FFFF2150, FFFF1054, FFFF34B3 and FFFF34C1. It repeatedly uses shared arithmetic/interpolation/predicate infrastructure; repeated helper use does not identify the underlying physical signal.
- At PC `0x6259C`, it stages a selected source word at FFFF2150+0x784. The source can be FFFF8E22 or an alternate GBR-relative word at +0xDA. The resulting value passes through indirect transforms and a `0x7F80` bound.
- At PCs `0x62692–0x626A2`, it calls `sub_22EFC` with curve base `0x0EEDE`, axis base `0x0E04A` and the bounded intermediate query shifted right by five before UBYTE lookup conversion.
- Axis bytes at `0x0E04A`: `00 04 08 0C 10 14 1C 28`. Curve bytes at `0x0EEDE`: `06 10 1B 26 30 3C 50 50`. This is an eight-point UBYTE 1D curve. The returned value is staged at FFFF2150+0x798 and reused by the remaining routine.
- The VVT/VTC interpretation remains unproven. The lookup geometry/query/result path is target evidence; sensor identity, engineering units and actuator consequence are still open.

**Pathway:** FFFF8E22 or GBR+0xDA → FFFF2150+0x784 → indirect transforms / bound → query `0x0EEDE` against `0x0E04A` → FFFF2150+0x798 → rest of `sub_5FA70`.

**Confidence:** HIGH for lookup structure and dataflow; MEDIUM for conditional source selection/intermediate transforms; LOW for physical semantics and VVT/VTC attribution.

### Z14 — broad engine-state and signal-processing consumers
**Span:** `[0x0644B2,0x070000)`

Z14 is large and heterogeneous, containing many consumers and record-update helpers.

- The first routines `sub_644B2`, `sub_644FE` and `sub_64522` operate on caller-supplied record structures and manipulate selected byte/word fields. Z13 calls into this helper boundary through the surrounding stateful path, but the record is not thereby identified as a cam-control object.
- The zone includes the pedal progression/normalized APS consumer path. FFFF992E is copied into the FFFF9860 snapshot as FFFF9878; the target pedal-progression curves at `0x10206` and `0x10CC2`, axis `0x109B4` and Q15 blend map `0x0C3D6` stage internal pedal demand toward FFFF1000.
- Z14 contains the larger pedal/torque/flow/QH0/TVO conversion population. Those are multiple stages, not a single map consumer or one physical throttle motor interface.
- At PC `0x6FF5C`, Z14 calls Z15 `sub_7004E`. The caller then compares the returned/calculated state against FFFF2150, FFFF34C1 and FFFF3628 values, showing that Z14 also participates in diagnostic/qualification state work.

**Pathway:** FFFF992E → snapshot FFFF9878 → pedal curves/blend → FFFF1000 → Z14 pedal/torque/flow/TVO work → Z06 airflow/throttle feedback; separately, Z14 state path → Z15 `sub_7004E`.

**Confidence:** HIGH for the identified APS and cross-zone call links; LOW for a single zone-wide semantics.

### Z15 — DTC slot writer and monitor qualification
**Span:** `[0x070000,0x080000)`

Z15 is the strongest DTC/status district, but monitor roots remain distributed.

- `sub_71F74` is a central status writer. It uses GBR FFFFA074, computes a 3-byte slot address from the supplied slot number, reads the 12-byte ROM record at `0x12E38` and uses the pointer-index table at `0x13780` to inspect option/descriptor targets. It does not replace the static 84-byte group/subcode mask at `0x12844`.
- It is called by monitor roots throughout Z15–Z17, including the Z17 mask/snapshot route and the Z16 example condition monitor. The same writer is not proof that all monitors use the same enable gate or have the same physical trigger.
- Near the end of Z15, `sub_7FFCC` calls Z16 routines `sub_8007C`, `sub_80216`, `sub_8029A` and conditionally `sub_8001E`, `sub_800E2`, `sub_8023A`, `sub_80448`, `sub_804DA`. This is a concrete sequential task/monitor fanout across the Z15/Z16 boundary.
- A Z15 branch at `0x70856` also calls Z17 `sub_ABD58`, tying selected monitor state to static-mask/snapshot DTC qualification.

**Pathway:** distributed monitor roots → `sub_71F74(slot)` → FFFFA074+3×slot status; ROM DTC record/pointer/option graph consulted separately; Z05 reads/assembles responses and Z22 formats reports. Z15 task fanout → Z16 monitor/event routines.

**Confidence:** HIGH for slot-writer and DTC structure mechanics; MEDIUM-HIGH for the broad monitor district; exact semantics of every descriptor bit and every gate remain monitor-specific.

### Z16 — event history, status gates and RAM-extrema sampler
**Span:** `[0x080000,0x090000)`

Z16 contains misfire/roughness-related event history and broader monitor/status support. It should not be reduced to only a misfire module.

- Z15 `sub_7FFCC` enters several Z16 routines in a fixed code order, with some calls conditioned on an incremented state byte at FFFF2150+0x59F. This is a scheduler/task connection rather than an arbitrary nearby function family.
- The `sub_8B8A4` path uses static mask `0x12844`, runtime state FFFF99F0/FFFF860B/FFFF3614, and a difference between FFFF2150+0x30E and +0xB2E. It scales/stages a result at FFFF2150+0x2C8 and can call `sub_71F74` with slot `0x58`. This is a concrete threshold/status monitor, but the physical identity of its operands is not established by this pass.
- `sub_8B87E` is a generic status predicate: given a slot, it indexes FFFFA074+3×slot and checks byte+2 bit 0x08. That helper is not a complete misfire detector.
- The existing Z16 routine at `0x815B0` reads the cross-region RAM-extrema pointer lists documented in V9: three/four distinct pointer cohorts feed minimum/maximum accumulators in FFFFA69A–FFFFA6F9. Physical signal names and accumulator reset cadence remain unresolved.
- The prior per-cylinder interval/cylinder attribution work remains relevant, but the Mode $06 A2–A5 producer/EWMA bridge and cycle lifecycle are still separate open edges.

**Pathway:** Z15 task fanout → Z16 event/monitor routines → status writer / history RAM; separately, R20/R21 pointer lists → Z16 extrema sampler → RAM min/max accumulators.

**Confidence:** HIGH for status-slot predicates and extrema pointer mechanics; MEDIUM for event-history grouping; physical sensor identity and Mode $06 producer linkage remain open.

### Z17 — monitor/state population with distinct SCI2 and DTC pathways
**Span:** `[0x090000,0x0AE670)`

Z17 is the largest and least homogeneous zone, with 364 named subroutine entries and five interrupt/service entry paths. It needs internal pathway clusters rather than a single subsystem name.

1. **SCI2 caller:** `sub_9908A` reads state under FFFF34C1, uses counter/phase state including FFFF3851 and FFFF9F15–FFFF9F17, selects R22 bytes at `0x154E0` or `0x15529`, and calls Z12 `sub_5D2AC`. The normal phase windows and direct-reader stale-state overrun risk are documented in V5–V8.
2. **Static-mask/snapshot DTC qualification:** Z15's caller at `0x70856` invokes `sub_ABD58`. This routine sets GBR to FFFF9860 (snapshot bank) and reads the static group/subcode mask at ROM `0x12844`. It tests multiple mask/snapshot fields and calls Z15 `sub_71F74` with explicit slot identifiers, including the `0x10–0x1E` family and additional higher slots. This mask is a gate for this pathway, not a universal runtime DTC-disable switch.
3. **Ordered task/state fanout:** Z17 caller PC `0x9D598` dispatches `sub_A6B30`. It uses GBR FFFF34B0, checks mask byte `0x12844+0x39` bit 7, FFFF3628 and fields under FFFF9BC4/FFFF9B40, then executes a long ordered sequence of internal tasks, with branch-dependent optional calls. This is orchestration, not one sensor handler.
4. **Threshold monitor example:** `sub_A4664` uses FFFF2150+0x338 against ROM `0x9352`, compares FFFF9860+0x90 against FFFF866B/FFFF866A, checks FFFF84B4/FFFF84D4 and can call Z15 `sub_71F74` with slot `0x28`; it also updates FFFFA378 state.
5. **Multi-predicate evaluator:** `sub_A58AE` begins with signed differences using FFFF84B4 and FFFFA324+0x24, checks FFFF35CB+0x1F, FFFF35A4 and FFFF3628, then chains multiple shared boolean/numeric helpers with early exits. Until each predicate is mapped to its producer, no single sensor or DTC name is justified.

The zone also contains TRAPA32, SCI0 RXI0 and SCI2 TXI2/TEI2/RXI2 interrupts. These establish an active interrupt/serial service population but do not identify the remote peer or protocol.

**Pathway:** Z17 state/phase logic → R22 lookup bytes → Z12 SCI2 helper; independently, Z15 monitor caller → Z17 `sub_ABD58` + mask/snapshot predicates → Z15 `sub_71F74`; Z17 internal state gates → `sub_A6B30` ordered task fanout and individual monitor routines.

**Confidence:** HIGH for cross-zone calls and named RAM/ROM dependencies; MEDIUM for broad task/monitor roles; LOW for a zone-wide subsystem label, individual physical signal names and cadence.

### Z18 — periodic callback and Channel-7 output-state path
**Span:** `[0x0AE670,0x0AFB1A)`

- The callback target at `0xAE670` is `loc_AE670`, entered by a Z01 callback-table entry. It calls `sub_AE6D6`, `sub_AF290`, `sub_AE82E` and `sub_AE8CE`, then conditionally executes more helpers based on FFFF34C1/FFFF1D99 state.
- `sub_AE6D6` uses FFFF1D83, FFFF859C, FFFF84B4 and ROM threshold `0x8FCB`. `sub_AE8CE` installs GBR `0xF49E` and accesses calibration/state in the `0xADF2/0xAF72` neighborhood. That is a concrete calibration-linked subpath, but its physical actuator identity remains under investigation.
- The periodic routine's output path writes ATUII BFR7B at FFFFF592. This is a register endpoint; it is not yet proof of an IVT/VVT cam actuator or physical PFC pin.
- Z19 overrun handling calls helper routines in this zone, so Z18 is also reused outside the periodic callback route.

**Pathway:** Z01 122-entry callback list → Z18 `loc_AE670` → state/map helpers → ATUII BFR7B; Z19 overrun maintenance → Z18 helper routines.

**Confidence:** MEDIUM for callback/output register path; LOW for physical actuator assignment.

### Z19 — CAN controller overrun and mailbox maintenance
**Span:** `[0x0AFB1A,0x0AFE5A)`

- `INT_HCAN1_OVR1` reads HCAN1_IRR_W at FFFFD808 and checks the overrun bit. The same handler also reads HCAN0_IRR_W at FFFFD008, so it is important not to describe the whole short routine as exclusively an HCAN1-only branch.
- It acknowledges the relevant interrupt request bits and returns from interrupt. Adjacent `sub_AFB84` checks HCAN1_RXPR1_W at FFFFD840.
- The handler calls Z18 helpers `sub_AF5E2` and `sub_AF5B4` along additional paths. That makes the overrun/maintenance logic cross the Z18/Z19 boundary.

**Pathway:** HCAN1/HCAN0 interrupt request status → Z19 overrun/ack logic → Z18 mailbox/state maintenance helpers; receive-priority inspection uses HCAN1 RXPR1.

**Confidence:** HIGH for controller-register mechanics; low for network peer or the initiating message that caused an overrun.

### Z20 — service-record dispatcher, HCAN1 transmit request and selector writes
**Span:** `[0x0AFE5A,0x0B437E)`

- `sub_AFE5A` installs GBR FFFF9A66 and walks 30 service records. It evaluates record state and calls helper logic before making transmit-priority/request writes to HCAN1 TXPR1/TXPR0 at FFFFD820/FFFFD822.
- The routine calls Z19 `sub_AFD76`, Z18 helpers `sub_AF5E2`/`sub_AF5BA`, and Z21 `sub_B4E30`. The service-record loop therefore intersects both controller and buffer/receive-state maintenance.
- `sub_B0A5C` is a separate selector/payload decoder. It reads FFFF2F5C (selector) and FFFF2F5D (payload), then writes selected bytes into FFFF9916 offsets +9 through +0x10. Selector identity is proven at the software level; external diagnostic peer/protocol semantics are not.
- Do not infer that all service-record writes are CAN payloads or that each selector identifies a specific sensor.

**Pathway:** FFFF9A66 service records → HCAN1 TX priority/request registers; separately, FFFF2F5C/F -> selector/payload decoder → FFFF9916 source fields → Z01 task/snapshot routes. Z20 also calls into Z18/Z19/Z21.

**Confidence:** HIGH for register writes, selector/payload stores and call edges; external peer/message semantics remain unknown.

### Z21 — HCAN1 receive interrupt, parser and staged payload buffer
**Span:** `[0x0B437E,0x0B5818)`

- `INT_HCAN1_RM1` at `0xB56F0` reads HCAN1_IRR_W at FFFFD808 and HCAN1_RXPR1_W at FFFFD840. It services selected mailboxes 30, 29 and 27, copies 8-byte frames through `sub_B57D8`, then routes frames to `sub_B437E` or `sub_B5392`.
- `sub_B437E` sets GBR FFFF3B88, requires the staged length byte at offset +8 to equal 8, classifies the header/type nibble and routes specific branches through Z20 helpers `sub_B4226`, `sub_B41DC`, `sub_B41FE` and others.
- `sub_B5392` sets GBR FFFF3DA8, checks state at FFFF3DAC and the 8-byte length/header constraints, then uses the longword field at ROM `0x163A8` (the +4 pointer from `0x163A4`) as the RAM destination. It copies seven message bytes into that destination, currently resolved as FFFF3DBC, and updates FFFF3DB2/FFFF3DAC status.
- The ROM pointer and byte staging are target proof; the CAN message ID, ECU peer and application meaning are not assigned.

**Pathway:** HCAN1 mailbox interrupt → 8-byte frame copy → Z21 header/type parser → selected Z20 state/ack helpers or seven-byte payload stage at FFFF3DBC.

**Confidence:** HIGH for interrupt, parser and buffer mechanics; LOW for peer and application message semantics.

### Z22 — diagnostic/reporting builders, Mode 01 and Mode $06 result handling
**Span:** `[0x0B5818,0x0C2CC8)`

- `sub_B89FE` is in the Mode 01 PID response-builder population and works with selected PID/support/data inputs. It is a report formatter/dispatcher, not the acquisition producer for the reported signal.
- `sub_BADE4` installs GBR at `0x16748`, indexes a descriptor row by an 8-bit selector, reads the descriptor type at row +0x1C and associated pointer/field at +0x20. The descriptor family is 43 rows at `0x16750–0x16CB0`.
- `sub_BACF2` builds/scales result fields using FFFFA058 and data in FFFFB374/FFFFB2E0 and writes a result record. It is one of the result-construction paths; not proof that it produces every Mode $06 monitor value.
- A Z22 route calls Z21 `sub_B512A` from the code around PC `0xB5CFC`, an explicit cross-zone service/output edge.

**Pathway:** upstream Z15–Z17 monitor producers → stored/runtime results and Mode $06 descriptors → Z22 result/report construction; Mode 01 PID inputs → `sub_B89FE` PID builder; selected Z22 response/output path → Z21 `sub_B512A`.

**Confidence:** HIGH for descriptor parsing and formatter mechanics; individual Mode $06 producer bridge, test-unit interpretation and cycle lifecycle remain open.

## 3. Cross-zone route register

| Route | Verified bridge | What it tells us | What it does not tell us |
|---|---|---|---|
| Z02 → Z01 | `INT_TRAPA62` at 0x25004 calls `sub_20DCE` at 0x20DCE | Interrupt entry and callback implementation are in different zones | That the 122-entry table lives in Z02 |
| Z01 internal | `sub_209A6` and `sub_20DCE` use separate 62/122 callback lists | Two interrupt/task layers feed separate work groups | Same-cycle ordering across the lists |
| Z03 → Z02/Z04 | `sub_25B5C` calls; `sub_2A024` call | Timer work depends on shared state/acquisition support | One common sensor path |
| Z04 → Z05 | Calls to `sub_31DAA`, `sub_324AC`, `sub_32678`, `sub_327FE` | Request parser routes to response builders | Service IDs map directly to DTC semantics |
| Z05 → Z06 | Tail block 0x369D0–0x36A04 | Curve query and result staging feed conditioning/feedback | That Z06 initiated the 0x0FEE0 query |
| Z06 → Z07 | Call to `sub_3B2B0` at 0x3A844 | Structured signal/state conversion crosses boundary | Single actuator ownership |
| Z07 ↔ Z08 | Z07 calls `sub_40074/400E0`; Z08 calls Z07 `sub_3F478` | Shared bounded transform/state helper path | The two zones are one subsystem |
| Z09 → Z08/Z10 | Earlier helper calls and call to `sub_4B498` | Fuel duration assembly uses shared math and adjacent transform stage | Engineering units |
| Z10 → Z11 | Call to `sub_52B6E` at 0x523AE | A definite handoff across the fuel-state boundary | One linear fuel algorithm |
| Z11 → Z12 | Calls to `sub_5D79E/5D828` | Serial setup/cleanup is invoked from selected Z11 branches | All Z11 logic is serial |
| Z12 → Z13 | Call to `sub_5FA70` at 0x5FA28 | Z13 is called from a preceding mixed service/timer zone | VVT/VTC semantics |
| Z14 → Z15 | Call to `sub_7004E` at 0x6FF5C | State/control path touches monitor/qualification code | Z14 is a DTC subsystem |
| Z15 → Z16/Z17 | Task fanout at 0x7FFCC; call to `sub_ABD58` | Monitor/control code reuses adjacent event and remote mask paths | Every call runs on every cycle |
| Z17 → R22/Z12 | `sub_9908A` selects R22 bytes and calls `sub_5D2AC` | Caller, sequence data and serial helper are in three different places | External peer/protocol meaning |
| Z17 → Z15 | `sub_ABD58` calls `sub_71F74` | Mask/snapshot qualifications update shared DTC slot state | Universal DTC disable bit |
| Z18 → output | `loc_AE670` callback path writes FFFFF592 | Software state reaches an ATUII register | Exact actuator/pin assignment |
| Z19 → Z18 | Overrun handler calls `sub_AF5E2/AF5B4` | Maintenance helpers cross the boundary | Message source |
| Z20 → Z18/Z19/Z21 | Service-record loop calls maintenance/parser helpers and writes TXPR | CAN controller service is a cross-zone activity | CAN IDs, peer or payload semantics |
| Z21 → Z20 | Receive parser calls Z20 state/ack handlers | Receive processing can update shared service state | What remote ECU sent it |
| Z22 → Z21 | Call to `sub_B512A` around 0xB5CFC | Reporting/output code uses a lower-zone sender/helper | Whether it is an external CAN payload or only a transport primitive |

## 4. Corrections to V13

1. **122-entry callback implementation:** moved conceptually from Z02 to Z01. Z02 contains `INT_TRAPA62`, which calls Z01 `sub_20DCE`; copy and 122-entry dispatch are implemented in Z01.
2. **0x0FEE0 transfer-curve caller:** corrected from Z06 `sub_36A26` to the Z05 tail block `0x369D0–0x36A04`. Z06 performs subsequent staging/conditioning/feedback.
3. **Ignition routine labels:** the pinned LST contains `sub_471D4`, `sub_470CC` and descriptive routine labels at the correction sequence, but no `sub_472DC` or `sub_46E42` named entry. V13's exact named-entry wording is withdrawn. The existing ignition map/trim evidence is not withdrawn; only unsupported function-name/call-edge claims are corrected.
4. **Z16 label breadth:** `sub_8B87E` is a DTC status-slot bit predicate; it is not itself a misfire detector. Z16 remains a mixed event-history/monitor-processing zone.
5. **Z18 entry name:** callback address `0xAE670` is labelled `loc_AE670` in the LST; use that label, not an invented `sub_AE670` symbol.

## 5. High-value next hops

1. **Z13:** trace both producers of FFFF8E22 / GBR+0xDA and resolve the indirect transformation chain between FFFF2150+0x784 and the curve query. Test any VVT/VTC hypothesis only against producer and downstream consumer evidence.
2. **Z17:** split `sub_A6B30` into subclusters by each task's input/output RAM and caller gates; separately resolve the `sub_ABD58` mask-byte → slot → polarity relationships.
3. **Z05/Z06:** trace FFFF182C+0x20 upstream and the staged FFFF84A4+2 result downstream before assigning a more physical meaning to the `0x0FEE0` query.
4. **Z08:** reconcile the named/descriptive routine entries in the ignition correction sequence with the existing map-selection trace; do not rely on the stale `sub_472DC/sub_46E42` labels.
5. **Z15/Z16/Z22:** continue the per-monitor source → status slot → Mode $06 result path, keeping the formatter separate from result producers and the static SupMask separate from other gates.
6. **Z20/Z21:** trace service-record selector ingress and CAN receive IDs/payload branches without presuming BCM/NATS or assigning an external peer.
7. Continue only on these bounded edges; no whole-ROM scanner or zone-boundary reshuffle is indicated.

## 6. Preservation

This V14 package is RECORD_ONLY. It refines functional descriptions and corrects attribution errors without changing the current 22 zone boundaries or the physical R01–R31 partition. No ROM bytes, LST, A2L, XML/XDF, calibration cells/scalings, scanner/tool source, CI scripts or work-order lifecycle were changed.
