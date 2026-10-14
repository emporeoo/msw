# Phase 6B readiness

Recommended exact milestone: persist one replacement-backend guest identity and
its minimal account/player profile, then prove a fresh client/server restart
reloads the same account, aid, role_guid, region and profile into the already
validated login and minimal hall flow.

Define the backend-owned guest identifier and client routing/selection contract
from source/runtime before adding any token or field. Current development identity
is msw-development / aid=1 / role_guid=1 / region=4 / login_entry=950104. SDK
UID/UIN/SESSION stay absent. No official SDK credential or signed token is needed
or claimed by Phase 6A.

Use a small durable schema and explicit creation/reload boundaries; do not expand
to broad account CRUD, full inventory, rewards or progression. Preserve the
60-test gateway baseline, recorded packet schemas, persistent zlib continuation
and original client FSM/UI callbacks. Reconnect/resume contracts need their own
audit if included; the current gateway supports only fresh bounded sessions.

Phase 6C remains separately scoped: practice/match creation and battle preparation
after persistence, with source/wire evidence. No match button was used in Phase 6A.
