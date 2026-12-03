# Ghidra access re-check, 2026-10-25

**CONFIRMED: the read-only/noanalysis ARM64 oracle runs on this host.** The prior record
(DECISIONS.md / unresolved.md / HANDOFF.md, 2026-10-24) that "this host has no Ghidra
install (`analyzeHeadless` absent, `GHIDRA_HOME` unset)" was wrong. It checked only PATH and
an environment variable.

## What is actually installed

| Item | Location / value |
|---|---|
| Ghidra | `tools/ghidra_12.1.4_PUBLIC/` (git-ignored, `.gitignore:115`), includes `support/analyzeHeadless.bat` |
| Java | `C:/Program Files/Java/jdk-26.0.2.1/bin/java.exe` |
| Running GUI | `javaw` PID 20164, `ghidra.GhidraRun` from the same install |
| MCP bridge | `ghidra-mcp.exe` (uv cache), connected to the GUI |
| MCP program | `/D:/projects/superwar/extracted-apk/lib/armeabi-v7a/libclient.so`, `ARM:LE:32:v8`, sha256 `08cbbe40…c5e9` — **ARMv7, never ARM64 evidence** |
| ARM64 project | `analysis/phase5b-connect-reply/native/project/arm64-final.gpr` (no lock file) |

Every earlier ARM64 export (sight, parent-tile, trigger-k1a-v1) used this same install via
`phase7j0-native-movement/export_native_sight.py`, which invokes `AnalyzeHeadless` through
`java -cp Utility.jar ghidra.Ghidra` and never needed PATH or `GHIDRA_HOME`.

## Reproduction proof

`export_arm64_k1b.py` (this folder) is the same command and gates as the 7J-0 exporter
(installed-hash gate on `extracted-apk/lib/arm64-v8a/libclient.so` = `63a1f6e4…4e9f`,
mapped-image prefix `cc69ceb7…f07c`, read-only discard line in the log, exporter-script
hash gate), with outputs routed to `../private/native/k1b-*` and metadata here.

`export_arm64_k1b.py repro-factory-v1 0xa494e4` completed in 13 s. The export text hash is
`1d45fbf12529f74fbdd771bb9289424438ab4cd4da0e6d821a7eedf212d67292`, **byte-identical** to
the preserved `sight-trigger-factory-k1a-v1.txt` recorded in
`../sight-export-trigger-factory-k1a-v1.json`. Metadata: `k1b-export-repro-factory-v1.json`.

## Consequence

- The 7K-1B static native tier is **available**. Static ARM64 prerequisite work (trigger,
  teleport, sight, bullets) can continue.
- Static exports are not runtime measurements. Prospective runtime matrices still need the
  device RUN_ENV_SERVER oracle, independent tooling review before freeze, and any GB/GM
  classification still needs owner approval. None is implied here.
