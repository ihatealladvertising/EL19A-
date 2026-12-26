# EL19A f501 ROM cartography — FFFF9916 source-block progression (V12)

Date: 2026-12-26  
Disposition: RECORD_ONLY / endpoint-inward progression, first source-block pass. This is a bounded follow-through from known P212x/P2135/APS consumers and their snapshot aliases. It is not a whole-RAM writer census, physical sensor assignment, or complete decoding of the FFFF9916 structure.

Target: VERSA f501.bin, 1 MiB, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Pinned listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## 1. Executive result

The source block at FFFF9916 is a mixed runtime state/handoff area, not one sensor acquisition record and not a single-producer structure.

This pass found three distinct feed classes:

1. **Service-record selector writes:** sub_B0A5C takes a selector byte and data byte from the FFFF2F00 workspace and places selected byte values into offsets within the FFFF9916 block. The fields around +0x09 through +0x10 are not all the same kind of signal.
2. **ATU31 interrupt-driven state assembly:** INT_ATU31_IMI3A calls sub_209A6. Under status gates, sub_209A6 walks a 62-entry function-pointer group at ROM 0x21760. Five consecutive entries, 0x217C0–0x217D0 (indices 24–28), invoke a coherent bundle of functions that assemble or derive FFFF9916 fields +0x12 through +0x22.
3. **TRAPA62 acquisition and snapshot:** INT_TRAPA62 samples ADC results into FFFF2CAC and FFFF2CAE, then calls sub_20DCE. That separate routine copies 0xB7 bytes from FFFF9916 to FFFF9860 and subsequently dispatches its own 122-entry callback list at 0x2187C.

The two interrupt-side pathways are distinct. The 62-entry group is inside sub_209A6 called from INT_ATU31_IMI3A; it is not the 122-entry callback list executed by sub_20DCE. Shared RAM state links the paths, but the current static evidence does not establish same-cycle ordering, freshness, or physical sensor identity.

## 2. The source/snapshot relationship

sub_20DCE copies source bytes FFFF9916..FFFF99CC to destination FFFF9860..FFFF9916, same offset, for 0xB7 bytes. The monitor-visible words are therefore snapshot aliases of source-side RAM, not separate acquisition values.

Relevant aliases:

| Source field | Snapshot alias | Existing monitor / control use |
|---|---|---|
| FFFF991C (+0x06) | FFFF9866 | P2122/P2123 monitor operand; direct source writer still unresolved |
| FFFF9920 (+0x0A) | FFFF986A | P2127/P2128 monitor operand; individual byte writes found in service-selector path |
| FFFF9926 (+0x10) | FFFF9870 | P2135-related vector field; one byte writer found in service-selector path |
| FFFF9928 (+0x12) | FFFF9872 | P2135-related word; derived by sub_6502C |
| FFFF992A (+0x14) | FFFF9874 | P2135-related word; selected/retained by sub_685A6 |
| FFFF992C (+0x16) | FFFF9876 | Related range/threshold word produced in sub_65174 |
| FFFF992E (+0x18) | FFFF9878 | Normalized APS-like value from sub_65174, consumed by pedal-progression/blend path |
| FFFF9930 (+0x1A) | FFFF987A | Derived byte from sub_654DC |

This is a shared snapshot neighborhood, not proof that every field represents the same physical component or sampling event.

## 3. Upstream task hub: INT_ATU31_IMI3A and sub_209A6

The alternate VBR vector slot at 0x201E4 points to INT_ATU31_IMI3A at 0x2040C. The interrupt handler calls sub_209A6 at 0x20854.

sub_209A6 inspects status byte FFFF8641 and dispatches several separate function-pointer groups. The group at 0x21760 has 62 entries (0x21760..0x21858), selected conditionally by the status path around loc_20C38. Its loop loads each BE32 function pointer, calls the target, advances the index, and repeats until the 62 entries have been visited.

Five adjacent entries in that group are particularly informative:

| ROM pointer entry | Table index | Target | Source-block role established in this pass |
|---|---:|---|---|
| 0x217C0 | 24 | loc_687DC | Writes FFFF9932 and FFFF9934 using FFFF2CAC and FFFFB2E2, with ROM bounds at 0x91C2/0x91C6 |
| 0x217C4 | 25 | loc_64BDC / sub_64BE6 | Writes FFFF9936 and FFFF9938 using FFFF2CAE and FFFFB2E4 |
| 0x217C8 | 26 | loc_64CC4 | Runs state calculations including sub_6502C and sub_65174; writes FFFF9928, FFFF992C and FFFF992E |
| 0x217CC | 27 | loc_68324 | Runs sub_685A6, which selects/retains FFFF992A from state and nearby source-block values |
| 0x217D0 | 28 | loc_654C8 | Runs sub_654DC; derives FFFF9930 from FFFF9928 and FFFF992A |

