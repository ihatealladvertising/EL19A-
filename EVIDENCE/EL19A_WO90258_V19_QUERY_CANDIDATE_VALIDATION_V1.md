# WO90258 — V19 pre-call RAM-hit candidate validation V1

**Disposition:** RECORD_ONLY validation of the user-supplied candidate list against the pinned target instructions. This is Population-B callsite reconciliation and an A/B discovery lead register, not a change to the 158-axis denominator and not an XML promotion.

## Pinned inputs

- Target ROM: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- LST: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`.
- LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- V19 XML blob checked: `298ae400e65e28c5b93fc052a8fae1bfcb9b3835`.

## Method

For each listed PC, the callsite was reconstructed from the actual target instructions immediately before the call and its SH-2 delay slot. The helper implementation was then inspected to identify where the query argument is consumed:

- `sub_22B44`, `sub_22B7C`, `sub_22C00`, and `sub_22DA8` search the R7 first query against the R5 axis; the second query comes from the caller stack and is searched against R6.
- `sub_22EFC` takes R4=table/vector, R5=axis base, R6=query.
- Target row-major table indexing uses R5 as row/Y and R6 as column/X. Thus for the two-query helpers above, R7 is the Y/R5 query and the stack argument is the X/R6 query. Do not infer this mapping from which RAM address happened to be read in the pre-call window.
- A raw pre-call read is not accepted as a lookup argument unless the actual effective value is copied into R7, the designated stack argument, or R6 as required by that specific helper.

## Results

The row-by-row matrix is in `EVIDENCE/EL19A_WO90258_V19_QUERY_CANDIDATE_VALIDATION_V1.tsv`.

**FFFF85B8 (AN27 NTC):** The supplied `0x0EBD8 @ 0x4DB0C` association is not direct. `FFFF84B8` is copied to R5 in the delay slot of the earlier `sub_22DF8` call at `0x4DACE` on ROM base `0x0EBC8`. The later `0x0EBD8` call at `0x4DB0C` receives `U8[FFFF849A]` in R6. Therefore preserve `0x0EBC8` as a separate reachable lookup; do not call `0x0EBD8` a direct FFFF84B8 query axis.

**FFFF85A9 (25 RPM/LSB):** The direct calls to `0x0E7B8` and `0x0F014` are confirmed: `sub_22EFC` receives FFFF85A9 in R6 against axes `0x0E27D` and `0x0E285`. The `0x0B212 @ 0x77CAA` entry is false for FFFF85A9; that call receives FFFF85A4 in R7.

**FFFF85A4 (50 RPM/LSB):**
- Confirmed against Y/R5 axes `0x0F54E` for `0x0AB62`/`0x0AB72`; against Y/R5 `0x0E0BE` for `0x0B012`/`0x0B112`/`0x0B212`; and against Y/R5 `0x0F226` for the four transient maps.
- Confirmed against one-dimensional axes `0x0E12C` (`0x0EA5C`) and `0x0F186` (`0x0F176` conditional table family).
- The supplied associations of FFFF85A4 to X/R6 axes `0x0F552` (AB62/AB72), `0x0E0E2` (B012/B112/B212), and `0x0E5C8` (AFF2) are reversed. The second query to those X/R6 axes is carried on the caller stack and has a different source.
- The supplied ADF2 association to Y=`0x0F4AE` is confirmed by target call registers, but it conflicts with V19's existing query-to-axis labels: the target passes FFFF85A4 to R5/Y=`0x0F4AE`, while the second, FFFF8494-derived stack query goes to R6/X=`0x0F4CA`. The V19 label currently puts FFFF85A4 on X=`0x0F4CA`. This is a V20 correction candidate, not an XML edit in this WO.
- The same call path also reaches map `0x0AF72` at `0xAE928` using the same FFFF85A4 first query, Y=`0x0F4AE`, and X=`0x0F50A`. This was not in the supplied list.
- A separate call to `0x0A452` at `0xAEE4C` was found in the same AEE10 routine. FFFF85A4 goes to R7/first query against R5/Y=`0x0F576`; FFFF84BA is passed via stack against R6/X=`0x0F57E`. This conflicts with the current V19 query-to-axis descriptions for A452 and requires reconciliation with the existing sensor trace before any definition change.
- At `0x5AE88`, the FFFF85A4 query can select any of `0x0F16E`, `0x0F17E`, `0x0F176`, `0x0F18E`, `0x0F19E`, or `0x0F196` depending on mode/status branches. `0x0F176` is not the only reachable ROM table.

## Population disposition

- Treat the supplied list as candidate input, not a final axis-hit matrix.
- Preserve Population B's 158-axis denominator and attach these verified results as callsite-level validation/errata.
- Feed additional reachable roots `0x0EBC8`, `0x0AF72`, the conditional `0x0F16E/0x0F17E/0x0F18E/0x0F19E/0x0F196` family, and the `0x0A452` input/query mismatch into Population A/B reconciliation.
- No cross-ROM comparison was used to discover any item. No XML or reader-source JSON was edited.
- The matrix does not imply physical-unit promotion: the 50 RPM/LSB source is already established for FFFF85A4, but V20 axis direction and current V19 query metadata must be reconciled per callsite. Retain unresolved/conflicting assignments rather than silently swapping XML axes.

