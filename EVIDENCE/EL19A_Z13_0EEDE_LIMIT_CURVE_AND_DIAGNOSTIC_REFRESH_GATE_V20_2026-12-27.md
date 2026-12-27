# Z13 0x0EEDE limit-curve mechanics and diagnostic refresh gate — V20
Date: 2026-12-27

## Scope and source identity

Read-only target-side confirmation for Z13, ROM interval 0x05FA70–0x0644B2, using the pinned annotated SH7058 listing:

- ROM: VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.
- Listing archive: EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip.
- Listing member SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

This checkpoint consolidates the target mechanics of curve 0x0EEDE and corrects the caller attribution for the P0443-containing composite diagnostic gate. It does not assign a physical signal, engineering unit, EVAP function, or actuator.

## 1. Curve query and transform

Within sub_5FA70, the routine establishes GBR = FFFF8E54.

At 0x62554–0x62568, the query-source selector is:

- Test U8[FFFF8E8C].
- Test U32[FFFF9234].
- When FFFF8E8C is nonzero and FFFF9234 is zero, select U16[FFFF8F2E] and stage it at FFFF28D4.
- Otherwise, select the retained U16[FFFF8E22] and stage that at FFFF28D4.

The selected word is capped at 0x7F80 at 0x62682. The curve query is then formed as:

    q = UBYTE(min(selected_u16, 0x7F80) >> 7)

At 0x62692, the routine supplies curve 0x0EEDE and axis 0x0E04A to sub_22EFC. That helper is the generic eight-point UBYTE curve reader; it preserves GBR and clobbers R0–R7. The query therefore reaches the helper as an 8-bit index-domain value after the explicit divide-by-128 operation. The older cartography shorthand describing this as a >>5 transform is incorrect.

The helper's UBYTE result is converted to a high-byte fixed-point UWORD by the shift/zero-extension sequence at 0x626A6–0x626AE:

    curve_result_u16 = UBYTE(curve_result) << 8

The result is stored at FFFF28E8 (FFFF2150+0x798) at 0x626B0.

For reference, the target curve bytes are:

    0x0EEDE: [6, 16, 27, 38, 48, 60, 80, 80]

The associated raw axis bytes at 0x0E04A are:

    [0, 4, 8, 12, 16, 20, 28, 40]

These are raw target payloads only. No target engineering-unit conversion has been established.

## 2. Downstream limiter role

The value from FFFF28E8 is not an isolated or dead lookup result. It participates in a series of minimum-selection steps.

At 0x626B2, the instruction uses GBR+0x1AE with GBR=FFFF8E54; the effective address is FFFF9002. It is not FFFF91AE. At 0x626B6, the curve-derived limit is compared with this staged word and the smaller value is selected. The selected minimum is written to FFFF9026 (GBR+0x1D2).

Further min-clamps follow against:

- the local array element addressed through r10 with offset 0x78*4;
- the local array element at offset 0xE2;
- FFFF2150+0x28E;
- GBR+0x1CC = FFFF9000;
- GBR+0x1A8 = FFFF8FFC;
- FFFF2150+0x28.

The final selected cap is stored at FFFF2878 (FFFF2150+0x728) at 0x6273C. FFFF2878 is read again at 0x62A4C in the same routine and participates in a later comparator/branch. This makes the curve-derived cap live in the downstream state calculation.

The routine also forms a centered difference from U16[GBR+0] (FFFF8E54) minus the final selected r5, adds 0x8000, and stores the result at FFFF9032 (GBR+0x1DE) at 0x6275C. FFFF9032 is read at 0x62ADC and compared with another UWORD candidate. Branch selection then writes a selected value to FFFF902A (GBR+0x1D6) at 0x62AEE.

The pinned listing contains no direct reader of FFFF902A. A separate routine's same displacement does not alias it: that routine uses GBR=FFFF9350, so its effective address is FFFF9526. This is a bounded direct-xref result, not proof that no indirect or external consumer exists.

**Target-supported classification:** 0x0EEDE is a live eight-point UBYTE limit/bound curve feeding a multi-stage minimum-selection and state-update path. It is not proven to be an ignition-advance table, cam-position table, or direct actuator command.

## 3. Composite diagnostic gate and the P0443 connection

