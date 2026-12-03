import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import java.nio.file.*;

public class ExportMovement extends GhidraScript {
    public void run() throws Exception {
        if (!currentProgram.getLanguageID().toString().equals("AARCH64:LE:64:v8A") ||
            !currentProgram.getExecutableSHA256().equals("cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c"))
            throw new IllegalStateException("Wrong ARM64 image");
        String[] args = getScriptArgs();
        StringBuilder out = new StringBuilder(currentProgram.getExecutableSHA256() + "\n");
        DecompInterface dec = new DecompInterface();
        dec.openProgram(currentProgram);
        for (int i = 1; i < args.length; i++) {
            var address = toAddr(args[i]);
            var function = getFunctionAt(address);
            if (function == null) function = getFunctionContaining(address);
            if (function == null) {
                disassemble(address);
                function = createFunction(address, null);
            }
            if (function == null) throw new IllegalStateException("No function: " + address);
            var result = dec.decompileFunction(function, 45, monitor);
            out.append("\nFUNCTION ").append(address).append("\n");
            if (result.decompileCompleted()) out.append(result.getDecompiledFunction().getC());
            else out.append(result.getErrorMessage());
            var instructions = currentProgram.getListing().getInstructions(function.getBody(), true);
            while (instructions.hasNext()) out.append(instructions.next()).append("\n");
        }
        dec.dispose();
        Files.writeString(Path.of(args[0]), out.toString());
    }
}
