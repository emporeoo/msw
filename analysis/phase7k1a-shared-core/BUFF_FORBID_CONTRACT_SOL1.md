# Buff-owned spell forbid tokens

2026-10-22. Implemented offline, independent review pending.

CONFIRMED source buff_system.AddBuffFromProto sets forbid_icon indexes using the buff
GUID before attributes/timers/notification. Existing same-ID refresh/stack paths return
before this step and do not add another token. DelBuffFromUnit cancels after deletion
notification and before local on_del_callback and ON_DELETED_BUFF.

The existing supported-buff service accepted forbid_icon but silently omitted it. Seven
new source-shaped scenarios reproduce four failures/two errors before implementation.
The implementation uses the existing KitCasting token service and _forbid_icon_slots mapping.
It resolves all indexes before GUID/attribute/event mutation, keeping unmodelled slot groups
refused. Token identity must preserve other buffs/casts forbidding the same slot.

Tests cover notification order, same-ID refresh, overlapping buffs, callback re-add,
unsupported-index preflight, expiry/death and recall eligibility. This is shared offline
service support; no new live ability, geometry approval or complete-kit claim follows.
Source fingerprints: buff_forbid_source.json. Dedicated-server parity remains UNKNOWN.

Current seven integration cases pass. Forbid cancellation precedes post-delete callback
and event, so same-ID callback re-add owns a new surviving token.
