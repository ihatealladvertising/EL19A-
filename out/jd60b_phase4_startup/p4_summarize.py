#!/usr/bin/env python3
"""Phase 4: merge the raw results and write the answer table and summary."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p4_lib as P

raw = P.RAW
startup = P.json.loads((raw / "startup.json").read_text(encoding="utf-8"))
cs = P.json.loads((raw / "chipselect.json").read_text(encoding="utf-8"))
seg = P.json.loads((raw / "segments.json").read_text(encoding="utf-8"))
pkg = P.json.loads((raw / "package.json").read_text(encoding="utf-8"))
val = P.json.loads((raw / "validation.json").read_text(encoding="utf-8"))

answers = [
    dict(question="1. Reset entry and initial sequence",
         answer="Reset vector 0xFFF00100 maps (MSR[IP]=1, ETRE=1, OERC=10, ISB=001) to ETR slot 1 at 0x480008: 'ba 0x585468'. Startup sets r1=0x7F8800, r13=0x7FFFF0, r2=0x8484C4, then calls 11 routines. Routine 0x54A20C sets MSR[IP], EIBADR=0x480100 and BBCMCR[ETRE]=1, OERC=10; 0x54A19C sets PDMCR |= 0x027A; the routine ends in a self loop at 0x5854B4.",
         label="CONFIRMED", evidence="reset_table.tsv, startup_sequence.tsv, raw/validation.json"),
    dict(question="2. Chip select covering 0x480000-0x5B5EA4",
         answer="Not written in the package. No instruction writes BR0/OR0/BR1/OR1 base values. At reset the global CS0 answers all addresses until the first ORx write (manual 10.7). Later code only changes bits: BR0..3 |= 0x40 (BL), OR0 AM[8], OR1/OR2 AM[10], OR2 |= 0x00200000. The chip select number and range for 0x480000-0x5B5EA4 stay OPEN. The only fully programmed bank is CS2: BR2=0x00A60823, OR2=0xFFFE0440, 128 KB at 0x00A60000-0x00A7FFFF, 16-bit port.",
         label="OPEN (global boot CS0: SUPPORTED; CS2: CONFIRMED)", evidence="mc_register_access.tsv, chipselect_config.tsv, mapping_mode_logic.tsv"),
    dict(question="3. The 0x840000-0x87C9E4 region",
         answer="It is a second address window with a data segment list: 38 segments, 179,687 bytes, 3,747 records. Valid code has 0 branch targets into it, 852 pointer references to it, 3,337 constant-address reads (mostly pages 0x840000, 0x842000, 0x843000, 0x846000, 0x849000, 0x86B000, 0x86C000) and 2 halfword writes at 0x87C840 and 0x87D080. r2=0x8484C4 points into it. Code copies 0x840000-0x87FFFF (256 KB) to 0x00A40000-0x00A7FFFF. BR2/OR2 define a 128 KB bank at 0x00A60000 inside that copy. So it is a data image (tables and constants), almost read-only, copied or aliased to the 0xA4xxxx window. It is not executable code. OPEN: no BRx/ORx base write for 0x840000 exists in the package, so its chip select and device type are not proven.",
         label="CONFIRMED (data window, copy/alias); OPEN (chip select of 0x840000)",
         evidence="image_segments_p4.tsv, image_gaps_p4.tsv, raw/segments.json"),
    dict(question="4. Programming-package interpretation",
         answer="The records are addressed write/download blocks of at most 48 data bytes (record length <= 60). 21,302 blocks cover 1,022,245 of 4,180,452 bytes (24.45%) in 60 segments with 59 gaps kept open. Addresses strictly ascend; each next block starts at the previous end, except 59 jumps that equal the 59 gaps. 13 short blocks (17-44 bytes) are all the last block of a segment. The package is not a complete application image: 3,158,207 bytes of the span are absent, and code references 275 addresses in gaps plus 67 outside the span.",
         label="CONFIRMED", evidence="short_records.tsv, record_address_jumps.tsv, raw/package.json"),
    dict(question="5. Independent validation",
         answer="Instruction-level trace from the reset entry and all 17 table handlers reaches %d words (%d bytes) in %d blocks (%d in the flash window, %d in 0x840000). No reached instruction is in a gap, unaligned, or undecodable. Key writes (EIBADR, BBCMCR, PDMCR, BR2/OR2, OR0/OR1/OR2 masks, copy loop) were read directly at their exact addresses. %d reached blocks fail the Phase 3 valid-source heuristic (nop-heavy code), so that heuristic under-counts code. Indirect calls are not followed, so the reach set is a lower bound." % (
             val["reached_words"], val["reached_bytes"], val["checks"]["reached_blocks_total"],
             val["checks"]["reached_blocks_flash_window"], val["checks"]["reached_blocks_ext_840000"],
             val["checks"]["reached_blocks_flagged_invalid_source"]),
         label="CONFIRMED", evidence="reachability_by_block.tsv, raw/validation.json"),
]
P.write_tsv("answers.tsv", ["question", "answer", "label", "evidence"], answers)
summary = dict(
    phase="Phase 4 - external memory and startup reconstruction",
    input="23701JD60B.bin",
    answers=answers,
    startup=startup, chipselect=cs, segments=seg, package=pkg, validation=val,
)
P.dump("summary.json", summary)
print("summary.json written; answers:", len(answers))
