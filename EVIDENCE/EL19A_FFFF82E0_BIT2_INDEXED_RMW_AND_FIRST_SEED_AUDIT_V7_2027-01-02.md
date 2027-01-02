# FFFF82E0.bit2 indexed-RMW and first-seed writer audit — V7 (2027-01-02)

## Result

This targeted audit revisits the unresolved indexed/GBR-relative byte RMW population whose base is `FFFF82E0`, specifically to test for a missed first setter of `FFFF82E0.bit2`. It uses the pinned Stage-16 listing and the existing `WO65118_ram_byte_bit_xref_unresolved.tsv` rows, whose earlier `index_not_provable` status required manual register-provenance resolution.

**Result:** every identified indexed RMW form with GBR base `FFFF82E0` that could be resolved in this pass targets E0 itself, E1, or E3 at fixed offsets. None sets `FFFF82E0.bit2`. The only operation in the reviewed population that touches E0.bit2 is a clear operation: `sub_2C0EA` uses `R0=0` with `AND.B #0xF3`, clearing bits 2 and 3. The known `sub_2BDA6` arbitrary-destination writer remains behind outer State 5 and cannot explain its own first entry through its two explicit call sites.

This strengthens the V6 fixed-ROM bootstrap-barrier finding, but does not exclude every computed pointer, unresolved indirect callback, external/loader, DMA, retained-RAM, or alternate boot source.

## 1. Source population

The unresolved xref file contains these indexed byte-RMW records with GBR base `FFFF82E0`:

| ROM PC | Operation | Recovered R0 / effective address | Bit-level effect |
|---|---|---|---|
| `0x2B434` | `OR.B #0x80,@(R0,GBR)` | `R0=1`; target `FFFF82E1` | Sets E1.bit7 |
| `0x2B442` | `OR.B #0x40,@(R0,GBR)` | `R0=1`; target `FFFF82E1` | Sets E1.bit6 |
| `0x2B46C` | `OR.B #0x20,@(R0,GBR)` | `R0=1`; target `FFFF82E1` | Sets E1.bit5 |
| `0x2B8B4` | `AND.B #0xFE,@(R0,GBR)` | `R0=3`; target `FFFF82E3` | Clears E3.bit0 |
| `0x2B8B8` | `OR.B #0x40,@(R0,GBR)` | `R0=0`; target `FFFF82E0` | Sets E0.bit6, not bit2 |
| `0x2B8D6` | `AND.B #0xFE,@(R0,GBR)` | `R0=0`; target `FFFF82E0` | Clears E0.bit0 |
| `0x2BC16` | `OR.B #2,@(R0,GBR)` | `R0=0`; target `FFFF82E0` | Sets E0.bit1 |
| `0x2BC1A` | `AND.B #0xFE,@(R0,GBR)` (BSR delay slot) | `R0=0`; target `FFFF82E0` | Clears E0.bit0 |
| `0x2BC42` | `OR.B #2,@(R0,GBR)` | `R0=0`; target `FFFF82E0` | Sets E0.bit1 |
| `0x2BC46` | `AND.B #0xFE,@(R0,GBR)` (BSR delay slot) | `R0=0`; target `FFFF82E0` | Clears E0.bit0 |
| `0x2BC52` | `OR.B #0x80,@(R0,GBR)` | `R0=4`; target `FFFF82E4` | Outside E0..E3 |
| `0x2C0F2` | `AND.B #0xF3,@(R0,GBR)` | `R0=0`; target `FFFF82E0` | Clears E0.bits2 and 3; no set |
| `0x2C132` | `OR.B #1,@(R0,GBR)` | `R0=0`; target `FFFF82E0` | Sets E0.bit0 |
| `0x2D030` | `AND.B #0xDF,@(R0,GBR)` (BRA delay slot) | `R0=3`; target `FFFF82E3` | Clears E3.bit5 |
| `0x2D08C` | `AND.B #0xEF,@(R0,GBR)` (BRA delay slot) | `R0=3`; target `FFFF82E3` | Clears E3.bit4 |

The final unresolved-xref record at `0x9A784` is a computed store with no resolved GBR base and belongs to `set_1DC0_bit2_clear_17DD_1843`; it is not a demonstrated reference to `FFFF82E0` and is not promoted as one.

## 2. Key register provenance

### `sub_2B414` — E1, not E0

`sub_2B414` loads GBR=`FFFF82E0` at `0x2B416..0x2B418`. The first branch sets `R0=1` at `0x2B432` before `0x2B434`; the later branches likewise set `R0=1` at `0x2B440` and `0x2B46A` before the RMWs. All three stores therefore target `FFFF82E1`, not the base byte `FFFF82E0`. They cannot set E0.bit2.

