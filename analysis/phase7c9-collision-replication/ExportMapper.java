import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import java.nio.file.*;

public class ExportMapper extends GhidraScript {
    public void run() throws Exception {
        if (!currentProgram.getLanguageID().toString().equals("AARCH64:LE:64:v8A") ||
            !currentProgram.getExecutableSHA256().equals("cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c"))
            throw new IllegalStateException("Wrong native program");
        String[] args = getScriptArgs();
        StringBuilder out = new StringBuilder("ARM64 mapped image SHA256: " + currentProgram.getExecutableSHA256() + "\n");
        DecompInterface dec = new DecompInterface();
        dec.openProgram(currentProgram);
        for (int i = 1; i < args.length; i++) {
            var address = toAddr(args[i]);
            disassemble(address);
            var f = getFunctionAt(address);
            if (f == null) f = createFunction(address, null);
            if (f == null) throw new IllegalStateException("No function at " + address);
            out.append("\nFUNCTION ").append(address).append(" ").append(f.getName()).append("\n");
            var result = dec.decompileFunction(f, 45, monitor);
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
