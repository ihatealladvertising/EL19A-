# EL19A Tier 3 Shared-Axis 4x4 Candidates

**Status:** CANDIDATES RECORDED — SEMANTICS UNRESOLVED  
**Target:** EL19A `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N  
**Scope:** Five reported 4×4 UBYTE objects with shared axes at `0xE002`; no direct target-reader hit established for these five addresses.

## Candidate set

| Address | Current evidence | Candidate disposition |
|---|---|---|
| `0xFB32` | Reported 4×4 UBYTE; exact payload match across three related ROMs; VQ40 donor xref at `0xFB32` associates with a coolant axis at `0xF946` (degC ×8). | Retain as a separate generic candidate; donor coolant association is not EL19A semantic proof. |
| `0xEB11` | Reported 4×4 UBYTE; exact payload match across three related ROMs; VQ40 donor label “Idle speed floor – vs coolant (AT)” reported, but donor usage/transfer is unverified. | Generic binary-pattern candidate. |
| `0x105CC` | Reported 4×4 UBYTE; exact payload match across three related ROMs; donor xref is payload-similarity evidence at a different address. | Generic binary-pattern candidate. |
| `0xBE96` | Reported 4×4 UBYTE; exact payload match across three related ROMs; donor xref is payload-similarity evidence at a different address. A competing geometry interpretation (8×1 UWORD) remains to be excluded. | Generic candidate; geometry caveat retained. |
| `0xF823` | Reported 4×4 UBYTE; exact payload match across three related ROMs; donor xref is payload-similarity evidence at a different address. | Generic binary-pattern candidate. |

## Shared structural evidence (reported)

- Each object is reported as 4×4 UBYTE, with X and Y both referencing `0xE002`.
- Payloads are reported verbatim-identical in 3/3 related ROMs.
- Four objects (`0xEB11`, `0x105CC`, `0xBE96`, `0xF823`) are reported to have a binary-switching pattern in which one value occupies approximately 14/16 cells.
- The two exceptional-cell coordinates have not been extracted or compared. No raw 16-byte payload dump for all candidate addresses and all three ROMs was available in this review.
- No direct EL19A target-reader hit was established for these five addresses in the reviewed scanner `tables.tsv`/`calls.tsv` evidence. The two references to axis extent `0xFB22–0xFB31` end immediately before `0xFB32`; they are not reads of the `0xFB32` candidate.

## Axis interpretation guardrail

The target-side A0E2 trace confirms that `0xE002` is used as one axis of an active 4×4 lookup, but its query producer and physical domain remain unresolved. Explorer metadata displays an `x*0.78125` transform for `0xE002`; related target work orders explicitly state that this conversion is not independently established as a target-side physical-unit conversion. Do not assign throttle percentage or another physical unit to these candidates on this basis.

## Required next evidence

1. Obtain raw 16-byte payloads for each candidate from each of the three related ROMs.
2. Compare exceptional-cell coordinates within and across the four binary-pattern candidates.
3. Confirm `0xBE96` geometry against the alternative 8×1 UWORD interpretation.
4. Seek candidate-specific target reader/call evidence before assigning function or promoting XML names/units.

## Disposition

Record all five as **provisional structural candidates only**. Do not promote them to named calibration definitions, assign physical units, or infer active runtime use from cross-ROM equality or donor labels. `0xFB32` remains a separate lead from the four binary-pattern candidates.

No XML calibration definitions or scanner/tooling changes are implied by this record.
