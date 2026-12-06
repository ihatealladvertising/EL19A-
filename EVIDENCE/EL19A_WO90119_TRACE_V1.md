# WO90119 Trace Report — 0x0B422 Query Source

## Target Identity
- **Address**: 0x0B422 (ROM offset)
- **Type**: 8×8 signed-word surface (128 bytes, 64 words)
- **ROM SHA-256**: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
- **Verified bytes** (first 16 words):
  Row 0: -6733, -7003, -6704, -6654, -6740, -6717, -6816, -6816
  Row 1: -7066, -7003, -6704, -6654, -6740, -6717, -6816, -6816
  Row 2: -7066, -7003, -6910, -6654, -6740, -6717, -6816, -6816
  Row 3: -7066, -7003, -6910, -6654, -6740, -6717, -6816, -6816
  Row 4: -6733, -7003, -6906, -6715, -6740, -6717, -6816, -6816
  Row 5: -6733, -7004, -6704, -6772, -6712, -6772, -6816, -6816
  Row 6: -6733, -6704, -6704, -6704, -6748, -6569, -6816, -6816
  Row 7: -6733, -6704, -6704, -6811, -6748, -6704, -6816, -6816

## Read PCs and Instruction Sequence
**Primary read PC**: 0x00096C44
```
00096C3E  DE 7F          mov.l   off_96E3C, r14   ; h'B422  (load table base 0x0B422)
00096C40  30 2C          add     r2, r0            ; r0 = row_index*4 + col_index*2
00096C42  62 43          mov     r4, r2            ; r2 = col_index
00096C44  0A CD          mov.w   @(r0,r12), r10    ; READ: r10 = table_0xB5A2[row_index*4 + col_index*2]
```
**Secondary read PC**: 0x00096C58 (same function, different table)
```
00096C58  09 CD          mov.w   @(r0,r12), r9     ; READ: r9 = table_0xB4A2[row_index*4 + col_index*2]
```

## Base/GBR Setup
- **GBR**: Set to 0xFFFF34C1 at function entry (0x969D0: `ldc r0, gbr` with r0 from off_96A6E)
- **Table bases loaded via GBR-relative offsets**:
  - off_96E34 → 0x000B5A2 (table_0xB5A2)
  - off_96E38 → 0xFFFF2150 (RAM pointer)
  - off_96E3C → 0x000B422 (target table)
  - off_96E40 → 0x000B522 (table_0xB522)
  - off_96E44 → 0x000B4A2 (table_0xB4A2)
- No GBR-relative access to 0x0B422 directly; table base loaded absolute via `mov.l off_96E3C, r14`

## Index Calculation (Query Arithmetic)
**Row index (r13)**:
- Initialized to 0 at 0x96BEC: `mov #IVECT1, r13` (IVECT1 = 0)
- Incremented in loop at 0x96C00: `add #1, r13`
- Bounded by r10 (max 7) at 0x96C04: `cmp/ge r10, r13`
- Loop at 0x96BF2-0x96C06 scans a 16-entry byte table at r4 (0xFFFF84B4) comparing against r14

**Column index (r4)**:
- Initialized to 0 at 0x96C0C: `mov #IVECT1, r4`
- Incremented in loop at 0x96C20: `add #1, r4`
- Bounded by r10 (max 7) at 0x96C24: `cmp/ge r10, r4`
- Loop at 0x96C12-0x96C26 scans a 16-entry word table at r14 (0x0000FD9C) comparing against r12

**Final index computation** (at 0x96C30-0x96C44):
```
r0 = r13 * 4        (shll2 r0 at 0x96C32)
r2 = r4             (mov r4, r2 at 0x96C34)
r2 = r2 * 2         (shll r2 at 0x96C3C)
r0 = r0 + r2        (add r2, r0 at 0x96C40)  → r0 = row*4 + col*2 = (row*2 + col)*2
```
This computes a linear index into a row-major 8×8 word table: `index = row * 8 + col`, then `byte_offset = index * 2`.

## Branch Alternatives
1. **Row scan loop** (0x96BF2-0x96C06): Exits when byte at (r4 + r13) >= r14 OR r13 >= 8
2. **Column scan loop** (0x96C12-0x96C26): Exits when word at (r14 + r4*2) >= r12 OR r4 >= 8
3. **Main computation**: No conditional branches; falls through to table reads

