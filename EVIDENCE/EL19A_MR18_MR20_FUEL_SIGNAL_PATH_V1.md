# WO90273 — Fuel and injector-scheduling signal-path checkpoint V1 (shared-RAM correction)

**Status:** IN_PROGRESS. **Authority:** RECORD_ONLY. No ROM/XML/calibration mutation.

## Transient lookup paths: corrected effective addresses, axes and staging
EL19A calls sub_22C00 for 0x0AC62 at 0x96300 and 0x0ACE2 at 0x9632E in sub_962B8. The helper pointer arguments are Y/R5=0x0F226 and X/R6=0x0F22E, but these identifiers refer to **runtime RAM breakpoint vectors**, not fixed ROM-resident axes: the V21 target crosswalk maps the Y vector to FFFF83FA and X vector to FFFFA074. They are searched as raw byte vectors.

The first/Y query is U8[FFFF859C+8] = U8[FFFF85A4], the known-path floor RPM/400 bucket. The second/X query is a caller-stack byte derived from U16[FFFF8494] using signed/high-byte extraction. This corrects the earlier V1 misread of FFFF84A0: at PC 0x962D8, with GBR=FFFF8494, the effective operand is **U16[FFFF8494]**, not U16[FFFF84A0]. The sibling sub_AC488 caller for 0x0ACA2/0x0AD22 prepares its own stack query from U16[FFFF8494] at 0xAC4A6, with separate caller-specific byte extraction.

The 0x0AC62 and 0x0ACE2 results stage at **FFFF2150+0x920**. The sibling 0x0ACA2/0x0AD22 lookups in sub_AC488 stage at **FFFF2150+0x921**. The prior V1 FFFF2A70/2A72 staging claim is withdrawn. These are internal calculation slots, not demonstrated fuel quantity, AFR or injector pulsewidth.

The four tables are separate instances and calls. The Juke mMTEX1/mMTEX2 names and 4°C units remain donor hypotheses. 0x0AC62 has exact payload copies only in 9AH3E and 9SA1A; 0x0ACE2 has no exact match in the eight-image MR20 cohort. The v22 naming versus DAMOS naming discrepancy is unresolved functionally.

## Shared RPM query provenance
U8[FFFF85A4] is copied from FFFF85CC by the periodic 0x28-byte sub_20DCE snapshot FFFF85C4..FFFF85EB -> FFFF859C..FFFF85C3. The bounded upstream target path sets FFFF85CC=min(U16[FFFF85CE]>>5,255); U16[FFFF85DA] has Mode 01 PID 0x0C scaling of 12.5 RPM/LSB, yielding the known-path relation U8[FFFF85A4]=min(floor(RPM/400),255). This is not a global single-writer or freshness proof: FFFF85CC's complete producer set and any alternate/computed writers remain outside the bounded negative scan, and the periodic mirror need not be simultaneous with each consumer.

## Other target readers
- 0x0EB78 at 0x5FBB4 via sub_22F28, axis 0x1500C, query U8[FFFF851A]. Output is written to FFFF90F0, clamped to at least 1, then stored FFFF90C0. mTKNST and injector effect remain unproven.
- 0x0F0AA at 0x588DE via sub_22EFC, axis 0x0F556. Its eight bytes are zero. Paired 0x0F0F6 and signed 0x8000-centred multiply/scale write function-local GBR state. The zero vector is non-discriminating; mTSATMP must not be promoted.
- 0x105FC at 0x393E4 via sub_22F80, axis 0x0FA42. U16[GBR+0x68] is used only after sequential sub_224EC validity gates; otherwise R6 receives 0xFFFFFFFF. Result is stored GBR+0x88. Exact payload copies occur in 4ME6B and both distinct 14ME6B revisions.
- 0x1061C at 0x623AA via sub_22F80, axis 0x0F982; output is stored at FFFF9072 after separate validity/query logic. It has no MR20 exact payload match and does not inherit 0x105FC donor identity.
- The broad candidate list includes 0x0E7D8, 0x0DF4C, 0x0EB32, 0x0EBF8, 0x0ED64, 0x0F426, 0x0F10E, 0x0E424, 0x0AB62 and 0x0AB72. WO90232 separately establishes 0x0ED64/0x0EDA0/0x0EE68/0x0F01C/0x0F10E as AN27/ECT-query users; their appearance in the original candidate list does not make them fuel tables. Other candidates remain unproven absent their own target reader/query/sink paths.

