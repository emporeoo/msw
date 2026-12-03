# Default QWER switching and return

2026-10-23, Sol1. PENDING INDEPENDENT REVIEW. C/D remain incomplete.

CONFIRMED recovered source: spellSwitchSlot/SwitchSpell follow the current spell's
switch_id, maintain a return record, copy share_cd, apply switch_gcd, notify94 with
current distance/cancel duration/cooldown, touch charge recovery, cancel the previous
return and publish ON_SWITCH_SPELL. The default auto-return waits cancel duration plus
switch_gcd, resolves upgraded spell IDs, switches back and publishes ON_AUTO_SWITCH_BACK.
is_reset_cd_on_switch_done resets recorded cooldowns and starts the initial spell's full
cooldown. Hero death does not release the yield component or clear passive hero slots;
the pinned default neutral-clock return continues while dead.

kit_switching.py implements this default one-step QWER path and explicit cancel back to
the initial slot. No command enables it as a skill cast. Source custom depth/target,
override/cancel-duration APIs, ordinary attack switching, passive fast casts, nonneutral
clocks and rebuild/reconnect publication are outside this implemented API. They are open
work, not completed functionality. The existing source publish policy is shared with
buff-add dispatch: ordinary errors log/continue, removed keys are skipped, added keys
wait. UnsupportedCombat propagates; prior effects are not rolled back. Priority/timed
subscriptions and Python2 equal-priority dictionary ordering remain unimplemented.

INFERRED replacement mechanism: switch callback Spell views receive match-owned GUIDs
on first use and retain identity until their source ID upgrades. This is not an original
GUID allocation-order claim. No GUID is transmitted by NotifyUISwitchSpell. Full spell
construction/private-state inheritance and module execution remain separate C/D work.

switch_source_sol1.py and switch_source_sol1_v3.json pin source bodies, death/respawn,
neutral YieldTime and event publication plus source flags/schema. Earlier v1/v2 records
are retained. Fourteen focused tests pass, including real MatchRuntime advancement,
Captain100121->100161->100121 after3000ms, upgrade during the wait, source Spider-Man
share_cd and1008 switch_gcd/return cooldown, callback error/refusal handling and cleanup.
Current full/focused regression state belongs in Assignment1 TEST_STATUS.md.

Captain passive shield-go/back events, speed/attack switching, projectile/native work,
genuine damaging client ability and full K0/K1/K2 acceptance remain open. No live
allowlist or native domain is expanded by this source consumer.
