# WO90384 — P1123 / PF10 Shared-State and RAM Initialization Trace

Date: 2026-12-27  
Target: VERSA f501 / EL19A, FID 8CMCKRN5, SH7058  
Primary evidence: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6.lst` (annotated listing inspected during this work)

## Scope

Continue the P1123-associated ADC diagnostic investigation by examining RAM initialization and block-copy behavior for `FFFF3628–FFFF3638`, with particular attention to `FFFF3632.bit3` and `FFFF3638.bit1`, which gate PF10 direction configuration and related state logic.

## Findings

### 1. RAM declarations are not initialization evidence

The listing's RAM declarations (including `.res.b 1`) describe reserved storage. Any displayed `FF` fill or uninitialized database byte is not proof that firmware writes `0xFF` at startup. Do not infer reset values from declarations alone.

### 2. No established startup copy into FFFF3628–FFFF3638

The inspected unrolled copy helper at `0x21FFC` is used for a separate RAM copy (observed caller setup: source `FFFF2CEC`, destination `FFFF2D0C`). This does not establish initialization of the target state region. No startup zero-fill or ROM-to-RAM copy into `FFFF3628–FFFF3638` was established in this pass.

This is a bounded negative finding, not proof that no indirect initialization exists anywhere in the firmware.

### 3. FFFF3628 is used as a shared state-block base

Multiple routines load the literal address `FFFF3628` into a register and access fields by offsets. One example around `0x239A2` reads offset `+7` (`FFFF362F`) and tests bit 6. This supports treating the region as shared state storage, but does not yet establish a complete C-like structure layout or field semantics.

### 4. GBR-relative stores must be resolved against the active GBR

A store to a matching numeric GBR offset is not evidence of a write to this block unless the active GBR value is proven at that point. The inspected stores at GBR offsets `+0x0A` and `+0x10` include routines whose GBR bases are elsewhere (for example `FFFFB5E6`); these must not be attributed to `FFFF3632` or `FFFF3638`.

## PF10 logic correction carried forward

The earlier branch interpretation was corrected by re-evaluating SH-2 `TST` and branch conditions:

- In the PFIOR update sequence around `0xAA7E2–0xAA800`, mask `0xFBFF` first clears bit 10.
- `tst #0x10,r0` followed by `bt` skips the OR when `FFFF360C.bit4` is clear. When bit 4 is set, `0x400` is ORed back in.
- Thus the computed PFIOR bit 10 equals `FFFF360C.bit4`, provided the referenced register/bit mapping is confirmed.
- The subsequent `tst #8` / `bf` sequence skips the PFIOR write when `FFFF3632.bit3` is set; the write is performed when bit 3 is clear.
- This sequence is a direction-register update, not a demonstrated PFDR/output-latch write. Do not claim that it drives PF10 high or low.
- Exact SH7058 MMIO naming/address mapping for the word access at `FFFFF74E` still requires hardware-manual verification before finalizing the PFIOR label.

The state equation previously established at `loc_AA78A` remains:

`FFFF360C.bit4 = !FFFF360C.bit3 && FFFF3638.bit1`

This is the result of the local branch logic; the external meaning of the two input state bits is unresolved.

## Current evidence disposition

| Item | Established | Unresolved |
|---|---|---|
| `FFFF3628` | Used as shared block base | Full structure and initialization lifecycle |
| `FFFF362F.bit6` | Read/tested by diagnostic-related code | Semantic meaning and producer |
| `FFFF3632.bit3` | Gates whether PFIOR update is skipped | Producer, reset value, semantic name |
| `FFFF3638.bit1` | Consumed by multiple state/qualification paths | Producer, reset value, semantic name |
| PF10 direction | Conditionally configured via a word register write | Exact MMIO register identity and board-level pin function |
| PF10 output level | Not established by this sequence | PFDR/output-latch writer and external circuit |

## Relationship to the P1123 / ADC investigation

Existing target evidence associates `sub_AA460` with DTC selectors `0x56` and `0x57`, both crosswalked to P1123. Its ADC0 threshold qualification sets `FFFF3605.bit1` under a state-counter gate. This does not prove PF10 is the throttle-control-motor-relay command; no physical harness mapping has been established.

## Next action

Perform a targeted write-site census for routines that load `FFFF3628` as a base and store through register-plus-offset addressing, then resolve every candidate store's effective address. Separately trace all producers of `FFFF3632.bit3` and `FFFF3638.bit1`, including indirect pointer stores and aliases. Avoid another broad RAM scan.

## Confidence

- High: RAM declarations are not reset-value proof; GBR writes require active-base resolution; the local branch logic described above.
- Medium: `FFFF3628` functions as a shared state-block base.
- Open: startup initialization of the region, exact MMIO identity of `FFFFF74E`, producers/semantics of the two gating bits, and PF10 external circuit identity.
