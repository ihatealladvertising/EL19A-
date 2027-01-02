# Path-B State-6 selectors 0x02 / 0x06 wrapper return contracts — V42

Date: 2027-01-02  
Status: RECORD_ONLY; full flash chain remains NO-GO.  
Target: stock VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
Primary listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Dispatcher routing

V18's count-below-2 State-6 primary-selector map contains two wrapper routes:
- primary selector `0x02` calls `sub_2DE04` at `0x2DE04` (dispatcher `0x2C418–0x2C422`);
- primary selector `0x06` calls `sub_2DE10` at `0x2DE10` (dispatcher `0x2C426–0x2C430`).

## Wrapper 0x02 — sub_2DE04

The complete wrapper is four instructions:
- `0x2DE04`: load target `sub_30830`;
- `0x2DE06`: set R4=`2`;
- `0x2DE08`: tail `JMP @R2`;
- delay slot `0x2DE0A`: set R5=`0x11`.

There is no local call/return, no stack frame, and no R0 assignment. The wrapper tail-jumps directly into `sub_30830`, preserving the original caller's PR. Therefore the caller receives the raw `sub_30830` R0.

## Wrapper 0x06 — sub_2DE10

The second wrapper is structurally identical:
- `0x2DE10`: load target `sub_30830`;
- `0x2DE12`: set R4=`6`;
- `0x2DE14`: tail `JMP @R2`;
- delay slot `0x2DE16`: set R5=`0x11`.

There is no local call/return, stack frame, or R0 assignment. It tail-jumps to the same generic helper and preserves caller PR.

## Final return domain

By V20, `sub_30830` propagates generic `message_update_state` output unchanged:
- E2 with bit4 set, unsigned byte `0x10–0xFF`; or
- SCI1 SCR1 OR `0x84`, unsigned byte `0x84–0xFF).

Both classes lie outside outer states 0–8. Consequently:
- selector `0x02` returns generic out-of-domain message-state R0 from `sub_30830(R4=2,R5=0x11)`;
- selector `0x06` returns generic out-of-domain message-state R0 from `sub_30830(R4=6,R5=0x11)`.

Neither wrapper returns the selector, either argument, nor any normalized state value. No live message, runtime failure, or flash operation is inferred. RECORD_ONLY; full flash chain NO-GO.

No ROM, calibration, XML/XDF, A2L, tooling, ECU state or vehicle hardware was changed or tested.

## Exact listing anchors

- Selector-`0x02` dispatcher branch: `0x2C418–0x2C422`.
- `sub_2DE04` complete tail wrapper: `0x2DE04–0x2DE0A`.
- Selector-`0x06` dispatcher branch: `0x2C426–0x2C430`.
- `sub_2DE10` complete tail wrapper: `0x2DE10–0x2DE16`.
- `sub_30830` generic return proof: V20 `message_update_state`.

Disposition: selectors `0x02` and `0x06` both tail-jump to `sub_30830` and return its generic out-of-domain message-state R0 unchanged. RECORD_ONLY; full flash chain NO-GO.