This is a real scheduled/interrupt-side task bundle: adjacent dispatch entries feed different fields of the same source block. It does not mean that all fields share one input, one physical sensor or one conversion model.

### 3.1 ADC sample inputs used by the task bundle

INT_TRAPA62 separately calls sub_2AA64 with two selectors and stores scaled results:

- Selector 7: sub_2AA64 selects ADC0 result register ADDR7 at FFFFF80E. INT_TRAPA62 zero-extends the returned word, shifts right six bits, and stores U16 at FFFF2CAC (PC 0x25388).
- Selector 0x16: sub_2AA64's second ADC-group branch selects ADDR14 at FFFFF824, controlled by the ADCSR1/ADCR1 register block at FFFFF838/FFFFF839. The caller shifts the returned word right six bits and stores U16 at FFFF2CAE (PC 0x25398).

These are register/result-channel identifications only. No connector pin, sensor name, voltage conversion or engineering unit is assigned.

The source chains now established are:

- ADC0 ADDR7 result -> FFFF2CAC -> loc_687DC -> FFFF9932 / FFFF9934.
- ADC1-group ADDR14 result -> FFFF2CAE -> sub_64BE6 -> FFFF9936 / FFFF9938.

Because these writes happen in the TRAPA62 interrupt routine while the consumers are dispatched from INT_ATU31_IMI3A, the relationship is a shared-RAM cross-interrupt handoff. A static trace does not tell us which interrupt runs first in every mode or how fresh each sample is when consumed.

## 4. Field-level producer disposition

### 4.1 Service-selector fields

sub_B0A5C uses FFFF2F5C as a selector and FFFF2F5D as the byte payload, then writes selected bytes within the FFFF9916 block. In the observed branch family:

- selector 0x20 writes byte +0x09 (FFFF991F);
- selector 0x21 writes byte +0x0A (FFFF9920);
- selector 0x30 writes byte +0x0B (FFFF9921);
- selector 0x31 writes byte +0x0C (FFFF9922);
- selector 0x32 writes byte +0x0D (FFFF9923);
- selector 0x40 writes byte +0x0E (FFFF9924);
- selector 0x41 writes byte +0x0F (FFFF9925);
- selector 0x42 begins the next branch at +0x10 (FFFF9926).

This is a selector-addressed service-record update surface. It should not be described as an ADC vector or a redundant sensor pack. The producing transport/service caller and external source identity remain a separate boundary.

### 4.2 Derived engine-state fields

- **FFFF9928 (+0x12):** sub_6502C compares signed/normalized values from FFFF9936 and FFFF9932, applies nonnegative fallback handling and mode/status branches, and writes its selected result to FFFF9928. It is a derived state word.
- **FFFF992A (+0x14):** sub_685A6 chooses between FFFF9920 and values from FFFF9932/FFFF9936 based on state at FFFF1E63, then conditionally retains/writes the selected word. It is a state-selection/retention value, not established as a raw acquisition result.
- **FFFF992C (+0x16):** sub_65174 writes a related range/threshold word from its operating-state and calibrated calculation path.
- **FFFF992E (+0x18):** sub_65174 writes a normalized APS-like value. Its independent operational consumer uses snapshot FFFF9878 through pedal-progression curves 0x10206 and 0x10CC2, axis 0x109B4 and Q15 blend map 0x0C3D6, with results staged toward internal pedal demand at FFFF1000. This is a confirmed bridge between the snapshot source block and normal-control pedal-demand processing; do not assign physical percent or voltage units from this trace.
- **FFFF9930 (+0x1A):** sub_654DC reads FFFF9928 and FFFF992A, selects the larger UWORD, multiplies by ROM UWORD 0x505B, takes the high word and saturates to 0xFF before storing one byte. This is a derived byte used by the related snapshot/P2135 field path.

### 4.3 ADC-derived words

- **FFFF9932 (+0x1C):** loc_687DC stores a signed difference based on U16 FFFF2CAC and U16 FFFFB2E2.
- **FFFF9934 (+0x1E):** loc_687DC also stores the U16 FFFF2CAC sample value.
- **FFFF9936 (+0x20):** sub_64BE6 stores the difference between twice U16 FFFF2CAE and U16 FFFFB2E4.
- **FFFF9938 (+0x22):** sub_64BE6 stores twice U16 FFFF2CAE.

These are conditioned/calculated values. ADC channel assignment is known from register addresses; physical pin and sensor identities are not.

### 4.4 Open field: FFFF991C

