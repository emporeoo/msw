# Unresolved / limits

- **UNKNOWN** combat-side meaning of `subid`: used only to form `dstn = game_<subid>` and as the
  combat routing name; value 1 is a project handle. Its relation to `ConnectCombatSuccCb.stub`
  (service_subid for CombatService calls) is INFERRED, not proven.
- **UNKNOWN** `ConnectCombatSuccCb` sender connection and `code` (verify code) semantics.
- **UNKNOWN** whether the real queue filled the other four human slots with server AI for
  match type 3 (`faction_player_count [5,0]`, `faction_ai_count [0,0]`, `match_ai_timeout 0`).
  The hall flow does not need it; combat roster is Phase 7B+.
- **INFERRED** root cause of handoff-02 abort: unicode `gate_ip` into native `asiocore`
  connect (Scudo "misaligned pointer when deallocating 0xfffffffe"). Proven only
  differentially: the single change to a msgpack-bin `str` removed the crash. No Ghidra
  analysis of the native binding was performed (not required to proceed).
- Other proven callbacks still send strings as msgpack str (-> unicode on the client). They
  work, but the original framework would send Python 2 str as bin. Revisit only if a later
  consumer requires `str`.
- `start_tick` (MatchSuccess) is only logged; 0 used. `icon`/`frame` in confirm_info use the
  GroupPlayer defaults (0) because the persisted profile has none.
- The team card shows "(Bot)" next to the empty persisted name; display-only, not investigated.
- `estimated_time` = 0 (client itself starts MATCHING with 0); real queue estimates unknown.
- Original crash handler left one minidump in app-private storage (see cleanup.json).
- Combat retries after the gateway stopped were not captured (listener closed with the run).
