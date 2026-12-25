# EL19A / 350Z intake-cam schedule pattern comparison — 2026-12-25

**Status:** PROVISIONAL TARGET CORRELATION — no VVT table identity or physical unit confirmed.  
**Target:** VERSA f501.bin, FID 8CMCKRN5, SH7058/SH705822N.  
**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
**Pinned annotated LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.  
**Reference image:** 8u07a.jpg, repository blob 17ab7df7e4bff4489f6b21fd515fe2090137f99a.

## 1. Result

The strongest newly identified **2D intake-cam schedule pattern candidate** is an EL19A pair:

- 0x0AF72: varying 8×8 UBYTE surface; candidate active member.
- 0x0ADF2: 8×8 UBYTE surface with all 64 cells equal to 0x80; neutral member of the same paired lookup/interpolation path.

This is a materially better schedule-shaped candidate than the previously retained scalar 0x0EEDE lead. It remains **unconfirmed**: the two query domains have not been physically identified, there is no target-side degree conversion, and the paired output has not been connected to a proven cam-solenoid or timer-output endpoint.

The earlier fuel/charge interpretation of 0x0AF72 was too strong. The target evidence establishes its lookup and shared downstream correction path, not a fuel identity. Keep the physical function unassigned while testing the VVT hypothesis.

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

Multiplying the shared Y values by 50 gives 1200–5200 RPM, which is plausible beside the screenshot's RPM range. This remains **provisional**: a plausible breakpoint range does not prove the query is RPM. The X vectors and their query domain are also unresolved.

## 4. Exact target lookup path

The pinned listing establishes:

1. sub_AE8CE installs GBR=0xF49E.
2. At call PC 0xAE910, sub_22C00 reads table 0x0ADF2, Y axis 0x0F4AE, X axis 0x0F4CA.
3. At call PC 0xAE928, the same helper reads table 0x0AF72, the same Y axis 0x0F4AE, and X axis 0x0F50A.
4. Both calls use the same two query coordinates:
   - Y query: U8[FFFF859C+8] = U8[FFFF85A4].
   - X query: U16[FFFF8494] >> 8; an existing caller branch can supply 0xFF.
5. Results are staged separately:
   - 0x0ADF2 → U8[FFFF1708] (FFFF1054+0x6B4).
   - 0x0AF72 → U8[FFFF1707] (FFFF1054+0x6B3).

Neither coordinate is physically identified:

- FFFF85A4 is copied from FFFF85CC; the producer and physical meaning of FFFF85CC remain unresolved. Do not label it RPM from the shape of the axis.
- The physical domain and producer of the high byte of FFFF8494 remain unresolved. Do not label it load from the screenshot resemblance.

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
| RPM-like domain | Displayed 1200–6000 RPM | Shared Y values 24–104; ×50 would be 1200–5200 | Plausible, not proved |
| Load-like domain | BFS-load display | X query is high byte of FFFF8494; raw breakpoints 25–128 | Plausible, units unresolved |
| Z pattern | Visible 0–27.5° | AF72 is 0x80-centred, 0–60 counts; ADF2 is all 0x80 | Similar broad range under hypothetical conversion |
| Temperature handling | One displayed map | Target pair is temperature-indexed and interpolated | Compatible with a temperature-dependent schedule family |
| Output proof | 350Z XML/editor labels degrees | EL19A reaches FFFF1CA5 / FFFF1012 and further internal state | Cam function and physical endpoint unresolved |

**Disposition:** 0x0AF72 is the strongest 2D EL19A intake-cam schedule *pattern candidate* so far. 0x0ADF2 is its all-neutral companion. This candidate pair outranks 0x0EEDE as a schedule-shaped match, but it does not supersede or merge with the separate 0x0EEDE scalar VTC-context lead.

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
