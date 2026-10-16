# Exact ARM64 mapper evidence

CONFIRMED target/library and ELF mapping are in arm64_mapper_target.json. Source native SHA256 is `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`. Mapped analysis SHA256 is `cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c`; AARCH64:LE:64:v8A, image base0. Both PT_LOAD segments, BSS and relocations are represented; instruction bytes remain unchanged. Ghidra arm64-final/arm64-mapped.bin was processed read only/noanalysis. The open ARM32 MCP program was not evidence.

| Native surface | Address |
|---|---|
|PyMethod table / mapper vtable / singleton|0x28fd5c0..0x28feec0 /0x276bd10 /0x2e57500|
|MoveOneStep binding / implementation|0xa170d0 (ifi,slot+0x1b8) /0xa28560|
|unit step / steering|0xa6bf50 /0xa6c04c|
|static classifier / raw query / IsObstacle2 binding|0xa54cd4 /0xa5a558 /0xa1a638|
|rocker search / A* / heuristic / stop|0xa57a80 /0xa82984 /0xa62414 /0xa624f8|
|smoothing / grid LOS / floating LOS|0xa513dc /0xa5a9f8 /0xa59efc|
|SetTile / reparent / nearest walkable|0xa30214 /0xa6bb88 /0xa57ec4|
|mapper update binding / implementation|0xa19da8 (slot+0x300) /0xa2df88|
|Create / loader / header / grid ctor|0xa255b4 /0xa251ec /0xa52ad0 /0xa52bb4|
|AddGadgets binding / implementation / factory|0xa13234 /0xa26374 /0xa494e4|
|UpdateTrigger binding / implementation / query|0xa214a8 /0xa3062c /0xa49074|

Narrow exports are retained privately with disassembly and decompilation. The speculative0xa1ac5c trigger export was excluded; trigger-binding-correct.txt and trigger-native.txt contain the verified binding. ExportMapper.java checks exact language/hash before any requested export. No analysis of unrelated native subsystems was needed.

CONFIRMED native numerical details: FPS30 produces integer33ms substeps, speed/30 per full step, remainder/33, float32 stores, and repeated DOWN resets trace. The rocker search has32 nodes despite a512 field elsewhere. Neighbor order NW,N,NE,E,SE,S,SW,W; cardinal/diagonal costs10/14; diagonal corner cutting disallowed; directional heuristic and strict native heap ties matter. Stop heuristic<=6; exhaustion uses lowest-heuristic fallback. Smoothing uses grid/float LOS and2cell lookahead, x5 on nonroot layers,150/120/90-degree segment thresholds at8/16/32 units and path length cap400. Heading change>5 degrees clears the trace.

Native update clamps delta to100000ms and iterates33ms steps. This is not evidence for the external scheduler. Parent changes clamp toward an inset map bound and find a walkable cell, using radius*8 on parent changes and1000 on blocked movement. Chebyshev rings scan top/bottom rows then side columns.

CONFIRMED bounded oracle: exact client native RUN_ENV_SERVER,42 source buildings, radius2/SetNoObstacleTrue, both faction masks/layers0and3;47 cases/2670 positions match the port exactly. INFERRED broader equivalence follows traced code and these samples. UNKNOWN: original dedicated server parity, unseen geometry/angle cases, dynamic unit/building collision, native gadget body-overlap thresholds and external timer cadence.