### `sub_2B88A` — bit6 setter and bit0 clear

`sub_2B88A` sets GBR=`FFFF82E0`. It sets `R0=3` at `0x2B8B0` before the E3.bit0 clear at `0x2B8B4`; it then sets `R0=0` at `0x2B8B6` before the bit6 OR at `0x2B8B8`. After the helper work, `R0=0` at `0x2B8D2` and the final RMW at `0x2B8D6` clears E0.bit0. This routine supplies E0.bit6, not E0.bit2.

### `INT_SCI1_TEI1` — E0.bit1, E0.bit0, and E0+4

The ISR sets GBR=`FFFF82E0` at `0x2BBE2..0x2BBE4`. `R0=0` at `0x2BC14` and `0x2BC40`, so the ORs at `0x2BC16` and `0x2BC42` set E0.bit1. Their BSR delay slots at `0x2BC1A` and `0x2BC46` clear E0.bit0. At `0x2BC50`, `R0=4` before `0x2BC52`, so that final OR targets `FFFF82E4`, not E0.

### `sub_2C0EA` — explicit E0.bit2 clear

`sub_2C0EA` loads GBR=`FFFF82E0` and sets `R0=0` at `0x2C0F0`; `AND.B #0xF3` at `0x2C0F2` therefore targets E0 and clears mask bits 2 and 3. This is a clear of E0.bit2, not a first-setter. The routine's additional indexed read and word write are to E0+2 and E0+8 respectively.

### `message_update_state` — E0.bit0 only

`message_update_state` establishes GBR=`FFFF82E0`, sets `R0=0` at `0x2C12E`, and `OR.B #1` at `0x2C132` sets E0.bit0. It does not set bit2.

### `sub_2CFB8` — E3, not E0

`sub_2CFB8` has GBR=`FFFF82E0`. The two AND operations use `R0=3` established at `0x2D02C` and `0x2D088`, so the delay-slot RMWs at `0x2D030` and `0x2D08C` address E3. Neither reaches E0.bit2.

## 3. First-seed assessment

- The selected-boot routine `sub_24C70` zeroes E0..E3; E0.bit2 starts zero.
- The fixed GBR-indexed xref population above has no E0.bit2 setter. `sub_2C0EA` only clears it; the other RMWs affect E0.bits0/1/6, E1 bits5/6/7, E3 bits0/4/5, or E0+4.
- The fixed direct-reference and byte-writer inventories recorded in prior reports likewise have not identified a 0-to-1 setter for E0.bit2.
- The generic `sub_2BDA6` packet-copy primitive can write a packet-supplied address, but its only two direct callers (`0x2C58E`, `0x2CE36`) are both descendants of outer State 5. The `0x2C90E` poller-tail call is also State-5 ancestry by V5.
- A non-serial or unlocated source is not excluded: unresolved dynamic pointers/callbacks, external loader or boot ROM, retained RAM not covered by the selected-boot assumption, DMA, or an alternate VBR/session context may still be relevant.

**Bounded conclusion:** no positive fixed GBR-indexed RMW writer for `FFFF82E0.bit2` is present in the unresolved-xref rows whose effective address can be reconstructed from the pinned instructions. This reinforces, but does not extend to a global proof beyond, the V6 fixed-ROM bootstrap barrier.

## 4. Disposition

**RECORD_ONLY.** The first post-initialization E0.bit2 setter remains unlocated. The next useful search, if continued, is limited to remaining computed-pointer / indirect callback or non-ROM provisioning sources that can write the `FFFF82E0` byte; do not repeat the direct-store or indexed-RMW census. Full flash chain remains NO-GO. No live ECU, bus, J2534, pin/RAM/SFR, boot-mode, erase, write, or programming action was performed.

## Source anchors

- Unresolved index-xref file: `EVIDENCE/WO65118_ram_byte_bit_xref_unresolved.tsv`, rows with GBR base `FFFF82E0`.
- `sub_2B414`: `0x2B414..0x2B46E`.
- `sub_2B88A`: `0x2B88A..0x2B8E8`.
- `INT_SCI1_TEI1`: `0x2BBCC..0x2BC6C`.
- `sub_2C0EA`: `0x2C0EA..0x2C108`.
- `message_update_state`: `0x2C10C..0x2C162`.
- `sub_2CFB8`: `0x2CFC0..0x2D09A`.
- Controlling bootstrap report: `EL19A_PATHB_OUTER_STATE5_BOOTSTRAP_GATE_AND_PACKET_COPY_CYCLE_V6_2027-01-02.md`.