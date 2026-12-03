# Source late damage-stage continuation

7K-1A remains ACTIVE, INCOMPLETE. All code here is authored by implementer2 and
needs a different reviewer. These are source mechanisms, not dedicated-server
parity or new original-client skill evidence.

CONFIRMED source: final_damage_source_impl2.json fingerprints DealDamage and its
post-resistance ON_DAMAGE_BEFORE_MOD_HEALTH observer, attacker
ON_FINAL_BEFORE_MAKE_DAMAGE ratio list, and victim ON_DAMAGE_BEFORE_MOD_SHIELD
subtractive list. ADDITION skips the first observer and retains both mutators.
Ratios apply in list order, then clamp to zero. Shield reductions subtract their
sum and clamp again. The downstream shield, inherent shield, direct-kill and
vamp branches consume the adjusted amount in their existing source order.
Nonfinite callback values refuse before shields/health are spent.

The source event registry carries actual Spell, caster and target identities,
damage type, critical state, first-target flag, subtype and origin at the stages
where the source supplies them. extra_info remains None in this API domain.
Ordinary callback errors follow source logging/continuation; UnsupportedCombat
continues to escape as the project's fail-closed boundary.

Ten focused cases pass. Initial pre-implementation probes reproduced the
unsupported-stage guard (five errors, three cases already passed). The later
first-target and shield-spending cases add positive integration coverage.

CONFIRMED producer source: late_organic_source_impl2.json fingerprints actual
common_close_atk.SpellHit and Action_DealDamage. The primary hit calls the action
with one target. Secondary NORMAL_RANGE damage uses a separate action call, so
both primary and first secondary receive is_first=True, later secondaries False.
The decoded100101 producer now supplies this context and repeats the source
dead/invincible/immune check after callbacks. An empty result is unapplied.
Four source/producer cases cover real GUID, resulting health, these flags and
callback immunity. An initial organic probe used reversed subscription arguments;
that fixture error was corrected. It is not evidence of a production defect.

Numeric helpers still refuse these subscriptions because they lack this source
Spell contract. Existing selection/geometry, module allowlists and native gates
are unchanged. Other pre/during-damage stages, complete DOT/debuff/options and
all original acceptance requirements remain open. The full damage pipeline is
not complete. No source test or accepted evidence was edited to permit these stages.

Current verification: full implementer2-duration-v1 passed1681 run/1680 successful,
N1 sole expected failure,592 C/35 E. It predates these damage changes.
Focused selected C plus late/tower cases passed604/604 before the organic extension.
Full implementer2-late-damage-v1 is running with608 C/35 E,41 production hashes.
No new native/device/gateway run. Assignment1 TEST_STATUS.md owns current results
and retained environment state. Continue directly to remaining source stages.

## Early-veto, post-absorption and pre-defense continuation

Full late-damage-v1 PASSED1697 run/1696 successful/N1 only,608 C/35 E.
The source veto now publishes attacker/victim/event_spell/hanle_result before
immunity/critical/absorption; the source misspelling and first-result rule remain.
Seven focused cases pass, including unspent shields/resource/critical pre-roll.
ON_ALL_DAMAGE_CALC_OVER observes spent shields and subtracts the same reduction
sum from post-shield real damage and pre-shield vampire damage independently.
Seven focused cases cover this distinction, ADDITION, negative reductions and floors.
Invalid callback data at this late stage refuses after source absorption has occurred;
this API does not promise rollback of already executed source callback mutations.

Before-make ratios and before-take reductions now run after crit and before defense.
The victim's damage field is adjusted, while event_damage retains the source
pre-attacker snapshot. ADDITION bypass and the later minimum-one floor are retained.
Nine new cases pass. Four incoming unaccepted refusal tests have guarded successors;
original files remain unchanged, all other assertions remain selected. Numeric helper
refusal tests remain selected unchanged. extend_damage_tests_impl2.py records the
exact limited method transformations. No accepted source/evidence tolerance changed.

Initial full focused selection had one generated-test fixture NameError (missing match
import); fixed. Current focused631/631 passes. Skip-stage probes were strengthened to
record callback visits outside the source exception-catching boundary. They do not
rely on AssertionError escaping a source event callback.
Full implementer2-predefense-v1 is selected next,631 C/35 E and41 production hashes.
These stages still need another reviewer. Original damage/cure and C acceptance gaps
remain open; complete pipeline, native/live ability and milestone approval are not claimed.

## Source health/fatal callbacks implemented, pending review

Full implementer2-predefense-v1 PASSED1720 run/1719 successful/N1 sole expected
failure,631 C/35 E. Audit passed994 scanned files, no secret hits or incoming
analysis drift; retained database rows match. Health-calculation ratios and fatal
proxy vetoes now pass11 source cases plus two decoded organic integration cases.
They suppress post-observers, timestamps, stats, vision and death queue; earlier
source vampire cure remains intact. Amplified reductions recheck existing fatal
state safeguards. Raw/opaque proxy flags and numeric missing-context guards remain.
Focused current644/644 passes. Full implementer2-health-v1 is selected next,
644 C/35 E,41 production hashes. Next acceptance gap is complete source DOT/debuff/
notification/vision/options context; no new module/native/live allowlist is enabled.
Authored code remains pending a different reviewer. No milestone self-approval.

## Health-stage verification and context continuation

Full predefense-v1 PASSED1720 run/1719 successful/N1 only,631 C/35 E.
Source ON_BEFORE_CAL_HEALTH applies ratios after the health floor. Any nonpositive
ratio vetoes even when two negatives multiply positive. A nonempty fatal proxy
list vetoes even when its first value is False. Vetoes return before observers,
timestamps, statistics, vision and death. Earlier source vampire cure remains.
The existing fatal-state checks run again after amplification, without reapplying
the health floor. Numeric missing-context health subscriptions fail closed.
Eleven health cases and two additional decoded-attack cases pass. Focused644/644
passes. Full health-v1 is running,644 C/35 E,41 production hashes, fixed selection.

Next source context probes exposed a current-tree defect: actual passive100151
metadata still emitted NotifyVisionBlown. The source DoModifyHealth excludes passive,
DOT and debuff damage from exposure. Additional probes reproduce DOT refusal and
missing show_text/make_death/extra_info options. Initial context fixture had a
NameError, corrected before the meaningful failing run (one failure/six errors).
New literal-only DOT row evidence does not activate its buff/module or any hero.
