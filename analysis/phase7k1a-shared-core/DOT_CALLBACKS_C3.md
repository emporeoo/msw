# Actual periodic DOT/debuff callback service

2026-10-23. CONFIRMED source mechanism and integration, authored by continuation3,
independently approved within the exact six-row bounds in REVIEW_DOT_C3.md. This does not activate a hero ability or close7K-1A.

dot_callback_source_c3.py verifies the original callback table hash and existing
buff-system/callback function hashes, extracting six actual literal rows:
3011610 and1021131-1021135. Their source cb_buff_tick callback uses the buff target,
buff damage row0 and amount ratio, immediate first frame, then neutral unit-bound
waits. It calls Action_DealDamage with subtype BUFF, is_debuff=True and row text flag.
Existing source100130 retains its separate callback and delayed first tick.

Two other literal DOT rows,1010041101/1010041201, have speed attributes. They remain
unloaded and require the existing native speed consumer approval. No whitelist,
native bound, cast module or playable roster is expanded. Data extraction does not
establish gameplay implementation for those two rows.

The six rows now use ordinary owned buff creation, grouping/replacement, debuff
pre/post events, source damage context, shield/health/fatal stages, death/rewards and
expiry/teardown. Before-debuff proxy lists veto even with False. Invincible targets
reject debuffs after that event. Immediate damage observers may delete the new buff;
the creation path then returns before expiry arming or NotifyAddBuff, matching the
source post-ApplyBuffCallback release check. A source coroutine still yields once
after its tick callback deletes the buff; it exits on the next resume.

Sixteen focused cases pass: all five magic ranks, immediate/periodic timing, source
Spell identity, DOT/debuff/subtype/wire, proxy/invincibility, health veto, refresh,
caster replacement, late-frame behavior, death/reward once, literal zero-damage
minimum-one physical DOT, deletion/reentry and teardown. Initial missing-row errors,
the reproduced NotifyAddBuff-after-deletion failure and all final logs are retained
privately. Independent review reproduced two further event-order defects: dead
timed eligibility must follow BEFORE_DEBUFF, and deletion from either debuff post
event must suppress final ADDED_BUFF and return None after both post events. Four
additive failure cases now pass after correction. Independent729/729 C plus four
extra eligibility probes pass; final full continuation3-dot-review-v1 passes1818/
1817/N1,729 C/35 E. Retained rows match and PostgreSQL is restored stopped.

Equal-deadline timer ordering remains the existing INFERRED replacement-server
policy. Current expiry at4000 precedes a later-created equal-deadline periodic resume,
so the4000ms magic buffs hit at0/1000/2000/3000. No original-client/native proof is
claimed. All source pins, incoming tests and accepted historical evidence remain.
