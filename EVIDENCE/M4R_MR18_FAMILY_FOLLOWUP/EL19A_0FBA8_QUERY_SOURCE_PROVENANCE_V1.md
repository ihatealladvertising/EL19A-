# EL19A 0x0FBA8 / 0x1003E Query-Source Provenance — v1

**Disposition:** BOUNDED NEGATIVE — the previous-value operand chain is established through FFFF97C4, but the upstream writer/source of FFFF97C4 is not located.  
**Target:** VERSA f501.bin, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.  
**Related WOs:** WO64949, WO65003, WO65099, WO65662, WO65674, WO65686, WO90029, WO90030.

## 1. Target axis and donor-crosswalk context

The target axis is `0x0FBA8`, record `AX-0FBA8-2-8`, an 8-point UWORD big-endian ROM vector:

`[0, 5, 10, 15, 20, 25, 30, 40]`.

It indexes curve `0x1003E`, whose target values are:

`[255, 272, 282, 299, 307, 316, 324, 342]`.

The WO90029 all-pairs crosswalk found four M4R-712 axes with the exact same *affine-normalized nonlinear shape*:

- `Ctb_is_n_d_dif` at `0xA0023274`;
- `Ctb_is_n_i_dif` at `0xA002D11C`;
- `Ctb_is_n_p_dif` at `0xA002B914`;
- `Ctb_is_n_dif` at `0xA00282B4`.

All four donor vectors are `[32368,32468,32568,32668,32768,32868,32968,33168]`; the donor A2L declares raw-to-physical `rpm = (raw - 32768) / 4`, and input quantity `Vxx_dif_n_sp`. Their M4R characteristic references describe static-error derivative/integral/proportional correction and P/D torque-related functions.

**Interpretation boundary:** this is shape-only donor correspondence. It is not exact target values, not target-side unit proof, and not an independent-engine confirmation (the four axes are all M4R-712). It provides a coherent donor hypothesis to compare against the target query expression, but it does not justify assigning RPM to the EL19A axis.

## 2. Exact target query expression

The target reader call is `sub_915A4` → `sub_22F54` at `0x00091618`, with table pointer `0x1003E` and axis pointer `0x0FBA8`.

### 2.1 The first operand — signed state byte FFFF1992

- `0x00091082` sets R5 to `FFFF1990`.
- `0x000910BA` reads byte at offset +2: `U8[FFFF1992]`.
- `0x000910C2` moves that byte into R7.
- WO65003 / WO65099 already trace the state/producer context for this byte; this report does not repeat that producer trace.
- `sub_915A4` sign-extends R7 at `0x000915C2`.

### 2.2 The second operand — cached byte FFFF974D, refreshed from FFFF97C4

At `sub_90EA4` entry:

- `0x00090EB8–0x00090EBA`: GBR is set to `FFFF9714`.
- `0x00090F78`: reads `U8[FFFF9714+0x39] = U8[FFFF974D]`.
- `0x00090F7E`: stores the byte into the low byte of the first outgoing stack argument at the current caller SP+3.
- `sub_915A4` saves nine registers (36 bytes). `0x000915BA` reads its first stack argument at encoded displacement 0x24; after the 36-byte prologue this is caller SP+0, whose low byte is the byte previously stored at caller SP+3.
- `0x000915C0`: sign-extends that low byte into R2.

Therefore, the second query operand at this call is `S8[FFFF974D]`, a cached byte. It is not an uninitialized stack value.

### 2.3 Difference, clamp and absolute magnitude

Within `sub_915A4`:

- `0x000915C6`: `sub r2,r7` → signed difference `S8(FFFF1992) - S8(FFFF974D)`.
- `0x000915C8–0x000915E6`: clamps the result to signed-byte range [-128,127].
- `0x000915E8–0x00091602`: converts the clamped result to absolute magnitude; the signed `-128` edge is explicitly mapped to zero.
- `0x00091610`: table pointer `0x1003E`.
- `0x00091614`: axis pointer `0x0FBA8`.
- `0x00091618`: calls `sub_22F54`.

The effective lookup query is:

`q = abs(clamp(s8(FFFF1992) - s8(FFFF974D_previous), -128, 127))`

with the `-128` result mapped to `0`.

## 3. FFFF97C4 — two reads, one cached copy, no direct writer found

The pinned listing and the existing WO65118 RAM xref agree on two direct byte reads of `FFFF97C4`, both with GBR=`FFFF9714`:

| PC | Function | Instruction/effective address | Result |
|---|---|---|---|
| `0x0009112C` | `sub_90EA4` | `mov.b @(h'B0,gbr),r0` → read `FFFF9714+0xB0 = FFFF97C4` | R0 copied to R6 at `0x9112E`, then copied to `FFFF9714+0x9A = FFFF97AE` at `0x91130`; R6 is tested at `0x91154–0x91158` and gates later routine flow |
| `0x00091406` | `sub_90EA4` | `mov.b @(h'B0,gbr),r0` → read `FFFF97C4` | copied to `FFFF9714+0x39 = FFFF974D` at `0x91408`, becoming the previous-value cache used on a later invocation |

No direct write to `FFFF97C4` appears in WO65118. Its two direct rows are both reads; there is no direct byte/word/long writer row at that effective address.

### 3.1 The immediately preceding helper was checked