FFFF991C (+0x06), mirrored to FFFF9866 and used by P2122/P2123, remains the important open source-side field.

The corrected static RAM xref did not provide a direct fixed-address writer for this field. A bounded review of the known dynamic/indexed writer candidates did not resolve a computed store to +0x06. This is a bounded negative only: it does not exclude a dynamic pointer alias, an unindexed copy, a hardware/interrupt handoff or a writer outside the reviewed candidate set.

Do not infer its producer from the adjacent APP/ETC fields. The next targeted hop should specifically resolve any computed or bulk-copy writer capable of reaching FFFF991C.

## 5. Separate dispatch layers — corrected architecture map

Keep these two paths distinct:

### ATU31 interrupt-side task fanout

    VBR 0x201E4
        -> INT_ATU31_IMI3A (0x2040C)
        -> sub_209A6 (called at 0x20854)
        -> status-gated callback groups
        -> 62-entry group at ROM 0x21760
        -> indices 24–28 at 0x217C0–0x217D0
        -> FFFF9916 derived-state fields

### TRAPA62 acquisition and periodic snapshot/callback layer

    VBR 0x200FC
        -> INT_TRAPA62 (0x25004)
        -> sub_2AA64 selectors 7 and 0x16
        -> FFFF2CAC / FFFF2CAE
        -> sub_20DCE
        -> 0xB7-byte FFFF9916 -> FFFF9860 copy
        -> separate 122-entry callback list at ROM 0x2187C

The two paths share RAM and functions may observe values produced by the other path. This trace has not established a universal phase order or exact producer-to-consumer latency. The 62-entry callback group at 0x21760 must never be merged with the 122-entry list at 0x2187C.

## 6. Updated endpoint-inward route map

The current route from known DTC endpoints now extends upstream as follows:

    P212x / P2135 monitor operands in FFFF9860
        <- same-offset snapshot copy
        <- mixed source block FFFF9916
        <- service-selector writes + ATU31 state-task bundle
        <- ADC0 ADDR7 / ADC1-group ADDR14, state RAM and ROM bounds
        <- separate TRAPA62 acquisition and INT_ATU31 task dispatch

The APS side offers an independent branch:

    sub_65174 -> FFFF992E -> snapshot FFFF9878
                              -> pedal-progression/blend maps
                              -> internal pedal demand at FFFF1000

This is the first strong endpoint-inward convergence from the P212x/P2135 monitor neighborhood to the normal-control pedal-demand route. It is still a software-state connection, not a proof that the diagnostic operands are the same physical APP tracks.

## 7. Next hops and stop boundary

Recommended next order:

1. **Resolve FFFF991C (+0x06):** review computed pointer stores/copies and the specific producer/callback population that can reach this byte. Keep the search bounded; do not repeat the full RAM xref.
2. **Trace service-selector origin:** follow the caller that supplies FFFF2F5C/FFFF2F5D and identify the concrete request/record ingress. Do not assign CAN/SCI peer meaning by proximity.
3. **Map ADC14/ADC7 shared consumers:** list only the existing first consumers of FFFF2CAC/FFFF2CAE; determine whether the samples feed other control/monitor functions and whether any second branch converges on the same source.
4. **Confirm interrupt state gates at a broad level:** keep INT_ATU31 IMI3A's status-controlled task fanout separate from TRAPA62's acquisition/snapshot path. Do not assume a fixed cross-interrupt ordering.

Stop when an upstream producer, callback root or shared state hub is identified and a second independent branch confirms the convergence. Do not promote physical signal names or engineering units from register-channel identity alone.

## 8. Sources reused

- EVIDENCE/EL19A_ROM_CARTOGRAPHY_V11_ENDPOINT_INWARD_PROGRESSION_2026-12-26.md and EVIDENCE/EL19A_ROM_CARTOGRAPHY_V11_ENDPOINT_HOP_REGISTER_2026-12-26.tsv.
- EVIDENCE/EL19A_DTC_SENSOR_ACTUATOR_DEEP_TRACE_2026-12-25.md.
- EVIDENCE/EL19A_SNAPSHOT_AND_QUERY_DOMAIN_MAP_V1.md.
- EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv and EVIDENCE/WO65118_ram_byte_bit_xref_unresolved.tsv.
- EVIDENCE/EL19A_MAIN_APP_FUNCTIONAL_ZONES_V1.md/.tsv.
- EVIDENCE/EL19A_DTC_SCALAR_ENDPOINTS_V1.tsv.

Disposition: RECORD_ONLY. No ROM, listing, calibration definition/scaling, XML/XDF, A2L, scanner/tool source, physical-region boundaries, functional-zone boundaries or work-order lifecycle changed.
