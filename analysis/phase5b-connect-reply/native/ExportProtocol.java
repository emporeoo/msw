import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import ghidra.program.model.symbol.SourceType;
import ghidra.program.model.address.AddressSet;
import java.nio.file.*;

public class ExportProtocol extends GhidraScript {
    public void run() throws Exception {
        String[] args = getScriptArgs();
        for (String line : Files.readAllLines(Path.of(args[1]))) {
            String[] p = line.split("\t", 4);
            var address = toAddr(p[0]);
            String name = p[3];
            if (getSymbolAt(address) == null) createLabel(address, name, true, SourceType.IMPORTED);
            if (p[1].equals("2") && Long.parseLong(p[2]) > 0 && getFunctionAt(address) == null) {
                currentProgram.getFunctionManager().createFunction(name, address,
                    new AddressSet(address, address.add(Long.parseLong(p[2]) - 1)), SourceType.IMPORTED);
            }
            var function = getFunctionAt(address);
            if (function != null && (name.equals("plt__Unwind_Resume") || name.equals("plt___stack_chk_fail") || name.equals("plt___cxa_throw") || name.equals("plt_abort"))) function.setNoReturn(true);
        }
        DecompInterface dec = new DecompInterface();
        dec.openProgram(currentProgram);
        StringBuilder out = new StringBuilder("Derived mapped image SHA256: " + currentProgram.getExecutableSHA256() + "\n");
        for (int i = 2; i < args.length && !args[i].equals("serve"); i++) {
            var address = toAddr(args[i]);
            disassemble(address);
            var f = getFunctionAt(address);
            if (f == null) f = createFunction(address, null);
            out.append("\nFUNCTION ").append(address).append(" ").append(f.getName()).append("\n");
            var result = dec.decompileFunction(f, 45, monitor);
            if (result.decompileCompleted()) out.append(result.getDecompiledFunction().getC());
            else out.append(result.getErrorMessage());
            var instructions = currentProgram.getListing().getInstructions(f.getBody(), true);
            while (instructions.hasNext()) {
                var instruction = instructions.next();
                out.append(instruction.getAddress()).append(" ").append(instruction).append("\n");
            }
        }
        dec.dispose();
        Files.writeString(Path.of(args[0]), out.toString());
        if (args[args.length - 1].equals("serve")) {
            Class<?> backend = Class.forName("com.lauriewired.ghidramcp.headless.HeadlessBackend");
            Object server = backend.getMethod("start", ghidra.program.model.listing.Program.class, int.class).invoke(null, currentProgram, 8082);
            println("ARM64 Ghidra MCP backend ready on 127.0.0.1:8082");
            Path stop = Path.of(args[0] + ".stop");
            for (int i = 0; i < 1800 && !Files.exists(stop); i++) Thread.sleep(1000);
            server.getClass().getMethod("stop").invoke(server);
        }
    }
}
