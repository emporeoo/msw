# Minimum AccountAvatar creation

The active 3.23.1327 updater has no replacement for the audited modules. Their
selected OBB entries match preserved original blobs byte for byte. This is
archive selection evidence, not an inference from embedded 3.23.1293 filenames.
The installed updater is backed up under private/Documents. Selection, archive
hashes, raw entry hashes, source and normalized bytecode hashes are published in
source_selection.json and source_evidence.json. Recovered modules were never
imported or executed on the host, and recovered-client was not modified.

AccountAvatar.init_from_dict is exactly LOAD_CONST None; RETURN_VALUE in the
selected normalized bytecode. See bytecode_audit.json. No init dictionary key is
read. Fresh initialization uses `{}`, MessagePack `80`. Missing/empty info bytes
are invalid for the Python unpackb path despite protobuf allowing omission.

| Field/state | Classification at creation | Source and behavior |
| --- | --- | --- |
| Entity ID | Required by dispatch | Canonical ObjectId; constructor stores self.id, registry uses it |
| Class/type | Required by dispatch | Salt-0 RpcIndexer index 1222445948 resolves AccountAvatar |
| init dictionary | Required encoded payload | Explicit empty map; contents unused by init_from_dict |
| UID/account ID, auth/session | Unused | Not read by constructor, init or creation callback |
| Region/server info | Unused as init fields | Region logic has only a later CheckClientRegion RPC |
| Name/avatar/profile placeholders | Unused | No reads or required dictionary keys |
| SDK fields | Unused | Read later by AccountLogic.login after promotion |
| logger | Defaulted/runtime prerequisite | Base logger then existing global logger; startup supplies it |
| server proxy/stub | Required object state, attached by dispatch | AsioServerProxy(gate, encoder, proto); owner=entity; entity.set_server(proxy) |
| gate/encoder/proto | Required runtime prerequisites | Existing CONNECTED gate, its encoder, msgpack proto |
| login_entries | Defaulted | [] in AccountAvatar constructor |
| is_doing_login | Defaulted | False in constructor |
| login_in_combat | Defaulted | False from account_login_logic init component |
| hall_net_status | Defaulted | EClientNetStatus.NONE from reconnect init component |
| in_tutorial_map | Defaulted | False from beginner init component |
| xinshou_start_time | Defaulted | 0 from beginner init component |
| roll_name_times | Defaulted | -1 from beginner init component |
| is_user_name | Defaulted | False from beginner init component |
| cur_sensitive_name_times | Defaulted | 0 from beginner init component |
| genv.account/player | Unused at creation | Creation assigns neither; on_become_player assigns account later |
| Other profile fields | Unused/unknown beyond this boundary | No profile constructed; later player requirements unaudited |

Components decorator installs the seven account components. _callComponents('init')
calls only the three __init_component__ routines above. Prompt, region, hotfix
and activation have no creation initializer. async_client_avatar adds methods,
without running a constructor or scheduling a call. on_entity_creation is the
inherited ClientEntity logger callback; there is no account-specific replacement.

Dispatch map: persistent inflate -> LE32 frame parser -> uint16 method 3 ->
IGateClient::CallMethod virtual +0x48 -> ARM64 mb_gate_client::create_entity
(0x13be694) -> Python create_entity(raw,index,eid,info). Callback argument types
are string,int,string,string, with raw from Md5OrIndex.md5, ZigZag-decoded index,
id and info. Python increments received_seq, resolves INDEX2RPC[index], converts
id to ObjectId, and unpackb(info, encoding='utf-8', ext_hook=ext_hook). Empty map
contains no extension value, so the BSON extension hook is not invoked.

main_game.InitClientEntityClass registers AccountAvatar and methods then computes
salt-0 indices. EntityFactory gets the class and calls AccountAvatar(entityid).
ClientEntity adds it to mbengine.common.EntityManager._entities before component
initialization. Gate attaches AsioServerProxy, calls the no-op init_from_dict,
then on_entity_creation. genv.account is assigned only by separate promotion.

Native schema/type presence is permissive: EntityInfo and Md5OrIndex IsInitialized
both return 1 (0x13fec20, 0x13f6094). All four EntityInfo fields are optional.
Application requirements above are separate from protobuf required labels.
