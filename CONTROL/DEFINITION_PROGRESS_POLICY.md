# EL19A Definition Progress Policy

**Status:** USER-DIRECTED — ACTIVE OPERATING RULE (Profile: `dec5-shift`; `pre-dec5-conservative` in §§1–8 remains preserved and re-implementable per [`CONTROL/DEC5_SHIFT_AND_PROTOCOL_PROFILES.md`](DEC5_SHIFT_AND_PROTOCOL_PROFILES.md))  
**Effective:** 2026-11-29 (Amended 2026-12-05: **Dec 5 Shift** — Finite-Space & SH7058-Consensus Override)  
**Target:** Nissan EL19A / MR18DE MT / SH7058 / FID `8CMCKRN5`  
**Authority:** This policy operationalizes the current programme direction. It governs ChatGPT/coordinator decisions and all definition-building/review work. Under the active `dec5-shift` profile (§9), it supersedes stricter proof thresholds that delayed tunable outputs; to run or restore the strict target-only `pre-dec5-conservative` protocol (§§1–8, `EL19A_release1_conservative_v17.xml`), follow [`CONTROL/DEC5_SHIFT_AND_PROTOCOL_PROFILES.md`](DEC5_SHIFT_AND_PROTOCOL_PROFILES.md).

## 1. Primary rule: advance the definition before pursuing complete understanding

The EL19A definition is a deliverable in its own right. **Unknown physical meaning, units, query conversion, selector logic or distant consumer behavior must not prevent inclusion of a structurally established target calibration object in a raw or provisional form.**

Do not require complete reconstruction of the ECU strategy, MBT calculation, every caller, the final actuator endpoint, physical units for every axis, or repeatable vehicle testing before making a useful definition increment. Those investigations improve tuneability; they are not universal entry gates.

The decision must be: *what is the most informative, honest representation we can publish with the evidence already available?* It must not default to: *what remains unknown, therefore what must we postpone?*

## 2. Keep three independent statuses

Do not collapse these dimensions into one pass/fail judgement:

1. **Structural status** — target address, storage type/width, endian where applicable, exact extent, element count and geometry.
2. **Semantic status** — what the object appears to represent, its role, axis/query meaning, units, conversion and selection context.
3. **Tuning status** — how confidently a user can identify the operating region/cells and interpret the effect of a change.

An object may be structurally confirmed while its physical meaning is provisional and its practical tuning context remains incomplete. Record all three honestly.

## 3. Definition inclusion decisions

| Decision | Minimum basis | Required presentation |
|---|---|---|
| **INCLUDE_RAW** | Target-backed address, storage, extent and geometry are established. | Include the actual target bytes. Use raw scaling and a generic factual name where meaning is unknown. Use a verified ROM axis as raw values; otherwise use an explicitly labelled sample/index axis only when row/column orientation is established. |
| **INCLUDE_PROVISIONAL** | Structural basis is established and one or more meaningful target or cross-ROM signals support a useful candidate classification. | Include it with a visibly provisional/candidate name or annotation. Preserve the evidence, confidence and alternatives in the manifest. Never silently turn a hypothesis into a confirmed physical label. |
| **HOLD** | A concrete structural or integrity defect prevents safe representation: unresolved address/extent/geometry, conflicting target-byte identity, unbounded overlap/alias, or a credible risk that the bytes are not a calibration object. | State the exact defect and the smallest discriminator needed to clear it. Missing physical units or incomplete algorithm tracing alone are not HOLD reasons. |

A raw/index presentation is a legitimate incremental definition result, not a failed investigation. Do not invent RPM, load, temperature, airflow, throttle angle, degrees, percentages or other physical units. Equally, do not withhold the object merely because those labels are not yet available.

## 4. Relaxed use of convergent cross-ROM evidence

Cross-ROM evidence is allowed to support **priority and provisional family classification** without being treated as proof of exact EL19A semantics. Relevant independent signals include:

- full-payload identity or strong full-payload numerical correspondence, with the decoding/bit-mask method and sensitivity recorded;
- common reader/helper implementation or calling convention;
- matching table geometry and axis storage/lookup mechanics;
- compatible axis values or breakpoint structure;
- matching caller/selector structure, A2L/XML links or consumer patterns.

