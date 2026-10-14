# Success semantics

CONFIRMED selected source d25f6b0e: TryLoginGameResult always processes failure
or its failure fallback and calls StopLogin. A fabricated code=0 is unjustified.

CONFIRMED selected source 13631d22/09fea869/95165a50: PlayerAvatar promotion calls
statusTransitionTo(ONLINE); NONE -> ONLINE invokes EventOnPlayerLogin, which
sets genv.player, invokes OnLoginSucc, then SDK reporting and hall_main.Start.

INFERRED server behavior: create initialized PlayerAvatar then send inherited
become_player. This reuses confirmed entity wire methods, rather than adding a
success reply. Live validation remains pending. No unknown auth is validated.

CONFIRMED local identity requirements: missing legacy identity did not prevent
the real request. Replacement backend can own a compatibility account identity;
no Google/NetEase credentials need fabrication. Post-login SDK reporting still
requires an audit before live promotion.
