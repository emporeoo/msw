import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import ghidra.program.model.listing.Function;
import ghidra.program.model.address.Address;
import ghidra.program.model.symbol.Reference;
import java.nio.file.*;
import java.util.*;

public class ExportLoader extends GhidraScript {
    public void run() throws Exception {
        StringBuilder out = new StringBuilder();
        out.append("SHA256: ").append(currentProgram.getExecutableSHA256()).append("\n");
        DecompInterface dec = new DecompInterface();
        dec.openProgram(currentProgram);
        Set<Function> seen = new LinkedHashSet<>();
        for (String arg : Arrays.copyOfRange(getScriptArgs(), 1, getScriptArgs().length)) {
            Address target = toAddr(arg);
            if (currentProgram.getExecutableFormat().equals("Raw Binary")) {
                disassemble(target);
                if (getFunctionAt(target) == null) createFunction(target, null);
            }
            out.append("\nTARGET ").append(target).append("\n");
            for (Reference ref : getReferencesTo(target)) {
                out.append(ref.getFromAddress()).append("\n");
                Function f = getFunctionContaining(ref.getFromAddress());
                if (f != null) seen.add(f);
            }
            Function f = getFunctionAt(target);
            if (f != null) seen.add(f);
        }
        for (Function f : seen) {
            out.append("\nFUNCTION ").append(f.getEntryPoint()).append(" ").append(f.getName()).append("\n");
            var result = dec.decompileFunction(f, 90, monitor);
            if (result.decompileCompleted()) out.append(result.getDecompiledFunction().getC());
            else out.append(result.getErrorMessage());
        }
        dec.dispose();
        Files.writeString(Path.of(getScriptArgs()[0]), out.toString());
    }
}
