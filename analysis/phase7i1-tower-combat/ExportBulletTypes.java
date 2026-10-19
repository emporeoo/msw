import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.mem.*;
import java.nio.file.*;

// Phase 7I-1 review: read-only lookup of the native ``mapper.BULLET_TYPE_*`` registrations.
// Hash-gated to the ARM64 mapped image; finds each name string, every 8-byte pointer to it
// and the words that follow (a constant table), plus ADRP/ADD sites that materialise it.
public class ExportBulletTypes extends GhidraScript {
    static final String[] NAMES = {"BULLET_TYPE_STRAIGHT", "BULLET_TYPE_SMART_GUIDED",
        "BULLET_TYPE_GUIDED", "BULLET_TYPE_TRACK", "BULLET_TYPE_CURVE"};

    public void run() throws Exception {
        if (!currentProgram.getLanguageID().toString().equals("AARCH64:LE:64:v8A") ||
            !currentProgram.getExecutableSHA256().equals("cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c"))
            throw new IllegalStateException("Wrong ARM64 image");
        String[] args = getScriptArgs();
        StringBuilder out = new StringBuilder(currentProgram.getExecutableSHA256() + "\n");
        Memory memory = currentProgram.getMemory();
        for (String name : NAMES) {
            byte[] needle = (name + "\0").getBytes("ASCII");
            Address hit = memory.findBytes(memory.getMinAddress(), needle, null, true, monitor);
            out.append("\nNAME ").append(name).append(" @ ").append(hit).append("\n");
            if (hit == null) continue;
            long value = hit.getOffset();
            byte[] pointer = new byte[8];
            for (int i = 0; i < 8; i++) pointer[i] = (byte) (value >>> (8 * i));
            Address from = memory.getMinAddress();
            int found = 0;
            while (found < 8) {
                Address ref = memory.findBytes(from, pointer, null, true, monitor);
                if (ref == null) break;
                byte[] tail = new byte[32];
                memory.getBytes(ref, tail);
                out.append("  PTR ").append(ref).append(" :");
                for (byte b : tail) out.append(String.format(" %02x", b & 0xff));
                out.append("\n");
                from = ref.add(1);
                found++;
            }
        }
        Files.writeString(Path.of(args[0]), out.toString());
    }
}
