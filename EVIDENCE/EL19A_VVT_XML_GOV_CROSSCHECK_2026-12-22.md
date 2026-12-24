# VVT XML and GOV/GOV3 Candidate Cross-Check — 2026-12-22

**Status:** additive repository review; no target XML/ROM definitions changed.
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N.
**Branch:** `review/v23-rpm-axis-corrections-20261222`.

## 1. Other XML definitions with VVT entries

Repository XML definitions include:

- `EVIDENCE/CF48D.xml`
  - `VVT MBT Compensation Quantity Table` at `0xC2D4`.
  - `VVT NK Threshold TP Table` at `0xC31C`, X axis at `0xC30C`.
  - `VVT Drive Abnormality Diagnosis Judgement Delay Map` at `0x8D01`, X axis `0xB26A`, Y axis `0xB262`.
- `EVIDENCE/CF49A.xml` and `EVIDENCE/CF49A-1.xml`
  - `VVT Drive Abnormality Diagnosis Judgement Delay Map` at `0x8D1D`, X axis `0xB286`, Y axis `0xB27E`.
- `public/assets/aistudio/CF48D_7797437d.xml` is a duplicate CF48D definition, not an independent calibration source.

The repo contains `EVIDENCE/CF48D.bin` (1 MiB), allowing direct address inspection for CF48D. The CF49A XMLs have no matching CF49A binary in the EVIDENCE directory, so their listed addresses are definition evidence only here.

## 2. CF48D binary values inspected

Direct byte reads from the repository's CF48D.bin:

- `0xC2D4`: `40 40 40 40 40 40 40 40` (8 identical bytes).
- `0xC31C`: first 16 bytes are all `00`; its XML X-axis at `0xC30C` begins `08 10 18 20 28 30 38 40 48 50 58 60 68 70 78 80`.
- `0x8D01`: 64-byte 8×8 diagnostic matrix, consisting only of `0x00` and `0x64` cells. Its axes:
  - `0xB26A`: `78 7D 82 87 8C 91 96 AA`.
  - `0xB262`: `22 24 26 28 2A 2C 38 40`.

These provide real VVT-related examples, but they are a flat compensation vector, a zero-valued threshold vector in this stock image, and a binary-like diagnostic delay surface. None is an 8-point smooth saturating control curve like the target `0x0EEDE`.

The CF48D XML also has two separate names, `Time of Closed Loop, GOV-Neutral Compensation Table` at `0xB658` and `Time of PI Control, GOV-Neutral Compensation Table` at `0xB660`. These are literal XML names; they are not proven aliases for the Nissan A2L symbols `mTGOV` or `mTGOV3`. CF49A has similarly named GOV-Neutral entries at `0xB674` and `0xB67C`.

## 3. Recheck of target 0x0EEDE against those VVT patterns

Pinned target values remain:

- `0x0EEDE`, 8×1 UBYTE: `06 10 1B 26 30 3C 50 50` (7 unique; increasing then plateau).
- Axis `0x0E04A`: `00 04 08 0C 10 14 1C 28`.
- Target reader: `sub_5FA70` calls `sub_22EFC` at `0x626A2`; query producer/domain and first meaningful consumer remain unresolved.

The target curve's smooth increasing/saturating pattern is unlike the inspected CF48D VVT diagnostic matrix and the flat VVT compensation/threshold vectors. That is a useful negative comparison, not proof that `0x0EEDE` cannot be VVT-related in some other application. Retain the existing raw VTC-context lead and WO90375 ownership; do not assign units or a VVT control function.

## 4. GOV / GOV3 status

The repo's Nissan donor/crosswalk material includes `mTGOV`, `mTGOV3`, `mTGOVCLCH`, `mTGOVL`, and related symbols. The forum-crawl summary describes the `mTGOV/mTGOV3/mTGOVL` family as idle/deceleration timing tables. The V6 crosswalk gives multiple competing 8×1 UBYTE donor-symbol candidates for target roots in the `0x0E828` neighbourhood; it does not uniquely map one target root to one symbol.

Strongest target-side lead in that group:

- `0x0E828`, 8×1 UBYTE: `4B 4B 4B 58 5D 5D 5D 5D` (75, 75, 75, 88, 93, 93, 93, 93).
- Reader `sub_22DF8` at `0x4B16C`; query is a clamped `U8[FFFF849A] << 1` load-derived value.
- At `0x4B176`, the lookup result is combined with `U8[FFFF1054+0x1DE]`.
- The downstream physical/function sink is not established in the existing WO90159 record.

Other nearby roots in the joint crosswalk include `0x0E830` and `0x0E838` (flat/constant), `0x0E840` (EL13A-different), and `0x0E848`/`0x0E858` (separate target-reader/query cases). Their broad donor-symbol brackets are not sufficient to assign GOV/GOV3.

**Disposition:** GOV/GOV3 symbols are present in donor evidence; `0x0E828` is a credible target candidate worth tracing, but no EL19A GOV or GOV3 identity is yet proven. `0x0EEDE` has no corresponding GOV/GOV3 lead in the current evidence; its donor candidates remain `mTPDNSLIM` and a conflicting Juke `mTVTCKTN` bracket.

## 5. Next discriminating work

The highest-value next step for GOV/GOV3 is to continue from the `0x0E828` result at `0x4B176` to its first consequential consumer, while independently comparing exact donor payloads and symbol/axis declarations. Do not infer `X-128 deg` output scaling from donor metadata until the target-side arithmetic and sink establish it.

