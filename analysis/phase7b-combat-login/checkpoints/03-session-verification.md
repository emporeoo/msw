# Verification code semantics before live session callback

CONFIRMED from active client:

- `ConnectCombatSuccCb` supplies `code:Str` from server to client.
- `InitCombatData` stores it as `combat_verify_code`. If UDID exists and the
  string contains no hyphen, it appends `'-' + udid`. There is no hash, cipher,
  signature, parsing, comparison or native transformation in this path.
- The initial `PlayerLoginCombat` does not send the code. It sends device data,
  whose UDID can be compared with the connect_server authmsg.
- Later `resume_game` sends the stored string as RE_CONNECTION authmsg.
  `ClearPlayerCombatData` clears it and disconnects the combat client.
- No hall callback or persisted profile comparison uses this code in the traced path.

The bounded project implementation may therefore supply a plain session-owned
string without imitating unavailable original generation. It deterministically uses
`7b + map_guid` as ASCII bytes, kept in memory with the hall-owned allocation/player.
The client appends UDID itself. This value is a local session label, not a new
authentication mechanism. Reconnect acceptance is outside 7B and is not implemented.

UNKNOWN: original server generator, randomness, entropy, expiry, authoritative
reconnect validation and original hall-to-combat transfer of verification state.
No claim of reconstructing those server-only rules is made.
