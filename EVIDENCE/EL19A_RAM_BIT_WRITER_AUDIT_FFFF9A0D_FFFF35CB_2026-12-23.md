# EL19A RAM Bit-Writer Audit — FFFF9A0D and FFFF35CB

**Date:** 2026-12-23  
**Target:** Nissan VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N  
**Scope:** Static writer/reader reconciliation for `FFFF9A0D.mask=0x02` and the ambiguous “bit 2” of `FFFF35CB`. This is an additive evidence note, not a new work order.

## Executive result

- `FFFF9A0D.mask=0x02` has a resolved set path at `0xBE1B2`, a resolved conditional clear at `0xBDD12`, and a second clear instruction at `0x38276` whose code-island entry/reachability remains unresolved. The resolved set/clear predicates make this look like a state/interlock or handshake bit; its physical subsystem and semantic name are not established.
- `FFFF35CB` is a mixed status byte. The exact-address corrected RAM cross-reference contains six reads and no direct writes. Follow-up indexed-address resolution found base-byte writers for masks `0x20` and `0x40`, but no writer for either `0x02` or `0x04` in the currently resolved static/indexed-write set.
- “Bit 2” must be written as an explicit mask. One-based bit 2 means `0x02`; zero-based bit 2 means `0x04`. The evidence does not justify treating these as interchangeable.
- A premature interpretation of `0x84D9C` as a write to `FFFF35CB.mask=0x04` is explicitly withdrawn: the effective address is `FFFF35D3`, because `R0=8` at the instruction.

No ROM, XML, scanner, generator, or historical index was changed in this investigation.

## Pinned repository evidence

Inputs verified on `main` for this review:

| Artifact | Repository blob SHA | Use |
|---|---|---|
| `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv` | `2e7771338842e6700874ca00bfafea5fe8f1ceee` | Corrected resolved RAM byte/bit access index |
| `EVIDENCE/WO65118_ram_byte_bit_xref_unresolved.tsv` | `9561c1abb75e213815a2efaab115e1ecf945930b` | Unresolved indexed/base/displacement access candidates |
| `EVIDENCE/WO65120_function_call_summary.tsv` | `1bd318b15fa540ed5b629723c7f4618517db302f` | Function/caller context |
| `EVIDENCE/WO65120_call_graph.tsv` | `9753731619af9c5b7c14fdb23b1b898f4a89186e` | Caller/callee cross-check |
| `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip` | `d07ae7727a23b6781cfcae7babcbd448f8429d20` | Instruction-level address and register audit |

The corrected xref is an additive successor to the historical WO65118 index; the original index and its unresolved-site record remain preserved.

## 1. FFFF9A0D mask 0x02

### Resolved setter — 0xBE1B2, sub_BE166

At `0xBE1B2`, the routine executes `or.b #2,@(r0,gbr)` with:

- `GBR = FFFF99E4`
- `R0 = 0x29`
- Effective address = `FFFF99E4 + 0x29 = FFFF9A0D`

The immediately preceding logic tests:

1. `FFFF99E4.mask=0x02`; and
2. if that mask is set, `FFFF35C0.mask=0x20`.

The set instruction is reached when either prerequisite is clear. Expressed as a Boolean condition:

`set(FFFF9A0D.mask=0x02) = !FFFF99E4.mask0x02 OR !FFFF35C0.mask0x20`

The bit remains clear through this decision only when both prerequisite masks are set. The call summary places `sub_BE166` in the `sub_BE1B8` state-management cluster.

### Resolved conditional clear — 0xBDD12, sub_BDC78

The clear path is taken when:

- `FFFF9A12.mask=0x10` is set; and
- `FFFF99F1.mask=0x80` is clear.

At `loc_BDD00`, the routine clears `FFFF9A12.mask=0x10` and `FFFF99E4.mask=0x02`, then clears `FFFF9A0D.mask=0x02` and writes the updated byte at `0xBDD12`.

**Source correction:** the value tested with mask `0x80` is from `FFFF99F1`, not from `FFFF9A0D`. Any earlier description of this predicate as testing `FFFF9A0D.bit7` is incorrect and superseded by this note.

The ADC0-derived hysteresis processing elsewhere in the broader routine cluster is not sufficient to claim that ADC0 directly drives this bit. The exact clear predicate above is the evidence-backed condition.

### Additional clear instruction — 0x38276

A separate code-island instruction reads `FFFF9A0D`, applies `AND #0xFD`, and stores the byte, thereby clearing mask `0x02`. In the same short region, a GBR-relative operation with `GBR=FFFF35CB` and `R0=0x27` modifies `FFFF35F2.mask=0x02`.

The code-island entry point, caller, and normal-path reachability have not been established. Count this as a located clear instruction, not as a proven regularly executed state transition.

### Other FFFF9A0D writes

The remaining resolved writes to this byte alter other masks and preserve `0x02`: bit `0x80` at `0xAD176`, `0xADA94`, `0xADBF6`; bit `0x20` at `0xB0D80`, `0xB18BA`, `0xB3808`; bit `0x08` at `0xB1B44`, `0xB3A00`; and bit `0x40` at `0xC1D8C`, `0xC1E90`.

