# Source spell-distance consumer

2026-10-23, Sol1. Pending independent review. Checkpoint C remains incomplete.

CONFIRMED recovered source: Spell defaults distance_type to2, ordinary attacks to1,
and explicit proto overrides win (fixed-distance teleport10005 uses0). The pinned
spellExecDistanceFormula adds the proto base to ModComplexType.UpdateResult. The existing
KitAttrMod.calculate(extra) supplies this arithmetic, including modifiers and locks.
spellOnModifyDistance gathers matching known spells with an authored distance field;
the attribute trigger sends NotifySpellDistance109 to the owning player.

KitCore now computes current source ranges from each registered slot/switch and modifier.
Learning notifications use that current range. The spell_distance attribute trigger
publishes the player notification for registered kit heroes. Unsupported hero registries
refuse before attribute mutation. atk_distance triggers remain refused because ordinary
attack consumers are separate. No spell module, target selection, projectile or teleport
cast is enabled. This is source arithmetic/replication, not a native geometry contract.
Dictionary iteration order from the original Python2 runtime remains UNKNOWN.

spell_distance_source_sol1.py/json pins the arithmetic, trigger, entity defaults and
typed notification schema. Seven additive cases cover regeneration, default1001 removal,
all91 active learning ranges with flat/percent modifiers, switch ranges/locks, fixed
teleport metadata and retained refusals. The pre-implementation run is retained in
private/spell-distance-development-v1.txt. C401/401 and E22/22 pass. Full results belong
in Assignment1 TEST_STATUS.md. No device/native run or original-client proof follows.
