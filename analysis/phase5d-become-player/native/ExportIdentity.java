import ghidra.app.script.GhidraScript;
import java.nio.file.*;

public class ExportIdentity extends GhidraScript {
    public void run() throws Exception {
        StringBuilder out = new StringBuilder();
        out.append("name=").append(currentProgram.getName()).append("\n");
        out.append("language=").append(currentProgram.getLanguageID()).append("\n");
        out.append("sha256=").append(currentProgram.getExecutableSHA256()).append("\n");
        String[] ranges = {"13eed80:352", "13ef7b4:248", "13be9e4:336", "13faacc:12", "13f6094:8"};
        for (String range : ranges) {
            String[] parts = range.split(":");
            byte[] bytes = getBytes(toAddr(parts[0]), Integer.parseInt(parts[1]));
            out.append(range).append("=");
            for (byte value : bytes) out.append(String.format("%02x", value & 255));
            out.append("\n");
        }
        Files.writeString(Path.of(getScriptArgs()[0]), out.toString());
    }
}
