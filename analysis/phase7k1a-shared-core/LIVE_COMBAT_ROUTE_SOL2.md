# Next original-client combat skill route

Updated2026-10-23. Source investigation and shared animation/coroutine dependencies;
no new device experiment or live proof.

CONFIRMED pinned source entry points were read with review_source_sol2.py:
meiguoduizhang_spl1.SpellStart, meiguoduizhang_spl3.SpellStart and
meiguoduizhang_passive.SpellStart. Full source hashes remain in the K0 lock.

- Shield throw starts animation and tracks outbound/return targeting. Its damaging
  consumer requires projectile/selection closure; a server-side direct-damage injection
  would not prove the original skill.
- The ultimate installs force-move animation events, a target-death subscription, line/
  bind effects and a range trigger. It cannot be enabled from the current shared cast core.
- Passive subscribes to shield-go/back events. Owned buff absorption is a prerequisite,
  not a replacement for the actual throw/return and passive dispatch.
- spl2 still has the explicit OD-A1 crash gate. The broader 15 Hz domain is unapproved.
- Flash and Heal retain C-TELEPORT and C-SIGHT dependencies respectively.

INFERRED priority: finish the source projectile and animation consumer closure for shield
throw as the next combat vertical slice, with every geometry input checked against the
existing approved domain. UNKNOWN whether that full consumer fits OD-A1 without another
owner decision. Do not add any of these spells to PORTED_CODES until closure and relevant
source/integration/native tiers pass. A genuine 489 skill input and correlated original
receiver/HP/cooldown evidence remain required, with device and DB restoration.

CONFIRMED continuation: source animation clocks, action callback wrappers and neutral
coroutine waits are implemented offline. The actual201ms magic1 missile event is verified
through the callback bridge, without a real projectile or combat cast. Default module
event dispatch, crash/guided/acceleration bullet ownership and native trajectory/collision
contracts remain. Do not interpret that plumbing test as a live or completed skill.

## Decompiler defect resolved before porting

CONFIRMED: `_TryCreateNextGoBullet`'s recovered text has a false outer
`if not last_target` and a bogus `None if 1 else ...` expression. That text would leave
target_list uninitialized on one path and take the wrong next-projectile branch.
Pinned normalized Python2 bytecode in throw_branch_sol2.json instead proves:

1. Set ignore_list to None or (last_target,), then select on both paths.
2. A nonempty target list jumps to sorting and guided bullet creation.
3. An empty list with a previous target creates the extra bullet and returns.
4. An empty list without a previous target creates the rotated return bullet and returns.

inspect_throw_bytecode_sol2.py verifies the exact jumps and source image hash using xdis;
it does not execute recovered bytecode. This removes a concrete source-porting defect,
not the bullet geometry/native gate. Keep source masters unchanged.

## Sol1 dependency clarification, 2026-10-23

CONFIRMED: verify_throw_distance_sol1.py and throw_distance_sol1_v2.json pin the actual
100ms DistanceCheckAndBack loop. Strict3D length < distance continues polling; equality
or excess creates a return bullet, destroys outbound and jumps back without a break.
Outbound destroy calls ClearDistanceCheck, which stops/removes caster/target handles.
Do not invent an explicit break or treat neutral coroutine plumbing as native teardown
proof. Native destruction callback timing and self-cancellation remain UNKNOWN. Required
crash-unit/obstacle-unit collision/socket, smart-guided/accelerated return and replication
consumers are not approved by OD-A1 selection/crash-free-spl2 approval. No skill enabled.
The initial throw_distance_sol1.json is preserved; v2 clarifies the equality wording,
with identical bytecode assertions. No native evidence changed.