## Separate injector sink boundary
WO90233 proves U16[FFFF119C+2*channel] is consumed by sub_4A784, staged in FFFF126E, transformed by sub_543CC into FFFF1276 and passed through sub_28794 to ATUII compare registers FFFFF640+2*channel. The producer of FFFF119C remains unknown. None of the candidate lookup outputs here is causally joined to that sink. No table-to-injector pulsewidth, fuel-mass unit or cylinder assignment is claimed.

## Cohort and open boundary
The TSV retains independent hashes and identifiers for EL19A, EL13A, 8W83B, EE310, all five DATs, Qashqai 1TRKH1HN6 and two separate 14ME6B revisions. Qashqai/14ME6B source ZIP hashes are not in the published WO90270 artifact and remain unresolved. EE310 is a 512KiB source-only candidate, not a code-semantic vote. Per-image MR20 code paths, injector timer clock/prescaler/polarity and physical pin/driver endpoint remain open.

Sources: pinned EL19A LST SHA 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; target ROM SHA bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a; WO90232 axis/query report SHA e5c23d359b57ce4aaa12108e787f064b3c5e6826; WO90245 85A4 writer precedence SHA baa89ddbeff270488e1e03583b610c247c6abac1; WO90233 SHA effc6f006c1e4a52389a4fb3567aa313d6ea9d05; WO90228 V14 SHA 60a105d3f9607301b4f68f6f9f2c0272e4c7db5a; joint rail SHA d3779964d24619ab07508d51dfa142cd4bfbda30; Juke leads SHA 8b5db0067e1551eeb6d977523a4c7bfd5e591385; WO90270 artifact SHA adc0393dd80717d7e149204bd39d9a96a2bc066d8967e7ea806bddd5f370787c.

WO90273 remains IN_PROGRESS; table-to-injector joins and per-image code closure remain open.
## MR20 transient-map reader candidates — 2026-12-14

The existing V1 target ledger records exact payload copies for target `0x0AC62` only in 9AH3E and 9SA1A. Their linked CFG rows provide code-side candidate readers:

| Donor image | Table candidate | Call PC / function | Query inputs | Axes | Result staging |
|---|---:|---|---|---|---|
| 9AH3E | `0x0AF6E` | `0xB0EB4` / `0xB0E7E` | `U8[FFFF863C]`; `extu.b(arg_R7)` | `0x102D3`, `0x102DB` | `FFFF3326` |
| 9AH3E | `0x0AFAE` | `0xCF854` / `0xCF81E` | `U8[FFFF863C]`; `extu.b(arg_R7)` | `0x102D3`, `0x102DB` | `FFFF3327` |
| 9SA1A | `0x0B5EC` | `0xBDBCC` / `0xBDB96` | `U8[FFFF861F]`; `extu.b(arg_R7)` | `0x111AB`, `0x111B3` | `FFFF318A` |
| 9SA1A | `0x0B62C` | `0xDCD54` / `0xDCD1E` | `U8[FFFF861F]`; `extu.b(arg_R7)` | `0x111AB`, `0x111B3` | `FFFF318B` |

The CFG register groups these rows with the four EL19A transient maps (`0x0AC62`, `0x0ACA2`, `0x0ACE2`, `0x0AD22`) but does not unambiguously bind each donor table address to one target map. Therefore the rows are recorded as donor-only reader candidates; no query-unit equivalence is claimed. Notably, EL19A's Y query is `U8[FFFF85A4]` while these donors use `FFFF863C` or `FFFF861F`, and the donor second query is an argument-register byte. Those are different raw query sources until their producers and transforms are traced.

Four donor-only rows were added to the TSV. The known injector sink `FFFF119C+2*channel` remains unjoined; these calls only stage at `FFFF3326/3327` or `FFFF318A/B` in the linked context. This does not establish a fuel or injector function.