import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import ghidra.program.model.listing.Function;
import java.nio.file.*;

// Phase 7D-2: read-only export of remove-path / lifecycle functions.
// Refuses anything except the exact ARM64 mapped image used since 7C-9.
// Args: <out.txt> addr... ; an address prefixed with '@' exports the function
// CONTAINING it (for call sites), otherwise the function starting at it.
public class ExportRemovePath extends GhidraScript {
    public void run() throws Exception {
        if (!currentProgram.getLanguageID().toString().equals("AARCH64:LE:64:v8A") ||
            !currentProgram.getExecutableSHA256().equals("cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c"))
            throw new IllegalStateException("Wrong native program");
        String[] args = getScriptArgs();
        StringBuilder out = new StringBuilder("ARM64 mapped image SHA256: " + currentProgram.getExecutableSHA256() + "\n");
        DecompInterface dec = new DecompInterface();
        dec.openProgram(currentProgram);
        for (int i = 1; i < args.length; i++) {
            boolean containing = args[i].startsWith("@");
            var address = toAddr(containing ? args[i].substring(1) : args[i]);
            Function f = getFunctionContaining(address);
            if (f == null || (!containing && !f.getEntryPoint().equals(address))) {
                disassemble(address);
                f = containing ? getFunctionContaining(address) : getFunctionAt(address);
                if (f == null && !containing) f = createFunction(address, null);
            }
            if (f == null) { out.append("\nNO FUNCTION for ").append(address).append("\n"); continue; }
            out.append("\nFUNCTION ").append(f.getEntryPoint()).append(" ").append(f.getName())
               .append(" body=").append(f.getBody().getMinAddress()).append("..").append(f.getBody().getMaxAddress())
               .append(" requested=").append(args[i]).append("\n");
            for (var ref : getReferencesTo(f.getEntryPoint()))
                out.append("  XREF ").append(ref.getFromAddress()).append(" ").append(ref.getReferenceType()).append("\n");
            var result = dec.decompileFunction(f, 60, monitor);
            if (result.decompileCompleted()) out.append(result.getDecompiledFunction().getC());
            else out.append(result.getErrorMessage());
            var instructions = currentProgram.getListing().getInstructions(f.getBody(), true);
            while (instructions.hasNext()) {
                var inst = instructions.next();
                out.append(inst.getAddress()).append(" ").append(inst).append("\n");
            }
        }
        dec.dispose();
        Files.writeString(Path.of(args[0]), out.toString());
    }
}
