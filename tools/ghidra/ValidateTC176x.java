import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.mem.*;
import ghidra.program.model.lang.*;

public class ValidateTC176x extends GhidraScript {
    @Override
    public void run() throws Exception {
        println("PROGRAM=" + currentProgram.getName());
        println("LANG=" + currentProgram.getLanguageID());
        println("PROCESSOR=" + currentProgram.getLanguage().getProcessor());
        MemoryBlock block = currentProgram.getMemory().getBlock("FLASH_EXTRA_UNCLASSIFIED");
        println("BLOCK=" + block.getName() + " " + block.getStart() + "-" + block.getEnd() + " len=" + block.getSize() + " exec_before=" + block.isExecute());
        block.setExecute(false);
        println("BLOCK_EXEC_AFTER=" + block.isExecute());
        AddressSpace space = currentProgram.getAddressFactory().getDefaultAddressSpace();
        long[] offsets = {0x200L, 0x8000L, 0x40000L, 0x80000L, 0xBF000L};
        for (long off : offsets) {
            Address start = space.getAddress(0xA0040000L + off);
            byte[] bytes = new byte[16];
            int got = currentProgram.getMemory().getBytes(start, bytes);
            StringBuilder sb = new StringBuilder();
            for (int i = 0; i < got; i++) sb.append(String.format("%02X ", bytes[i] & 0xFF));
            println("WINDOW=" + start + " BYTES=" + sb.toString());
            AddressSet set = new AddressSet(start, start.add(31));
            DisassembleCommand cmd = new DisassembleCommand(set, null, true);
            boolean ok = cmd.applyTo(currentProgram, monitor);
            println("DISASSEMBLE_" + start + "=" + ok);
            Address addr = start;
            for (int i = 0; i < 8; i++) {
                Instruction ins = currentProgram.getListing().getInstructionAt(addr);
                if (ins == null) { println("NO_INSN_AT=" + addr); break; }
                println("INSN=" + ins.getAddress() + " | " + ins.toString() + " | len=" + ins.getLength());
                addr = ins.getAddress().add(ins.getLength());
            }
        }
    }
}
