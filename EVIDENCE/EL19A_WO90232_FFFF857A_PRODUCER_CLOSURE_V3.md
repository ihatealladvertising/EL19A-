# WO90232 — FFFF857A producer closure V3

**Date:** 2026-12-08  
**Work order:** CONTROL/WO90232.md — IN_PROGRESS  
**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Annotated LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## 1. Reuse of closed producer evidence

The open FFFF857A producer item from WO90232 Checkpoints V1/V2 is resolved by target-side evidence already published in:
- CONTROL/WO64841.md, blob d35d6c2c194046e94dd09a9f18981c0cd53610db.
- CONTROL/WO65184.md, blob 58eb54974a924b2dd6906bb8e2c94ccbdc1208b5.
- CONTROL/WO65305.md, blob 5ea179f6e66cfd87b1edebc0cb3dff14511a24b8.
- EVIDENCE/EL19A_WO90228_RESIDUAL_ENDPOINTS_V7.md, blob 40c83b1927ced5ecf4ae3943de4dba90839ceca5.

The target writer is sub_3723C:
1. GBR = FFFF8534.
2. It derives a bounded UWORD total from U16 FFFF1860, U16 FFFF8546 and UWORD FFFF1054+0x68.
3. The first product is shifted right 9 and UWORD-saturated; the second is shifted right 11 and added with UWORD saturation.
4. If total < 0x3C00, query = total * 4 into ROM table 0x10AA4. Otherwise query = total - 0x3C00 into ROM table 0x10A84.
5. sub_22E7C performs the UWORD lookup at 0x372A8. Its return is shifted right 8 and stored as UBYTE FFFF857A at PC 0x372B2. The new-minus-previous query delta is stored at FFFF8548 at 0x372BA.

This confirms the producer chain and the two possible ROM source tables. The producer is a bounded transformed UWORD lookup derived from timer/state inputs. It is not a physical airflow, RPM, Load or percent value on the available target evidence. The earlier donor-only mITANDQH / 1/256 shape comparison remains vocabulary evidence only.

## 2. Consumer join

The FFFF857A byte is used as a raw second query in:
- 0x0A342 / 0x0A382 pair: sub_22C38 at 0x37BF8, X axis vector 0x0DFFA; the same caller also uses RPM-domain U16 FFFF85DA on Y.
- 0x0A552: its two call contexts use the same X-query byte, while the Y query is U16 FFFF85DA with helper-specific ×4 breakpoint comparison.
- Additional consumers are documented in WO90228 V7 / EVIDENCE/EL19A_WO90228_RESIDUAL_ENDPOINTS_V7.md; reuse those exact first-consumer boundaries rather than repeating a new xref census.

For the 0x0A342 caller, the first query U16 FFFF85DA is timer-capture-derived (min(U16[FFFF8596] >> 6, 255)). The older WO64841 report correctly recorded that its RPM meaning was not yet established at that time. WO90228 Checkpoint V8 subsequently supplied the independent target OBD Mode 01 PID 0x0C proof: the handler at 0xB905E..0xB906C computes FFFF85DA × 50 in SAE 0.25 RPM/LSB encoding, proving FFFF85DA = 12.5 RPM/LSB. Thus the producer is timer-capture-based and the physical RPM scale is now target-proven; retain the existing RPM axis treatment on A342/A552.

## 3. Definition disposition

- Keep the 0x0DFFA / 0x0E339 X query domains raw.
- No RPM, airflow, QH, Load or percent conversion is assigned to FFFF857A.
- No XML change is required by this producer closure.
- Do not repeat the closed WO64841 / WO65184 / WO65305 producer or reader searches.

## 4. Remaining WO90232 boundaries

1. FFFF85A4 fixed-0xFF writer candidate: continue only to resolve alternate writers and runtime freshness/precedence; do not turn the known writer into a global constant claim.
2. FFFF84BA versus FFFF84B8: exact source conversion equivalence remains unproven; retain separate query identities.
3. Runtime transient axes FFFF83FA / FFFFA074: producer/value-population closure remains open.
4. Continue the broader sub_22xxx/sub_23xxx consumer census with a source-discovery denominator built from the consumers, not from the existing 181-row crosswalk.
5. Audit the forward/inverse ECT axis formula before a successor XML write.

**Disposition:** FFFF857A's producer is now CLOSED as a raw timer/state-derived lookup output. WO90232 remains IN_PROGRESS; no global axis or consumer completeness claim is made.

## Correction V3.1 — later PID 0x0C proof supersedes older RPM caveat

WO64841's 2026-11-16 statement that FFFF85DA lacked a target RPM conversion was superseded by WO90228 Checkpoint V8 (2026-12-07). The target OBD Mode 01 PID 0x0C handler at 0xB905E..0xB906C encodes FFFF85DA × 50 in SAE 0.25 RPM/LSB, proving FFFF85DA = 12.5 RPM/LSB. Its timer-capture ancestry remains true; the later PID proof resolves its physical domain. This correction preserves, rather than discards, the exact producer lineage.
