# EL19A — TP Min/Max candidate screen (2026-12-24)

**Disposition (updated 2026-12-24):** 0x0F2DA is now the leading probable target-side TPMAX functional correspondence. The original negative disposition below was incomplete because it omitted that lookup-and-upper-bound path. No TPMIN assignment is established.  
**Target:** Nissan Versa `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Definition reviewed:** `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`; pre-V34 main-branch blob `a0e97f530ff58f528a3bb68aa522d12e8698a4ce` (updated by the V34 checkpoint below).

## 1. Question and acceptance signature

The Nistune workshop deck describes TP Min/TP Max as bounds on a calculated theoretical pulsewidth (TP) quantity, used to constrain TP when the MAF-derived estimate undershoots or overshoots, particularly during deceleration and acceleration. Its examples distinguish these bounds from the main fuel surface and from the global injector/K multiplier.

The donor-side Nissan V6 SH7058 A2L provides a useful structural lead:
- `mTTPMAX`, “TPMAX value table”, 16-point UBYTE curve at donor address `0xDB06`, with a 0–6000 RPM donor axis.
- Runtime measurement names `vNTPMAX` and `vNTPMIN` occur in the same donor vocabulary.

This is a **donor signature**, not a target crosswalk. A credible EL19A match requires more than a 16-point RPM-shaped curve. The target must show that the lookup result bounds the calculated TP quantity (or is passed into an equivalent lower/upper clamp). A separate RPM-indexed classifier, state gate, airflow correction, temperature correction or diagnostic normalization is not sufficient.

## 2. Target TP path used as the discriminator

The target-side TP calculation already recorded in `EVIDENCE/EL19A_TP_INITIAL_VALUE_FUEL_CORRECTION_RECONCILIATION_2026-12-23.md` is reused rather than repeated:

- `0x10FEA` supplies an ECT-indexed initial TP-like quantity.
- `0x0A552` supplies a multiplicative correction surface applied to that base; raw 128 is neutral.
- The corrected TP-like word is staged through `FFFF84AC` and `FFFF8496`, with a rolling snapshot at `FFFF8494`.
- The normal per-channel fuel computation consumes that TP-like quantity and proceeds through signed per-channel deltas and ATU-II compare scheduling.

This makes a direct target consumer-side clamp around the TP working quantity the most useful discriminator. It does **not** establish that every RPM-indexed curve elsewhere in the ROM is a TP bound. No new terminal compare was found in this screen that accepts a candidate curve result as the lower or upper bound of the `0x10FEA` / `0x0A552` TP calculation.

## 3. Candidate dispositions

The screen reviewed the 16-point V23 curves with RPM-related/static-grid or shared query candidates, and checked neighboring 16-point curves whose donor shape/name evidence could otherwise create a false positive.

| EL19A object | Target-side query / shape | First consequential target use | TP Min/Max disposition |
|---|---|---|---|
| `0x0E678`, `0x0E688` | Two 16-point UBYTE QDSPT airflow curves; identical payloads and separate readers; display cells match L/min after ×2 | Rev-hang / dashpot airflow pair; primary/Alt and Drive/Neutral ordering remain unresolved | **Reject.** Airflow/dashpot role, not a TP lower/upper bound. |
| `0x0E974` | 16-point UBYTE; three readers; query uses `U16[FFFF85D6]` / snapshot `U16[FFFF85AE]`, shifted and capped | Result bytes `FFFF1F0C/1F0D/1F0E` feed same-routine state gates | **Reject.** Query lineage reaches an ATU-II ICR0A capture / reciprocal calculation; physical timebase and units remain unresolved. It is not established as RPM or TP. |
| `0x0ECEE` | 16-point UBYTE; query `q=min(2*max(U8[FFFF85A4]-8,0),255)`; this specific `FFFF85A4` path is 50-RPM/count | Compared with three sibling curves and the high byte of `FFFF8494`; writes category 0–4 to absolute `0x000001FA` | **Reject.** RPM-indexed threshold-band classifier, not a scalar TP clamp. |
| `0x0E424` | 16-point UBYTE; one reader using `U8[FFFF85A9]` | Combines with `0x0E434` / `0x0E43C` into software value `FFFF1C78` | **No match.** Internal qualification/composite path, not TP bound. Keep its raw candidate identity. |
| `0x0E9FC` | 16-point UBYTE; reader forms `max(U8[FFFF85A9]-16,0)` | Result contributes to a composite checked by return predicates and DTC/status dispatch | **Reject.** Diagnostic/status qualification, not TP clamp. |
| `0x0F082` (with `0x0F072`) | 16-point UBYTE, sparse/non-monotonic payload; query includes `FFFF85A9` | Results combine into `FFFF28F4`; callback coefficient `FFFF134E` is reused by ECT curves `0x0F33E/34E/35E` | **Reject.** Shared software-coefficient and ECT correction path, not TP Min/Max. |
| `0x0EB30` | 16-point UBYTE; target query uses the PID-0C engine-speed word `FFFF85B2` with caller-side offset/bounds | Centered result accumulates into `FFFF1382`, then participates in a gated `FFFF1DC0.bit4` / `FFFF105C` feedback path | **Reject.** RPM-conditioned correction/feedback, not a TP clamp. |
| `0x1033C` | 16-point UWORD; target PID-0C/RPM-proxy query is supplied as `U8[FFFF85A9] << 8` | Normalizes the `FFFF8494` operand for CAN PID 0x04 calculated engine load | **Reject.** Diagnostic calculated-load conversion; also UWORD rather than the donor UBYTE TPMAX shape. |
| `0x108B4` | 16-point UWORD, 4.4 query index; payload is one step (6400 below index 6.0, 7750 from index 6.0 onward) | Confirmed Q0.16 IIR coefficient used in a filter/history path | **Reject.** Unitless IIR coefficient, not a TP limit. |
| `0x100DE` | 16-point UWORD; payload `[0,0,0,0,0,0,0,0,0,0,44,103,161,278,360,488]`; query `U8[FFFF85A9] << 8` | Added to the separate ECT-indexed `0x100BE` result, then capped against prior state `FFFF10CA` to make `FFFF10CC` | **No match.** The downstream minimum is between a composite sum and prior state; the `0x100DE` result is not established as a TP upper bound. Its physical unit remains unresolved. |
| `0x12A2E` | 16-point UWORD, all zero | Adds a zero contribution alongside `0x12A0E` | **Reject.** Inert in the traced path. |
| `0x0E904`, `0x0E914` | 16-point UBYTE; each reader builds a composite query from `U8[FFFF85A9]` and `U16[FFFF8494]` | Results are stored into correction banks and immediately multiplied by separate UWORD operands | **No match.** Correction chain with unresolved physical unit for the load operand; no TP-bound compare established. |
| `0x0F33E` (and sibling `0x0F34E/35E`) | 16-point UBYTE; `0x0F33E` payload is `3F 3F 35 29 00 00 00 00 00 00 00 00 00 00 00 00`; both known readers use AN27 ECT byte `FFFF84B8` | ECT-indexed outputs are multiplied by shared `FFFF134E` and staged for the later control/state path | **Explicit donor false-positive rejection.** Corpus A2L candidate ranking lists V6 `mTTPMAX` among possible donor labels for this shape, but target query and consumer are ECT/correction logic, not RPM/TP limiting. Do not label `0x0F33E` as TPMAX. |

### Query-domain caution: `FFFF85A9` is not a universal RPM axis

Some target paths support an RPM-scaled interpretation of `FFFF85A9` through the `sub_346E0` producer and its relationship to the crank-period word. Other evidence records the copied byte as a 4.4-style index whose underlying quantity remains unresolved, including the `0x108B4` step consumer and the bounded producer audit. The byte is a shared snapshot field; its meaning must be established at the actual callsite and active producer. This screen therefore does not promote RPM units to every table that reads `FFFF85A9`.

A related discrepancy is recorded for future XML review: V23 currently captions the `0x0E974` child axis as RPM, while the dedicated reader/query trace follows that path back to a timer-capture-derived reciprocal index with no proven physical timebase or RPM conversion. This screen does **not** edit V23; treat that child-axis label as an audit item for the next controlled XML review.

## 4. Original result at the time of the bounded candidate screen (TPMAX conclusion superseded by Addendum §7)

The initial enumerated candidate pool did not contain the RPM-indexed upper-bound reader at 0x0F2DA. Its scanner-derived constant-like classification was accepted without reconciling the complete lookup consumer. That omission produced a false negative for TPMAX; Addendum §7 supplies the corrected target-side result. No TPMIN candidate was established.

1. Within the original screened subset, no candidate had the required combination of an RPM-indexed target characteristic **and** a proven consumer that clamps the TP working quantity.
2. `0x0F33E` is the closest misleading A2L-shape candidate, but its target AN27 ECT query rejects the V6 `mTTPMAX` label.
3. The RPM-related candidates found are already better explained by QDSPT/dashpot, state gating, threshold classification, feedback, calculated-load normalization, or unrelated correction paths.
4. The target TP path's exact `0x10FEA` / `0x0A552` arithmetic remains as previously reconciled. This screen does not reopen or revise that equation.

**Original XML disposition (superseded by Addendum §7):** the initial screen made no definition edits. The later V34 checkpoint labels 0x0F2DA provisionally and adds 0x09A5A as a separate raw state-banded lookup; neither receives donor Z scaling.

## 5. Best next discriminator

Search from the TP working word and the actual downstream arithmetic, not from RPM-shaped ROM curves:

- Identify every target comparison/clamp that consumes the computed TP value staged at `FFFF8496` / `FFFF8494`.
- For each lower/upper comparison, trace the opposing operand backwards to its ROM reads and lookup callsites.
- Only then compare any discovered characteristic with the donor `mTTPMAX` / `vNTPMAX` and `vNTPMIN` roles.
- Keep the global MAF transfer, global K, TP Min/Max, injector latency/dead time and minimum injector pulsewidth as separate unresolved questions.

This is a bounded evidence recommendation, not a request to start new scanner development. Existing open-work-order boundaries remain intact. Following the V34 correction, the remaining TP discriminator is the physical domain/conversion of the selected FFFF8496 word and the interpretation of the 0x09A5A selector inputs; do not repeat the broad RPM-curve candidate scan.

## 6. Reused evidence and no-change boundary

- `EVIDENCE/EL19A_NISTUNE_WORKSHOP_TUNING_NOTES_COMPARISON_2026-12-23.md` — Nistune functional fingerprints and candidate search lead.
- `EVIDENCE/EL19A_TP_INITIAL_VALUE_FUEL_CORRECTION_RECONCILIATION_2026-12-23.md` — target `0x10FEA` / `0x0A552` equation and downstream fuel-path connection.
- `EVIDENCE/EL19A_WO90141_CLOSEOUT_V3.md` and `EVIDENCE/EL19A_WO90141_CORRECTION_V2.md` — `0x0E974` readers, capture-derived reciprocal query and unresolved physical timebase.
- `EVIDENCE/EL19A_WO90228_0ECEE_RPM_QUERY_THRESHOLD_BAND_V1.md` — `0x0ECEE` query and categorical band classifier.
- `EVIDENCE/EL19A_WO90228_0E9FC_RETURN_STATUS_AND_DTC_DISPATCH_V2.md` — `0x0E9FC` query, composite return predicate and diagnostic dispatch.
- `EVIDENCE/EL19A_WO90228_0F072_0F082_SINK_FOLLOWTHROUGH_V21.md` and `EVIDENCE/EL19A_WO90228_43_ROOT_RECONCILIATION_V30.tsv` — `0x0F072/0x0F082` coefficient chain and dependent ECT curves.
- `EVIDENCE/EL19A_WO90170_TRACE_V1.md` — `0x0EB30` target payload, PID-0C query and feedback use.
- `EVIDENCE/EL19A_WO90191_TRACE_V1.md` and `CONTROL/WO90332.md` — `0x100DE` UWORD payload and combined/clamped state path.
- `CONTROL/WO65502.md` and `CONTROL/WO65736.md` — `0x108B4` Q0.16 coefficient and `FFFF85A9` input-domain boundary.
- `EVIDENCE/EL19A_WO90232_AXIS_QUERY_DEPENDENCY_V1.md` — path-specific RPM bucket correction and axis-provenance caveats.

At the time of the initial screen, no work order or project artifact was changed. The V34 addendum below records the subsequent main-branch XML and WO90228 checkpoint update.

## 7. Addendum — target-side TPMAX path recovered (2026-12-24)

**Superseding disposition:** the original candidate screen's blanket “no EL19A TPMAX/TPMIN assignment found” is incomplete. The screen omitted 0x0F2DA, which is now the leading **probable TPMAX functional correspondence**. No TPMIN assignment is established by this work.

### 0x0F2DA — target-proven RPM-scheduled upper bound

The Stage-16 annotated listing for the pinned target shows the following in ISR loc_37424:

- 0x37824–0x3782C: U8[FFFF85A9] is passed to sub_22E10 for the 16-point UBYTE table at 0x0F2DA. The lookup input is target-proven at 25 RPM/count, giving an effective 0–6000 RPM presentation for raw query knots 0,16,...,240.
- 0x3782E–0x37832: the raw returned byte is staged at U8[FFFF184A] (GBR=FFFF180C).
- 0x37834–0x3783E: the byte is shifted left eight and used as an upper bound against the current unsigned 16-bit intermediate; the lower value is selected.
- The 0x0F2DA branch is selected when U8[FFFF85F6].bit7 is clear. r8 is loaded with FFFF8494 at 0x375C4 and remains the base through the common tail. 0x378D0 writes the selected UWORD to FFFF8494+2 = FFFF8496.

This satisfies the defining consumer-side signature for a TPMAX-like curve much more strongly than a 16-point shape match alone. The V6 A2L mTTPMAX (16-point UBYTE RPM curve) is therefore the leading donor functional correspondence. The exact OEM symbol identity, physical units, and conversion of the EL19A 16-bit working value to theoretical injector pulsewidth remain unresolved; no donor scaling is imported.

### 0x09A5A — mutually exclusive alternate source

When U8[FFFF85F6].bit7 is set, the same ISR instead uses a 4×4 UBYTE lookup at 0x09A5A. The two selector bands are:

- FFFF85D0: four bands selected at 64, 128 and 192.
- FFFF84BD: four bands selected at 7, 15 and 22.

The flattened index is 4*(FFFF85D0_band-1) + FFFF84BD_band. Its UBYTE result is shifted left eight and joins the same FFFF8496 store at 0x378CA–0x378D0. This is an alternate state-selected source for the same TP-like working value, not a demonstrated TPMIN and not itself assigned mTTPMAX.

### Reconciliation and remaining boundary

The V23 XML now labels 0x0F2DA “[P] TP Working-Value Upper Limit vs Engine Speed — mTTPMAX Candidate”, gives its target-derived x25 RPM query presentation, and adds 0x09A5A as a separate raw 4×4 state-banded candidate. The candidate screen's earlier negative conclusion is superseded for TPMAX but remains valid in finding no proven TPMIN. Exact physical unit/timebase, pulsewidth conversion, and runtime branch frequency remain open. No ROM, LST, A2L, donor calibration scaling, or work-order lifecycle/status was changed.
