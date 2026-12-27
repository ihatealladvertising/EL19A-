# Mode $01 PID $01 / PID $41 static monitor-helper mask analysis

Date: 2026-12-27  
Target: Nissan VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N  
Scope: read-only target disassembly and existing Mode $01 PID index. This note records helper-level findings; it does not assign SAE response-byte meanings that have not been proven.

## CAN PID $01: dynamic DTC state plus static helper predicates

The CAN PID $01 handler is at 0xB8CDA (within the CAN dispatch path beginning at sub_B8C54). It scans the 198 runtime DTC slots at FFFF A074 + 3*slot, uses the descriptor pointer table at ROM 0x13780, and combines runtime slot state with descriptor options and other runtime qualifiers. Reviewed tests include runtime status byte +2 bit 0x04, descriptor word +0 bit 0x80, and state inputs around FFFF35AE, FFFF35CB+0x1B, and FFFF3628+5.

The handler also calls sub_B878C and sub_B87BC. Their return bytes are appended to the PID response, but the exact SAE byte/bit assignment for each return has not yet been established. The sub_33E18 helper is only a response-buffer append/increment routine (FFFF2FBB + index, FFFF3316); it is not the monitor calculation.

Important handler distinction: the K-line PID $01 handler is 0x31E88. Earlier spots at 0x31F08 and 0x31F3C belong to that K-line handler, not the CAN PID $01 handler at 0xB8CDA. Do not merge the two paths.

## sub_B878C: compact static predicates

The helper reads the SupMask byte at 0x1284A (group 0x06), testing bit 7. That exact group/subcode pair matches DTC slot 10, P0300.

It also reads 0x1287B (group 0x37), testing bits 7, 6, 5 and 4. Bits 7 and 6 match slot 151 P0172 and slot 152 P0171 respectively. Bits 5 and 4 have no matching DTC record in the 198-record table.

The returned local flags byte has:
- bit 0 reflecting the P0300 predicate with inverse polarity: when 0x1284A.bit7 is set, this return bit is clear; when the mask bit is clear, the return bit is set.
- bit 1 set when the four-bit group-0x37 predicate is incomplete (at least one of the tested bits is missing).
- bit 2 set unconditionally by this helper.

These are static support/predicate bits. They are not evidence that the helper itself detects or trips those DTCs.

## sub_B87BC: broad composite SupMask tests

The helper performs 74 tst operations across 23 mask-byte load sites, covering 17 distinct SupMask bytes. Twenty-four of the individual test operations match an actual DTC record. Nine of the 17 bytes contain at least one tested bit that matches a record. A tested bit with no record match does not imply the whole byte is unused; other subcodes may exist on untested bits.

Exact tested-bit joins to the 198-slot DTC table:

| SupMask byte | Tested bits that match DTC records |
|---|---|
| 0x1284A | bit 6 → slot 11 P0420; bit 5 has no matching record |
| 0x12891 | bits 7, 6, 5, 4, 3, 2, 1, 0 → no matching records |
| 0x1287C | bit 1 → slot 159 P0441 |
| 0x1287D | bit 7 → slot 161 P0456; bit 6 → slot 162 P1456; bit 5 → slot 163 P0442; bit 4 → slot 164 P1442 |
| 0x1287E | bit 1 → no matching record |
| 0x1284D | bit 2 → no matching record |
| 0x12874 | bits 7 through 0 → no matching records |
| 0x12876 | bit 7 → slot 121 P0139; bit 5 → slot 122 P0138; bit 3 → slot 123 P0137; bit 1 → slot 124 P0138 |
| 0x12871 | bits 7, 6, 5, 4, 2, 1 → no matching records |
| 0x1286F | bit 7 → slot 113 P0131; bit 6 → slot 114 P0132; bit 5 → slot 115 P2A00; bit 4 → slot 116 P2A00; bit 2 → slot 117 P0130; bits 3 and 1 → no matching records |
| 0x12870 | bits 7 through 1 → no matching records |
| 0x12881 | bit 7 → slot 184 P0133; bit 6 → slot 185 P0133; bit 3 → slot 186 P0031; bit 2 → slot 187 P0032; bits 5, 4, 1, 0 → no matching records |
| 0x12882 | bit 7 → slot 188 P0133; bit 6 → slot 189 P0133; bits 5 and 4 → no matching records |
| 0x1288A | bits 3 and 2 → no matching records |
| 0x1288F | bit 2 → slot 196 P0130; bit 3 → no matching record |
| 0x12877 | bit 7 → slot 125 P0038; bit 5 → slot 126 P0037; bits 6 and 4 → no matching records |
| 0x12846 | bit 6 → no matching record |

The helper's local return byte sets:
- bit 0 at 0xB87EC when a mixed predicate fails. It combines 0x1284A bits 6/5 with a copied 0x12875 value and 0x12891 bits 0/1; the P0420 mask bit participates, but the flag is not a P0420-only indicator.
- bit 2 at 0xB8814 when the EVAP predicate fails, involving 0x1287C.bit1, 0x1287D bits 7–4 and 0x1287E.bit1.
- bit 3 at 0xB8820 when 0x1284D.bit2 is clear; that bit has no matching DTC record.
- bit 5 at 0xB8968 when a large composite sensor/monitor predicate fails, involving 0x12874, 0x12876, 0x12871, 0x12891, 0x1286F and 0x12870.
- bit 6 at 0xB89E2 when another composite heater/sensor predicate fails, involving 0x12877, 0x12871, 0x12891, 0x1286F, 0x12870 and 0x12881.
- bit 7 at 0xB89EE when 0x12846.bit6 is clear.
- bit 1 is not set by this helper.

### P0605 correction

Do not attribute P0605 slot 3 to either helper's tested mask bits. Slot 3 is SupMask group 0x02 / subcode 7, i.e. 0x12846.bit7. sub_B878C does not read 0x12846; sub_B87BC tests 0x12846.bit6, which does not match slot 3. The earlier tentative P0605 mapping to sub_B878C is withdrawn/corrected.

## PID $41 cross-reference boundary

The existing Mode $01 index records PID $41's CAN handler at 0xB99C6 and lists the same helpers, sub_B878C and sub_B87BC. Its dynamic fields include two groups:
- FFFF340C, FFFF35AE, FFFF35E6, FFFF362D and FFFF B456;
- FFFF340B, FFFF35AE, FFFF35E6, FFFF362D and FFFF B454.

This establishes shared use of the static helper family in PID $01 and PID $41, while their dynamic/status source groups differ. The exact PID $41 callsite insertion offsets and direct mapping of helper return bits to SAE PID $41 readiness bits remain unproven in this checkpoint.

## Conclusions and next bounded discriminator

- CAN PID $01 combines a dynamic 198-slot status/descriptor scan with two static SupMask-derived helper bytes.
- PID $01 and PID $41 share the same static helper family; PID $41 has separate dynamic status inputs.
- The helpers contain P0300/P0172/P0171/P0420, EVAP, oxygen-sensor and heater-associated mask tests, but composite predicates and unmatched mask bits prevent a direct one-bit/one-DTC interpretation.
- Do not label the returned helper bits as specific SAE readiness-monitor bits until the response insertion offsets and SAE byte layout are reconciled at the PID $01 and PID $41 callsites.
- Next bounded step: compare only the PID $01 and PID $41 response-construction callsites to pin each helper return's output position and distinguish static helper bytes from dynamic monitor-status bytes.

RECORD_ONLY. No ROM, LST, A2L, XML/XDF, calibration cells/scalings, tooling, PID index, or work-order lifecycle changed by the investigation recorded here.
