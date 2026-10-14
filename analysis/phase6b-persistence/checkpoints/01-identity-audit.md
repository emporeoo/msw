# Identity audit before implementation

Phase 5/6A reports, handoff, roadmap, gateway modules/tests and development
overrides were read before changes. Unchanged baseline: 60/60 tests pass outside
the restricted socket/temp sandbox. Existing working tree changes are preserved.

TryLoginGame is the existing ten-field map: auth, entry, pid, is_new, sauth,
debug_key, is_audit, region, hotfix_version, intranet_login. Live entry=0, pid='',
is_new=false, region=4. AccountLogic.login adds device/build/channel metadata to
auth. SDK u/t and UID/UIN/SESSION are absent. SAUTH is provider-generated and
must remain untouched. Source: original py/d25f6b0e.py, corroborated by the
login-completion source manifest and Phase 5 live capture.

AsioUdpGateClient generates device_id=str(IdManager.genid()) in its constructor
(original py/2a773c5f.py:78), then sends it through the existing connect_server.
It is a transient routing identifier, not an install credential. No persistent
project identifier exists. SDK/device telemetry identifiers are not project
secrets. AccountAvatar initialization is empty; player account/aid/role_guid are
server-supplied compatibility data, not credentials.

OnLoginSucc (original py/76eb299e.py:950) skips local account saving without
auth.u. Existing region queue/localdata/player chat files have proprietary
semantics. GetDebugKey reads Documents/7758521, but its authentication semantics
are unknown. None will be repurposed.

Chosen narrow local mechanism: ADB adapter creates/reads exactly one opaque
project credential in Documents/project-guest-v1. A project-owned read-only
observer reads this file and records its SHA256 reference with the current
original gate deviceid. The backend verifies that association through the same
selected ADB device before replying to connect_server. The raw credential never
enters the game protocol or logs. The gateway accepts one bounded connection.
ADB is a trusted local development channel; this is not remote authentication.
Existing SDK shutdown continuation/region hooks remain necessary for development.
No new game field, SDK identity, APK/OBB/NPK/native change is required.

Host audit: Docker/Compose executables absent. PostgreSQL 18.1 installed under
C:/Program Files/PostgreSQL/18/bin; existing service listens on 5432 and requires
an unknown administrator password. Use those existing binaries for a separate
project-owned cluster under ignored .local, loopback port 55432, separate owner
and application roles. No system installation/service changes or UAC needed.