For VVT, retain WO90375's bounded trace of `0x0EEDE` query producer and first meaningful consumer. No production XML change is justified by this cross-check.


## 6. Architecture correction — 350Z VVT is not a target pattern comparator

The CF48D/CF49A examples above are retained only as repository inventory facts. Their value patterns must **not** be used as positive or negative calibration-pattern evidence for EL19A `0x0EEDE`.

The target engine is MR18DE with a single variable intake-cam timing system. The MR18DE service description characterizes it as hydraulic continuous cam-phase control with fixed intake valve operating angle, using crank position, cam position, engine speed and coolant temperature as inputs and IVT solenoid ON/OFF pulse-duty as the ECM output.

The CF48D XML identifies a 2006 350Z Touring automatic application. Published 350Z strategy documentation distinguishes VQ35 generations: Gen1 DE has intake VCT only and fixed exhaust timing, while RevUp/HR variants add exhaust-cam control with a different electromagnetic retarder system. It also notes that the intake-cam map structure differs across generations. Regardless of the precise CF48D sub-generation, it is a VQ35 350Z implementation, not an MR18DE calibration architecture.

Accordingly:
- CF48D/CF49A VVT table names and payload shapes are **architecture-mismatched donor material**; they do not establish the expected EL19A VVT curve shape, table count, axis arrangement, selection logic or value range.
- The prior observation that `0x0EEDE` does not resemble the CF48D diagnostic matrix or flat vectors is withdrawn as a useful discriminator. It is not evidence against a VVT role.
- Keep `0x0EEDE` exactly where target evidence places it: an unresolved VTC-context lookup with query producer and first consequential consumer still open under WO90375. Its smooth saturating values are suggestive only; function remains unconfirmed.
- For further pattern work, prioritize MR18DE/MR20DE single-intake-cam sources and same-family ROM/XML evidence. Use 350Z material only for clearly marked generic Nissan terminology, not target pattern transfer.

This correction changes the comparative interpretation only. No target XML definition, scaling, address or ROM content was modified.

## 7. GOV investigation checkpoint and donor-comparison rule — 2026-12-24

**Status:** unresolved target-side integration; research interpretation updated. No calibration definitions or ROM bytes changed.

### 7.1 CF48D / 350Z evidence is a related implementation, not the target

Most anecdotal SH705x tuning information available to us is expected to originate from 350Z sources. Treat those sources as useful for Nissan terminology and functional hypotheses, not as direct EL19A calibration documentation.

The matched CF48D material is the appropriate next reference implementation to inspect as a coherent package: CF48D binary, CF48D XML, V6 A2L, and corresponding hex/disassembly evidence. Establish how that CF48D implementation actually stores, selects, scales, queries, and consumes its GOV-related objects, then compare those mechanisms against EL19A independently.

Use a layered comparison:

1. Function correspondence — whether both ECUs implement the same control purpose.
2. Data structure — dimensions, element types, axes, neighbouring objects and payload patterns.
3. Implementation — lookup callers, query transformations, interpolation, fixed-point arithmetic, RAM signals and branch/selection logic.
4. Calibration differences — values, breakpoints, limits, table counts and operating conditions.
5. Physical interpretation — whether the function has the same real-world meaning in the MR18DE target context.

A CF48D match increases confidence in a hypothesis but does not prove EL19A equivalence. A mismatch may be a genuine implementation difference and does not, by itself, invalidate a target-side identification. Do not transfer CF48D names, addresses, scalings, axes, RAM symbols or behavior without EL19A confirmation.

### 7.2 Current EL19A GOV boundary

- `0x0E828` remains the strongest GOV-family candidate from donor-symbol correlation, but its target trace is bounded: reader `sub_22DF8` at `0x4B16C`, with a clamped U8 query derived from `FFFF849A`; the lookup result is first combined at `0x4B176`. That query is not established as RPM, and the consequential downstream consumer / physical role remains unresolved.
- `0x0E840`, `0x0E848`, and `0x0E858` are separate branch-selected target vectors/cases around the shared helper at `0x44268`. Their correction contributions reach internal staging fields `FFFF1237`, `FFFF1239`, and `FFFF1D38`, but no physical spark-angle or coil-driver endpoint has been demonstrated. Do not label these as GOV/GOV3 solely from CF48D or 350Z naming.
- The donor A2L's `vGOVIDL` address `FFFF23D8` is not a target symbol match. EL19A instruction `0x56BE8` writes a word to `FFFF23D8` as a structure field (`FFFF2150+0x288`), so the numeric address collision is not evidence of equivalent variable semantics.
- No target equivalent of donor `afGOV` at `FFFF1C10` has been identified. The exact EL19A equivalents of the GOV-enable flag and GOV-idle value remain unknown.
- No target-side dataflow has demonstrated that GOV deceleration timing bypasses the normal MBT-relative ignition correction path. Donor descriptions of GOV/GOV3/GOVL, coolant additions, Drive/Neutral selection, or limiter behavior remain hypotheses until the matched implementation comparison and EL19A traces support them.

### 7.3 Disposition and next discriminating comparison

Keep all GOV-family labels provisional. Do not change a limiter or claim a normal-ignition-path bypass based on donor evidence alone. The next useful work is a bounded CF48D package comparison (binary + XML + V6 A2L + hex), followed by target-side correspondence checks for the GOV lookup inputs, enable/idle state, branch selection, correction composition and final spark consumers.

**No XML, ROM, work-order, or repository calibration changes were made in this investigation pass.** This section records the current evidence boundary and comparison method only.

