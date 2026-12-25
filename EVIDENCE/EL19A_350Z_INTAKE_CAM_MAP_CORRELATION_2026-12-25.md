# EL19A / 350Z screenshot candidate review and Channel 7 output trace — 2026-12-25

**Status:** 0x0ADF2/0x0AF72 VVT-pattern hypothesis DOWNGRADED; Channel 7 BFR7B state-dependent output path traced, actuator identity unresolved.  
**Target:** VERSA f501.bin, FID 8CMCKRN5, SH7058/SH705822N.  
**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
**Pinned annotated LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.  
**Reference image:** 8u07a.jpg, repository blob 17ab7df7e4bff4489f6b21fd515fe2090137f99a.

## 1. Result — corrected disposition

The 0x0ADF2 / 0x0AF72 pair is a verified pair of 8×8 lookups, but **the 350Z screenshot resemblance does not survive query-domain reconciliation as an RPM × load intake-cam map identification**.

- 0x0AF72 is the varying member (raw UBYTE 128–188).
- 0x0ADF2 is its all-0x80 companion.
- Both share a Y query from U8[FFFF85A4], use the high byte of U16[FFFF8494] as their X query, and pass through temperature-indexed endpoint selection/interpolation.
- The known producer of FFFF85A4 makes it an RPM/400 bucket on that source path. With stored Y breakpoints 24–104, that path would place the lookup at 9,600–41,600 RPM, incompatible with the screenshot's conventional engine-speed grid.
- The X query is a periodic copy of an A552-derived internal state (FFFF8496 → FFFF8494), not a proven engine-load coordinate.
- No target-side Z conversion or cam-control consumer is established.

Therefore retain these as **raw paired state-dependent correction lookups**, not as a VVT map and not as a fuel map. The hypothetical (raw−128)×0.5 display remains an unsupported resemblance only. The separate 0x0EEDE scalar lookup remains the only live VTC-context lead on the current shortlist, and it is also unconfirmed.

## 2. Reference image

The supplied RomRaider screenshot displays a table titled **Intake Cam Timing**, approximately 11×11, with RPM and BFS-load axes and visible values from approximately 0 to 27.5 degrees. The map has low/zero regions and broad stepped/plateau regions.

This is pattern evidence only. The 350Z VQ35 implementation is not the same calibration architecture as the single-intake-cam MR18DE target. Its degrees, axes, table count and strategy cannot be transferred directly.

## 3. EL19A payloads and stored axes

### 3.1 0x0AF72 — varying member

Exact 8×8 raw UBYTE payload, row-major:

| Row | Raw cells |
|---:|---|
| 1 | 128, 148, 168, 168, 148, 138, 138, 158 |
| 2 | 128, 148, 168, 168, 148, 138, 138, 158 |
| 3 | 128, 168, 178, 188, 178, 158, 158, 158 |
| 4 | 128, 168, 178, 188, 178, 168, 168, 168 |
| 5 | 128, 128, 168, 168, 168, 168, 168, 168 |
| 6 | 128, 128, 158, 158, 158, 158, 158, 158 |
| 7 | 128, 128, 158, 158, 158, 158, 158, 158 |
| 8 | 128, 128, 128, 128, 128, 128, 128, 128 |

Distinct levels are 128, 138, 148, 158, 168, 178, 188. The raw table is centred on 0x80, with a maximum positive offset of 60 counts.

A hypothetical transform (raw − 128) × 0.5 would yield 0–30 in steps of 5, broadly overlapping the screenshot's displayed range. **No target caller applies this ×0.5 transform.** It is a pattern-comparison hypothesis only, not an authorized RomRaider scaling or degree interpretation.

### 3.2 0x0ADF2 — all-neutral companion

Exact 8×8 raw UBYTE payload: all 64 cells are 128 (0x80). Although flat in the stock image, this object is called immediately before 0x0AF72 and both results enter the same paired consumer. It should therefore be described as the neutral companion of this lookup pair, not dismissed as an unrelated blob. Its VVT role is still unconfirmed.

### 3.3 Stored axis vectors

| Axis role | ROM address | Stored UBYTE breakpoints |
|---|---:|---|
| Shared Y axis | 0x0F4AE | 24, 40, 56, 64, 72, 80, 88, 104 |
| 0x0ADF2 X axis | 0x0F4CA | 25, 31, 38, 45, 60, 76, 96, 120 |
| 0x0AF72 X axis | 0x0F50A | 25, 31, 38, 60, 76, 96, 121, 128 |

The direct producer trace changes the interpretation of the Y query. U16[FFFF8596] is shifted right three to form the RPM-derived word used by the OBD PID 0C path; the same shifted word is further shifted right five and saturated to create FFFF85CC, which is copied to FFFF85A4. On that known producer path, FFFF85A4 = min(floor(RPM/400), 255). The Y vector 24–104 would therefore correspond to approximately 9,600–41,600 RPM on that path—not a plausible 350Z intake-cam RPM axis. The alternate ×50 presentation is not established for this query. The X query U16[FFFF8494] is a periodic shadow of FFFF8496, an A552-derived internal working state; its physical unit is unresolved and it must not be called load.