Converging signals may justify a high-confidence *family correspondence* and a provisional candidate category. A single shape match may justify investigation priority. Neither, by itself, proves donor subtype names, operating-mode selection, physical units, scaling or the target's control strategy.

For the current ignition family, the combined CF48D payload correspondence, EL19A/CF48D helper similarities and axis structure are sufficient to treat EL19A `0x9B2E`, `0x9C2E` and `0x9DAE` as a **high-priority candidate ignition-map family** and to progress their definition presentation now. The correspondence does not independently prove which target address is cold, high-octane or high-detonation. Preserve the exact donor labels as hypotheses only. Preserve the fact that `0x9C2E` and `0x9DAE` are separate ROM objects even though their 256-byte payloads are identical.

Use simple confidence terms (HIGH / MEDIUM / LOW) separately for structure, family correspondence and physical semantics. Confidence must describe the supported claim, not the whole object.

## 5. Axis and scaling treatment

- Use exact target ROM axis vectors and raw values when their address, width, count, extent and map relationship are established, even if engineering units are unknown.
- Where physical query meaning is unresolved, label the axis as raw/query-domain data and explain that it is not confirmed RPM/load/etc.
- Where a physical axis is absent or dynamic, a sample-index axis is acceptable only when table orientation and index mechanics are established. Label it as a sample index, not a vehicle operating axis.
- Use raw scaling for map values until a target-supported conversion is available. Do not import donor scales as target fact.
- If bit flags, sentinel values or alternate readers affect the interpretation, keep those variants explicit; do not normalize them away in the published object.

## 6. Practical tuneability is a higher, selective gate

A table is **practically tuneable with meaningful physical interpretation** when its operating region or cell-selection context and its relation to an observable response are defensible from target-side query/consumer evidence or repeatable empirical correlation. It is not necessary to reconstruct the full ECU strategy or MBT computation.

Apply this higher bar selectively to the highest-value objects and claims. Do not require it for every raw/provisional object in the definition. Keep "present in RomRaider", "candidate function identified" and "practically tuneable" as distinct claims.

## 7. Work-order and release behavior

- A bounded investigation may end with an unresolved physical domain. Record the exact boundary, but do not let that result block a structurally valid raw/provisional definition increment.
- Axis-completion and generic-workbench work are enrichment/automation tracks, not prerequisites for each definition release.
- Prefer an actual, reviewable XML and manifest delta over another planning-only cycle. Each release increment must state what became newly included, renamed, better-scaled, better-axed or newly qualified. Do not describe a byte-identical copy as a substantive definition upgrade.
- Before starting another broad investigation, check whether the current evidence already justifies a raw/provisional inclusion or a candidate label. When it does, build that increment first and continue semantic work in parallel.
- Work orders and Findings should preserve evidence and corrections, but administration, complete indexing or a global semantic census must not become a new gate to useful definition progress.

## 8. The governing question

At every decision point, choose the highest-confidence tunable representation that can be defended **now**:

**confirmed physical meaning (`[PROVEN]`) → multi-signal SH7058 consensus (`[SH7058-CONSENSUS]` / `[P]`) → raw target calibration object → candidate-only inventory → HOLD only for a concrete structural/integrity defect.**

Never promote uncertainty into fact. Never use "incomplete end-to-end trace" as an excuse to strip working names, axes, or conversions back to raw hex.

---

## 9. 2026-12-05 Manager Override: Finite-Space Elimination & SH7058-Consensus Promotion

**Why this override exists:** Strict end-to-end-trace gating stalled published definitions (`CALIBRATIONS/EL19A_release1_conservative_v10.xml`: `2/286` non-raw axes, `10/260` non-raw data scalings; `CALIBRATIONS/EL19A_M4R_master_tree_v1.xml`: `2/434` non-raw axes, `10/441` non-raw data scalings; `tools/romraider_xml_export.py` milestone output: `target_verified_count=0`), leaving `EVIDENCE/STAGE3_EL19A_UNIFIED_LEADS.md` (`166` 541-corpus exact payload donors, `112` V6 monotonic brackets) and `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/PROFILED_DONOR_VERSA_MATCHES_2026-12-03_QA_V1.md` (`105` exact+axis matches in `23710-EE310`, `74` in Qashqai, `57` in Juke, `37` in `CF48D`) unused. Because EL19A (`VERSA f501.bin`) is a **finite 1 MiB calibration space**, theorizing plus elimination is explicitly authorized to build a complete, confidently defendable tunable definition.

