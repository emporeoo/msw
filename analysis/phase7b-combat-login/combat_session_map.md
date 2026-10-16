# Combat session identity and lifecycle

| Value | Source | Meaning and validation |
|---|---|---|
| aid=2 / role_guid=2 / region=4 | existing GuestRepository LOAD | Durable identity; not carried in combat connect/login |
| MSWLOGIN0001 (12 raw bytes) | existing hall PlayerAvatar | Shared EntityManager entity and CombatService request owner |
| deviceid | fresh IdManager.genid for combat gate | Transport identity, distinct from hall and durable player |
| authmsg | device UDID | Opaque initial device identity; compare privately with login d_i.udid |
| dstn=game_1 | CombatGameStart.subid=1 | Must match current allocation.endpoint.combat_name |
| map_guid | hall MatchSuccess allocation | Must match login data.map_guid and current human membership |
| team / match_id=6 | hall Teams / MatchRequests | Existing in-memory allocation links the human and mode |
| callback stub=1 | local combat instance | CombatService service_subid, encoded natively as service_guid |
| callback code | project session label | Plain string stored by client; UDID suffix added for reconnect |
| hs=0 | persisted minimal hall_stub | Routing metadata echoed in login |

Sessions.connect accepts only the active hall-owned HANDED_OFF allocation and its
human PlayerAvatar. NEW_CONNECTION and destination/entity/device shapes are
validated before a reply. It does not create an account/player or introduce a
credential. This preserves the existing single-client local development association.
It is not an internet authentication service.

Session state: CONNECTED -> SESSION_SENT -> LOGIN_CAPTURED -> CLOSED. Duplicate
active sockets/connect frames are rejected. Disconnect clears device and code
bytes and the registry entry. The hall owns team/match/allocation lifetime; its
disconnect clears all three. Combat disconnect leaves hall's allocation and zlib
state intact, allowing original client cleanup to run. No SQL writes occur.

The combat gateway is a separate TCP listener/module hosted alongside the proven
hall runner through one injected factory. Frame/compression, session association,
RPC encoding/decoding and allocation remain separate modules. Hall's historical
CLI and passive Phase 7A capture behavior remain independently available.

CONFIRMED: both sockets stay connected through handshake and login. Hall remains
ONLINE=11 through login, second FSM becomes IN_BATTLE=2. Attempt 1 only enters
HOSTED=12 after the gateway deliberately closes hall at its observation deadline.
Attempt 2's planned combat close does not corrupt hall: a later pong is accepted;
original reconnect-failure handling then deliberately clears both connections.

Independent persistent zlib input/output streams were reconstructed from each
socket's captures. Neither stream is reset by traffic on the other. Encryption is
False throughout. Current initial development flow uses TCP. A natural teardown
retry switched combat to KCP inside the original reconnect code; no UDP/KCP
response or transport-matrix experiment was implemented. Original fresh-session
combat preference in another runtime state remains UNKNOWN.