## 4. Exact target lookup path

The pinned listing establishes:

1. sub_AE8CE installs GBR=0xF49E.
2. At call PC 0xAE910, sub_22C00 reads table 0x0ADF2, Y axis 0x0F4AE, X axis 0x0F4CA.
3. At call PC 0xAE928, the same helper reads table 0x0AF72, the same Y axis 0x0F4AE, and X axis 0x0F50A.
4. Both calls use the same two query coordinates:
   - Y query: U8[FFFF859C+8] = U8[FFFF85A4]. On the known producer path, FFFF85A4 is RPM/400; the stored Y breakpoints 24–104 therefore do not represent a conventional engine-speed grid.
   - X query: U16[FFFF8494] >> 8; an existing caller branch can supply 0xFF. FFFF8494 is a periodic shadow of FFFF8496, an A552-derived internal state, not target-proven load.
5. Results are staged separately:
   - 0x0ADF2 → U8[FFFF1708] (FFFF1054+0x6B4).
   - 0x0AF72 → U8[FFFF1707] (FFFF1054+0x6B3).

Neither coordinate is physically identified:

- FFFF85A4 is copied from FFFF85CC. The known producer chain derives FFFF85CC from timer-derived RPM state; on that path FFFF85A4 is RPM/400, not RPM/50.
- FFFF8494 is a periodic shadow of FFFF8496, an A552-derived internal working quantity. Its physical domain remains unresolved; it is not target-proven engine load.

## 5. Temperature-indexed pair interpolation and consumers

sub_AE9EA reads both staged bytes and uses U8[FFFF84BA] with ROM breakpoints 0x8F09 and 0x8F0A to select an endpoint or linearly interpolate between FFFF1708 and FFFF1707. The resulting UBYTE is stored at FFFF1CA5.

Important qualifications:

- FFFF84BA is NTC-derived / temperature-like, but final physical sensor identity and conversion are not promoted.
- sub_AE942 runs after sub_AE8CE and can replace FFFF1CA5 from alternate byte/UWORD sources or use the 0x80 sentinel path. The map pair is one source path, not the exclusive producer.
- sub_AEC4A consumes FFFF1CA5, applies an offset based on FFFF1D12+0x64, recentres/clamps the result and stores a byte at FFFF1012.
- sub_AEE10 then uses FFFF1012 in additional lookup/correction arithmetic, including 0x0A452. This is a real downstream internal path, but does not identify a cam-angle or solenoid command.
- No target-side edge from this pair to the known TCNT7A path or a proven IVT solenoid output has been established.
- Do not treat the FFFF1012 destination alone as proof of fuel, lambda or cam function.

## 6. Correlation assessment

| Feature | 350Z screenshot | EL19A pair | Assessment |
|---|---|---|---|
| Map form | 2D RPM × BFS-load schedule | Two 8×8 lookups sharing Y query and using separate X vectors | Structurally compatible |
| RPM-like domain | Displayed 1200–6000 RPM | Known Y query is RPM/400; axis 24–104 implies 9,600–41,600 RPM | Contradicted on known producer path |
| Load-like domain | BFS-load display | X query is A552-derived FFFF8496/FFFF8494 state | Not proven load; units unresolved |
| Z pattern | Visible 0–27.5° | AF72 is 0x80-centred, 0–60 counts; ADF2 is all 0x80 | Similar broad range under hypothetical conversion |
| Temperature handling | One displayed map | Target pair is temperature-indexed and interpolated | Compatible with a temperature-dependent schedule family |
| Output proof | 350Z XML/editor labels degrees | EL19A reaches FFFF1CA5 / FFFF1012 and further internal state | Cam function and physical endpoint unresolved |

**Disposition:** downgrade 0x0ADF2 / 0x0AF72 to raw paired state-dependent correction lookups. The shared Y and X coordinates do not currently support an RPM × load VVT-map interpretation. The 350Z screenshot supplies only a superficial value-range/topology resemblance. The pair does not outrank 0x0EEDE as a VTC-context lead, and no physical VVT identity is established.

Do not transfer degrees, RPM scaling, load units or a 350Z symbol into target definitions. Do not tune these cells based on the screenshot.

## 7. Next bounded tests

1. Establish the producer and physical range of FFFF85A4 / FFFF85CC; independently resolve the high byte of FFFF8494.
2. Determine whether the shared Y query and X query correspond to RPM and load.
3. Follow FFFF1CA5 / FFFF1012 toward the first consequential IVT consumer, if any.
4. Test for an operand-level connection to FFFF1D0A / TCNT7A; do not join the paths by proximity.
5. Keep the 0x0EEDE query/consumer trace separate.

## 8. Repository and lifecycle boundary

- CONTROL/WO90375.md includes this pair as an additional bounded candidate under the existing VVT investigation.
- WO90375 remains **OPEN**. WO90358 remains **IN_PROGRESS**.
- No ROM, LST, A2L, donor asset, calibration value, XML, scanner or tool changed. No work order was created or closed.
- The current WO90375 constraints prohibit XML/calibration edits. V23 titles/scalings therefore remain unchanged pending target-side functional closure and an authorized successor definition update.
- RomRaider import was not run.

