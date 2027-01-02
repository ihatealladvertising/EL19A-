> **Sequencing clarification (V13, 2027-01-02):** the ordered table in §5/§6 is one possible progression-0 → FER → progression-1 execution, not the only possible ordering. Because progression 0 enables SCR1.RIE at `0x2BED2` before committing progression 1 at `0x2BFDE`, selected-startup SCI1 priority 9 can allow the FER ISR to pre-empt between those writes. In that case E0.bit6 can be set while the progression word is still 0, after which the suspended progression-0 branch commits 1. See `EL19A_SCI1_FER_LATCH_CLEAR_AND_PROGRESSION0_PREEMPTION_WINDOW_V13_2027-01-02.md`. The PC1/RxD1 identity and opposite PCDR sample conditions in this V12 note remain valid.


# PCDR_W.bit1 / PC1-RxD1 framing-error qualifier and Path-B progression-1 latch — V12 (2027-01-02)

## Scope and disposition

This report closes the static register-identity and branch-condition discriminator between the progression-0 PCDR gate, the SCI1 framing-error latch producer, and the progression-1 consumer.

Target: stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB.  
Target SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
Pinned listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`.  
Listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

**Disposition: RECORD_ONLY.** Static ROM and official MCU-manual reconciliation only. No live ECU, bus, J2534, pin/SFR/RAM measurement, boot-mode, erase, write, or programming operation. This report does not claim an actual pin level, framing error, interrupt, latch transition, accepted message, or flash handoff. Full flash chain remains NO-GO.

## 1. Hardware identity: PCDR_W.bit1 is the PC1/RxD1 input sample

The SH7058 manual defines:
- `PCIOR` at `FFFFF73A`: Port C I/O direction; bit 1 is PC1IOR. Zero selects input, one selects general output.
- `PCCR` at `FFFFF73C`: Port C function control; bit 2 is PC1MD. The value 1 selects the alternate `RxD1` input function on PC1.
- `PCDR` at `FFFFF73E`: Port C data; bit 1 is PC1DR.

The selected f501 startup writes these values in `sub_258A4`:
- `0x258E2`: `PCDR_W = 0x0015`
- `0x258E4`: `PCIOR_W = 0x0015`
- `0x258E8`: `PCCR_W = 0x0055`

A second selected-startup path repeats them in `loc_25966`:
- `0x25984`: `PCDR_W = 0x0015`
- `0x25986`: `PCIOR_W = 0x0015`
- `0x2598C` delay slot: `PCCR_W = 0x0055`

Consequences:
1. `PCIOR_W=0x0015` leaves bit 1 clear, so PC1 is not configured as a general output.
2. `PCCR_W=0x0055` sets `PC1MD` (bit 2), selecting `RxD1` on PC1.
3. The SH7058 manual says a PCDR read for a non-general-output PC1 returns the pin state. Thus the target's read of `PCDR_W.bit1` is an input/pin sample from the MCU's PC1/RxD1 receive function, not a software-owned state flag.
4. The preceding `PCDR_W=0x0015` writes zero to bit 1 of the data latch. That does **not** force later bit-1 reads to zero in this input/peripheral configuration; the read returns the pin state.

The bounded target register census and the slot-41 audit also identify two PCDR read-back/write sites in `loc_3B740` (`0x3B796` and `0x3B8D8`). Each writes back the value just read, so neither changes bit 1. No ordinary PC1 output-mode write is identified in this resolved startup/access set. This is not a universal exclusion of every computed-pointer or external configuration possibility; the selected startup's explicit PCCR/PCIOR writes are the direct positive evidence used here.

No board net, harness conductor, ECM connector terminal, signal source, voltage, polarity-to-vehicle-function, or live PC1 level is established.

## 2. Progression 0: sampled PC1/RxD1 high condition arms the receive path

In `sub_2BEAC`:
- `0x2BEB4` reads `U32[FFFF8224]`.
- When it equals zero, the routine reads `U16[FFFFF73E]` at `0x2BEBE`.
- `0x2BEC2` tests mask `0x0002`.
- `BF loc_2BECA` at `0x2BEC4` takes the SCR update path when the tested bit is set. A clear sample exits without that update.
- `0x2BECE` executes `OR #0x50` on SCR1; the store is in the delay slot at `0x2BED2`.
- With the SH7058 SCR map, this mask sets RIE (bit 6) and RE (bit 4), enabling receive/error interrupts and the receiver.
- The routine then commits `U32[FFFF8224]=1` at `0x2BFDA–0x2BFDE`.

