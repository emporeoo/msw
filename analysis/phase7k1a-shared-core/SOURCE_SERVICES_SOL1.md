# Current review disposition, 2026-10-23

The sealed incoming wire/registry implementation was independently reviewed
within its stated bounds in REVIEW_IMPLEMENTER2_SOL1.md. This does not approve
implementer2 authored damage corrections or later bound recall module changes.
The historical author record below retains its original checkpoint status.

# Generic wire packing and source hook registry

2026-10-23, Sol1. **IMPLEMENTED, PENDING INDEPENDENT REVIEW.** These close
implementation gaps in two original 7K-1A requirements. They do not complete the
milestone, activate more abilities or supply original-client receiver evidence.

## Generic notification service

CONFIRMED source `NewPackParams` preserves the arguments supplied to it, including
trailing None. It does not fill omitted Python defaults. The frozen K0 schema has
629 notification classes. `extract_notify_service_sol1.py --check` verifies that
schema, the pinned implementation and the existing dummy-oracle [7, None] result.
It produces `server/combat_gateway/kit_notify_data.json`.

`kit_notify.pack` resolves the source opcode and delegates to the established
float32/nested-extension wire encoder. It refuses unknown names and unsupported
objects. Four classes with custom packers remain with their existing owners:
NotifyCreateActor, NotifyCreateUnit, NotifyUIKillHeroEvent and NotifyUnitLevel.
`KitCore._emit` packs before changing recipient/faction metadata or appending a
journal event, so encoding failures leave the journal unchanged.

Six tests cover all625 generic opcode resolutions, argument preservation,
extensions43/44, float32, malformed values, custom boundaries and journal routing.
The625 loop proves wire lookup only. Parameter semantic validity, recipients and
receivers for arbitrary notifications remain UNKNOWN until their consumers are
ported and exercised. No claim of625 supported gameplay notifications follows.

## Named source hook registry

CONFIRMED source `event_comp` and `EventCallback` fields are hash-pinned by
`extract_hook_service_sol1.py --check`. `kit_hooks` supplies the source
`(callback_record, unit, shared_arguments)` signature through Core.event_subscribe,
numeric/name event lookup, static kwargs, strict lazy expiry (`end_tick < now`),
ascending priority sort with reverse traversal, priority swallowing, publication
mutation and registered-hero bound-method release/teardown.

The source returns before ordinary callbacks when publication removes the last
priority entry. Duplicate priority registrations retain the source duplicate-key
behavior. Ordinary callbacks snapshot keys, skip removed keys and use the current
replacement record. Source callback errors log and allow later callbacks to run.
UnsupportedCombat propagates deliberately so missing coverage cannot become a
successful action. Process-control BaseException values also propagate.

CONFIRMED Captain's required passive uses two string events outside ECbEvent:
meiguoduizhang_shield_go and meiguoduizhang_shield_back. The pinned
gcore/spells/meiguoduizhang_shield_util.py (SHA256
6b3dac23b0da4618bdf897d6e285bd2054f0321dbbf17ec9a008b93657e638ef)
now supplies those names to the generated registry data. A separate case first
reproduced rejection, then verifies subscribe/publish/unsubscribe for both names.
Other unregistered custom source event names remain refused by the source API;
extend only with their pinned consumer, not invented gameplay. The source registry
is therefore implemented within the recorded event/registered-hero domain, not a
claim of every future custom event consumer.

INFERRED compatibility bounds: ordinary callback order uses Python3 insertion order,
not a claim about Python2 dictionary order; the default priority sentinel uses the
64-bit maximum integer. Foreign bound-method lifecycle covers registered hero
objects, not an unported arbitrary CombatUnit entity model. Source lazy expiry
deletes callback entries without inventing additional bound-owner cleanup behavior.

Existing direct callback adapters keep their keyword signature, exception policy
and empty-event dictionary contract. Replacing a source record through that adapter
detaches its priority/bound metadata. Source event_unsubscribe removes empty events;
release clears both representations. All legacy attribute interaction and pre-damage
coverage guards remain binding. In particular, an expired pre-damage registration
can still conservatively refuse before dispatch. This does not implement the
pre/during-calculation damage stages.

Actual recall now registers source EventCallback records for both take-damage
events. A deleted or replaced recall handler refuses damage before HP/journal
mutation. Seventeen cases cover signature, expiry boundaries, priority/mutation,
error policy, adapter compatibility, bound cleanup and this real recall integration.

## Verification and review

Initial notify test used an incorrect guessed channel opcode102. The pinned source
is90; the new test was corrected, with its first bytes/log preserved privately.
Initial combined hook run511 had one legacy empty-dictionary mismatch. Production
adapter compatibility was repaired; focused511/511 then passed. A subsequent close
check includes an empty legacy dictionary retained after unsubscribe and passes all
17 registry cases. Accepted historical tests were not changed.

After full v1 passed1600/1599/N1, a follow-up duplicate-registration probe reproduced
stale priority metadata when replacing a source record through the legacy adapter.
The adapter now removes all residual priority keys for that replacement, while the
source unsubscribe API retains its single-removal behavior. The same new test now
includes duplicate registration; failure log is retained privately. Focused v3 and
full v2 verify the fix. Neither full result constitutes independent approval.
Full v2 also passed1600/1599/N1. The subsequent custom-name dependency adds one case;
focused C now has512 cases and full v3 records the final production state.

The latest full result, production hashes and retained-environment restoration are
owned by Assignment1 TEST_STATUS.md. Review this change alongside the earlier
post-damage corrections/payload work. No different reviewer has yet reviewed these
authored changes, and the author does not approve them.

Next original C group is the cohesive cast lifecycle in
CAST_LIFECYCLE_CLOSURE_SOL1.md. Generic wire packing and source subscriptions remove
two prerequisites; charge/parallel/immunity and actual module activation remain open.
