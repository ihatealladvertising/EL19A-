# EL19A ATU-II timer writer census — V9 checkpoint

Date: 2026-12-05
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
Pinned annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`
Listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

V9 is an additive, partial writer-census checkpoint. It does not close WO90092 and does not alter ROM, LST, XML, scanner code, or prior V7/V8 evidence.

## 1. Effective-address reconstruction

The following target instruction sequences resolve to the ATU-II channel-0 register addresses, not merely to similar instruction forms:

| PC | Routine | Effective write | Value | Evidence / path |
|---:|---|---|---:|---|
| 0x028E8 | sub_2898 | FFFFF404 / PSCR1 | 0x1F | R2 is formed as FFFFF400 at 0x028D8/0x028E0; routine called by sub_2AA4 |
| 0x02996 | sub_2982 | FFFFF401 / TSTR1 | 0x0B | R2 starts FFFFF440 from ATUII_TCNT1A_W and is adjusted by -0x40; routine called by sub_2AA4 |
| 0x0B8708 | sub_B86C0 | FFFFF404 / PSCR1 | 0x1F | R6=FFFFF440, R2=R6-0x40; gated by FFFF3F3F.bit5 |
| 0x0B870C | sub_B86C0 | FFFFF401 / TSTR1 | 0x0B | Same gated block |
| 0x0246CC | sub_246B4 | FFFFF400 / TSTR1 | 0x73 | R2=FFFFF400; called by sub_246EC |

The instruction-form scan for `mov.b r0,@(4,r2)` returns many unrelated structure writes. Those were not counted as PSCR1 unless the base register was independently proven to be FFFFF400. Similarly, a write to offset 1 was not counted as TSTR1 without proving the same base.

## 2. Reachable setup paths

**Reset/early initialization path:** sub_2AA4 is called at 0x026BE and again through an indirect call at 0x0270A. Within sub_2AA4, sub_2898 writes PSCR1=0x1F; later sub_2982 writes TSTR1=0x0B. This is a concrete ordered path where the divider is configured before channel 0 is started.

**Secondary reinitialization path:** sub_24D98 calls sub_246EC at 0x024D9A. sub_246EC calls sub_243AE (TCNT0/TIOR0/TIER0 setup), then other peripheral setup routines, then sub_246B4 at 0x024718. sub_246B4 writes TSTR1=0x73 at 0x0246CC. The value retains STR0=1, so it starts channel 0, while also selecting other channel start bits. This path does not itself show a PSCR1 write.

**Mode/status-gated setup path:** sub_B86C0 is called from 0x0B7946 and from 0x0B7A1C. It tests FFFF3F3F+1 bit 0x20 at 0x0B86CA–0x0B86CE. When the bit is clear, it writes PSCR1=0x1F then TSTR1=0x0B. When set, it branches around the register setup. This is an additional start/configuration path, not proof of a global final writer.

## 3. Consequences and limits

- All three identified TSTR1 writes set STR0, so all three start TCNT0 when executed.
- Both identified PSCR1 writes set 0x1F (Pφ/32). The reset path and the gated path therefore agree on the divider.
- The secondary reinitialization path writes TSTR1=0x73 but no PSCR1 write was identified in that routine.
- This checkpoint does not yet prove that there are no other alias/computed-address writers, nor that PSCR1 remains unchanged across every runtime mode. The census is instruction- and call-path-based, not a whole-program dynamic execution proof.
- The actual Pφ clock frequency, pin wiring, external event identity and cadence remain unknown. No Hz, RPM or elapsed-time conversion follows from the divider alone.

## 4. FFFF8654 and interrupt freshness

No new conclusion is claimed here. The literal-reference negative and sub_25804 update/gate semantics remain as documented in V8. A complete indexed/GBR/pointer/block-copy/DMA alias audit, first-use initialization proof and cross-interrupt serialization trace are still open.

## 5. Next work

1. Complete the effective-address census for all candidate TSTR1/PSCR1 stores, including the remaining ambiguous instruction forms and any alias paths.
2. Establish whether any runtime path changes PSCR1 after the identified initializations.
3. Complete FFFF8654 alias and block-writer census, startup ordering and first eligible sub_25804 value.
4. Complete INT_ATU02_ICI0A / INT_ATU12_IMI1AE / INT_ATU31_IMI3A / INT_TRAPA62 freshness and interrupt-masking analysis.
5. Keep fitted package, board trace and harness signal as external unknowns pending physical evidence.

## 6. Guardrails

No RPM, Hz, elapsed-time or physical sensor interpretation without independent clock/source/cadence proof. Keep FFFF196C raw UWORD. No XML, ROM, LST, A2L, scanner or production-definition changes. Preserve the six successor-only map/dimension corrections and keep 0x0ADF2 unchanged. WO90091 remains independent and untouched.