## 9. Source anchors

- VERSA f501.bin — target ROM blob 3c0b1a261a13801ecd703ba05f8f4e88d8bb4267.
- EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst — pinned listing SHA-256 above; especially 0xAE8CE–0xAE940, 0xAE942–0xAEA94, 0xAEC4A–0xAEC7A, and 0xAEE10–0xAF010.
- CONTROL/WO65037.md — paired map output, interpolation, alternate writer and consumer trace.
- CONTROL/WO64894.md / CONTROL/WO64899.md — FFFF859C+8 copy/source boundary; FFFF85CC producer unresolved.
- CONTROL/WO65058.md — relevant input/query and downstream arithmetic boundaries.
- EVIDENCE/EL19A_VVT_DN_AIR_QUANTITY_CLASSIFICATION_2026-12-25.md — prior VVT candidate classification; this report adds the 350Z-pattern candidate without claiming confirmation.


## 10. Independent Channel 7 BFR7B output path — not a proven VVT endpoint

A separate path in the same callback routine group writes the ATU-II Channel 7 B buffer register. This is a stronger hardware-output lead than a name/value-pattern match, but its physical function is still unknown.

### 10.1 State writer and slot selection

- The callback table at 0x2187C contains 122 entries and is invoked by sub_20DCE.
- Pointer entry 0x219C4 is sub_AE670, entry 83 (zero-based index 82).
- sub_AE670 calls sub_AF290 at 0xAE678; the return byte is moved to R14 at 0xAE67A and preserved through sub_AE82E.
- sub_AF290 uses U8[FFFF84BA] and ROM breakpoint 0x8457. If FFFF34E0.bit2 is clear it subtracts 3 from the query; if set it uses the query directly. It returns index 1 when the adjusted value is <= ROM[0x8457], else index 0.
- sub_AF17A at 0xAE6C4 writes an indexed slot based at FFFF1D12+0x62: index 0 is FFFF1D74 and index 1 is FFFF1D75. Several mode/status gates select zero, 0xFF, a raw correction byte, or a calculated/saturated byte. The computed branch reads U32[FFFF1054+0x68C+4×index] and U8[FFFF84D4+0x56]; the physical meaning of these operands is unassigned.

### 10.2 Snapshot ordering

- After the 122 callback calls complete (0x2120C–0x21218), sub_20DCE copies 0x6A bytes from FFFF1D12 to FFFF1CA8 using sub_2245C at 0x21234.
- Source FFFF1D12+0x62 (FFFF1D74) therefore maps to destination FFFF1CA8+0x62 (FFFF1D0A).
- sub_AF17A runs inside callback 83 before the end-of-sweep copy. sub_AF410 / sub_AF484 / sub_AF538 also run in sub_AE670 before the copy. Consequently, the BFR7B update reads the previous completed sweep's FFFF1D0A snapshot, not the FFFF1D74 byte just written earlier in that same callback pass. No wall-clock period is assigned to this callback/snapshot cycle.

### 10.3 Exact hardware-register write

- sub_AF410 reaches sub_AF484 at 0xAF47C and then loc_AF538.
- sub_AF538 first tests FFFF3620.bit3:
  - If clear, U8[FFFF85D0] selects BFR7B value 0x0339 (positive) or zero.
  - If set, FFFF85F4.bit6 selects the formula input: set selects ROM byte 0x8F2C; clear selects U8[FFFF1D0A].
- The formula path multiplies the selected byte by ROM[0x8FD7] = 33 and by 0x27 = 39, then divides by 0x50 = 80 via sub_21AC0.
- At 0xAF592, the return delay-slot instruction writes the UWORD result to @(0x12,R2), with R2=FFFFF580. The effective address is **FFFFF592**, exactly the LST symbol **ATUII_BFR7B_W**. It is not FFFFF580 / TCNT7A.

### 10.4 Hardware boundary and VVT status

The Renesas SH7058 Hardware Manual identifies TIO7A–TIO7D as Channel 7 PWM output pins (Table 1.2, printed page 14; pins 151–154). This establishes a possible PWM output capability for Channel 7. It does **not** establish that this ROM enables TIO7B, configures the PFC mux, connects the package pin to an IVT solenoid driver, or uses this path for cam control.

No operand-level dataflow has been found from the paired map outputs FFFF1707/FFFF1708 → FFFF1CA5 → FFFF1012 into the BFR7B calculation or its U32[FFFF16E0/FFFF16E4] input pair. The paired maps and BFR7B path must remain independent until such an edge is demonstrated.

Reference: [Renesas SH7058 Hardware Manual, Table 1.2 / page 14](https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual#page=56).

**Disposition:** confirmed internal state → snapshot → Channel 7 BFR7B update path; PWM-output capability is documented; IVT/VVT assignment and physical pin routing remain unproven.
