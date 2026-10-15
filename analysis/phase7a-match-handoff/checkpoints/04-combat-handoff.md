# Combat handoff

`CombatGameStart(combat_info)` 2032088632 (player_combat_logic.py): CONFIRM_SUCC -> MATCH_END,
`_TryCleanupCombat`, then `YieldConnectCombat` waits 1000 ms unless `is_room`, stores
combat_info and calls `connect_combat.TryConnectServer('game_%s' % subid, gate_ip, gate_port)`.
No NAT/pharos remap applies (pharos disabled, NAT only HMT, no net_line_select address).
`ConnectGate` builds a **new** `AsioUdpGateClient(host, port, client_config, proto='msgpack',
is_combat=True)` and calls `start_game(10, combat_name, genv.player.id, udid)`; the hall
gate client stays in `genv.gate_client`. Endpoint/session fields: subid, gate_ip, gate_port
(+ optional is_room). **No token in the handoff**; the verify code arrives later in
`ConnectCombatSuccCb`.

handoff-02: all hall callbacks accepted, but `gate_ip` packed as msgpack str reached the client
as `unicode` (client unpacks with encoding='utf-8'); 3 ms after `TcpClient2.async_connect` the
process aborted (Scudo: misaligned pointer when deallocating 0xfffffffe, SIGABRT), closing the
hall socket. The client framework itself packs Python 2 str as msgpack **bin**. handoff-03
changed only `combat_info.gate_ip` to bin; the client logged `gate_ip: '192.168.1.42'` (str)
and connected. [combat_endpoint.json](../combat_endpoint.json).

Transport: USE_KCP was already False from the hall's KCP->TCP fallback, so the combat client
used ChannelClient2/TcpClient2 TCP directly; no UDP probe reached 22105. `enforce_encryption`
False (no seed/session key); `zipped_enable=1`. Hall connection remained connected and active.
