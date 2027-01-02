# Path-B State-6 count-below-2 primary-selector return-domain reconciliation — V43

Date: 2027-01-02  
Status: RECORD_ONLY; full flash chain remains NO-GO.  
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Scope and method

This report reconciles the V18 State-6 dispatcher map for `U32[FFFF8440] < 2`. It consolidates the individual child return-contract reports V25–V42 and applies the outer-state comparison boundary established in V19/V20.

The State-6 caller stores the child helper's raw R0 into `U32[FFFF821C]`. On a later `sub_2B4A4` invocation, values outside 0–8 miss the explicit outer-state equality chain; values numerically 0–8 enter that chain. Numerical entry into the compare domain is not itself proof of a meaningful state transition, valid transaction, or accepted protocol response.

## Complete direct-map reconciliation

| Primary selector | Child / route | Traced completed return class | Numeric overlap with 0–8 |
|---|---|---|---|
| `0xA3` | `sub_2F324` | Generic `sub_2B734` message-state result | No |
| `0x12` | `sub_2F6E8` | Generic `sub_2B734` or `sub_30830` message-state result | No |
| `0x14` | `sub_2D0B4` | Fixed `0x3A8` | No |
| `0x21` | `sub_2EF6C` | Generic message-state result; raw `FFFF9BFF` with bit6 set (`0x40–0x7F` or `0xC0–0xFF`); explicit `R0=1` validation return | **Yes: 1** |
| `0x22` | `sub_2E97C` | Generic message-state result; gated fixed `0x5AA` response-marker return | No |
| `0xA4` | `sub_2F864` | Generic message-state result; direct `sub_2B792(R4=0xA4,R6=3)` returns `0x0A` or `FFFF82E4|0x80`; fixed `0x674`; fixed `0x8D` | No |
| `0xAC` | `sub_2FEFC` | Fixed `0x83C`; generic message-state result; fixed `0x372` | No |
| `0x3B` | `sub_308B0` | Generic `sub_2B734` / `sub_30830` message-state result, including nested `sub_30AD4` route | No |
| `0x27` | `sub_2FC6C` | Secondary 1: generic error or explicit `1`; secondary 2: explicit `0` rejection or `U8[FFFF82E2]|0x08` accepted response; other secondary: generic error | **Yes: 0, 1, potentially 8** |
| `0x34` with secondary `0x83` | `sub_30B2C` | Full child contract includes explicit `0` on count-other/fallback path and generic/helper message-state outputs on other gates; count-below-2 reachability remains conditional on its status gates | **Yes: 0** |
| `0x11` | `sub_30EF4` | Generic message-state result | No |
| `0x1A` | `sub_2F470` | Generic message-state result; `0x0A` / `FFFF82E4|0x80`; raw `FFFF99E9|0x20` | No |
| `0x30` | `sub_2D450` | Generic finalizer result if any byte in `FFFF9BC0–FFFF9BCF` is nonzero; otherwise fixed `0x24A` | No |
| `0x02` | `sub_2DE04` → `sub_30830` | Generic message-state result | No |
| `0x06` | `sub_2DE10` → `sub_30830` | Generic message-state result | No |
| `0x09` | `sub_2DE1C` | Generic `sub_2B734` / `sub_30830` message-state result | No |
| `0x31` | `sub_306D0` | Generic message-state result; table-resolved raw staged byte `2–12`; fixed `0x41C` when staged byte is 1 | **Yes: 2–8** |
| `0x32` | `sub_30540` | Generic message-state result; direct nonzero-R4 `sub_2B792(R4=0x32,R6=3)` returns `0x0A` or `FFFF82E4|0x80` | No |
| `0x33` | `sub_2FB8C` | Tail `sub_2B734` for valid input/table; tail `sub_30830` for invalid/range/sentinel cases | No |
| `0xA0` | `sub_2D104` | Generic message-state result; direct `sub_2B792(R4=0xA0,R6=5)` returns `0x0A` or `FFFF82E4|0x80`; fixed `0x90` | No |

For any primary selector not matched by the direct map, the dispatcher routes to `sub_30830` with `R4=selector`, `R5=0x11`; V20 establishes that generic output as out-of-domain.

## Numeric-overlap set

Four direct-map children have at least one identified return class that can be numerically within 0–8:

1. **Selector 0x21:** explicit `R0=1` on one validation-error branch. Its raw `FFFF9BFF` status-byte returns have bit6 set and are outside 0–8; generic results are also outside.
2. **Selector 0x27:** explicit rejection returns `0`, secondary-1 accepted path returns `1`, and the secondary-2 accepted path returns `U8[FFFF82E2]|0x08`, which can equal 8. Other paths are generic message-state output.
3. **Selector 0x34 / sub_30B2C:** the count-other/fallback branch explicitly returns `0`. Other traced paths return generic or helper-derived out-of-domain values. The count-below-2 caller context still needs branch-reachability narrowing within this child.
4. **Selector 0x31:** a table-resolved staged first byte is returned raw when it is 2–12 (after the finalizer result is overwritten by the copied byte); values 2–8 overlap the outer numeric domain. Other branches return generic message-state output or fixed 0x41C.

These four selectors are the next priority for caller/consumer reconciliation. The numerical values 0–8 are only values that enter the outer comparison chain; this report does not assign their semantic meaning. In particular, it does not assert that every numeric overlap denotes a valid next state or that any invalid transaction occurs.

## Domain partition

- **16 direct-map entries:** all identified completed returns are outside outer states 0–8.
- **4 direct-map entries:** at least one identified completed return numerically overlaps 0–8 (selectors 0x21, 0x27, 0x34 and 0x31).
- **Unmatched primary selectors:** generic `sub_30830` output, outside 0–8.

The map coverage is a static return-contract reconciliation, not a runtime dispatch trace. It does not establish that any selector was received, that a response was transmitted, that a state transition occurred, or that flash programming was attempted.

## Follow-on discriminator

The highest-value next pass is not another broad selector scan. It is to cross-reference only the numeric-overlap producers against the subsequent outer-state handlers:
- selector 0x21's explicit 1;
- selector 0x27's explicit 0/1 and possible 8;
- selector 0x34's explicit 0 under the count-below-2 caller context;
- selector 0x31's returned raw bytes 2–8.

The target is to determine whether each overlapping value is intended to re-enter a substantive outer state, represent a response-complete/idle sentinel, or be filtered by a further precondition before the next outer dispatch. Do not promote a meaning based on the integer alone.

No ROM, calibration, XML/XDF, A2L, tooling, ECU state or vehicle hardware was changed or tested. RECORD_ONLY; full flash chain NO-GO.

## Source reports

- V18: State-6 dispatcher count/selector map.
- V19–V20: outer-state admission and generic finalizer return bounds.
- V25–V27: selector 0x34 / 0x11 / 0x14.
- V28–V30: selector 0x1A / 0x09 / 0x21 / 0x22.
- V31–V35: selector 0xA3 / 0x12 / 0xA4 / 0xAC / 0x3B.
- V36–V42: selector 0x27 / 0xA0 / 0x30 / 0x31 / 0x32 / 0x33 / 0x02 / 0x06.

Disposition: count-below-2 State-6 direct-map children are individually adjudicated for return domain. The unresolved work is concentrated in the four selectors whose identified outputs can numerically enter the outer 0–8 comparison chain. RECORD_ONLY; full flash chain NO-GO.
