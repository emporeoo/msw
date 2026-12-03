# Speed consumer, 7K-1A

2026-10-24. Batch 2 VERIFIED WITHIN ITS DOCUMENTED BOUNDS. Final separate review
SOUND (REVIEW_SPEED_REPAIR.md), final full1862/1861/N1.
7K-1A remains incomplete. No live allowlist or milestone acceptance.

## Source contract

CONFIRMED by pinned speed_source_k1a.py and read-only source inspection:
modUpdateAttr calls UpdateResult, then SpeedSpecialModify(time_rate) when
calculation is unlocked. The separate modifier lock_list selects the first
locked value inside UpdateResult; it still receives SpeedSpecialModify.
This port supports neutral clocks only and no calculation-freeze mode.
Above 52, speed becomes 52 + excess * 0.5; below 22, 22 - deficit * 0.5.
The result is the notified attribute value. _ModUnitAttr_Speed gives the mover
max(round(speed, 2), 1e-05), using Python 2 rounding of the exact binary value.

CONFIRMED source damping: remove and re-add value * py_arg * ratio under the
buff key at 100 ms updates. Fountain row 100025 contributes speed pct 0.7.
Source pct arithmetic retains float residue; the mover receives rounded speed.

## Native evidence and classification

CONFIRMED GX on the 44 measured fixtures only: the ARM64 client in
RUN_ENV_SERVER and production StaticMapper agree on 4840 positions per
repetition, with two identical repetitions. This is not dedicated-server parity.
See ../phase7k0b-native-contracts/speed_k1a/REPORT.md and REVIEW_CAPTURE_K1A.md
for the complete inputs and limits.

Conditions include 15 Hz 66/67 ms steps, faction 1, root and tile 3, radius 2 /
model radius 5.5, 42 static buildings, SetNoObstacle(True), obstacle class 10,
map class 0, steering speed/walkable angle 999, and a fresh mapper per fixture.
Measured speed values range from 1e-05 to 61.3. Floor samples hold position;
18 fixtures end stationary, limiting wall-sliding coverage. Untested speed values,
starts, radii, factions, tiles and deltas remain INFERRED. Source attribute
arithmetic is separate evidence. AI/soldier and dynamic collision paths are not
covered. No GB bound, GM primitive, or owner domain approval follows.

## Ownership and compatibility

KitAttributes.prepare validates the speed consumer before attribute installation
or buff replacement. Unknown fountain owners and non-neutral clocks refuse before
these changes. KitSpeed.set_speed updates movement and its mapper together.
MatchRuntime.register_lane synchronizes a supported kit hero's effective speed
before publishing the lane, including late registration and re-registration.

fountain.py remains byte-identical, SHA-256
5a6ffad17fb8f50bf11e091c0ace8171642c6436f962baccdd631c0b1e39fdb5.
For kit lanes, runtime invokes KitSpeed.update_fountain: the historical fountain
updates an isolated movement object, its status/trigger clock is retained, its
speed notification is suppressed, and its ratio feeds the shared attribute model.
Only the shared attribute flush publishes kit speed. Non-kit lanes call the
historical fountain directly. This is a replacement-server compatibility adapter,
not the real home_speed_refresh or a complete damping buff implementation.

The historical fountain's center/radius approximation remains INFERRED. No real
100025 buff object or add-buff notification is introduced. C-TRIGGER and general
damping buff support remain required for original content closure. Captain
shield-go still needs attack switching; 10018 still needs trigger integration.
AI speed, charge_speed, and the two speed-dependent DOT rows remain separate work.

## Verification and preservation

Original unaccepted test_speed_k1a.py, test_buff_groups.py, and
test_kit_attributes.py remain unchanged. Guarded successors inherit every other
case. Buff-group refusal uses still-unported atk_distance rather than newly
supported speed; positive grouped speed replacement is tested separately.
test_speed_repair.py covers locks, rounding, mutation boundaries, lane binding,
runtime fountain/notification ownership and the historical fountain hash.
Fresh full speed-repair-v1 passed 1858/1857/N1. The separate reviewer found a
retained-buff metadata mutation before unsupported speed refusal. Three deep-state
cases failed before the added preflight and pass afterwards; source pre-add callback
side effects and ignored lower-rank behavior remain. Final recheck SOUND:46 focused +10 adversarial probes. Final full
speed-repair-final-v3 passed1862/1861/N1,773 C/35 E,46 production hashes.
No new device/native capture or original-client gameplay proof was performed.
