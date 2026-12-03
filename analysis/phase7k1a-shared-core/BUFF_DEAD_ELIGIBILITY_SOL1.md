# Dead-hero buff eligibility correction

2026-10-23, Sol1-authored; **pending independent review**. This is a followup source
correction, not an expansion of Sol1's independent verdict on Sol2's changes.

CONFIRMED recovered CheckCanAddBuff: a dead non-hero cannot receive buffs; for a
dead hero, a proto with positive max_duration is rejected unless
force_reserve_on_died is true. The branch checks the proto's duration, not the
caller's give_duration. Non-hero buff consumers remain unsupported here.

KitCore.add_buff lacked the hero branch. It could create shield effects/timers or
refresh an existing timed, non-reserved buff after death. The new guard returns
None before that mutation and before post-add events. It preserves reserved timed
buffs and source proto-duration0 behavior even with a positive caller duration.
This changes no living-hero branch, owner identity, damage path or geometry contract.
Pre-add, debuff and periodic hooks remain separately unported/refused.

Five new cases cover no effects/GUIDs/timers/notifications on rejection, no refresh,
reserved shield expiry, proto-duration0 and the exact source function fingerprint.
Two fail before correction; all five pass afterwards. Evidence:
development-dead-buff-sol1.json and private/dead-buff-precorrection-sol1.txt.
The 394-case focused suite passes. No accepted test or prior record changed.

The source preflight applies only to represented kit-hero buff consumers. It does
not claim complete CheckCanAddBuff eligibility or original dedicated-server parity.
