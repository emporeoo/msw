# Post-228 contracts

CONFIRMED from `916b9d2b.py:CombatSystem.StartServerGame` and normalized bytecode:
228, then `NotifyStartCombatVX(self.palyer_guids.values())`, then server-only
`core_env.SendGameLoaded(core_env.map_guid)`, then `is_game_start_go=True` and activity
startup. The function has no yield or reply wait.

388 is S->C gate 8, `[[integer hero unit GUIDs],388]`. Its online receiver does not use
the GUID list to change simulation. It starts the 5v5 scene effect, which hides HUD,
disables the joystick temporarily, restores them, and calls `OnCombatRealStart`.
The original sender's PreNotify applies intro buffs 100043 (AI), 100045 and 100044.
Those server buff effects remain deferred in this bounded replacement. Roster order
is deterministic position order here, rather than original Python 2 dict order.

`SendGameLoaded` is an injected original-server callback, not a client packet or a
client acknowledgment. The recovered Python supplies one positional map GUID and
does not consume a return value. Its external implementation, service route and
downstream mutation are UNKNOWN: no definition exists in either recovered Python
tree. Replacement records the call boundary and start flag in memory, explicitly
marks `external_callback_implemented=False`, and fabricates no RPC. Whether the
original callback updates allocation bookkeeping is INFERRED, not established.

Live confirmation of 388 is pending the separately tested sync attempt. External
server callback parity is a review limitation even if online movement succeeds.
