# EL19A WO90278 — ATU31 wait-bit address correction (V5)

**Status:** ADDITIVE RECORD_ONLY correction; WO90278 remains IN_PROGRESS.  
**Target:** VERSA f501.bin · 1 MiB · SH705822N · FID 8CMCKRN5  
**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Target ROM Git blob:** 3c0b1a261a13801ecd703ba05f8f4e88d8bb4267  
**Pinned LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Execution:** RECORD_ONLY. ROM and LST read-only. No A2L, calibration XML, workbook, Findings, or tool source changed.

## 1. Correction to V3

V3 described the INT_TRAPA62 wait condition as FFFF863D.bit0. Re-evaluation of the exact instructions shows that this is an address error.

At 0x25096 the code loads word_250E8 = FFFF8634 into r6. The poll at 0x25098 reads byte @(0x0D,r6), which resolves to:

FFFF8634 + 0x0D = FFFF8641

At 0x2509A it tests bit 0; at 0x2509C, bt loc_25098 repeats while the bit is clear. The wait therefore polls **FFFF8641.bit0**, not FFFF863D.bit0.

The pinned LST RAM map marks FFFF863D and FFFF8641 as UNDEFINED storage placeholders; those declarations do not set runtime values. FFFF863D has no direct operand occurrence in this wait path.

## 2. Concrete bit-0 producer in INT_ATU31_IMI3A

The interrupt handler starts at 0x2040C. Its prologue establishes GBR=FFFF8634 at 0x20426–0x20428.

The relevant local-counter sequence is:
- r11 is loaded with FFFF B61C at 0x20432.
- UWORD [r11+0x0E] is loaded at 0x20444, incremented at 0x20448 and written back at 0x2044C.
- That incremented value is held in r12.
- At 0x20484–0x20488, r12 is compared with 0x0A.
- When equal, 0x2048A copies the current FFFF8641 status byte, 0x2048C ORs in 0x11, and 0x2048E stores the byte to GBR+0x0D = FFFF8641.
- 0x20492 writes IVECT1 back to [r11+0x0E], the same local counter cell.

Thus this handler contains a concrete target-side set of FFFF8641.bit0 when its +0x0E UWORD counter reaches 10. The same write also sets bit 4. The branch is conditional on the incremented counter being exactly 10; this is not an unconditional set on every interrupt.

Raw target-ROM opcode checks agree with the pinned listing:
- 0x2048A–0x2048E: 60 23 CB 11 C0 0D (status copy; OR 0x11; byte store to GBR+0x0D).
- 0x25096–0x2509C: 96 27 84 6D C8 01 89 FC (load FFFF8634; read +0x0D; test bit 0; branch while clear).

## 3. Other nearby references and limits

The same byte is used by other code:
- sub_2088C loads FFFF8641 at 0x208C0, ORs bit 3 and stores at 0x208C8; on its counter==2 branch it ORs bit 2 and stores at 0x208D8. These operations do not set or clear bit 0.
- sub_209A6 reads FFFF8641 at 0x209BE/0x209D2/0x209FC and uses bit 1 and bit 4 as branch conditions.
- The later 0x20D64 store clears bit 1 (AND 0xFD), not bit 0.
- The LST references FFFF8641 through the named word_208F4, the named byte_8641 GBR-relative operand, and the INT_TRAPA62 base-plus-displacement poll. No claim is made that this is a complete arbitrary-pointer alias census.

## 4. First-event interpretation

This corrects the byte address and establishes one concrete set path for bit 0. It does **not** close first-event ordering:
- INT_TRAPA62's wait loop is reached after earlier setup and interrupt unmask in the traced path.
- The INT_ATU31 counter's initial value and its timing relative to the wait and the later sub_2AA4 → sub_275C fill are not established here.
- The conditional sub_2C634 clearing path in V4 is not shown to precede this event.
- No conclusion is made about physical purpose or external meaning of the flag.

Accordingly, V3's reference to FFFF863D.bit0 is superseded by **FFFF8641.bit0**. The actual set instruction and branch condition are now identified, but the initial state and event-order join remain unresolved. The outstanding first-use FFFF1146 / global selector-bound question remains open.

WO90278 remains IN_PROGRESS / RECORD_ONLY. No global selector maximum, DAD6 bank extent, physical units, sensor identity, actuator role, or calibration semantics are promoted.
