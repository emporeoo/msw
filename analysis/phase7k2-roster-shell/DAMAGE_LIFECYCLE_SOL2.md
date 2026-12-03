# All91 kit-enabled damage and scheduled rebirth

Sol2 evidence candidate, 2026-10-23. PENDING independent review.

test_roster_damage_lifecycle_sol2.py exercises each of the91 source heroes as a registered
victim in an isolated two-hero CombatDamage with roster_shells and kits enabled. It uses
real BuildingEntities, MatchRuntime, the shared source damage service, death queue,
rewards and500ms reborn phase. A real source1007413 combined armor/shield buff must be
removed completely by the lethal hit and death. Original dedicated-server parity UNKNOWN.

Each victim grows to source level18, receives the actual source buff, then receives an
explicit numeric REAL-damage service fixture large enough to exhaust its shields,
inherent resource shield and health. The test checks one kill/reward, empty death queue,
no refusal, shield/defense/timer cleanup, scheduled well rebirth and energy-only fill.
No direct call to _reborn_unit substitutes for the scheduler. Pre-buff effective
attributes must match after death; retained modifier object classes may differ.

This is CONFIRMED replacement integration within that fixture. It does not prove a
Captain spl2 cast, any hero's passive or normal attack, native selection/geometry, real
world actor/selection startup, a client receiver or dedicated-server behavior. Captain's
previous independent K0 disposition stays1/91 on its sealed incoming snapshot. Other90
complete K0 scenarios remain open. No new native or live domain is authorized here.

Development logs private/damage-lifecycle-{first,second,third,fourth,fifth}-sol2-v1.txt
preserve fixture corrections: nonexistent drain helper, comparing modifier classes
instead of effective values, and omitting the real BuildingEntities required for
MatchRuntime's combat phase. The final real registry/runtime path passes all91 subcases.
Those fixture errors did not require a production change or an altered historical test.
