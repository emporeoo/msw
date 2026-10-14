# Remaining limits

No blocker remains for the Phase 6B persistence/restart goal.

- Guest association uses trusted local ADB plus a reversible project observer.
  It is one bounded client at a time, not public remote authentication. Future
  multi-install/remote access needs its own project credential transport design.
- Runtime AccountAvatar/PlayerAvatar ObjectId handles retain the Phase 5 values
  within each isolated connection. Durable account aid/player role_guid come
  from SQL. Multi-client entity routing and reconnect/resume are not implemented.
- SDK UID/UIN/SESSION and auth.u/t remain absent. Original SAUTH is unchanged;
  OnLoginSucc still skips provider-owned local account saving. The project file
  is the only persistent client guest credential.
- Losing that file selects a different guest. No account recovery/management
  workflow is implemented. Retain ignored database data and client file.
- Minimal profile name is empty, level 1, content maps empty. Original zero
  currencies/default display persist by client defaults, without content grants.
- The narrow save_profile repository path is tested; current hall does not
  mutate that profile, so there is no speculative save-on-logout RPC subsystem.
- Previous optional shop/social/SDK/telemetry timeouts remain as documented in
  Phase 6A. Critical activity/pong/time callbacks and hall entry remain healthy.
- PostgreSQL is the existing installed 18.1 binary, in an isolated project
  cluster. No Docker installation, Compose configuration or system service
  credentials were required. Production deployment/operations are out of scope.
- Matchmaking, practice creation, battle preparation and combat remain Phase 6C
  or later. No request for those features was answered.