A corrected listing attribution is important here.

The routine containing the P0443 slot check chain is INT_ATU31_IMI3B, beginning at 0x5F766 and returning at 0x5FA4E. It is not sub_5F5A8. The helper sub_5F5A8 is a separate routine. INT_ATU31_IMI3B calls sub_5FA70 at 0x5FA28.

Within INT_ATU31_IMI3B, the long check sequence from approximately 0x5F8E6 through 0x5F9FA calls shared helpers with multiple selectors. The P0443 slot-38 check is one member of that sequence: selector 0x26 is supplied at 0x5F9D6 and again at 0x5F9E0. It is not the sole predicate.

The routine aggregates the tested helper results into U8[FFFF1054+0x1A5] = U8[FFFF11F9] at 0x5FA08. Any nonzero check result takes the aggregate-to-one path; the all-zero path writes zero. Consequently FFFF11F9 is a composite multi-check status byte. P0443 is one tested predicate among several; the byte must not be labelled as a P0443-only state or purge-inhibit flag.

sub_5FA70 reads FFFF11F9 at 0x60012 and 0x61DEE:

- At 0x60012, the value gates a sub_644FE calculation and related internal status/state updates.
- At 0x61DEE, a value of one takes the branch to 0x61E3E; the delay slot stores r14 to FFFF9258, and r5 is set to one and written as a U32 to FFFF9234 at 0x61E42.

This affects the curve-query refresh choice described in section 1. When FFFF9234 is one, the fresh candidate FFFF8F2E is not selected; the routine retains FFFF8E22. A zero value can permit the fresh candidate only when FFFF8E8C is also nonzero. Thus the DTC aggregate influences whether the lookup input state is refreshed or retained. This is a real target-side diagnostic-to-state-policy connection, but it does not establish EVAP ownership of the curve or its input.

## 4. Donor context and semantic boundary

The strongest donor analogy remains V6 A2L characteristic mTPDNSLIM, described as a maximum purge-rate / purge-concentration limitation table in function KF7-371.1E[15] (“Canister purge control (model based)”). Its A2L conversion definitions use 0.25 factors for both curve and axis.

Applying those donor conversions hypothetically to the target raw payload would create a rising-then-saturating curve, but there is no target-side proof that the target has the same axis domain or units. Do not transfer the donor scaling or symbol as an EL19A label.

Other analogies remain weaker: the Juke VTC candidate does not match the target payload, and the M4R knock/MAF-min alternative has no matching target query or consumer contract. Neither should be promoted.

No direct normal purge-command duty, output pulse width, coil-current feedback, timer channel, GPIO sink, or actuator-driver endpoint has been joined to this curve. P0443's participation in a composite diagnostic gate is insufficient to identify the curve as an EVAP control object.

## 5. Disposition and next discriminator

- High confidence: curve 0x0EEDE is live; its query is the selected FFFF28D4 word capped and shifted right by seven; its UBYTE result is promoted to the high byte of a UWORD; it contributes to a multi-stage minimum/limit selection whose final cap at FFFF2878 is consumed.
- High confidence: the P0443 slot-38 test is one of several predicates in INT_ATU31_IMI3B; their composite result is stored at FFFF11F9 and can force FFFF9234, suppressing fresh-state selection.
- Open: physical signal and source domain of FFFF8F2E / FFFF8E22 / FFFF28D4; physical meaning and units of the lookup axis/ordinate; any EVAP association; and any direct actuator/output connection.
- Not promoted: EVAP/purge label, VTC/cam label, ignition label, or donor scaling.

The next bounded discriminator is the producer/domain contract for the fresh and retained state words feeding FFFF28D4, then a direct comparison against the type of purge-concentration input expected by the V6 donor function. Keep the separate FFFF9072 → FFFF8E28 → FFFF8F2E feedback path distinct from the 0x1061C/0x0F982 interpolator's query path and from the 0x0EEDE lookup itself.

RECORD_ONLY. No ROM bytes, LST, A2L, XML/XDF, calibration definitions, axes/scalings, tooling, zone boundaries, or work-order lifecycle were changed. WO90358 remains IN_PROGRESS; the V23 definition pair remains subject to the V24 release-integration gate.
