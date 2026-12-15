# WO90258 — V19 pre-call query cohort: argument-level audit V1

**Status:** PARTIAL / RECORD-ONLY. The supplied aggregate is a candidate-ranking input, not an argument-validated 192-axis promotion list.

## Target and baseline

- Target: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058, big-endian.
- Target ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Pinned LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- V19 XML: `CALIBRATIONS/EL19A_SH7058_tunable_v19.xml`, blob `298ae400e65e28c5b93fc052a8fae1bfcb9b3835`.

## Incoming aggregate (user-supplied; row-level export not attached)

Reported: 192/275 raw axes have at least one associated `pre_call_ram_reads` hit. Largest candidate cohorts: FFFF84B8 (22), FFFF85A9 (21), FFFF85A4 (14). Next: FFFF8494 (19), FFFF1000 (12), FFFF85AC (12), FFFF84EA (11).

**Denominator correction:** V19 has 275 raw axes in total = 117 `[CONST]` raw axes + 158 active non-`[CONST]` raw axes. Population B remains the 158-axis active cohort. The reported 192/275 must not be described as 192/275 active axes unless the input denominator is changed and justified.

The aggregate numbers are retained as supplied; they have not been independently recomputed because the exact per-axis/per-callsite join rows were not included in the evidence input.

## What the semantic-context field proves

In `tools/sh705x_semantic_context.py`, `trace_lookup_call_contexts()` defaults to `pre_window_bytes=96`. For an enclosing function it records **every RAM read** whose instruction PC lies between `max(function_start, call_pc-96)` and the lookup call PC. Each record includes address, width, mode, PC and distance. The routine does not taint those reads into R4/R5/R6/R7, identify stack arguments, or establish that a read supplies the lookup helper's query register. Consequently, `pre_call_ram_reads` is a bounded proximity feature, not by itself proof of a query argument.

Promotion needs the callsite argument path (including SH-2 delay slots and caller stack arguments), then the helper's own argument contract and axis pointer. The previous candidate audit remains authoritative where it has already made those checks.

## Argument-level checks against the pinned target

### FFFF84B8 — AN27 ECT candidate

- `0x4A5A0`: U8[FFFF84B8] is passed in R5 by the JSR delay slot to `sub_22DF8`, ROM vector `0x0E8B0`. This is a real direct lookup input.
- `0x4DACE`: U8[FFFF84B8] is passed in R5 by the JSR delay slot to a separate `sub_22DF8` lookup on `0x0EBC8`. This is also a real direct lookup input.
- `0x4DB0C`: the later `0x0EBD8` / `sub_22EFC` call receives U8[FFFF849A] in R6, not FFFF84B8. Treating the earlier 84B8 read as the EBD8 axis query is a false pre-call-window association.
- The AN27 ECT source/scaling evidence for FFFF84B8 is already present in WO90228 V14. It may be applied only to axes whose actual call argument is confirmed; it does not authorize assigning all 22 proximity hits to ECT.

### FFFF85A9 — RPM x25 candidate

- `0x4845C`: `sub_22EFC`, R4=`0x0E7B8`, R5=`0x0E27D`, R6=U8[FFFF85A9]. Confirmed direct query.
- `0x4846A`: `sub_22EFC`, R4=`0x0F014`, R5=`0x0E285`, R6=U8[FFFF85A9]. Confirmed direct query.
- `0x77CAA`: the `0x0B212` call is **not** an 85A9 query. Its first query is U8[FFFF85A4] in R7 against R5/Y=`0x0E0BE`; the caller-stack query derived from U16[FFFF8494]>>8 goes to R6/X=`0x0E0E2`.
- Preserve the two confirmed calls and the false association separately. The reported 21-axis cohort is not promoted as a whole from these checks.

### FFFF85A4 — RPM x50 candidate

