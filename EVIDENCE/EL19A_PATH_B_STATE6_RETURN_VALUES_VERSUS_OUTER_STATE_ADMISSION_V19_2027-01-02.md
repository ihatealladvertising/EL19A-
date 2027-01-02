# Path-B State-6 return values versus outer-state admission — V19

Date: 2027-01-02  
Status: **RECORD_ONLY**; full flash chain remains **NO-GO**.  
Target: stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.  
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
Primary listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Question

V18 established that State 6 calls `sub_2C2C0`, stores its raw returned `R0` to `U32[FFFF821C]`, and that not every child uses a small state-like return. This pass checks how the next invocation of the outer routine interprets that stored word.

## Outer-state admission map

`sub_2B4A4` loads `U32[FFFF821C]` at `0x2B4AE`. The bounded outer control flow explicitly handles the following values:

| Value | Outer path | Static behavior |
|---:|---|---|
| 0 | `0x2B6DA–0x2B6EC` | State-0 E0.bit5 gate; when bit5 is set, calls `sub_2C18A` and commits State 1; otherwise returns |
| 1 | `0x2B66A–0x2B676` | Calls `sub_2C164`, then commits State 2 |
| 2 | `0x2B4B0–0x2B4C8` onward | State-2 message-ready / checksum / selector admission logic |
| 3 | `0x2B678–0x2B6BA` | Same-invocation State-3 phase split into State 5 / State 6 / State 7 / State 0, or retains State 3 under its gates |
| 4 | `0x2B570–0x2B666` | State-4 recovery and parser/SCI status logic |
| 5 | `0x2B6F0–0x2B70E` | Calls State-5 handler `sub_2C220`; then selects State 0 if `FFFF8003==0xA1`, otherwise State 4 |
| 6 | `0x2B710–0x2B71E` | Calls State-6 dispatcher `sub_2C2C0`; stores its returned `R0` to `U32[FFFF821C]` and exits |
| 7 | `0x2B720–0x2B728` | Calls `sub_31354`; this is the previously documented IMASK-15 terminal spin |
| 8 | `0x2B6BA–0x2B6D8` | Checks `U32[FFFF8440]`; count 3/4 commits State 7, other values call `sub_2B268` and commit State 0 |

The branch shape matters: after the State-6 child returns, the current `sub_2B4A4` invocation exits at `0x2B72A`. It does not immediately re-run the state switch against the newly stored return. The value is examined by a subsequent invocation.

## No-match values

The outer routine has no matching branch for values outside the explicitly handled set above. In particular, after the State-3 and State-8 checks, a nonzero value that is not 5, 6, or 7 falls through the compare chain and exits at `0x2B72A`.

Consequently, a raw State-6 return outside `0..8` is **not** mapped to a known outer-state handler by this function. Examples of the return classes identified in V18 that warrant attention:

- Generic message-builder routes propagate `message_update_state` output. Depending on phase and E2.bit4, that helper can leave `R0` holding the E2 byte or the SCI1 SCR1 value after OR `0x84`. These are register-derived values, not a normalized state code.
- The dedicated selector-`0x82` branch can return the updated E3 byte after setting E3.bit6. Its complete numeric value is dependent on the prior E3 bits and is not proven to be one of the accepted outer states.
- Explicit State-6 subroutes identified in V18 return 1, 2, or 5. Those values do correspond to defined outer paths: 1 enters State-1 setup, 2 enters State-2 logic, and 5 enters the State-5 staged-selector path.

This establishes a static **return-domain compatibility risk**: some child return classes are demonstrably aligned to existing outer states, while other child return classes are not normalized into the state set before being written to `FFFF821C`.

It does **not** prove the ECU receives those selectors, reaches those branches, or becomes stuck. It also does not establish whether untraced child handlers constrain their own returns to the valid set. Every remaining State-6 child must be checked at all return sites before making a global claim.

## Practical consequence for the reverse-engineering ledger

Do not label the State-6 `R0` value simply as “next state” for every selector. Track each child exit in one of three categories:

1. **Confirmed state value:** explicitly returns a value in the accepted `0..8` set, with the matching outer-state handler identified.
2. **Raw/dynamic value:** propagates a register, peripheral, or status byte; must be traced to prove it is constrained to `0..8`.
3. **Unresolved:** not all exits of the child have been enumerated.

This is the appropriate next discriminator for the remaining children, beginning with paths that route through `sub_30830` / `message_update_state` and the selector-`0x82` E3 return.

## Exact listing anchors

- Outer routine entry and State-2 test: `0x2B4A4–0x2B4C8`.
- State-4 and State-1 dispatch: `0x2B566–0x2B676`.
- State-3 processing and State-8 path: `0x2B678–0x2B6D8`.
- State-0 gate and State-5/6/7 child dispatch: `0x2B6DA–0x2B728`.
- State-6 call and raw return store: `0x2B710–0x2B71A`.
- V18 child-return evidence: `0x2C558–0x2C55C`, `0x2C10C–0x2C162`, `0x30E6C–0x30EE4`, `0x2FC6C–0x2FE52`, and `0x30688–0x306C6`.

**Disposition:** the outer admission map is closed for values 0–8. The static no-match path for out-of-domain returns is proven; actual occurrence and runtime consequence are unobserved. Continue child-by-child State-6 return auditing. RECORD_ONLY; full flash chain NO-GO.
