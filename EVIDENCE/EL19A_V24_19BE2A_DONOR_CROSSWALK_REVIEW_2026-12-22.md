# EL19A V24 — 19BE2A donor crosswalk review

**Status:** RESEARCH PREVIEW — NOT FOR RELEASE OR TUNING USE  
**Base:** V23 staging preview blob `0cd9c0db79e4c0ebe0f32ef4c4f69929b3b2c944` on `review/v23-rpm-axis-corrections-20261222`  
**Branch:** `review/v24-19be2a-donor-crosswalk-20261222`  
**Preview:** `out/v24_research/EL19A_SH7058_tunable_v24_19BE2A_donor_crosswalk.preview.xml`

## Source identity

The copied donor XDF and tuning guide in the EL19A repository are byte-identical to the upstream `aws4273/VQ_Definitions` files:

- `Definitions/19BE2A.xdf`, blob `ec96ed721a49d6d100cf9f5fbc0f9c8273914119`. The header identifies a Nissan VQ40DE, SH7058, 1 MB flash definition.
- `Tuning Guides/19BE2A_tuning_guide.html`, blob `f9b9d99afb4ddb7a4e3785c332e5260fbdc1c7f7`.

**Version caveat:** the XDF header says v3.82 while the HTML guide says v3.81. The upstream repository tree did not contain the referenced `19BE2A_Changelog.md`. Treat the files as closely related donor artefacts, not a fully reconciled single release.

The XDF contains 848 table objects and 3,189 scalar objects. Its title confidence tags count 68 `[OK]`, 620 `[~]`, 3,061 `[?]` and 5 `[!]` objects. The majority are not established definitions. In particular, donor `[?]` labels are not suitable for direct production promotion.

## Decisions applied to the EL19A preview

### 1. Ignition lookup family: 0x09B2E / 0x09C2E / 0x09DAE

The three target placements remain 16×16 UBYTE with target-proven axes:

- X: ROM `0x0E4AC`, displayed as `x × 200/255 %` from the target PID 0x43 encoding.
- Y: ROM `0x0E4BC`, displayed as `x × 50 RPM` from the target PID 0x0C encoding.

The target reader's bit-7 contract is also established: it masks bit 7 from the interpolated numeric corners and carries bit 7 from sampled P00 as a separate attribute. The table lookups participate in the target ignition calculation/scheduling path.

The VQ40DE donor provides a striking cross-platform hypothesis: its warm ignition trim maps use `X−64` for degrees and `+128` as a knock-zone marker. The donor guide places the marker region from 37.5% load and 800–5600 RPM. EL19A 0x09B2E bit 7 begins at target column 5 (37.65% displayed load) and rows 2–13 (800–5600 RPM). This spatial agreement is much more specific than a shape-only match.

**But the target decode remains unproven.** The preview therefore keeps the three Z scalings as `Raw_UBYTE`. It describes the knock-zone / X−64 correspondence as a strong donor hypothesis, not a confirmed target unit or bit meaning. It does not assign donor cold/warm/high-octane labels.

Target selector evidence also matters: 0x09C2E and 0x09DAE are byte-identical in f501.bin, so the target selector between them is result-neutral. They must not be labelled as separate octane programmes on the basis of this donor.

### 2. Fuel compensation: 0x0A552

The target remains a 16×16 UBYTE table with target-specific axes X=0x0E339 (raw query) and Y=0x0E291 (RPM ×50). Its target scaler remains `x × 0.78125 %`.

The VQ40DE donor's main fuel-compensation map at donor address 0x0A2D1 uses `x/128 × 100`, mathematically identical to `x × 0.78125`. This is useful corroboration of the storage conversion convention only. The donor address, axes, MAF-based load strategy and VQ functional description are not imported.

### 3. Qualification surfaces: 0x0B012 / 0x0B112 / 0x0B212

The preview now uses neutral `Indexed Qualification-State Surface` names and keeps all three Z scalings raw.

The target evidence establishes:

- 16×16 UBYTE geometry.
- X query: `U16[FFFF8494] >> 8`, compared against vector 0x0E0E2.
- Y query: `U8[FFFF85A4]`, compared against vector 0x0E0BE; both query domains remain raw.
- 0x0B012 and 0x0B112 are selector alternatives that write FFFF2871; 0x0B212 has a separate path that writes FFFF2870.
- Their audited downstream processing is coefficient/qualification-state logic; no spark-angle or knock-retard endpoint has been proved.

This required a correction to V23: its 0x0E0BE Y axes were displayed as RPM ×50. That physical label is not justified for query U8[FFFF85A4] under the latest query-domain reconciliation, so V24 presents the axis raw.

The donor XDF does contain five 16×16 UBYTE misfire-detection-threshold candidates at 0x0B191, 0x0B291, 0x0B391, 0x0B491 and 0x0B591. They are all marked `[?]`. This makes a target misfire/diagnostic-family analogy worth investigating, but the target has three maps, different query provenance, and no established equivalent endpoint. V24 therefore does **not** call the EL19A objects misfire thresholds.

### 4. Donor addresses not transplanted

No VQ definition was copied to EL19A merely because an absolute address or broad SH7058 shape looked similar. In particular:

- VQ 0x10F1E is a 1×32 UWORD throttle-plate angle conversion curve; target bytes at 0x10F1E do not have that donor layout or content.
- VQ 0x1269C is the validation copy of a donor accelerator-pedal map; target bytes at 0x1269C do not establish that relationship.
- No global same-address/table-order parity is claimed between 19BE2A and EL19A.

## Validation and limits

- The V24 preview was based on V23; the 378 root-table set was preserved. No new ROM placements or tuning values were added.
- XML tag nesting was checked after the edits; no mismatched or unclosed tags were found.
- The 0x09B2E/0x09C2E/0x09DAE Z scalings remain raw.
- All three 0x0B query axes and Z values remain raw.
- The 0x0A552 target scaler and target axes remain unchanged.
- No ROM bytes, binary calibration values, production XML, or main-branch files were modified.
- RomRaider GUI import, GUI rendering, and actual ECU/runtime verification have not been performed. This remains a research preview, not a release candidate.

## Next gate

Before release, continue target-side proof for the 0x09 ignition-cell numeric conversion and bit-7 physical meaning, audit the remaining provisional/unknown roots, then run the project's full XML validation and RomRaider GUI import test. Only after the EL19A definition is stable should the reusable ROM table finder be specified against this validated corpus, with donor matches surfaced as candidates rather than auto-promoted definitions.
