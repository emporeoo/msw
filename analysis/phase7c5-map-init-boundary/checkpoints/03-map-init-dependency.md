# The first pending action is startup, not409

Active CombatSystem/CombatGame/combat_update/MapSystem sources and bytecode are
hashed in source_evidence.json and bytecode_audit.json. See the full ordered
dependency map in map_init_dependencies.md.

487 changes readiness only. The next CoreGameUpdate would set server PLAYING4,
reset ticks and call StartServerGame. First notification235 synchronizes tick
time. Then actors222, hero units, buildings and grass are created before409.
Those prerequisites cross this prompt's explicit no-sync/no-spawn boundary.
Directly sending409 after487 would violate the recovered online ordering.
The adapter will capture readiness and remain before235 rather than skip it.