Accordingly, the progression-0 gate is a sampled **PC1/RxD1 bit value of 1**. The code does not establish why the input is 1, how long it remains there, or whether it is observed during an actual execution.

## 3. SCI1 FER helper: sampled PC1/RxD1 low condition sets E0.bit6

The SCI1 ERI1 and RXI1 vector entries both point to `INT_SCI1_RXI1` at `0x2B82C`. Its first subroutine call is `sub_2B88A` at `0x2B83E), before the later parser-state checks.

`sub_2B88A` performs the following qualified sequence:
1. Reads SCI1 SSR1 at `FFFFF00C`.
2. Requires `SSR1 & 0x38 != 0`; this is the aggregate ORER/FER/PER status test.
3. Rereads SSR1 and requires bit 4 set. The SH7058 manual names SSR1 bit 4 **FER**, the framing-error flag.
4. Reads `PCDR_W` at `FFFFF73E`, then tests bit 1.
5. If PCDR bit 1 is set, it branches around the latch setter. If PCDR bit 1 is clear, it clears `FFFF82E3.bit0` at `0x2B8B4` and sets `FFFF82E0.bit6` using `OR.B #0x40` at `0x2B8B8`.

The resulting E0.bit6 setter condition is therefore **SSR1.FER=1 AND PC1/RxD1 sample=0**. The first aggregate status test is also satisfied when FER is set, but it is retained here because the target explicitly executes it.

The E0.bit6 write occurs before the handler's later parser-state checks. It is not contingent on a valid or accepted Path-B packet. The same ISR may subsequently continue or skip the ordinary parser according to its independent phase, `FFFF8212`, and E3 bit gates; that parser question is separate from the already-completed E0.bit6 RMW.

## 4. Manual context: consistent with a break/low-qualified receive check

The Renesas manual states that FER indicates an asynchronous framing error (including a zero stop-bit condition). It also describes reading the RxD pin after a framing error to distinguish a break condition; during break, the RxD input is held low.

That hardware behavior makes the target's sequence—FER set, then PC1/RxD1 sampled as zero—**consistent with a break/low-qualified receive-line check**. It is a useful interpretation of why the firmware samples RxD after testing FER.

This remains an interpretation of the software structure, not proof of:
- a break signal on this vehicle;
- the external circuit or device connected to PC1;
- any actual zero/one voltage or line transition;
- whether the ECU saw a break, a malformed stop bit, or another condition that set FER;
- an intended diagnostic protocol or authentication meaning.

The strongest target-level statement remains the literal condition pair: FER set and PCDR bit 1 clear.

## 5. Progression 1: latch consumer, not a second PCDR sample

When `U32[FFFF8224]==1`, `sub_2BEAC`:
- tests `FFFF82E0.bit6` at `0x2BEDA–0x2BEDE`;
- if bit 6 is clear, returns without advancing the progression word;
- if bit 6 is set, clears it at `0x2BEEA`, resets the progression counter byte `FFFF82E5`, performs the associated status/setup updates, and commits `U32[FFFF8224]=2` at `0x2BFDE`.

