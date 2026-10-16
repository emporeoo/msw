# Evidence limits

CONFIRMED (source + bytecode + live): 546/515/SetRedundancyCnt names, shapes, handlers,
no replies, 246 causality; synchronous StartServerGame (no yield) so these cannot gate
228; MapInit sends 409 before component init; monster boss 591/556 payloads and order;
helper 4086/4099 and God 2085 constructors; post-MapInit subsystem order; 228 contract
and receiver effects; nine post-409 packets accepted with zero tracebacks; client
iteration order of its four map components matches the CPython 2.7 model.

INFERRED: server play_comps order (validated model, no server binary); helper/God GUIDs
63–65 (isolated allocator, not original global NewGuid consumption — subscriptions,
spells and triggers consume GUIDs in the original); all-visible helper mask; server
`IS_USE_WORLD_VIEW_SOUND` equals the shipped False; SetRedundancyCnt server effect.

DEFERRED by scope (client-facing in the original, not needed by 228's receiver):
NotifyAddImmune 102 for helpers/God (and, from 7C-6, buildings); faction spell 10016
buff 100161 on F1 buildings plus its 2 s timer; all spawn/monster/mark/countdown timers;
dynamic-data coroutine; game-over timer.

UNKNOWN: live 228 behavior, 388 effects, recurring 235 cadence/contents under real
simulation, native scheduler cadence. No blocker remains for the pre-228 boundary.
