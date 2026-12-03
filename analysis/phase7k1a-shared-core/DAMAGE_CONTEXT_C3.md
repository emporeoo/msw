# Source damage context and victim integrations

2026-10-23. CONFIRMED source reconstruction; authored by continuation3 and pending
another reviewer. 7K-1A remains incomplete. No native/client/ability approval follows.

Incoming review and reproduced R1: REVIEW_CONTINUATION3_IMPLEMENTER2.md.
damage_context_source_impl2.py and dot_rows_impl2.py regenerate unchanged source
fingerprints and literal DOT row1010041101. No recovered code executes on the host.

The source damage API now propagates is_debuff, show_text, expose_vision, make_death
and the same extra_info object through the stages that supply it. DOT flags reach
post observers as weather_dot. DOT hits suppress hit flash. Passive/debuff/DOT hits
do not expose vision; explicit exposure false also suppresses it. Cure delegation
preserves show_text. Defaults retain ordinary damage wire/exposure behavior.

Nonlethal damage caps the reduction before fatal callbacks and existing death-state
preflights, including the soldier direct-kill override. Hero/soldier/structure owners
retain health, reward, guard-chain and death behavior. Raw proxy/native/state guards
remain. Arbitrary DOT buff timers, callback modules and live skills are not activated.

Verification:11 incoming context cases, four independent review cases and five
victim integration cases pass. Original selected C644/644 also passes after the fix.
The 20 cases are additive in the current runner. No incoming Python file changed
except the declared runner. Full regression on the new production is still pending.

Before implementation: independent review4 cases had one passive-exposure failure;
context11 had one failure/eight errors; victim integrations5 had five missing-option
errors. Initial building integration fixture used real damage subject to source
opening immunity and guard reduction, producing0.1 damage rather than a lethal hit.
That test setup was corrected to explicit large magic damage without changing any
production tolerance or existing test. Failed logs remain in Assignment1 private/.

Original acceptance still requires remaining damage/cure hooks, producer branches,
buff mechanisms/content, native approvals, original-client proofs and independent
review. These passing source/integration probes close only the named API gap.
