# WO90273 — Fuel and injector-scheduling signal-path checkpoint V1

**Status:** IN_PROGRESS. **Authority:** RECORD_ONLY. No ROM/XML/calibration mutation.

## Transient map naming/query discrepancy
EL19A directly reads 0x0AC62 at 0x96300 and 0x0ACE2 at 0x9632E through sub_22C00. They are distinct 8×8 UBYTE tables sharing raw axes 0x0F22E and 0x0F226. The caller sets GBR=FFFF8494, but the actual UWORD read is base+0x0C, i.e. **FFFF84A0**; this is the first query and enters signed/high-byte arithmetic. The other query is U8[FFFF85A4], an RPM bucket. Output values are staged in the FFFF2A70 neighbourhood. Separate duplicate-payload instances 0x0ACA2 and 0x0AD22 must remain separate addresses.
The Juke mMTEX1/mMTEX2 names and 4°C units remain donor hypotheses. 0x0AC62 has exact payload copies only in 9AH3E and 9SA1A; 0x0ACE2 has no exact match in the eight-image MR20 cohort. Neither output has been joined to the proven ATUII injector compare path. Therefore the V22 label versus donor-name discrepancy is not settled by these lookups.

## Other target readers
- 0x0EB78 at 0x5FBB4 via sub_22F28, axis 0x1500C, query U8[FFFF851A]. Output is written to FFFF90F0, clamped to at least 1, then stored FFFF90C0. mTKNST and injector effect remain unproven.
- 0x0F0AA at 0x588DE via sub_22EFC, axis 0x0F556. Its eight bytes are zero. Paired 0x0F0F6 and signed 0x8000-centred multiply/scale write function-local GBR state. The zero vector is non-discriminating; mTSATMP must not be promoted.
- 0x105FC at 0x393E4 via sub_22F80, axis 0x0FA42. U16[GBR+0x68] is used only after sequential sub_224EC validity gates; otherwise R6 receives 0xFFFFFFFF. Result is stored GBR+0x88. Exact payload copies occur in 4ME6B and both distinct 14ME6B revisions.
- 0x1061C at 0x623AA via sub_22F80, axis 0x0F982; output is stored at FFFF9072 after separate validity/query logic. It has no MR20 exact payload match and does not inherit 0x105FC donor identity.
- 0x0E7D8, 0x0DF4C, 0x0EB32, 0x0EBF8, 0x0ED64, 0x0F426, 0x0F10E, 0x0E424, 0x0AB62 and 0x0AB72 remain unclosed candidates.

## Separate injector sink boundary
WO90233 proves U16[FFFF119C+2*channel] is consumed by sub_4A784, staged in FFFF126E, transformed by sub_543CC into FFFF1276 and passed through sub_28794 to ATUII compare registers FFFFF640+2*channel. The producer of FFFF119C remains unknown. None of this checkpoint's new table results is causally joined to that sink. No table-to-injector pulsewidth, fuel-mass unit or cylinder assignment is claimed.

## Cohort and open boundary
The TSV retains independent hashes and identifiers for EL19A, EL13A, 8W83B, EE310, all five DATs, Qashqai 1TRKH1HN6 and two separate 14ME6B revisions. Qashqai/14ME6B source ZIP hashes are not in the published WO90270 artifact and remain unresolved. EE310 is a 512KiB source-only candidate, not a code-semantic vote. Per-image MR20 code paths, injector timer clock/prescaler/polarity and physical pin/driver endpoint remain open.

Sources: pinned EL19A LST SHA 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549; WO90233 SHA effc6f006c1e4a52389a4fb3567aa313d6ea9d05; WO90228 V14 SHA 60a105d3f9607301b4f68f6e9f2c0272e4c7db5a; joint rail SHA d3779964d24619ab07508d51dfa142cd4bfbda30; Juke leads SHA 8b5db0067e1551eeb6d977523a4c7bfd5e591385; WO90270 artifact SHA adc0393dd80717d7e149204bd39d9a96a2bc066d8967e7ea806bddd5f370787c.

WO90273 remains IN_PROGRESS; table-to-injector joins and per-image code closure remain open.