**Disposition:** the mask-`0x02` setter and primary conditional clear are instruction-level resolved. The bit behaves like a state/interlock or handshake flag, but its named subsystem and meaning remain **unknown**. The code-island clear remains a reachability question.

## 2. FFFF35CB — exact-byte readers and writers

### Exact-address corrected-xref rows

The corrected exact-address xref contains six `FFFF35CB` rows, all reads:

| PC | Routine | Read/test |
|---|---|---|
| `0x52430` | `sub_523B8` | mask `0x20` |
| `0x83C7E` | `sub_83B2C` | mask `0x08` |
| `0x83CB4` | `sub_83B2C` | mask `0x08` |
| `0xAFF48` | `sub_AFE5A` | mask `0x40` |
| `0xC1DA0` | `sub_C1C24` | mask `0x02` |
| `0xC1EE8` | `sub_C1C24` | composite mask `0x06` |

The `0xC1EE8` operation tests a composite mask containing `0x02` and `0x04`; it does not isolate `0x04`. `sub_C1C24` is called by `sub_C1408`; the downstream gating/output semantics are not yet resolved.

### Indexed-write candidates: effective-address corrections

The following apparent writes were checked by resolving the live `R0` value at each instruction. They do **not** target the base byte `FFFF35CB`:

| PC / routine | R0 at access | Actual effective address | Result |
|---|---:|---|---|
| `0x84D9C`, `sub_84CF4` | `0x08` | `FFFF35D3` | `OR #0x04` affects offset +8, not `FFFF35CB` |
| `0x84CD8`, `sub_84C1A` | `0x08` | `FFFF35D3` | `OR #0x40` affects offset +8 |
| `0x83FA8` / `0x83FAC`, `sub_83F70` | `0x01` | `FFFF35CC` | Operations affect offset +1 |
| `0x75626`, `sub_755E4` | `0x1D` | `FFFF35E8` | `AND #0xFB` affects offset +0x1D |
| `sub_5279E` indexed operations | `0x02` | `FFFF35CD` | Accesses affect offset +2 |
| `sub_64A72` indexed operations | `0x06` | `FFFF35D1` | Accesses affect offset +6 |
| `sub_AFA9E` indexed operations | `0x08` | `FFFF35D3` | Accesses affect offset +8 |
| `sub_B1D1A` indexed operation | `0x06` | `FFFF35D1` | Access affects offset +6 |

In particular, `0x84D9C` is an `OR #0x04` operation, but the base-plus-index calculation lands on `FFFF35D3`. It is not evidence of a writer for `FFFF35CB.mask=0x04`.

### Resolved writers to the actual base byte

Two writer families are established:

- **mask `0x20`:** `sub_523B8` sets `FFFF35CB.mask=0x20` at `0x524EA` and again at `0x52512`. In each case `R0=0`, so the effective address is the base byte.
- **mask `0x40`:** `sub_AFD76` sets `FFFF35CB.mask=0x40` at `0xAFDE2` (`R0=0`) and clears it with `AND #0xBF` at `0xAFDFA` and `0xAFE36`. This routine reads/writes `HCAN1_TXACK1_W` at `0xD830`, supporting the interpretation of mask `0x40` as a CAN1 TX acknowledgment status bit.

These proven meanings are local to their respective masks. They do not establish that the unresolved `0x02`/`0x04` masks are CAN-related.

**Disposition:** no writer for `FFFF35CB.mask=0x02` or `FFFF35CB.mask=0x04` has been identified in the currently resolved exact-byte and indexed-write set. This is a bounded negative, not proof that no indirect whole-byte copy, external ingress, or unresolved indexed writer exists.

## 3. Interpretation and confidence

| Item | Current finding | Confidence |
|---|---|---|
| `FFFF9A0D.mask=0x02` set predicate | `!FFFF99E4.mask0x02 OR !FFFF35C0.mask0x20` | High — instruction/effective-address resolved |
| `FFFF9A0D.mask=0x02` primary clear predicate | `FFFF9A12.mask0x10` set AND `FFFF99F1.mask0x80` clear | High — branch and byte source resolved |
| `FFFF9A0D.mask=0x02` semantic name | State/interlock/handshake-like flag; subsystem unknown | Provisional |
| `FFFF35CB.mask=0x20` | Set by `sub_523B8` | High |
| `FFFF35CB.mask=0x40` | CAN1 TXACK status, `HCAN1_TXACK1_W` context | High |
| `FFFF35CB.mask=0x02` writer | Not found in resolved set | Unresolved |
| `FFFF35CB.mask=0x04` writer | Not found in resolved set; one composite reader includes it | Unresolved |

Do not promote either byte into the calibration XML from this evidence. These are runtime state/status observations, not calibration objects.

## 4. Bounded next checks

1. Continue tracing `sub_C1C24` and its caller `sub_C1408` until the mask-`0x02` and composite-`0x06` tests' gated result is understood.
2. Search specifically for full-byte stores/copies and remaining unresolved indexed writes whose runtime base/index could land on `FFFF35CB`. Preserve the unresolved-site list; do not turn the current absence of a resolved writer into an absolute no-writer claim.
3. Resolve entry/caller/reachability for the `0x38276` code island only if it changes the interpretation of `FFFF9A0D.mask=0x02`.

This note records progress only. No new work order was created, no closed work order was reopened, and no XML or tool change is implied.
