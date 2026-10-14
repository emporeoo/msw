# Remaining limitations

No major blocker remains for the bounded minimal lobby. Phase 6A is complete.

- SDK UID/UIN/SESSION/auth.u remain absent. Official authentication was not
  recreated. Original local account saving still skips its auth.u branch.
- Store GetHotStoreData has a caught optional async timeout. SDK product query
  returns HTTP 404. Shop/purchase usability is not claimed.
- Social, invitations, mail, talents, daily missions, battle pass, race and
  progression services remain unanswered. Client defaults render the base hall;
  opening all feature panels has not been tested or claimed.
- The empty activity callback completes the initial activity wait. Existing
  local static prototypes still produce optional act_OnClientMessage requests.
  No events/rewards/activity content was invented or sent.
- Display name remains its existing empty default; level 1, zero currency and
  Thor display are original client defaults, not granted progression/ownership.
- Combat-server ping probes are unavailable. Hall TCP ping is independently
  healthy. No match/practice/battle creation was attempted.
- Gateway is bounded and closes after its observation deadline. Unbounded
  serving, reconnect/resume and durable identity are future work.
- Optional response schemas explicitly marked UNKNOWN in the catalog were not
  guessed or implemented. Known optional callback associations are INFERRED
  unless their complete async contract was traced.
- 91 normal updater extension archives were downloaded by the unmodified client
  and retained unchanged. Exact count/hashes are authoritative in cleanup.json.

Next bounded milestone is durable guest/account/player state. No persistence or
match subsystem was started by this task.
