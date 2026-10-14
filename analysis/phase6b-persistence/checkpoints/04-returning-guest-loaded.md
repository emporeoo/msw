# Session 2: LOAD from restarted PostgreSQL and backend

Fresh backend PID=3224 (previous 51672), fresh client PID=53337 (previous 40039).
Original transient transport deviceid differs, but the retained project guest
file's hash matches account PK=2. SQL path is LOAD; player PK=2, aid=2,
role_guid=2, MAS region=4 and minimal JSONB profile are unchanged.

Real client again created/promoted the original account/player and ran original
ONLINE/EventOnPlayerLogin/OnLoginSucc/hall_main.Start into HallUI. No SDK identity
or game protocol credential field was added. Read-only PlayerAvatar initialization
evidence confirms the same loaded profile on the client.

161.347-second connection observation, stopped by client force-stop/socket EOF
before the gateway's deadline. 30 healthy samples span 145.442 device seconds,
FSM [11,1,16,5], entry finished, loading hidden and network wait false. One empty
activity callback, 16 pongs and one server-time callback completed. Final sampled
hall is visible, ping=35ms. No practice/match input or handler.

Database counts remain exactly one account and one player. Creation/update
timestamps and migration row are unchanged, including after the extra PostgreSQL
restart. See session2.json, session2-db.json and restart_comparison.json.