1. **Authorize `INCLUDE_CONSENSUS` (`[SH7058-CONSENSUS]` / `[P]`):** When a target-verified structure aligns without contradiction across **multiple same-architecture SH7058 signals**—specifically exact payload / same-helper / same-geometry matches in `23710-EE310`, `23710-8W83B`, `23710-EL13A`, `CF48D`, `64811000p2_m.a2l`, `RFCC_2XHK19BDF1.a2l`, or `NissanDefinitions-master.zip`, corroborated by compatible `WO70046` monotonic brackets and compatible target caller width/shift arithmetic—promote the candidate **functional name, `COMPU_METHOD` scaling, and axes** into working RomRaider XMLs with a transparent `[SH7058-CONSENSUS]` / `[P]` tag (keeping `is_target_proof=False` in provenance metadata and leaving immutable baselines untouched). Do **not** strip such consensus tables back to `Raw_UBYTE` / `Axis_Raw`.
2. **Ban cross-architecture M4R EMS3110 shape-only promotion:** Per `EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/M4R_EL19A_RELATIONAL_TRIAGE_V1.md`, M4R Pearson (`r >= 0.990`) / value-shape-only candidates matched `0/44` declared axes and stamped `25` flat/unrelated EL19A tables with `id_knks_thd_add` (`82` under `Knock & Misfire Control`) in `EL19A_M4R_master_tree_v1.xml`. Cross-arch M4R shape similarity is prohibited from naming or categorizing EL19A XML tables unless the donor's own declared `AXIS_PTS_REF` AND SH7058 target evidence agree.
3. **1-hop RAM snapshot-alias & helper-shift axis propagation:** `sub_20DCE` (`0x020EF0` calling `0x021F3C` for 96B, `0x020F08` calling `0x021FFC` for 40B) mirrors live OBD/Consult RAM banks (`0xFFFF85C4 -> 0xFFFF859C`, `0xFFFF8534 -> 0xFFFF84D4`, `0xFFFF84A4 -> 0xFFFF849A`). Propagate verified PID domains across these bank mirrors plus helper shift multipliers (`×1`, `×4` / `shll2`, `×16`) directly in tooling and XML definitions to unlock RPM (`50/25/12.5/3.125 RPM/LSB`), Absolute Load (`x*0.78125%`), and Temperature axes across dependent tables without repeating per-table traces.
4. **Finite-space elimination & sink-first ordering:** Shrink the active tuning surface by quarantining `[CONST/FLAT]` (`0x00`/`0xFF`/`0x8000`) tables, DTC/handler slots, descriptor blocks (`0x09A66`), and CID tables; diff `EL19A` (MT) vs `23710-8W83B` (AT) and `23710-EL13A` (CVT) to isolate MT/Rev-Hang/dashpot logic; and close out core Fuel, Ignition (`0x470CE`/`FFFF85CB -> 0x9B2E/0x9C2E`), VTC, and ETC (`QH0`/`TVO`/`sub_36A26`) maps backward from OBD/actuator sinks before touching internal 1-bit status flags.

### 9.5 2026-12-06 Two-Tier Execution & Anti-Drift Rules (Preserving Micro-WOs While Unblocking `v8`)

During `v2`–`v7` iteration, XML cell scalings remained `96.9%` raw (`311/321` tables `Raw_*`, `73/83` named functional tables still raw, primary ignition `0x09B2E/0x09C2E/0x09DAE` demoted to `Raw_UBYTE`), while sessions also spent excessive cycles on cold-start/interrupt/SCI protocol deep dives (`WO90092` V8–V26). To keep progress convergent under `dec5-shift`:

