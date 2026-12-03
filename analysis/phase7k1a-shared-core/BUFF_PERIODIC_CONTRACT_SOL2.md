# Source100130 periodic buff lifecycle

2026-10-23, Sol2-authored. PENDING INDEPENDENT REVIEW. C remains incomplete.

CONFIRMED: periodic_source_sol2.py/json derives the exact promoted100130 proto and
cb_buff_tick_no_first template through pinned literal extraction. Original source,
source pins and existing extractors are unchanged. Runtime data is separate from the
existing kit_core_data.json; register_c_v2.py adds exactly the two new production paths,
preserving register_c.py byte-identically to the incoming seal. Prepared runtime data
was kept privately while the preceding full suite completed, then installed for this
increment. No recovered Python was executed.

The standard add_buff path now accepts that exact callback configuration with its
actual10013 spell/caster context. It installs the periodic coroutine before the expiry
timer, matching ApplyBuffCallback's position. No first-frame callback; the first wait
is5000ms. After each wake, a released buff exits. A live buff executes its actual zero
health-cure row through KitDamage, invokes its local on_tick callback, then always waits
another5000ms, even if the callback deleted the buff. Refresh does not create a second
coroutine or restart its clock. Delete/death is observed at the next periodic wake;
match close cancels all waits. Delayed frames schedule the next wait from actual resume,
as the source's yielded event_cd does, despite its separately computed unused tick_time.

The proto normally expires at1000ms, before the first5000ms callback. Base/power are
zero, and show_hp_preview is absent. There is no invented level-up healing or expected
cure notification. Existing supported pre-add duration extras can extend this lifetime;
tests then verify repeated zero-cure ticks and local callback behavior. No new native
contract, GM model, live spell or automatic passive activation follows.

Other callback prototypes/effects, scaled waits, modified100130 configuration and absent
or foreign spell ownership remain refused. Ordinary callback errors retain source
unfinished-task behavior; UnsupportedCombat uses the new terminal refusal policy. Prior
callback effects are retained; no general recovery/rollback is promised. Full common_lv_up
still needs its source passive registration/FastCastSpell and damage-subscription consumer.
FastCastSpell checks spellIsForbid, whose cannot_forbid root-parent-tile branch remains
unrepresented, then publishes ON_SPELL_END/statistics. Bypassing that path would not close
common_lv_up and has not been done.

Twelve new cases pass: normal first-tick-after-expiry/no cure, extended repeat, refresh,
delete during callback/final wait, death, refusal, ordinary callback failure, delayed-frame
cadence, unsupported config and match cleanup. Source record reproduction is included.
The pre-implementation9-case record retains8 missing-data errors. Current focused pre-add12,
delete lifecycle9, amount timers14 also pass. Fresh Captain world witness sol2-periodic-v1
passes current production, retaining all Sol2 review debt. Full results belong in Assignment1
TEST_STATUS.md. No native/device probe was needed for this code; later parent-tile evidence
is separate in A. Original-client combat proof is open.

Followup source check reproduced a local callback with on_tick_callbackargs=None being
skipped after a TypeError. Source tests argument truthiness and calls without arguments
when falsy. The one-line correction now preserves that branch for None/empty containers/
False/0; the twelfth case covers them. Pre-correction private JSON/log is retained. Full
integrity seal-v1 passed1527/1526/N1 before this correction; current seal-v2 includes it.

The same source check also preserves callback truthiness: a falsy callback is skipped
while its periodic task continues. The twelfth case now checks both argument truthiness
and a falsy callback. Final source-truthiness seal-v3 validates this one-line followup;
seal-v2 remains preserved as the earlier production snapshot.