Confirmed target argument paths include:
- `0x0AB62` / `0x0AB72`: FFFF85A4 is the first query against Y/R5=`0x0F54E`; the second stack query supplies X/R6=`0x0F552`.
- `0x0AC62`, `0x0ACA2`, `0x0ACE2`, `0x0AD22`: FFFF85A4 is the first query against Y/R5=`0x0F226`; the separate stack query from the U16[FFFF8494] path supplies X/R6=`0x0F22E`.
- `0x0B012`, `0x0B112`, `0x0B212`: FFFF85A4 is the first/Y query against `0x0E0BE`; U16[FFFF8494]>>8 supplies X/R6=`0x0E0E2`.
- `0x0AFF2`: FFFF85A4 is the first/Y query against `0x0E5CC`; the separate stack query supplies X/R6=`0x0E5C8`.
- `0x0ADF2`: target arguments put FFFF85A4 on Y/R5=`0x0F4AE` and the U16[FFFF8494] high-byte stack query on X/R6=`0x0F4CA`. Existing V19 query-to-axis metadata is reversed; this is a correction candidate, not a promotion as currently labelled.
- `0x0AF72` at `0xAE928` is an additional reachable map sharing Y=`0x0F4AE`, with X=`0x0F50A`.
- `0x0EA5C` receives FFFF85A4 directly in R6 against `0x0E12C`.
- `0x0F176` is one member of a conditional pointer family: `0x0F16E`, `0x0F17E`, `0x0F176`, `0x0F18E`, `0x0F19E`, `0x0F196`.
- `0x0A452` has a separate metadata conflict: FFFF85A4 is the first/Y query against `0x0F576`; FFFF84BA is the stack/X query against `0x0F57E`.

The RPM x50 producer/scaling is target-supported by WO90260. It does not remove the need to verify each axis argument and correct the reversed V19 metadata before editing definitions.

## Secondary candidate cohorts — first exact checks

| RAM candidate | Target-verified callsite(s) | Axis/query path | Current disposition |
|---|---|---|---|
| FFFF8494 | `0x77CAA/0x77CC8/0x77CE2` | U16[FFFF8494]>>8 is the stack-supplied X/R6 query to `0x0E0E2`; FFFF85A4 is the Y/R5 query. | Confirmed for this map family; physical domain remains unresolved. |
| FFFF1000 | `0x6BB24`, `0x66E26`, `0x66E3C` | U16[FFFF1000] is loaded into R7 and supplied as the first query to `sub_22D30`: Y/R5=`0x0FCBC` for `0x0C756`, and Y/R5=`0x0F6F2` for `0x0D456` / `0x0D656`. | Direct query confirmed at these callsites. Do not conflate with computed reads such as U16[FFFF1000 + (U8[0x088CE]*128 + 0x16)] at `0x4A98E`; the latter is an indexed array read, not the scalar at FFFF1000. |
| FFFF85AC | `0x6B6E0` | U16[FFFF859C+0x10]=U16[FFFF85AC] is moved to R7; `sub_22D68` uses it as first query against Y/R5=`0x0E2C9`; the second query uses X/R6=`0x0FEC0`. | Direct query confirmed for this `0x0CD56` call. Other nearby calls use different query sources. |
| FFFF84EA | `0x703EE`, `0x70540`, `0x701AC` | U16[FFFF84D4+0x16] is supplied in R6 to `sub_22F54` against `0x0F932`, to `sub_23144` against `0x1297E`, and via the JSR delay slot to `sub_23170` against `0x12B7E`. | Three direct query paths confirmed. Physical domain and the remaining reported candidate rows are unresolved. |

These examples show why candidate hits must be evaluated per callsite: the same function can make multiple lookups with different RAM arguments, and one RAM value can be a first-axis query in one helper family but a stack-supplied second-axis query in another.

## V20 disposition

- **No blanket 192-axis promotion.** Aggregate proximity hits do not establish helper argument flow.
- Preserve the 84B8 / 85A9 / 85A4 exact confirmed cases above as the immediate validation cohort; do not promote unlisted rows on group membership alone.
- Keep the secondary candidate groups as raw/provisional pending producer/domain evidence and per-callsite argument checks. FFFF1000 requires exact base-versus-index distinction.
- Keep V19 immutable; no XML or reader-source JSON was modified by this audit.

## Required row-level input to finish this tranche

The aggregate needs to be materialized as a TSV with, at minimum: table start, raw axis address and direction, helper/call PC, enclosing function, pre-call RAM read PC/address/width/distance, helper argument register or stack slot, argument value provenance, helper axis pointer register, and the matched axis address. This supports a deterministic pass/fail distinction among: proximity-only, helper-argument-confirmed, false association, axis-reversed, conditional table family, and unresolved/computed.
