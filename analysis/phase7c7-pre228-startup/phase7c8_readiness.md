# Exact next starting task (Phase 7C-8)

Phase 7C-7 is complete: every one-shot client-facing step before 228 is implemented and
live-accepted; the exact next source action is `NotifyAll('NotifyStartGameGo')`.

Recommended 7C-8 start (needs explicit authorization because it crosses into
gameplay):

1. Decide whether the deferred one-shot effects should be sent first for parity:
   NotifyAddImmune 102 (helpers, God, buildings) and faction spell 10016's buff 100161 on
   F1 buildings. Audit their exact packers (`NotifyAddImmune`, `NotifyAddBuff`) before
   adding them; neither is required by the 228 receiver.
2. Send exactly one 228 `[228]` (`0700000008000a0391cce4`) after the existing chain,
   then audit 388 `NotifyStartCombatVX` (unit-GUID list order is Py2 dict order of
   member GUID → unit GUID; PreNotify adds buffs 100043/100045/100044) and
   `SendGameLoaded`.
3. Capture the first client traffic after 228 (expected: UI/game-start, then input/
   frame-driven requests) and the client's expectation of recurring 235 before any
   movement work.
4. Only then design the bounded `CoreGameUpdateFrame` replacement (1000 ms 235
   accumulator with `is_force=False`), still without movement/AI/damage.

Use `--stage pregame` as the base and add a new explicit stage. Take a fresh device
backup (this cycle is cleaned up). Expect the two late privacy dialogs in the
original-control flow (tap OK at 960,593 and CONFIRM at 1160,768).