1. **Preserve the Two-Tier split (Tier A Micro-WOs vs Tier B Integration/Promotion):**
   - **Tier A — Local-Agent Micro-WOs (`WO90146`–`WO90219`):** Keep these tightly bounded single-surface/small-group traces running continuously for local agents. Keeping individual trace WOs `RECORD_ONLY` / no-XML keeps concurrent agents collision-free.
   - **Tier B — Integrator Consensus & Subsystem Integration (`WO90220`–`WO90223` → `EL19A_SH7058_tunable_v8.xml`):** Do **NOT** carry Tier A's `"No XML changes"` / `"raw until actuator sink"` guardrails into Tier B XML-release WOs. ChatGPT/integrator sessions must actively consume closed micro-WOs plus `EE310` / `CF48D` / `8W83B` / `EL13A` / V6 & Juke A2Ls to promote `[SH7058-CONSENSUS]` / `[P]` **data cell scalings, units, and categories** into `EL19A_SH7058_tunable_v8.xml` (including restoring `[P]` degree scaling on `0x09B2E/0x09C2E/0x09DAE` with explicit `OBD 0x0E` / `sub_4410E` caveats).
2. **Avoid ChatGPT duplication of local micro-WOs:** ChatGPT should focus on `WO90220`–`WO90223` consensus integration, subsystem batches, and reconciling closed local-agent results into `v8+`, leaving individual `WO90150`–`WO90219` execution to local agents.
3. **Hard stop on reset/interrupt/SCI-protocol deep dives:** Do not authorize multi-round traces of startup RAM fills, ATU interrupt nesting, or SCI/K-line diagnostic command parsers (`WO90092`-style) unless an explicit tuning map's axis or data scaling is directly blocked by it.




## 11. Unified definition outputs and scan strategies — 2026-12-17

The automatic definer exposes independent choices. Do not collapse them into a single "mode":

- **Definition level, `--mode`:** `conservative`, `consensus`, or `full`. These control the normal definition resolver and its promotion/eligibility policy.
- **Output contract, `--output-type`:** `definition` or `exploratory`. Exploratory is a parallel raw-only research output, not a fourth semantic promotion tier. It combines competing geometry/function-role/near-geometry hypotheses with broad exact-payload, curve-shape, axis-vector and conflicting-name corpus hypotheses. Its XML must keep raw identity scaling, must not transfer donor units or conversions, and must remain explicitly non-tunable/non-flash-eligible. Historical `--mode blue-sky` is retained as a compatibility alias for `--mode full --output-type exploratory`.
- **Scan strategy, `--scan-type`:** `standard` or `alias-aware`. Standard preserves historic direct decoded-ROM-offset addressing. Alias-aware requires `--address-map`; the map is validated against the exact decoded ROM SHA-256 and size, and the same R4/R5/R6 alias resolver used by `context_aware_scantool.py` is applied before candidate/catalogue grouping. A supplied map with the standard mode is rejected rather than silently ignored.
- **Call-flow, `--flow-mode`:** `bounded` or `cfg`, orthogonal to scan strategy and output contract.

Alias resolution is structural address-space evidence. It retains raw pointer values, resolved file offsets, map identity, extents and failures, but does not assert physical semantic equivalence or target proof.

The full read-only `tools/context_aware_scantool.py` remains supported as a separate evidence-dossier tool for cross-ROM comparisons, reader-trace joins, optional evidence providers, and complete candidate dossiers. The auto-definer's alias-aware strategy reuses its resolver; it does not replace or remove that utility.

### M4R semantic-reference boundary

The blanket M4R semantic quarantine is lifted for **source-local semantic hypotheses**. EMS3110 M4R A2L names, descriptions, declared physical units/conversions, declared axes, function associations and calibration payload correlations may be used to generate or rank hypotheses. Every such record must remain `processor_profile=EMS3110`, `evidence_class=cross_arch_donor`, `architecture_transfer_allowed=false`, `is_target_proof=false`, and `semantic_equivalence_asserted=false`. Do not transfer EMS3110 RAM addresses, code paths, scheduler or actuator implementation to SH7058. M4R-712/M4R-746 and duplicate encoded states are correlated sources, not independent votes.
