# Minimal practice implementation

PracticeExperiment subclasses the SQL-backed hall experiment only in --practice
mode. It adds installed openhero91 to the outgoing PlayerAvatar profile. Saved
profile, identity and hero_comp remain unchanged. Existing packet/schema/zlib
encoders remain the source of wire bytes; no new protocol framing or transport.

StartLocalGame{} creates a local server bookkeeping record with generation ID,
persisted aid/role_guid and LOCAL_REPORTED state. Duplicate start is idempotent;
another player cannot take it over. No mode/map/hero is assumed from the empty
RPC. Original client owns actual map ID and roster. LeaveCombatGame clears the
record idempotently; connection close also clears it. Nothing enters PostgreSQL.

The public catalogue resolves the passive empty-hero blocker without ownership
or a data-check bypass. First implementation live run practice-03 reaches battle.
practice-05 confirms control and teardown. No new S->C practice callback is sent:
the active flow does not await one. Historical persistent-hall mode is unchanged.

18 new tests plus unchanged84 yield102 passing. They cover schema/index/target,
binary keys, absent mode handling, invalid arguments, SQL identity/profile
isolation, catalogue encoding, full compressed stream split points, membership,
idempotency/cleanup, hall responses and practice-only bounded observation limits.
