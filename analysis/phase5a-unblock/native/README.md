# Bounded ARM64 loader analysis

Input SHA256: 63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f.
Ghidra processor: AARCH64:LE:64:v8A. This is the actual installed binary identity;
no ARMv7 addresses are presented as ARM64 evidence.

The normal ELF import repeatedly errored while interpreting unwind metadata and
was stopped. No usable fully analyzed ELF program resulted. A byte-identical raw
copy was imported at address 0 with no broad autoanalysis. The first PT_LOAD has
file offset 0 / virtual address 0 and includes the bounded functions and strings
used here. Later PT_LOAD data is offset by 0x10000 and is not correctly modeled by
this raw import; global values and virtual-call targets are unresolved. Treat the
exports as bounded disassembly/decompilation, not a complete native reconstruction.

Capstone operand scanning in find_xrefs.py found ReplaceXML xrefs at 0x768aa4,
0x768b0c and DocConfig at 0x768b54. Ghidra loader-raw.txt decompiles config init at
0x7687f4 with the input SHA. It reads `client.ReplaceXML`, default true, and can
register the document XML as `DocConfig` instead. The script bootstrap function
0xc54170 reads redirect.nxs and passes its bytes through the direct marshal/module
path; python-init.txt preserves that bounded function.

Exploratory exports begun mid-function were excluded from published analysis and
retained only in ignored private diagnostics. Their unaffiliated-register warnings
are not reliable entry-point evidence. The failed document XML marker and successful
loose-config marker are the decisive runtime observations for the usable workflow.

No native library or Ghidra program used by the existing MCP session was modified.
The MCP session still identifies the older ARMv7 program; this separate headless
workspace was used for actual ARM64 loader analysis only. All task-launched stalled
Java processes were stopped; bounded headless runs exited normally.
