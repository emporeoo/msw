# Region checkpoint

CONFIRMED from selected active source: GetLocationCodeByUid uses the default
queue when auth.u is absent. Original login_stage.SetDefaultLocation writes that
queue through DataQueue.push_int. MAS=4 exists in active 3.23.1327 consts and maps
to SOUTH_ASIA. CHN=0 is invalid for the active OVERSEA login truthiness guard.

Chosen development region: MAS=4, consistent with observed country MY. This is
local compatibility configuration, not an authenticated account region.
The region also travels as a top-level TryLoginGame argument, so it is server
relevant. The document development gate need not invent a new region code.

Plan: invoke the original SetDefaultLocation only at the guarded development
connection with empty identity/default, verify original lookup returns 4, then
reuse the validated creation/promotion. Restore the queue from a fresh backup.
CONFIRMED live-1: default 0 -> 4 on KCP; TCP fallback reads 4 unchanged.
Original AccountLogic.login reads region=4, retains active AccountAvatar,
is_doing_login=True and sends the real TryLoginGame. No region reset occurs.
No SDK identity or SAUTH is changed. Full runtime: private/live-1-runtime.txt.
