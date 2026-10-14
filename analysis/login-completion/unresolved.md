# Unresolved

Resolved: region 0, actual login request/schema/fields, minimum safe PlayerAvatar
construction, compatibility numeric identity, first lobby-specific request.

Remaining: PlayerAvatar promotion and actual ONLINE/EventOnPlayerLogin/
genv.player/hall_main.Start. The GetHallActs constructor retry reached the hard
lobby boundary before promotion could be released. No further live experiment
belongs to this task, and no lobby response was implemented.

Source-backed OnLoginSucc returns early without auth.u for local bookkeeping;
the original event caller then continues. Its post-promotion SDK reporting and
hall transition have not been exercised. Official authentication semantics are
unknown and are not required by the replacement request parser. SDK credentials
and signed tokens will not be fabricated.

Next bounded milestone: audit tightly ordered proven creation/promotion before
the 100ms activity retry, verify actual success, stop with GetHallActs unanswered.
Later hall/profile requirements remain outside this login bootstrap evidence.