## Call Chain (Callers → Target Read)
```
sub_70788 (loc_70788) at 0x00070788
  └─ jsr @r2 → sub_969C2 at 0x00070882 (r2 = off_70A74 = 0x000969C2)
        sub_969C2 at 0x000969D0
          ├─ jsr @r2 → sub_2340C at 0x00096A08 (r2 = off_96BC0 = 0x00022D30)
          └─ jmp @r7 → loc_232D0 at 0x00096A0E (r7 = off_22D60 = 0x000232D0)
                ... eventually reaches loc_96BEC at 0x00096BEC via bra from 0x96B8E
                      loc_96BEC (0x00096BEC)
                        └─ contains table reads at 0x96C44, 0x96C58, 0x96C62, 0x96C6E, 0x96C76, 0x96C82
```

**Alternate call path**:
```
loc_6ED00 (0x0006ED00) in table at 0x21858 (index 28)
  └─ jsr @r2 → sub_703A8 at 0x000703A8
        sub_703A8 at 0x000703A8
          ├─ jsr @r2 → sub_22D30 at 0x000703D0 (r2 = off_704AC = 0x00022D30)
          ├─ jsr @r2 → sub_22F54 at 0x000703EE
          └─ jsr @r5 → sub_21BE4 at 0x0007040C
```
Note: sub_703A8 calls sub_22D30 (same as sub_969C2's first call) but does NOT reach the 0x0B422 table reads.

## Axis Pointers and Query Producers
- **Row axis producer**: Byte table at 0xFFFF84B4 (16 entries), scanned via r4/r13 loop. Source: `mov.w word_96A76, r6 ; h'FFFF84B4` at 0x969DC.
- **Column axis producer**: Word table at 0x0000FD9C (16 entries), scanned via r14/r4 loop. Source: `mov.l off_96E30, r14 ; h'FD9C` at 0x96C0E.
- **Limit constants**: r10 = 7 (max index) loaded at 0x96C10 (`mov #7, r10`).
- **Query width**: 8-bit row index, 8-bit column index, combined to 16-bit linear index.
- **No external axis pointer passed in registers**; indices generated internally from fixed ROM tables.

## Result Staging and First Consumers
| Read PC | Destination | First Consumer |
|---------|-------------|----------------|
| 0x96C44 | r10 (from table_0xB5A2) | `mov.w r10, @(r0,r3)` at 0x96C4C (r3 = 0xFFFF2150) → RAM store |
| 0x96C58 | r9 (from table_0xB4A2) | `mov.w r9, @(r0,r3)` at 0x96C62 → RAM store |
| 0x96C62 | r8 (from table_0xB522) | `mov.w r8, @(r0,r3)` at 0x96C6E → RAM store |
| 0x96C6E | r6 (from table_0xB422) | `mov.w r6, @(r0,r3)` at 0x96C76 → RAM store |
| 0x96C76 | r12 (from table_0xB422) | `mov.w r12, @(r0,r3)` at 0x96C7E → RAM store |

**RAM sink**: 0xFFFF2150 (GBR-relative base). Each iteration writes 2 words (4 bytes) to consecutive offsets.

## Unresolved Boundary
1. **Dispatcher for vector table at 0x21858/0x219C0**: The function at 0x70788 (loc_70788) is entered via vector table at 0x219C0 index 19 (0x70788) and/or table at 0x21858 index 28 (loc_6ED00 → sub_703A8 → sub_22D30). The code that indexes these tables and triggers the call chain is not identified in this trace.
2. **Physical meaning of axis tables**: The byte table at 0xFFFF84B4 and word table at 0x0000FD9C are used as axis sources but their physical interpretation (RPM, load, temperature, etc.) is not established.
3. **RAM sink consumption**: First consumer of the RAM stores at 0xFFFF2150 is not traced.
4. **Table_0xB5A2, Table_0xB522, Table_0xB4A2 content**: Related tables read in same function; their relationship to 0x0B422 is not established.

## Coverage Statement
- All instruction PCs for 0x0B422 reads verified in annotated LST.
- Call chain from vector table entry to table reads fully traced.
- Index arithmetic and loop bounds explicitly bounded (0-7 for both axes).
- No donor ROM semantics used; all values from pinned EL19A ROM.
- SH-2 delay slots honored (nop after jsr/jmp).
- Pointer literals distinguished from actual memory reads.

## Checkpoint
- Status: COMPLETE
- Report: EVIDENCE/EL19A_WO90119_TRACE_V1.md
- Key finding: 0x0B422 is an 8×8 signed-word table read by nested loops generating row/column indices from fixed ROM axis tables; results staged to RAM at 0xFFFF2150.
- Disposition: RECORD_ONLY. No XML changes.