# AccountAvatar bootstrap

## Creation and promotion

The server's IGateClient `create_entity` is gate method 3 with protobuf EntityInfo. Class identifier is a Md5OrIndex of `AccountAvatar`: salt-0 index 1222445948, or raw bytes `AccountAvatar` with default index -1. The `id` must be valid 12-byte ObjectId data. `info` is MessagePack. The Python gate decodes it before constructing the entity, so missing/empty info bytes cannot replace an actual encoded empty map (`80`).

Native `mb_gate_client.create_entity 0x0123a77c` extracts raw/index/id/info and invokes the Python callback; the template call helper at `0x0123a858` explicitly has string,int,string,string argument conversion. Pseudocode parameter labels are unreliable, so the disassembly and helper signature are retained.

`EntityFactory` was registered by `main_game.InitClientEntityClass`; it constructs AccountAvatar with that ID. ClientEntity registers it with EntityManager. AccountAvatar initializes login_entries=[], is_doing_login=False and component initialization. Gate attaches AsioServerProxy, then runs init_from_dict and on_entity_creation. `init_from_dict` is a no-op; no mandatory profile key is consumed here ([f6cb771d.py:47](D:/projects/superwar/recovered-client/original/py/f6cb771d.py:47), [4e3a1e41.py:14](D:/projects/superwar/recovered-client/original/py/4e3a1e41.py:14), [70d9efcf.py:15](D:/projects/superwar/recovered-client/original/py/70d9efcf.py:15)).

Account components: prompt, login, beginner, reconnect, region, hotfix, activation. Initialization examined at this boundary supplies login_in_combat=False, hall_net_status=NONE, beginner defaults including roll_name_times=-1. Region/hotfix/activation callbacks exist but no mandatory init RPC or required server-fed AccountAvatar dictionary field was identified ([71e7c907.py:155](D:/projects/superwar/recovered-client/original/py/71e7c907.py:155), [6662fb62.py:11](D:/projects/superwar/recovered-client/original/py/6662fb62.py:11), [a38a9cc7.py:11](D:/projects/superwar/recovered-client/original/py/a38a9cc7.py:11)). An empty map is therefore a **static minimal candidate** for this entity, conditional on successful module/engine initialization. It is not a tested runtime guarantee.

Creation increments Python received_seq and leaves `genv.account` unset. Next, server IGateClient.entity_message method 5 sends reliable=True, same ID and method `become_player`, salt-0 index 1487976255. Empty parameters decode to {}; the no-argument decorator invokes on_become_player. This installs `genv.account`, registers the hall-disconnect listener and calls login ([4e3a1e41.py:73](D:/projects/superwar/recovered-client/original/py/4e3a1e41.py:73), [70d9efcf.py:26](D:/projects/superwar/recovered-client/original/py/70d9efcf.py:26)). Use indexed method names to avoid the extra salt request caused by raw fallback.

## Minimum state after promotion

Immediately used: entity ID, attached server proxy, active genv.gate_client, account_info, client/engine/build/match versions, device info, SDK SAUTH_JSON or empty no-channel case, region, audit/new-entry flags and hotfix version. Overseas missing UID region exits before TryLoginGame. Those globals are not supplied by empty entity info and must already come from normal startup/account flow.

`TryLoginGame` is C->S gate index 3, inner entity method index 1900374146 for salt 0, reliable=True. Its exact maps are catalogued in message_catalog.json. No required PlayerAvatar fields are invented.

## Success boundary

The account is not the PlayerAvatar. Server must later create an initialized PlayerAvatar and promote it. Player promotion consumes account/gs_name/level and profile state, starts disconnect/reconnect handling and transitions ONLINE; the FSM invokes EventOnPlayerLogin. That is the confirmed success bridge to genv.player/OnLoginSucc/hall Start. Many init components consume profile data, and base_comp is explicitly indexed; a minimal player dictionary is unresolved and beyond the first account/request observation ([13631d22.py:26](D:/projects/superwar/recovered-client/original/py/13631d22.py:26), [13631d22.py:81](D:/projects/superwar/recovered-client/original/py/13631d22.py:81), [09fea869.py:18](D:/projects/superwar/recovered-client/original/py/09fea869.py:18)).

TryLoginGameResult has no success branch in this recovered source. Send neither a guessed success code nor an empty PlayerAvatar to claim successful login. Account creation/promotion frames in packet_examples.json stop after causing the real client request.
