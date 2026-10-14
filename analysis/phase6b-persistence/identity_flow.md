# Project guest association

The client game protocol is unchanged. No guest_token/auth/sauth/debug_key/pid
reinterpretation. Native transport deviceid is temporary, generated per gate.
The project guest credential is 32 random bytes represented by 64 lowercase hex
characters. It lives only in the dedicated Documents/project-guest-v1 file on
the selected development emulator. SHA256 is stored in PostgreSQL; the raw value
is neither an account ID nor a player ID.

1. Persistent gateway startup migrates the database and selects one ADB device.
2. The adapter inspects the dedicated file. Absence generates one credential
   with cryptographic randomness; noclobber creation prevents replacement races.
   Existing malformed files fail; they are never silently replaced.
3. At original _connect_server entry, the project observer reads that file and
   logs SHA256 plus original transient gate deviceid, without altering either.
4. On receiving the unchanged fresh connect_server, the backend reads the
   selected device's runtime log through ADB. Both deviceid and hash must match
   the current connection and locally read credential before it replies.
5. Existing empty AccountAvatar creation/promotion and original TryLoginGame
   run. Account/player resolution uses the project credential held by the
   adapter, with audited request region=4.
6. A new hash creates account/player in one transaction; an existing hash loads
   its player. Only a successful committed row builds PlayerAvatar's profile.
7. Original ONLINE/login/HallUI callbacks and existing hall replies continue.
8. Restart repeats steps 1-7, reading the same client file and database rows.

This is a trusted local ADB bridge for one bounded development client, not a
public bearer-auth endpoint. ADB access and runtime logs are already trusted
development inputs. It cannot authenticate arbitrary remote clients or multiple
simultaneous installs. The existing read-only account runtime proof watcher is
also required. Hash references are not credentials. SDK UID/UIN/SESSION and
auth.u/t remain absent; SDK-generated SAUTH is preserved.

The dedicated file survives cleanup and restarts. Staged observer/config/server
list are reversible and removed after testing. Losing the credential creates a
different guest on next startup; there is no account recovery UI in this phase.
No project guest secret is copied into published evidence or source files.
