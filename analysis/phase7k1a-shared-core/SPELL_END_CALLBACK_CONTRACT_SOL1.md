# Spell end and channel-break callbacks

2026-10-22. Implemented offline, independent review pending.

CONFIRMED source SpellEnd publishes ON_SPELL_END(event_spell, break_type), after status,
current spell, animation and module cleanup. BreakChannel publishes ON_CHANNEL_BREAK
with event_spell after SpellEnd, unless the module SpellChannelBreak returns false.
Recall returns no value when dead, so death ends the spell without ON_CHANNEL_BREAK.
The old port used spell instead of event_spell; five new explicit-signature tests all
raised TypeError before the correction. They now pass, including callback reentry and
throwing callback behavior. Source fingerprints: spell_end_source.json.

A callback starting a new cast runs after the old cleanup and must survive it. Exceptions
propagate after cleanup and skip later channel events; no generic rollback is promised.

The source break_event cooldown branch occurs after SetCastStatus(NONE). The old refusal
comment incorrectly claimed the reverse. The unsupported branch remains preflighted
before replacement-server mutation as a deliberate fail-closed boundary. Real break_cd
reentry still requires the source animation-time/rate/event clock; it is not implemented
by this callback correction. PRE_CAST/parallel/immune paths remain open. No new geometry,
live ability or original dedicated-server parity claim is made.
