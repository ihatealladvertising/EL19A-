# EL19A sub_31070 command-state reachability — V16

Date: 2026-12-05
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
Pinned annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`
Listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

V16 maps the two direct sub_31070 callsites into their surrounding state/command path. It does not prove whether this command path is used during ordinary capture operation.

## 1. Parent state/command path

sub_30B2C at 0x030B2C is reached from the dispatcher call at 0x02C548. The dispatcher reaches this call when the selected substate is 4 and the command/type byte in r4 is 0x34 (ASCII '4'), after the preceding status/flag branches.

Within sub_30B2C:
- It loads the state word at FFFF8444 and tests bits 7 and 6.
- One path branches from 0x030B54 to the alternate internal entry at 0x030C08.
- The main path at 0x030BEC checks GBR+0x33C (with GBR=FFFF8104). If the value is below 3, it writes 3 to that state field at 0x030BF6 and calls sub_31070 at 0x030BFA.
- The alternate path beginning at 0x030C08 also uses GBR=FFFF8104. At 0x030CC6–0x030CCE it tests the same GBR+0x33C state against 3 and calls sub_31070 if below 3.

The two sub_31070 calls are therefore not arbitrary timer startup calls: they are state-conditional branches within the 0x34 command/state handling path.

## 2. IPR effect

sub_31070 clears IPRA–IPRL at FFFFED00..FFFFED16, then sets only IPRK and IPRL. This clears IPRC[3:0] (ATU02 ICI0A) and IPRD[3:0] (ATU12 IMI1E). It therefore removes the priority-8/priority-10 configuration established by sub_259C4 until that setup is applied again.

The routine also raises SR IMASK to 0xE and performs additional watchdog, RAM/table and timer-1 setup. It does not call sub_243AE in the inspected body, so it is not a demonstrated reinitialization of the channel-0 ICR0A capture configuration.

## 3. Reachability boundary

The 0x34 command/state path is statically reachable from the protocol/dispatch code. The annotated listing does not establish:
- which external command or operating condition causes the 0x34 path in normal use;
- whether the command is accepted while the TRAPA62 capture service is active;
- whether sub_31070 is called in the same runtime mode in which INT_ATU02/INT_ATU12 are producing samples;
- whether another sub_259C4 setup follows before capture interrupts resume.

Therefore V14's one-way nested-helper eligibility is valid after sub_259C4 and before sub_283E/sub_31070 clears, but runtime duration and mode reachability remain unresolved.

## 4. Next work

1. Trace command byte 0x34's producer/transport and the dispatchers at 0x02C242 and 0x02C90A.
2. Determine if the command path can execute while the TRAPA62 service loop is active.
3. Establish whether sub_31070's watchdog/table/timer1 work constitutes a mode reset or a temporary service-state transition.
4. Identify any subsequent sub_259C4 reapplication and re-enable sequence.
5. Continue FFFF1E64 gate initialization and FFFF8654 effective alias census.

## 5. Guardrails

No physical units, RPM, Hz or elapsed-time interpretation. Keep capture values raw. No XML, ROM, LST, A2L, scanner or production-definition changes. Preserve six successor-only axis corrections and 0x0ADF2. WO90091 remains independent.