`sub_90EA4` calls `sub_91802` at `0x00090FDC`, before the first `FFFF97C4` read. This helper was checked because it temporarily switches GBR to `FFFF9744` and uses several caller-supplied pointer slots.

The caller prepares these pointer values in its local frame, and the helper's resolved writes go to:

- `FFFF9788` (word store at `0x9196C`);
- `FFFF978A` (word store at `0x91936`);
- `FFFF97D0` (long store at `0x91A18`);
- `FFFF97D4` (long store at `0x919C8`);
- `FFFF97D8` (byte store at `0x9189A`).

None is `FFFF97C4`. The other stack-sourced values used by this helper are tested or used as numeric values; no resolved store through them targets `FFFF97C4`. This rules out the local `sub_91802` call as the missing direct producer within this inspected path.

### 3.2 Initialization path

`sub_91A4A` sets GBR=`FFFF9710` at `0x91A4C–0x91A4E`, then initializes adjacent fields:

- `0x91A5A`: `FFFF974C`;
- `0x91A5C`: `FFFF974D`;
- `0x91A5E`: `FFFF974E).

It does not initialize `FFFF97C4`. Thus the cache byte `FFFF974D` has an observed zero-init path, while the source byte `FFFF97C4` does not have an identified initialization or producer in this routine.

## 4. Bounded negative result and remaining transport boundary

The current evidence establishes:

1. `FFFF97C4` is read twice in `sub_90EA4`.
2. The first read is copied to `FFFF97AE` and used in a local branch gate.
3. The later read is copied to `FFFF974D` after the lookup, so the next invocation uses the newly sampled value as the previous-value operand.
4. The direct RAM xref contains no writer to `FFFF97C4`.
5. The nearby `sub_91802` call and `sub_91A4A` initializer were checked and do not write `FFFF97C4`.

The xref's own method-limit declaration is material: computed pointers, pointer tables, block-copy and `movca.l` transport are not modelled. Therefore, the negative result is **bounded to direct/resolvable accesses and the inspected local helper/init path**. It is not proof that no dynamic writer exists elsewhere. No source identity, source sensor, timebase, or physical domain can be assigned to `FFFF97C4` from this evidence.

## 5. Crosswalk disposition

WO90029 also exposes an important contrasting example: target axis `0x0E09A` has an exact raw numeric vector match `[0,32,64,96,128,160,192,224]` to M4R axis `ldp_tco_ip_nr_mpl` in both M4R versions. The M4R A2L associates that donor axis with input quantity `tco`, °C, and `ip_nr_mpl` characteristics. The target reader call at 0x04DB1A uses R6 = U8[FFFF849A], loaded from GBR=FFFF8498 at 0x04DAD4–0x04DAD6. The separate FFFF85A9 read at 0x04DB16 is into R0 and feeds later arithmetic, not the query register. This is a concrete example of why even exact raw-axis equality must not transfer a donor's physical label.

For `0x0FBA8`, the four M4R-712 candidates instead describe RPM/static-error-difference axes. The EL19A query formula is structurally compatible with a difference calculation, but the unknown `FFFF97C4` source prevents an RPM promotion. Keep all crosswalk matches structural-only.

## 6. Reuse / no-repeat list and stop boundary

Reused without repetition:
- WO64949 — original bounded `0x1003E` / `0x0FBA8` lookup trace.
- WO65003 and WO65099 — `FFFF1992` state producer context.
- WO65662 — `sub_90EA4` GBR base and `0x91406→0x91408` cached copy.
- WO65674 / WO65686 — adjacent state-copy neighborhood.
- WO90029 — all-pairs axis crosswalk and donor relationship context.
- WO65117 / WO65118 — existing effective-address dictionary and RAM-byte xref; neither regenerated.

**Stop boundary:** no producer for `FFFF97C4` is proven. A future continuation needs a concrete dynamic-pointer, block-copy, or alternate-context write lead. Do not repeat the global xref or broaden into a new RAM census solely to search for one.

**No target ROM, LST, axis-vector, query-register, address-register, XML, donor A2L, calibration image, or shared index was modified.**


## Addendum — corrected 0x0E09A target query register (2026-12-04)

Direct LST reconciliation shows that sub_4DAB0 sets GBR to FFFF8498, reads U8[FFFF849A] at 0x4DAD4, zero-extends it into R6 at 0x4DAD6, then retains R6 through the second sub_22EFC call at 0x4DB1A for curve 0x0EBE8 / axis 0x0E09A. The helper uses R6 as its UBYTE query. The FFFF85A9 read at 0x4DB16 is a separate R0 input for following arithmetic.

The immediate source path for FFFF849A is now established by WO65220/WO65248 and WO90031: sub_20DCE copies U8[FFFF84A4] to U8[FFFF849A] in a ten-byte snapshot, and sub_3723C writes the source byte at 0x3798E. The engineering units and full meaning of the quotient-derived byte remain unresolved. Exact raw-vector equality with M4R ldp_tco_ip_nr_mpl remains structural-only and does not prove a coolant-temperature target axis.


## FFFF849A source-chain update (2026-12-04)

The FFFF849A byte used by the 0x0E09A/0x0EBE8 query is a ten-byte snapshot copy from FFFF84A4 performed by sub_20DCE@0x20E36. FFFF84A4 is written by sub_3723C@0x3798E and shared with CAN PID $43 Absolute Load response encoding. This does not establish the physical units of the source byte or of the 0x0EBE8 curve.