**This progression-1 branch does not read PCDR_W.** Its input is the RAM latch that the SCI1 FER helper can set. Therefore the correct static decomposition is:
- PC1/RxD1 is sampled in progression 0 to arm progression 1;
- a later SCI1 ERI/RXI entry can set E0.bit6 when FER and the opposite PC1 sample qualify;
- a subsequent eligible `sub_2BEAC` invocation consumes E0.bit6 and advances progression 1→2.

The code establishes those conditional gates and their order in the state machine. It does not establish the actual timing between the receive interrupt and the next progression-1 consumer call.

Progression 2 has its own later PCDR bit-1 test; do not misattribute that separate sample to progression 1.

## 6. Combined static sequence and remaining boundary

| Step | Static prerequisite | Result |
|---|---|---|
| A | Slot-41 service reaches `sub_2BEAC`; progression word is zero; PC1/RxD1 sample is 1 | SCR1 RIE+RE set; progression word becomes 1 |
| B | SCI1 ERI/RXI handler enters; SSR1.FER is set; a later PC1/RxD1 sample is 0 | E3.bit0 cleared; E0.bit6 set |
| C | A later `sub_2BEAC` call observes progression word 1 and E0.bit6 set | E0.bit6 cleared; progression word becomes 2 |

The two PCDR samples are opposite logical values, but this does **not** prove a measured high-to-low transition occurred. They are independent conditional reads in different code paths. No signal trace, interrupt invocation, or timestamped event ordering is present.

Existing scheduler qualification also remains: `loc_2B380` reaches its `sub_2BEAC` call through ATU31 callback slot index 41; the earliest counter-derived eligibility is the tenth actual `INT_ATU31_IMI3A` handler entry after the selected startup initialization, not a wall-clock time. No actual tenth handler entry or slot-41 callback is observed.

The static RIE bootstrap and E0.bit6 source are now connected, but downstream accepted-message, target RAM image, valid kernel, handler installation, and dynamic `0x4B34` execution are not proven. Full flash chain remains **NO-GO**.

## Source anchors

### Target evidence
- `EL19A_PATH_B_ATU31_FIRST_SLOT41_GATE_AUDIT_V1_2027-01-01.md`, V2/V3 addenda: ATU31 callback ancestry, progression-0/1/2 gates, selected-startup Port C writes, PCDR read-back writer set.
- `EL19A_SCI1_RIE_EARLY_BOOTSTRAP_VIA_SUB2BEAC_PROGRESS0_V11_2027-01-02.md`: corrected SCR mask and progression-zero RIE setter.
- `EL19A_PATH_B_FFFF82E0_BIT6_FIRST_SEED_SCI1_ERROR_LATCH_V3_2027-01-01.md`: shared ERI1/RXI1 vector entry and exact `sub_2B88A` FER/PCDR/E0.bit6 sequence.
- `EL19A_PATH_B_FFFF8220_PHASE_PRODUCER_RECONCILIATION_V1_2026-12-31.md`: progression-1 consume and progression-2 phase gates.
- `INDEX/sh7058_mmio_census.tsv`: target PCCR/PCDR SFR address and access census.

### MCU hardware reference
Renesas, *SH-2E SH7058 F-ZTAT Hardware Manual*, Rev. 3.00 (09/04), document REJ09B0046-0300H:
- §21.3.6, printed p.757: PCIOR and PC1 direction.
- §21.3.7, printed pp.758–759: PCCR and PC1MD / RxD1 selection.
- §22.4.2, printed p.809: PCDR and pin-state read semantics.
- SCI section, printed p.478: SSR1.FER meaning.
- SCI receive/break detection flowchart, printed p.497: RxD pin sampling after framing error to detect break.
- Official document: https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual?language=ja&r=1054746

**Final disposition: RECORD_ONLY.** PC1/RxD1 identity and the required opposite PCDR sample conditions are statically established. Actual levels, events, progression transitions, accepted messages, RAM kernel validity, and `0x4B34` invocation remain unobserved. Full flash chain NO-GO.
