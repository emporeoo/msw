# First genuine selection request and stop

CONFIRMED user-triggered Captain America tile -> panel_heros.OnChecked ->
HeroSelectVisual.SelectHero(1001) -> NotifyManager.NotifyServer ->
genv.player.CallCombatNotifyMethod -> combat IGateSvr.notify_message gate7.
Matched NotifyMessage field1 bytes, MessagePack:

    [human_guid='4d53574c4f47494e30303031',1001,false,1452]

Method NotifyPlayerSelectHero, opcode1452. GUID is BIN, hero is INT config ID,
auto_confirm is BOOL False; opcode is last. No named parameters, entity RPC
hash, callback ID, service/subid envelope or explicit map target. The argument
identifies the allocated human on the current combat connection. Transport
PlayerAvatar entityid is raw12 bytes; the combat member GUID is its24-byte
ASCII hex representation. Neither is persistent aid2/role_guid2.

Captured at2026-10-15T04:48:56.221710+00:00, after223/1400 and before any other
selection notification. The first attempt at clicking in select-03 was blocked
by the external SDK overlay and emitted no selection packet. In select-04 the
single unobstructed tile click emitted1452. No automatic selection action was
observed before it. Exact safe frame and parameters: first_selection_request.json.

The gateway validates the human GUID, available hero1001 and auto_confirm=False,
stores the first request in memory, and freezes dispatch. It sends no ack. The
client therefore keeps hero0/status0 and shows no chosen/locked hero model.
This proves entry and the request contract, not successful application of a pick.

Original receiver requires core SELECTHERO status, SELECT_HERO period3,
active human membership and SELECT status before PlayerSelectHero applies the
pick. This bounded server stopped after1400, so select_period is stillNONE0.
Phase7C-3 must reconstruct the original1402 WAITING->SELECT_HERO continuation
and selection acknowledgment1405 before claiming an accepted pick. Replaying
1452 atNONE0 is not a valid gameplay selection. No1402,1405, confirmation1453,
loading225, map initialization409 or combat synchronization was implemented.
