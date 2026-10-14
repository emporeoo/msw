"""Build the bounded login reference and synthetic byte examples from static evidence."""
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
HASH = '08cbbe407ac2bb579d2993157ecefe748e03a1311a55da99e81064fd67a2c5e9'

def write(name, value):
    (OUT / name).write_text(value.rstrip() + '\n', encoding='utf-8')

def dump(name, value):
    write(name, json.dumps(value, indent=2, ensure_ascii=True))

def src(stem, line):
    return f'[{stem}.py:{line}](D:/projects/superwar/recovered-client/original/py/{stem}.py:{line})'

def vi(value):
    out = bytearray()
    while value >= 128:
        out.append((value & 127) | 128)
        value >>= 7
    out.append(value)
    return bytes(out)

def bf(number, value):
    return vi(number * 8 + 2) + vi(len(value)) + value

def intf(number, value):
    return vi(number * 8) + vi(value)

def frame(index, payload=b''):
    return struct.pack('<IH', len(payload) + 2, index) + payload

def rpc_index(name):
    digest = hashlib.md5((name + '0').encode('ascii')).digest()
    return int.from_bytes(digest[-4:], 'big') & 0x7fffffff

indices = {name: rpc_index(name) for name in ['AccountAvatar', 'become_player', 'TryLoginGame', 'TryLoginGameResult', 'RefreshLoginEntry', 'set_send_rpc_salt']}
dump('rpc_indices.json', {'salt': '0', 'algorithm_evidence': '17c141ab.py:30-34', 'values': indices, 'condition': 'Initial SEND_RPC_SALT and RECV_RPC_SALT are 0. A later salt change changes these indices.'})
eid = bytes(range(12))
type_info = intf(2, indices['AccountAvatar'] * 2)
create = bf(2, type_info) + bf(3, eid) + bf(4, b'\x80')
method = intf(2, indices['become_player'] * 2)
promote = bf(2, eid) + bf(3, method) + bf(4, b'\x80') + intf(5, 1)
connect = intf(2, 0) + bf(3, b'0123456789abcdef01234567') + bf(4, b'') + bf(5, b'') + bf(6, b'')
examples = [
    {'name': 'KCP initial sync_1 datagram', 'direction': 'client -> server', 'kind': 'transport datagram', 'bytes': b'\x01' + bytes(21), 'evidence': '011c7688-011c76ae; disassemble_kcp_connect.json', 'assumptions': 'None for the native initial send; retries are separate.'},
    {'name': 'seed_request', 'direction': 'client -> server', 'kind': 'clear RPC frame', 'bytes': frame(0), 'evidence': '01236d5c, 0128a4cc; native_descriptors.json', 'assumptions': 'enforce_encryption enabled; transport established; no frame encryption yet.'},
    {'name': 'seed_reply with synthetic seed 1', 'direction': 'server -> client', 'kind': 'clear RPC frame', 'bytes': frame(0, intf(1, 1)), 'evidence': 'native descriptor SessionSeed.seed=1 int64', 'assumptions': 'Illustrative seed, not a captured server value; Python/native seed API mismatch unresolved.'},
    {'name': 'connect_server with synthetic device ID, no previous GS', 'direction': 'client -> server', 'kind': 'clear RPC frame', 'bytes': frame(2, connect), 'evidence': '2a773c5f.py:241-258; 01236ff4', 'assumptions': 'enforce_encryption disabled, or bytes shown before encryption; synthetic 24-character ObjectId text.'},
    {'name': 'connect_reply CONNECTED', 'direction': 'server -> client', 'kind': 'clear RPC frame', 'bytes': frame(2, intf(2, 1)), 'evidence': 'native ConnectServerReply; 2a773c5f.py:332', 'assumptions': 'Before ARC4/zlib transforms when enabled; no entityid/extramsg required by the new-connect Python branch.'},
    {'name': 'create_entity AccountAvatar with empty map', 'direction': 'server -> client', 'kind': 'clear RPC frame', 'bytes': frame(3, create), 'evidence': '70d9efcf.py:15-24; 2a773c5f.py:371-393', 'assumptions': 'Salt 0, illustrative ObjectId bytes 00..0b, MessagePack empty map 80. Static minimal candidate, not live validated.'},
    {'name': 'entity_message become_player', 'direction': 'server -> client', 'kind': 'clear RPC frame', 'bytes': frame(5, promote), 'evidence': '4e3a1e41.py:73-75; 2a773c5f.py:404-447', 'assumptions': 'Same illustrative entity ID, salt 0, account already created. Before enabled transforms.'}
]
for example in examples:
    data = example.pop('bytes')
    example['hex'] = data.hex(' ')
    example['length'] = len(data)
dump('packet_examples.json', examples)

native = json.loads((OUT / 'native_descriptors.json').read_text(encoding='utf-8'))
schemas = {m['name']: m for d in native['descriptors'] for m in d['messages']}
services = {s['name']: s['methods'] for d in native['descriptors'] for s in d['services']}
steps = [
    {'step': 1, 'direction': 'client -> server', 'message': 'KCP sync_1', 'id': 1, 'fields': '01 followed by 21 zero bytes', 'framing': '22-byte UDP datagram', 'expected_response': '21-byte sync_2 beginning 02', 'state_change': 'native connection pending', 'confidence': 'CONFIRMED native initial bytes'},
    {'step': 2, 'direction': 'server -> client', 'message': 'KCP sync_2', 'id': 2, 'fields': [{'offset': 0, 'size': 1, 'meaning': '02'}, {'offset': 1, 'size': 8, 'meaning': 'native server clock value; unit/cookie acceptance requires confirmation'}, {'offset': 9, 'size': 4, 'meaning': 'native server source address/port cookie'}, {'offset': 13, 'size': 4, 'meaning': 'native server sets zero'}, {'offset': 17, 'size': 4, 'meaning': 'native server random integer'}], 'framing': '21-byte UDP datagram', 'expected_response': 'same packet with opcode 03 and final LE32 increased by 1', 'state_change': 'native handshake stage 3', 'confidence': 'CONFIRMED layout/copy; cookie validation not fully reconstructed'},
    {'step': 3, 'direction': 'client -> server', 'message': 'KCP sync_3', 'id': 3, 'fields': 'echo of sync_2 with byte 0=03 and LE32 at offset 17 incremented', 'framing': '21-byte UDP datagram', 'expected_response': 'sync_4', 'state_change': 'waiting for native completion', 'confidence': 'CONFIRMED native handler'},
    {'step': 4, 'direction': 'server -> client', 'message': 'KCP sync_4', 'id': 4, 'fields': 'client accepts 1 or 20 bytes beginning 04; also has >=24-byte path feeding KCP', 'framing': 'native server sends 20-byte 04 buffer then a 1-byte marker', 'expected_response': 'native handle_connected, then gate RPC', 'state_change': 'transport ready', 'confidence': 'CONFIRMED acceptance branches; full KCP packet multiplexing remains unresolved'},
    {'step': 5, 'direction': 'client -> server', 'message': 'IGateService.seed_request', 'id': 0, 'fields': [], 'framing': 'LE32 N | LE16 0 | Void; inside established transport', 'expected_response': 'IGateClient.seed_reply', 'state_change': 'wait for seed; only enforce_encryption branch', 'confidence': 'CONFIRMED conditional call, active config UNKNOWN'},
    {'step': 6, 'direction': 'server -> client', 'message': 'IGateClient.seed_reply', 'id': 0, 'fields': schemas['SessionSeed']['fields'], 'framing': 'gate frame plus protobuf', 'expected_response': 'IGateService.session_key', 'state_change': 'Python attempts key generation', 'confidence': 'CONFIRMED schema; seed integer versus seed.seed incompatibility unresolved'},
    {'step': 7, 'direction': 'client -> server', 'message': 'IGateService.session_key', 'id': 1, 'fields': schemas['EncryptString']['fields'], 'inner': schemas['SessionKey'], 'framing': 'gate frame plus protobuf EncryptString', 'expected_response': 'IGateClient.session_key_ok', 'state_change': 'enables ARC4 with generated key', 'confidence': 'CONFIRMED source sends serialized SessionKey bytes; native server RSA expectation differs'},
    {'step': 8, 'direction': 'server -> client', 'message': 'IGateClient.session_key_ok', 'id': 1, 'fields': [], 'framing': 'gate frame, ARC4 if that branch is enabled', 'expected_response': 'connect_server', 'state_change': '_on_rcp_channel_establised', 'confidence': 'CONFIRMED conditional source call; runtime compatibility UNKNOWN'},
    {'step': 9, 'direction': 'client -> server', 'message': 'IGateService.connect_server', 'id': 2, 'fields': schemas['ConnectServerRequest']['fields'], 'values': {'type': 0, 'deviceid': 'str(new ObjectId())', 'entityid': '', 'authmsg': '', 'dstn': 'genv.login_gs_name or empty bytes', 'routes': 'not set by native send_connect_server'}, 'framing': 'gate frame plus protobuf; ARC4 if enabled; sent before enable_compressor', 'expected_response': 'connect_reply and subsequent entity events', 'state_change': 'con_type=BUSY; enables zlib afterward if zipped_channel truthy', 'confidence': 'CONFIRMED calls/schema/native field setters'},
    {'step': 10, 'direction': 'server -> client', 'message': 'IGateClient.connect_reply', 'id': 2, 'fields': schemas['ConnectServerReply']['fields'], 'framing': 'gate frame plus protobuf, enabled transforms apply', 'expected_response': 'none directly', 'state_change': 'stores con_type; removes connection callbacks; does not create AccountAvatar', 'confidence': 'CONFIRMED Python receive callback'},
    {'step': 11, 'direction': 'server -> client', 'message': 'IGateClient.create_entity', 'id': 3, 'fields': schemas['EntityInfo']['fields'], 'values': {'type': 'Md5OrIndex(index=AccountAvatar salt-derived index) or raw AccountAvatar with default index=-1', 'id': '12-byte ObjectId', 'info': 'MessagePack map; empty {} is the bounded static candidate'}, 'framing': 'gate frame / protobuf EntityInfo / MessagePack info', 'expected_response': 'no explicit creation acknowledgement observed', 'state_change': 'registers entity and attaches AsioServerProxy; increments received_seq', 'confidence': 'CONFIRMED path; empty-map sufficiency INFERRED statically'},
    {'step': 12, 'direction': 'server -> client', 'message': 'IGateClient.entity_message:become_player', 'id': 5, 'entity_rpc_index_salt_0': indices['become_player'], 'fields': schemas['EntityMessage']['fields'], 'values': {'id': 'same account ObjectId', 'method': 'become_player index or raw name', 'parameters': '{} MessagePack or empty bytes', 'reliable': True}, 'framing': 'gate frame / protobuf / MessagePack parameters', 'expected_response': 'TryLoginGame; raw-name dispatch additionally sends set_send_rpc_salt', 'state_change': 'genv.account=self, disconnect listener, login()', 'confidence': 'CONFIRMED source/native boundary'},
    {'step': 13, 'direction': 'client -> server', 'message': 'IGateService.entity_message:TryLoginGame', 'id': 3, 'entity_rpc_index_salt_0': indices['TryLoginGame'], 'fields': ['auth', 'entry', 'pid', 'is_new', 'sauth', 'debug_key', 'is_audit', 'region', 'hotfix_version', 'intranet_login'], 'values': {'entry': 'new_login_entry only for login_is_new AND new_login_entry; otherwise 0', 'pid': '', 'is_new': 'True in that new-entry branch; otherwise False'}, 'framing': 'gate frame / protobuf EntityMessage / MessagePack map; reliable=True', 'expected_response': 'failure/redirect/account callbacks or initialized PlayerAvatar creation/promotion', 'state_change': 'is_doing_login=True', 'confidence': 'CONFIRMED client request contract; auth values and successful player state are runtime dependent'},
    {'step': 14, 'direction': 'server -> client', 'message': 'TryLoginGameResult / RefreshLoginEntry / PlayerAvatar boundary', 'id': 5, 'fields': {'TryLoginGameResult': ['code', 'kwargs'], 'RefreshLoginEntry': ['entry', 'gs', 'cid', 'pid', 'is_new'], 'PlayerAvatar': 'profile info not minimized in this phase'}, 'framing': 'IGateClient.entity_message or create_entity; protobuf with MessagePack', 'expected_response': 'failure cleanup, retry, or player transition', 'state_change': 'actual login-success boundary is PlayerAvatar promotion -> ONLINE FSM -> EventOnPlayerLogin -> OnLoginSucc/hall Start', 'confidence': 'CONFIRMED source boundary; full successful profile contract intentionally UNKNOWN'}
]
dump('login_flow.json', {'scope': 'original login only', 'transport_default': 'KCP; TCP fallback exists', 'steps': steps, 'not_a_capture': True})
dump('message_catalog.json', {'binary_sha256': HASH, 'source_of_wire_ids': 'native descriptors, not recovered Python service descriptor', 'services': services, 'messages': {k: schemas[k] for k in ['Void','SessionSeed','SessionKey','EncryptString','ConnectServerRequest','ConnectServerReply','EntityInfo','EntityMessage','Md5OrIndex']}, 'exchange': steps, 'entity_rpc_salt_0': indices, 'unknown': ['active config values', 'complete KCP packet demultiplexing and extensions', 'session API compatibility', 'successful PlayerAvatar profile contract']})

endpoints = [
    {'value': 'https://g104na.update.easebar.com/server.list', 'role': 'normal global/Taiwan formal Android discovery', 'origin': 'Python URL constant + native get_oversea_package/get_build_version + Python URL assembly', 'condition': 'gbform/twform with no week520 prefix override', 'evidence': ['886bd78e.py:7-25','76eb299e.py:287-339','76eb299e.py:368-371'], 'confidence': 'CONFIRMED branch; installed runtime branch unobserved'},
    {'value': 'https://g104.update.netease.com/cn_server.list', 'role': 'mainland cnform/testform discovery', 'origin': 'Python', 'condition': 'mainland package with cnform/testform build', 'evidence': ['886bd78e.py:20-21','76eb299e.py:315-318'], 'confidence': 'CONFIRMED branch'},
    {'value': ['42.186.112.217:8660/list','g104.ops.nie.netease.com/proxy/g104/list_public','10.212.2.233:8660/list'], 'role': 'internal/Win32 HTTP discovery fallbacks', 'origin': 'Python', 'condition': 'MakeFinalUrl internal/no-SSL path chooses admin, ops or inner_proxy', 'evidence': ['886bd78e.py:26-28','76eb299e.py:322-338'], 'confidence': 'CONFIRMED literals, reachability not checked'},
    {'value': '/<http_prefix><http_postfix>account_control.list', 'role': 'account-control/version/server availability data', 'origin': 'HTTP discovery', 'evidence': ['76eb299e.py:375','92744fad.py:91-151'], 'confidence': 'CONFIRMED parsing path'},
    {'value': '<server_no> <server_name> <server_type> <cluster_id> <host>:<port> ...', 'role': 'gate hostname/IP and port', 'origin': 'HTTP discovery or local configuration', 'evidence': ['92744fad.py:52-86','76eb299e.py:874','76eb299e.py:1214'], 'confidence': 'CONFIRMED shape; historical deployed host/port UNKNOWN without retained server.list'},
    {'value': '<get_doc_dir()>/server_list', 'role': 'local appended gate rows', 'origin': 'local config', 'condition': 'read only after incoming HTTP content passes footer check; appends gates, does not replace existing rows', 'evidence': ['92744fad.py:54-62','92744fad.py:73-86'], 'confidence': 'CONFIRMED hook; Android document path/access UNKNOWN'},
    {'value': 'conf/server<http_postfix>.list', 'role': 'local complete server list when IS_LOCAL_HTTP', 'origin': 'local config via native C_file resource lookup', 'evidence': ['76eb299e.py:1214-1225','9a11f3f6.py:40'], 'confidence': 'CONFIRMED branch; switch disabled in original'},
    {'value': 'genv.login_gs_name or empty', 'role': 'destination game-server name, not a network hostname or login opcode', 'origin': 'local config saved from server response, or RefreshLoginEntry server RPC', 'evidence': ['fb079db3.py:143','76eb299e.py:630','76eb299e.py:964','d25f6b0e.py:188-195'], 'confidence': 'CONFIRMED; fresh genv default None produces empty dstn'},
    {'value': ['conf/pub.conf','conf/local_test.conf'], 'role': 'client session encryption/compression configuration', 'origin': 'local packaged resource selected by script header', 'evidence': ['76eb299e.py:1197-1210','asset_evidence.json'], 'confidence': 'CONFIRMED locations; values UNKNOWN, Oodle compressed'},
    {'value': ['https://dns.update.netease.com/hdserver','https://dns.update.easebar.com/hdserver'], 'role': 'HTTPDNS fallback for HTTP requests', 'origin': 'Python + HTTP server response', 'evidence': ['fb119976.py:99-103','fb119976.py:629'], 'confidence': 'CONFIRMED fallback; do not mistake fallback IPs for gates'},
    {'value': 'NATManager.GetNat(...)', 'role': 'optional rewritten gate destination', 'origin': 'Python/config data + response', 'condition': 'NATTransferEnable; original NATTRANSFER=False', 'evidence': ['76eb299e.py:910-917','9a11f3f6.py:281','9a11f3f6.py:474-485'], 'confidence': 'CONFIRMED inactive original branch'},
    {'value': 'Pharos SDK server list', 'role': 'optional acceleration destination', 'origin': 'native/SDK response', 'condition': 'PharosEnabled; this original function always returns False', 'evidence': ['76eb299e.py:829-836','76eb299e.py:896-900'], 'confidence': 'CONFIRMED inactive original branch'}
]
dump('endpoint_map.json', {'endpoints': endpoints, 'no_production_requests_made': True, 'installed_build_unverified': True})

write('REPORT.md', f'''# Phase 4 bounded login protocol reconstruction

2026-10-14, Asia/Kuala_Lumpur. Original recovered client, with the ARMv7 native library checked in Ghidra. Static analysis only. Recovered Python was never imported or executed. No backend, APK patch, package modification, live connection, or broad lobby/matchmaking work was performed.

The bounded reference is produced, but the full Phase 4 exit criteria are **not yet met**. We know how discovery selects a gate, the transport call chain, the native RPC framing, account creation/promotion and the outgoing login request. Active packaged session flags, runtime redirection and the encrypted session API remain unresolved. Phase 5 can begin with a controlled endpoint and transport observation experiment; a compatible login response test is conditional on those prerequisites.

## Findings

* Formal global/Taiwan Android discovery resolves to `https://g104na.update.easebar.com/server.list`, subject to package/build and `week520` overrides. Gate hosts and ports come from response rows, not from that hostname or `login_gs_name`. See [endpoint discovery](endpoint_discovery.md).
* The least invasive hook is `<get_doc_dir()>/server_list`, which appends rows after a valid HTTP list is received. It is not an offline fallback or replacement. Use a distinct, selectable server number or isolate the gate list; otherwise random selection can still hit an original gate. If discovery is unavailable, use the existing local resource/script override route after proving precedence. [Redirection plan](redirect_plan.md) compares that with an isolated DNS/TLS route.
* APK rebuilding has not been shown necessary. The document-file hook and document package loaders are present. Installing a usable overlay, runtime loader precedence, and Android access are not validated.
* Normal entry explicitly selects KCP, with native handshake traffic before RPCs. TCP is also implemented. A static bytecode audit confirms that the retry/TCP branches jump past final failure cleanup, although the recovered source incorrectly suggests fallthrough. Runtime callback success remains untested.
* `start_game(5, genv.login_gs_name)` stores connection state and passes a timeout of 5 into the channel. It sends no opcode 5. Fresh login has empty entity ID, auth message and destination unless a prior GS name is restored.
* First native KCP send is exactly 22 bytes: `01` plus 21 zero bytes. The first required transport reply is 21 bytes beginning `02`; the client returns `03` with the final LE32 incremented. The completion marker begins `04`. [Wire format](wire_format.md) records what is and is not known.
* First application RPC is conditional: `seed_request` index 0 if `enforce_encryption` is true, otherwise `connect_server` index 2. Its counterpart is `seed_reply` index 0 or `connect_reply` index 2. The actual flag is not decoded yet.
* RPC frames are `LE32(2 + protobuf_length) | LE16(method_index) | protobuf_payload`. MessagePack applies to entity dictionaries/parameters inside protobuf bytes fields. It does not select the transport or encode the whole handshake.
* Native `client_gate.proto` has extra methods absent from the recovered Python descriptor. Initial login indices 0-5 remain aligned; later indices must use the native descriptor. Native protobuf descriptor dumps are preserved in [native_descriptors.json](native_descriptors.json).
* `create_entity(AccountAvatar, id, info)` installs an entity and its server proxy. A separate entity RPC `become_player` sets `genv.account` and sends `TryLoginGame`. A MessagePack empty map is a static minimal account-info candidate because `AccountAvatar.init_from_dict` is a no-op. It has not been tested in the installed client.
* `TryLoginGame` sends the ten documented top-level fields, including SDK auth, region and versions. Its result callback handles failures; sending a synthetic success code is not supported by that callback. Actual success is initialized `PlayerAvatar` promotion, ONLINE FSM transition and `EventOnPlayerLogin`. That profile is intentionally not minimized here.
* Native ARC4 and zlib converters are confirmed, with compression before encryption on output. The Python session wrapper expects `seed.seed`, while native `seed_reply` supplies an integer. The native client session send wraps the supplied bytes directly; the compiled native server expects RSA-decrypted `SessionKey`. This mismatch prevents asserting an operational encrypted handshake.

## Evidence and reproducibility

Binary SHA-256: `{HASH}`. Ghidra name `libclient.so`, ARM little endian, 32-bit pointers, image base `0x10000`. [Native findings](native_findings.md) lists exact addresses, pseudocode, instruction evidence and xrefs. No Ghidra symbols or comments were modified.

`source_evidence.json` records inspected source ranges, manifest identities and hashes. `asset_evidence.json` records exact package entry hashes and config offsets. `python_descriptors.json` and `native_descriptors.json` are independently decoded descriptor data. `packet_examples.json` contains synthetic examples, not captures. `bytecode_audit.json` confirms the seed attribute access, absence of a success branch in TryLoginGameResult, and actual retry jumps. `validation.json` checks all input/recovered hashes; `reference_validation.json` refreshes final excerpt/JSON/frame checks. Static checks do not establish runtime compatibility.

Reproduce with `.venv/Scripts/python.exe analysis/protocol-login/extract_descriptors.py`, then `inspect_assets.py`, `audit_bytecode.py`, `build_reference.py`, `verify_reference.py` and `verify_artifacts.py`. `inspect_source.py STEM:START:END` reproduces source excerpts without importing any game module. Ghidra exports in `native/` retain the tool outputs needed to audit the conclusions.

The requested reference artifacts are all in this directory. Begin with [Phase 5 requirements](phase5_requirements.md). The recommended original-client experiment logs the 22-byte KCP probe, lets it timeout, accepts the client's existing TCP fallback on the same dev port, and captures its first seed_request/connect_server frame. It requires demonstrated discovery/redirection, but no session reply. Account-response testing has the additional session prerequisites listed there. [Unresolved questions](unresolved_questions.md) records the remaining work. Stop at the account/login boundary.
''')

write('endpoint_discovery.md', f'''# Endpoint discovery

## Confirmed startup path

`init.init` sets `REPLACE_ASYNC=True`, `USE_KCP=True` ({src('eeffbb3c',25)}). Launcher finish imports `main_game` and calls `GameStart` ({src('99c08887',36)}). `main_game.InitClientEntityClass` registers the client classes and RPC names, then calculates the receive indices ({src('e24e9435',202)}). Login UI startup calls `GotoLoginStage`, `InitLoginStage`, `GotoLoginStage2`, `LoginChannel`, then `RequestHttpData` ({src('76eb299e',201)}).

`RequestHttpData` computes `http_prefix`, `http_postfix`, obtains `server.list`, and requests `account_control.list` ({src('76eb299e',358)}). A nonempty parsed list lets `UpdateFrame` call `RefreshLoginServerEntry` and switch HTTP -> WAIT ({src('76eb299e',257)}). Server validity depends on build, audit mode, account-control entries, server type and region. Selection populates `login_server_info`. The login button runs account/session/agreement/region checks, then `DoEnterGame -> TryConnectServer -> CheckDeviceLimit -> DoTryConnectServer -> ConnectGateTryUseAcceleration -> ConnectGate` ({src('c58a65d3',263)}, {src('76eb299e',805)}).

## URL construction

`both.url_consts.PACKAGE` is native `game3d.get_oversea_package()` on a client; mainland uses `g104.update.netease.com`, Taiwan/global use `g104na.update.easebar.com` ({src('886bd78e',7)}). Android formal builds use HTTPS even though the list request passes `use_admin=True`: admin_host is selected only in the internal/no-SSL branch ({src('76eb299e',322)}).

`gbform`/`twform`: empty prefix and postfix, so `/server.list` and `/account_control.list`. `cnform`/`testform`: prefix `cn_`, empty postfix. Inner builds: `inner_`, empty postfix. Other builds: prefix `pl/`, postfix `<build>_`. Document file `week520` can override prefix to `preview_`, `preview_cn_`, `inner_` or empty. These are confirmed conditionals, not observed installed values ({src('76eb299e',287)}).

No live discovery response was requested. Exact historical production gate IPs/ports are not recoverable from a URL constant. No `conf/server.list` or `conf/account_control.list` matched the tested path hashes in the two original packages or the revival script package. This is a named-entry search, not proof that no alternate resource path exists.

## Server list format

Incoming text is stripped and must end with `QWJq7w9y9&V%` ({src('a089f1de',8)}). The marker is a fixed footer check, not a cryptographic signature. Each usable line is split on literal single spaces and contains:

```
<integer server_no> <name without spaces> <type> <cluster_id> <host>:<integer port> [more gates...]
QWJq7w9y9&V%
```

Types recognized by the parser: `pub`, `pri`, `pro`, `gbform`, `gbpro`. Selection adds further restrictions; a parsed row is not necessarily selectable. Duplicate server numbers retain the first name/type and append gates by cluster. Extra whitespace can produce empty arguments. Address parsing uses `split(':')` and takes elements 0/1, so supply IPv4 or a hostname, not a literal IPv6 address ({src('92744fad',52)}).

Only after that footer check, `<get_doc_dir()>/server_list` is appended. It needs no own footer. It cannot rescue an absent/invalid HTTP response. Appending a duplicate server/cluster does not remove remote gates. The document path is native and platform dependent; it has not been resolved on an Android installation.

`DoTryConnectServer` honors an existing cluster ID when present, otherwise chooses geographically with a special India branch, then randomly chooses a gate tuple. Original Pharos is inactive because `PharosEnabled` always returns False. Original `NATTRANSFER=False` disables NAT redirection. `protector.FixIPV6` returns the host/port unchanged on Android ({src('76eb299e',839)}, {src('9a11f3f6',281)}, {src('c60787ab',33)}).

## login_gs_name and packaged config

`genv.login_gs_name` starts as None. A returning account restores `local_config.last_login_gs_name`; that value is saved from `genv.player.gs_name` after actual login. The server may update it through `RefreshLoginEntry(entry, gs, cid, pid, is_new)` ({src('76eb299e',630)}, {src('76eb299e',964)}, {src('d25f6b0e',188)}). It is an internal destination string. An empty fresh destination allows server-side selection; its routing semantics are not reconstructed beyond that boundary.

`ReadClientConfig` selects `conf/pub.conf` only when script header first element equals 1, otherwise `conf/local_test.conf`, then reads JSON via native `C_file.get_res_file`. Both entries are in original `res.npk`: IDs `68b54784` and `07b9f86b`, raw length 264, packed length 195, compression flag 3. Native archive reader case 3 calls Oodle. Packed and EXPK-decoded bytes are preserved in `config/`; they have not been expanded into JSON. `enforce_encryption`, `zipped_channel`, `loginkeypath` remain unknown for the packaged client ({src('76eb299e',1197)}).

HTTP fallback is separate: failed Python HTTP requests can fetch HTTPDNS mappings and replace DNS with a returned address. The HTTPDNS fallback IPs in `http_request_mgr.py` are not game gates. DNS-only redirection must account for this retry path ({src('fb119976',38)}, {src('fb119976',99)}).
''')

write('redirect_plan.md', f'''# Development server redirection plan

The preferred topology is `Android emulator/device -> isolated LAN -> development PC -> capture/test gate`. Determine the PC's reachable LAN address and choose a development port at test setup; no production endpoint or dev port is invented here. `127.0.0.1` on a phone points to the phone. Emulator host aliases differ by emulator and must be established for the actual target.

## Preference order and feasibility

| Method | Evidence | Practical decision |
| --- | --- | --- |
| Script/config override | Document `server_list` append hook; local list branch; `ReadClientConfig` resource lookup | First choice if discovery already supplies a valid footer and an isolated selectable dev entry can be used. |
| Existing script/resource overlay | NpkImporter reads `.nxs`; launcher mounts document packages, including a script fix loader | Use a separate dev overlay if full local discovery/forced destination or transport choice is required. Verify source version, NeoX bytecode encoding, loader precedence and updater behavior first. Recovered `.py`/normalized `.pyc` are not proven drop-in `.nxs` replacements. |
| DNS/hosts | Python discovery hostname plus explicit SSL wrapper with `CERT_NONE` | An isolated test DNS/TLS service is a viable plan if app data cannot be overridden. Installed TLS behavior and HTTPDNS fallback must be observed. Changing Windows hosts does not change a phone's DNS, and literal gate IPs cannot be redirected by DNS. |
| Local proxy/forwarding | Host/port passed to KCP/TCP native socket, separate HTTP stack | A LAN/router destination mapping can forward literal addresses. Preserve both UDP and TCP where required; a generic HTTP proxy does not carry KCP. |
| APK/native patch | No evidence it is required | Defer. No APK was patched or rebuilt in this phase. |

## Concrete config route

1. Use an emulator snapshot or backed-up app data. Record the installed package/build, script-header version and runtime `get_doc_dir()`; none of those Android values was observed in this phase.
2. If discovery is functional, add one local row to `<doc_dir>/server_list` with a distinct dev server number/name, a suitable server type, one cluster and exactly one `<PC_LAN_IP>:<DEV_PORT>`. Select that entry explicitly. Region automatic selection can replace it, so inspect the selected tuple before connecting. If overriding a duplicate server number, append semantics leave other gates in the random pool.
3. If discovery is absent, the local append hook alone cannot work. Prepare a separate dev resource/script override using the existing package mechanism. Set `IS_LOCAL_HTTP=True` and provide **both** `conf/server<postfix>.list` and `conf/account_control<postfix>.list` with the fixed footer. `RequestHttpData` still schedules remote account-control data afterward; the dev overlay must keep that subsequent failure from clearing the local result. Only a plan is provided here.
4. A narrow `ConnectGate` dev override can enforce the actual host/port after selection and override the in-memory `client` flags for a cleartext observation experiment. To choose TCP, set `USE_KCP=False` and recalculate immediately before gate construction because `DoEnterGame` and `InitLoginStage` reset it to True. Such a variant changes the transport/config under test; retain an original KCP run for comparison.
5. Prove that the dev config/module is actually loaded before relying on it. The source establishes document package use at {src('c1043fb2',775)} and a script package loader at {src('c1043fb2',1312)}. These do not establish loose-file precedence for arbitrary config files.

## DNS fallback route

On an isolated emulator network, resolve only the confirmed formal discovery hostname to the PC, and supply TLS on port 443 serving the exact server-list/account-control paths. The recovered `httplib.HTTPSConnection` and `DNSHTTPSConnection` call `ssl.wrap_socket` without cert requirements; recovered `lib/ssl.py` defaults to `CERT_NONE` ({src('6bfb9352',759)}, {src('fb119976',51)}, {src('9ceb412f',582)}). This supports a self-signed test endpoint statically. Installed library/overlay changes and legacy TLS negotiation remain untested. A working initial response avoids HTTPDNS retry bypassing the test resolver. Do not serve or alter unrelated patch/auth services.

Keep the original SDK/auth state when observing the real login request. The gate request itself precedes SDK auth transmission, but UI checks may prevent reaching it. No synthetic authentication bypass is implemented or promised.

APK rebuilding appears avoidable for the first observation, conditional on app-data access or isolated DNS/TLS. A fully local repeatable path has not been proven yet. Rollback is restoring the emulator snapshot/app data and test-network routing.
''')

write('login_flow.md', f'''# Bounded login flow

## ConnectGate boundary

Caller: login UI `DoEnterGame -> TryConnectServer -> CheckDeviceLimit -> DoTryConnectServer -> ConnectGateTryUseAcceleration`. Required globals include selected `login_server_info.cluster_gate_dict`, account/channel/region state, `login_gs_name`, `client_config['client']` and initialized native asiocore/registered entities. A direct invocation still needs initialized engine globals.

`ConnectGate(host, port)` loads client config if absent, applies iOS IPv6 translation only, creates `AsioUdpGateClient(host, port, clientconf, proto='msgpack')`, saves `login_gate_info`, registers success/reply/failure callbacks and invokes `start_game(5, login_gs_name)` ({src('76eb299e',1070)}). The constructor's second parameter is misleadingly named `ip`; it is the port. The gate is a Python subclass of native `asiocore.rpc_handler(service_type.gate_client)`.

The channel is KCP (`AsioUdpChannelClient -> KcpClient -> KcpConnection -> asiocore.async_kcp_connection`) when `mobilecommon.use_kcp` is true; otherwise TCP (`ChannelClient2 -> TcpClient2 -> TcpConnection2 -> asiocore.async_connection`). `start_game` resets receive sequence, sets CONNECTING, saves destination/entity/auth, and calls channel.connect(callback, timeout). The channel sets a timer using 5; this is the engine timeout value, not serialized data. TimerProxy forwards delay unchanged into native asiocore.add_timer(double). Seconds are inferred from the native integral/fractional timer construction; no live timing was measured ({src('2a773c5f',35)}, {src('2a773c5f',90)}, {src('4c8ea044',60)}, {src('ff6fe9df',24)}; native 0x0117cfb0/0x011fc070).

## Connection and failure callbacks

`handle_new_connection` attaches the native handler, cancels the timer and calls `channel_cb(True)`. False/timeout calls the registered failure callbacks and sets CONNECT_FAILED. True calls `_ConnectSucc` **before** setting gate status CONNECT_SUCCESSED, then starts the conditional encryption path or `_connect_server`. `_ConnectSucc` adjusts KCP timeout/tick and records connection telemetry; it does not authenticate an account ({src('2a773c5f',147)}, {src('76eb299e',1087)}).

`_ConnectFailed` handles gate selection/retries and switches `USE_KCP=False`. The recovered source misleadingly suggests falling through into final failure cleanup after a retry. Preserved normalized bytecode has JUMP_FORWARD at offset 387 to 580 after alternative-gate scheduling, and at 480 to 580 after TryConnectServer; both reach the final return without WAIT/OnLoginFail. This confirms that the retry/TCP path is structurally viable. Its runtime event success is still untested. `_ConnectReplyCb` removes connect-reply and failed callbacks, handles FORBIDDEN(4), MAX_CONNECTION(5), BUSY(0). CONNECTED(1) causes no account creation here ({src('76eb299e',1118)}, {src('76eb299e',1166)}; bytecode_audit.json).

## Initial gate exchange

If encryption is off: `_on_rcp_channel_establised -> _connect_server -> dispatch_rpc('send_connect_server', NEW_CONNECTION=0, device_id, '', '', login_gs_name or '')`. Native `send_connect_server` builds protobuf `ConnectServerRequest`, invokes native IGateService method index 2, serializes and frames it. If zipped_channel is truthy, compression is enabled **after** this send ({src('2a773c5f',241)}; native `0x01236ff4`, `0x0125c9a8`, `0x0128a4cc`).

If encryption is on: `send_seed_request -> seed_reply -> _send_session_key -> enable_encrypter -> session_key_ok -> _connect_server`. Padding lengths are 16-64 at each end, key derives from SHA digest of 32 random bytes, and the reply seed is included as int64. This path has a concrete Python/native mismatch and cannot be asserted operational. See [unresolved questions](unresolved_questions.md).

Server responses reach native `rpc_channel.handle_data -> rpc_request_parser.parse -> on_request -> IGateClient.CallMethod -> mb_gate_client receive method -> Python gate method`. Native dispatch queues callbacks through service_manager when needed; the callback is not guaranteed to execute synchronously on the receive thread (`0x0123b044`).

## Account and login request

`create_entity(raw, index, eid, info)` resolves the class, converts a 12-byte ObjectId, decodes MessagePack, registers the entity, attaches a server proxy, runs `init_from_dict` and `on_entity_creation`. It does not promote automatically. `entity_message(... become_player ...) -> AvatarEntity.become_player -> AccountAvatar.on_become_player -> genv.account=self -> StartListenHallDisconnect -> login -> TryLoginGame` ({src('2a773c5f',371)}, {src('4e3a1e41',73)}, {src('70d9efcf',26)}).

Login parameters mutate the existing `genv.account_info`, adding versions/device/build/language/timezone/country/region context. SDK data includes u/t/ud/d/pc/lc/ac/p/v/dn/o from `BuildChannelInfo`; `sauth` is native channel `SAUTH_JSON`. Overseas login returns before sending when UID region is missing. `TryLoginGame` fields and branches are in `message_catalog.json`. They are named map entries, not positional login fields ({src('d25f6b0e',22)}, {src('7167455b',685)}).

`AsioServerProxy.call_server_method` uses an ObjectId byte ID, salt-derived method index or raw name, MessagePack parameters and reliable=True. Native builds `EntityMessage` and sends IGateService method 3 ({src('947ac97c',117)}; `0x012378b0`).

## Success/failure boundary and stop

`TryLoginGameResult(code, kwargs)` is an entity RPC with named arguments `code`, `kwargs`. It clears is_doing_login and handles failures/cleanup. It has no successful branch, even though `ELoginReturnCode.SUCC=1` exists. Do not send code 1 expecting it to enter the lobby. `RefreshLoginEntry(entry, gs, cid, pid, is_new)` updates destination/cluster/new-entry globals for a retry; it does not itself open a new socket ({src('d25f6b0e',79)}, {src('d25f6b0e',188)}).

Real success needs initialized PlayerAvatar creation then promotion. `on_become_player -> statusTransitionTo(ONLINE)` triggers the NONE/OFFLINE -> ONLINE FSM callback `EventOnPlayerLogin`, which sets `genv.player`, calls `OnLoginSucc` and starts the hall. Player init touches many component dictionaries and local/profile fields, so empty player info is not established as usable ({src('13631d22',26)}, {src('09fea869',18)}, {src('95165a50',30)}). Investigation stops at that hall transition. No broader lobby response set was reconstructed.
''')

write('network_call_map.md', '''# Core network function map

```mermaid
flowchart TD
  A[HTTP discovery or local list] --> B[DoTryConnectServer selects cluster and gate]
  B --> C[ConnectGate]
  C --> D[AsioUdpGateClient native rpc_handler]
  D --> E[start_game timeout 5]
  E --> F{mobilecommon.use_kcp}
  F -->|true| G[KcpClient native async_kcp_connection]
  F -->|false| H[TcpClient2 native async_connection]
  G --> I[native transport handshake]
  H --> J[channel_cb]
  I --> J
  J --> K{enforce_encryption}
  K -->|true| L[seed_request / session key branch unresolved]
  K -->|false| M[send_connect_server]
  L --> M
  M --> N[IGateService stub / rpc_channel.CallMethod]
  N --> O[length / method index / protobuf / converters / native write]
  O --> P[receive parser / IGateClient dispatch / Python callbacks]
  P --> Q[create_entity AccountAvatar]
  Q --> R[entity_message become_player]
  R --> S[AccountAvatar.login / TryLoginGame]
  S --> T[ServerProxy MessagePack / send_entity_message]
```

| Responsibility | Python anchor | Native anchor |
| --- | --- | --- |
| Connect | 76eb299e:1070; 2a773c5f:108; 4c8ea044:60; e5cb2af7:52 | async_kcp_connection.do_connect 011c746c |
| Disconnect | 2a773c5f:117; 76eb299e:9 | rpc_handler_wrapper.disconnect 011dfc1a; connection native cleanup |
| Request dispatch | 947ac97c:117 | dispatch_rpc_forward 011df4b0; gate rpc_service.dispatch_rpc 0123b794 |
| Connect send | 2a773c5f:241 | mb_gate_client.send_connect_server 01236ff4 |
| Entity request send | 947ac97c:128 | mb_gate_client.send_entity_message 012378b0 |
| Serialize/frame/send | Native gate calls | rpc_channel.CallMethod 0128a4cc; connection virtual write at vtable +0x80; socket sync_send 011c7c7c for handshake |
| Receive/dispatch | 2a773c5f callbacks | handle_data 01289ff0; parse 0128c2b0; on_request 0128a29c; queued call_method 0123b044 |
| Entity creation | 2a773c5f:371; f6cb771d:47 | mb_gate_client.create_entity 0123a77c; Python call helper 0123a858 |
| Promotion | 4e3a1e41:74; 70d9efcf:26 | generic entity_message 0123a9cc, IGateClient index 5 |
| Notification | 2a773c5f:459-469 | native IGateClient indices 8/9; not needed before genv.player |

Transport reliability, protobuf entity reliable flag and Python received_seq are different layers. Notify methods dereference genv.player; sending them during account bootstrap is premature. Combat notifications and local nonsync dispatch are outside this reconstruction.
''')

write('wire_format.md', f'''# Initial wire format

## Confirmed layers

1. Default KCP UDP transport, with a custom 01/02/03/04 connect handshake. TCP is a separate supported path. Neither is established just because a UDP datagram arrives.
2. Optional native stream transforms: zlib compression then ARC4 encryption on output; decrypt then decompress on input. The converter processes the entire framed RPC stream, including the length and method index. Config activation is unknown.
3. Gate RPC: `uint32 little endian N | uint16 little endian service_method_index | Protocol Buffers payload`, with `N=2+payload length`, excluding its own four-byte prefix. Native writes host-memory integers on the confirmed ARM little-endian binary. No per-request sequence ID or checksum appears in this gate frame.
4. Entity payloads place MessagePack in protobuf `EntityInfo.info` or `EntityMessage.parameters`. Protobuf fields use their descriptor wire types; payloads are not one giant MessagePack array. RPC method indices are service-local and direction dependent.

Framing evidence: `rpc_channel.CallMethod 0x0128a4cc` writes four zero bytes, then the native descriptor method index as two bytes, serializes protobuf, and backpatches total minus four. `rpc_request_parser.parse 0x0128c2b0` consumes four length bytes then that many body bytes; `on_request 0x0128a29c` requires body length >=2, consumes the two-byte index and parses the request protobuf. Disassembly and pseudocode are saved in `native/`. Length handles partial/concatenated stream input; do not assume one datagram equals one gate frame.

## Transport handshake

`do_connect 0x011c746c`, instructions `0x011c7688-0x011c76ae`, constructs `01` plus 21 zero bytes and directly calls the UDP send helper with size 0x16. This is the first native network payload, before seed/connect-server RPCs.

`handle_connect_1 0x011c82f4` requires 0x15-byte reply and first byte 02. It changes byte 0 to 03, increments the four-byte value at offset 0x11, and sends 0x15 bytes. Native server `handle_kcp_sync_1 0x011f4720` builds a 02 reply with clock bytes at 1-8, source address/port cookie at 9-12, zero at 13-16, random integer at 17-20. Cookie/clock verification details in server sync_3 are not fully normalized; treat those fields as opaque unless implementing the observed native algorithm later.

`handle_connect_2 0x011c903c` recognizes first byte 04 for 1-byte or 20-byte packets; a >=24-byte branch feeds KCP and also signals connection readiness. The compiled native server sends a 20-byte 04 buffer and an additional 1-byte marker. That is enough to identify traffic and plan a handshake observation, but not a complete portable KCP implementation. Its custom multiplexing, conversation configuration, redundancy extensions, retransmission and checksum details remain unresolved. Do not install an off-the-shelf KCP endpoint and assume compatibility.

## Service IDs and entity method IDs

The native client gate descriptor at Ghidra `0x01e120e5` is 1631 bytes; native common descriptor at `0x01f41cc8` is 2168 bytes. Those are ELF-backed bytes with Ghidra rebase 0x10000, decoded without loading either binary or recovered modules. They differ from the Python descriptors. Full field types and native method order are in `native_descriptors.json` and `message_catalog.json`.

Initial C->S gate indices: seed_request=0, session_key=1, connect_server=2, entity_message=3. Initial S->C: seed_reply=0, session_key_ok=1, connect_reply=2, create_entity=3, destroy_entity=4, entity_message=5. NEW_CONNECTION is enum **0**; CONNECTED reply is **1**. Gate index 5 and entity TryLoginGame hash are unrelated namespaces.

Entity names use RpcIndexer: `MD5(name + salt)` last four digest bytes interpreted big endian, high sign bit cleared. Both salts initially are ASCII `0`. See {src('17c141ab',30)} and `rpc_indices.json`. Protobuf `Md5OrIndex.index` is **sint32**, so serialize positive index with zigzag `index*2`. Its default is -1. If index <0, the field named `md5` carries the **raw name** in this active path. It is not necessarily an MD5 digest. Using raw entity_message causes an additional client `set_send_rpc_salt` request before the desired method. Prefer confirmed salt-0 indices for a minimal synthetic response candidate.

Entity IDs use BSON ObjectId: 12 binary bytes on the wire; `deviceid` is `str(ObjectId())`, normally 24 ASCII hex characters. UUID support exists in IdManager but is not the selected implementation ({src('c62300e0',76)}, {src('c62300e0',115)}).

## MessagePack and encoding

Observed serializer call is `cmsgpack.packb(parameters, use_bin_type=True, default=msgpackext)`; decode uses `encoding='utf-8', ext_hook=ext_hook` ({src('947ac97c',127)}, {src('2a773c5f',443)}). The recovered cmsgpack module imports native `_packer`/`_unpacker` and falls back to `msgpack.fallback`; packb is `Packer(**kwargs).pack(o)` ({src('1a5e98be',5)}). The fallback implementation confirms smallest fitting signed/unsigned integer encodings and big-endian multibyte values, byte strings using bin c4/c5/c6 with use_bin_type=True, Unicode encoded UTF-8 using str headers, and empty map byte 80 ({src('db2a3cac',574)}, {src('db2a3cac',767)}). The actual native extension import branch has not been observed. Exact chosen runtime types must be captured; dictionary iteration does not guarantee a stable field order. Python 2 literal keys in TryLoginGame are byte strings and can therefore be bin-encoded keys, not merely Unicode str keys.

Extension 42 is ObjectId text, 43 combat-unit guid, 44 packed scaled vector, 47 combat-member guid. They are not needed for an empty AccountAvatar map; unsupported objects become repr(obj). RPC parameter maps use decorator names; an alternate positional convention is `{{'_': [...]}}`. `become_player` has no arguments, so empty bytes or empty map reach it. `TryLoginGameResult` expects keys `code`, `kwargs`; `RefreshLoginEntry` expects `entry`, `gs`, `cid`, `pid`, `is_new` ({src('7bee0c97',11)}, {src('1f09877d',33)}).

MessagePack empty map `80`, positive small ints, booleans and variable-length bytes agree with the inspected fallback source. Examples using that syntax are synthetic reconstruction, not proof of what a particular runtime dictionary serializes byte-for-byte.

## Encryption and compression boundaries

Native `enable_encrypter 0x01289c28` constructs separate ARC4 crypters for output/input. No nonce/MAC is visible in the clear RPC framing. ARC4 state is retained by the converter; stream reset/drop details still require inspection if enabling it. `enable_compressor 0x01289998` constructs zlib compressor state. `zlib_compressor.compress 0x0129b9dc` flushes with mode 2; constructor initializes zlib/deflate state and inflate window 15. This is a stream transform, not evidence that each packet is an independent zlib file.

Python key construction: 16-64 random padding bytes at each end; key is SHA digest of 32 random bytes, included in protobuf SessionKey with server seed. Native seed callback instead passes integer to a wrapper expecting `.seed`; native send_session_key copies supplied bytes into EncryptString, while compiled server decrypts with login_key_encrypter/algorithm_rsa. RSA public encrypt uses padding value 4 at `0x0129cbe4`. **Client-side RSA wrapping is not confirmed in this path.** Active config cannot be inferred from this inconsistency.

## Annotated examples

All clear gate frames below are before optional transforms and before KCP wrapping:

```
02 00 00 00 | 00 00              # seed_request, empty protobuf Void
04 00 00 00 | 00 00 | 08 01      # seed_reply with illustrative seed=1
04 00 00 00 | 02 00 | 10 01      # connect_reply: field 2 enum CONNECTED=1
```

`packet_examples.json` also gives complete synthetic connect_server, indexed AccountAvatar creation and promotion frames. Their annotations identify chosen test ObjectId/device bytes, omitted fields and preconditions. No account credentials or production capture is included. There is no proposed success response with invented profile data.
''')

write('account_avatar_bootstrap.md', f'''# AccountAvatar bootstrap

## Creation and promotion

The server's IGateClient `create_entity` is gate method 3 with protobuf EntityInfo. Class identifier is a Md5OrIndex of `AccountAvatar`: salt-0 index {indices['AccountAvatar']}, or raw bytes `AccountAvatar` with default index -1. The `id` must be valid 12-byte ObjectId data. `info` is MessagePack. The Python gate decodes it before constructing the entity, so missing/empty info bytes cannot replace an actual encoded empty map (`80`).

Native `mb_gate_client.create_entity 0x0123a77c` extracts raw/index/id/info and invokes the Python callback; the template call helper at `0x0123a858` explicitly has string,int,string,string argument conversion. Pseudocode parameter labels are unreliable, so the disassembly and helper signature are retained.

`EntityFactory` was registered by `main_game.InitClientEntityClass`; it constructs AccountAvatar with that ID. ClientEntity registers it with EntityManager. AccountAvatar initializes login_entries=[], is_doing_login=False and component initialization. Gate attaches AsioServerProxy, then runs init_from_dict and on_entity_creation. `init_from_dict` is a no-op; no mandatory profile key is consumed here ({src('f6cb771d',47)}, {src('4e3a1e41',14)}, {src('70d9efcf',15)}).

Account components: prompt, login, beginner, reconnect, region, hotfix, activation. Initialization examined at this boundary supplies login_in_combat=False, hall_net_status=NONE, beginner defaults including roll_name_times=-1. Region/hotfix/activation callbacks exist but no mandatory init RPC or required server-fed AccountAvatar dictionary field was identified ({src('71e7c907',155)}, {src('6662fb62',11)}, {src('a38a9cc7',11)}). An empty map is therefore a **static minimal candidate** for this entity, conditional on successful module/engine initialization. It is not a tested runtime guarantee.

Creation increments Python received_seq and leaves `genv.account` unset. Next, server IGateClient.entity_message method 5 sends reliable=True, same ID and method `become_player`, salt-0 index {indices['become_player']}. Empty parameters decode to {{}}; the no-argument decorator invokes on_become_player. This installs `genv.account`, registers the hall-disconnect listener and calls login ({src('4e3a1e41',73)}, {src('70d9efcf',26)}). Use indexed method names to avoid the extra salt request caused by raw fallback.

## Minimum state after promotion

Immediately used: entity ID, attached server proxy, active genv.gate_client, account_info, client/engine/build/match versions, device info, SDK SAUTH_JSON or empty no-channel case, region, audit/new-entry flags and hotfix version. Overseas missing UID region exits before TryLoginGame. Those globals are not supplied by empty entity info and must already come from normal startup/account flow.

`TryLoginGame` is C->S gate index 3, inner entity method index {indices['TryLoginGame']} for salt 0, reliable=True. Its exact maps are catalogued in message_catalog.json. No required PlayerAvatar fields are invented.

## Success boundary

The account is not the PlayerAvatar. Server must later create an initialized PlayerAvatar and promote it. Player promotion consumes account/gs_name/level and profile state, starts disconnect/reconnect handling and transitions ONLINE; the FSM invokes EventOnPlayerLogin. That is the confirmed success bridge to genv.player/OnLoginSucc/hall Start. Many init components consume profile data, and base_comp is explicitly indexed; a minimal player dictionary is unresolved and beyond the first account/request observation ({src('13631d22',26)}, {src('13631d22',81)}, {src('09fea869',18)}).

TryLoginGameResult has no success branch in this recovered source. Send neither a guessed success code nor an empty PlayerAvatar to claim successful login. Account creation/promotion frames in packet_examples.json stop after causing the real client request.
''')

write('phase5_requirements.md', '''# Phase 5 first live test readiness

## Decision

Ready to plan and start a controlled endpoint/transport observation once the installed client and LAN target are available. **Not ready to claim a complete compatible gate/login integration.** The full Phase 4 exit criteria remain open for active session config, demonstrated redirection, KCP data demultiplexing and session API compatibility. No live test was performed in Phase 4.

## Exact first experiment

1. Record the installed Android package/build, native library hash, overlay version and actual game document directory. Use a snapshot/backed-up test installation. Ensure normal startup reaches login UI with selected account/region and accepted resource versions.
2. Choose the actual PC LAN IP and a dedicated gate port. Establish the single dev gate using the document server_list route if valid discovery is available. Otherwise first prove local resource/overlay discovery, or use the isolated DNS/TLS discovery route in redirect_plan.md. Keep original gate tuples out of the selected random pool. Record login_gate_info.
3. In the later Phase 5 task, prepare a minimal **UDP capture/listener** on that address/port and retain timestamps, source/destination, raw lengths and hex, plus packet capture. In this phase no listener/backend is implemented. Tap ordinary online entry once.
4. First acceptance: PC receives the native 22-byte payload `01` plus 21 zero bytes. This proves redirection and identifies the native KCP handshake. It does **not** prove that the transport or account login is established. Preserve failure/retry/TCP attempts as evidence.
5. Second acceptance, after implementing/validating the observed custom handshake in Phase 5: complete 02/03/04 transport exchange and log the first **gate RPC**, `seed_request` or `connect_server` according to the actual client config. Resolve native KCP framing/extensions before interpreting payload as gate bytes. Decode with the extracted native descriptors.
6. Recommended first **application-RPC** experiment on the original client: log UDP on the selected dev port without completing its KCP handshake, and accept TCP on the same port. The initial KCP timeout leads `_ConnectFailed -> _CheckTCPConnection -> USE_KCP=False -> TryConnectServer`; preserved bytecode confirms it skips final cleanup. The TCP accept should expose the first clear gate frame: seed_request (index 0, body length 2) if encryption is configured, otherwise connect_server (index 2). No crypto reply is needed to capture that first request. This is the supported original fallback path, with live timing/event success still to verify. A separate dev config/overlay can later disable encryption/compression for a connect_server/account test if necessary, after proving its loader precedence.
7. Optional bounded response, only after transport/session framing is validated: send connect_reply CONNECTED, indexed AccountAvatar create with valid ObjectId and MessagePack empty map, then indexed become_player. Capture the outgoing TryLoginGame request and stop. Schema-valid clear examples are supplied; their transformed packet bytes and runtime sufficiency are not yet validated.

Use sanitized decoded logs after preserving access-controlled raw evidence; SDK tokens/device/account info can occur in TryLoginGame. Do not fabricate them for a claim of original-client compatibility. Keep the observation milestone distinct from authentication acceptance and lobby success.

## Prerequisites before an account response test

* Resolve resource override precedence or successful DNS/TLS discovery on the actual installation, plus selected server/region behavior.
* Expand/read the packaged 264-byte configs with a compatible Oodle decoder, or obtain their runtime values on the future client test. Record enforce_encryption, zipped_channel, loginkeypath and selected script header branch.
* If retaining KCP, resolve its native packet multiplexing and extensions, not just handshake opcodes.
* If encryption is active, reconcile integer seed callback versus Python seed.seed, and raw SessionKey wrapper versus native server RSA expectation; establish actual key exchange and cipher state.
* Verify registered salt/index values, entity IDs, engine globals and account region at runtime. Full PlayerAvatar/bootstrap remains a later bounded milestone.

A request-only capture via TCP fallback does not need PlayerAvatar profile reconstruction or Oodle config decoding: its first method ID reveals which branch is active. A working account response cannot be honestly called ready while the session prerequisites are unknown. The exact recommended first Phase 5 test is therefore: isolate the dev gate, log original UDP sync_1, let it timeout, accept original TCP fallback, log its first native gate frame, and stop before any invented login/profile reply.
''')

write('unresolved_questions.md', '''# Unresolved questions and limits

| Question | Current evidence | Required next evidence |
| --- | --- | --- |
| Actual installed package/build and loaded original/overlay/native combination? | Source metadata is global 3.23.1293; native ARMv7 hash recorded; revival metadata differs | Installed file hashes, script version and runtime package/build |
| Historical or actual selected gate host/port? | HTTP row parser traced; no retained discovery body found in named config entries | Accepted discovery fixture/response and login_gate_info on test client |
| App document path and write access? | game3d.get_doc_dir used explicitly | Actual Android installation path/access; do not guess from package ID |
| Local config/overlay precedence and update survival? | Local row append and document NPK loader hooks exist | Demonstrate selected entry/loaded module/config after startup |
| Packaged encryption/compression flags? | Exact pub.conf/local_test.conf entries found, EXPK decoded, Oodle compression flag 3 confirmed | Decode 264-byte JSON with a compatible Oodle tool or read active values in later live experiment |
| Operational encrypted handshake? | Native seed_reply converts seed to longlong; recovered wrapper accesses seed.seed. Client native send wraps supplied SessionKey bytes; compiled server RSA decrypts | Matched active wrapper/native combination, preserved bytecode audit if needed, and observed session exchange |
| KCP transport details? | Exact 22-byte sync_1, 21-byte sync_2/3, 04 acceptance; native ikcp creation and custom server cookie | Complete stream/datagram demultiplexing, conversation/extension/redundancy/checksum handling and capture |
| Successful live TCP fallback? | Preserved bytecode jumps over final cleanup on both retry branches; recovered source indentation is misleading | Actual callback/order observation and a reachable TCP gate |
| Exact serializer runtime type and map ordering? | use_bin_type=True, UTF-8 decoding, ext hooks confirmed | Decoded request/captured bytes, including Python2 str vs unicode |
| Active salt after bootstrap? | Both salts start at 0; server set_send_rpc_salt can change outbound index | Observe selected salt; do not assume fixed index forever |
| Minimum successful PlayerAvatar profile? | Creation/init and ONLINE success bridge inspected; numerous components consume profile data | Separate bounded profile reconstruction after real gate/account request is observed |
| Live TLS compatibility of DNS route? | Recovered httplib/ssl wrappers use CERT_NONE; HTTPDNS retry can bypass ordinary DNS | Installed SSL branch, TLS negotiation and initial request success |

The static reference reports conditional branches as conditional. No client/server packet exchange was captured, no recovered game module executed and no installed client patched. Static byte examples are before optional transforms and are not complete KCP datagrams except the initial transport probe. No production endpoint was contacted.
''')

write('native_findings.md', f'''# Native login evidence

Target: `libclient.so`, ARMv7 ELF, SHA-256 `{HASH}`, Ghidra image base 0x10000. Addresses below are Ghidra addresses, not unrebased ELF offsets. This phase queried Ghidra read-only.

| Address | Function/evidence | Conclusion |
| --- | --- | --- |
| 011df4b0 / 011df4a0 | dispatch_rpc_forward / rpc_handler_wrapper.dispatch_rpc | Python args sliced after handler/name; forwarded through current native service |
| 0123b794 | gate rpc_service.dispatch_rpc | Looks up dispatch name in native method map and invokes tuple handler |
| 004be8c4, 004beafe | _INIT_657, send_connect_server string xref | Registers gate dispatch map; xrefs include native send function at 004beb16/004beb26 |
| 011c746c | async_kcp_connection.do_connect | Native socket connect and initial direct 22-byte UDP sync |
| 011c7688-011c76ae | disassembly_kcp_connect | Zeroes 21 tail bytes, sets byte 0=1, sends length 0x16 |
| 011c82f4 / 011c903c | handle_connect_1 / handle_connect_2 | 02 reply, incremented 03 echo, 04 completion recognition |
| 011f4720 / 011f49c4 | compiled kcp_server sync_1/sync_3 handlers | 21-byte cookie/challenge reply; validation and 04 completion; not a replacement server implementation |
| 01236d5c / 01236dbc | send_seed_request / send_session_key | Empty protobuf Void; wraps supplied bytes in EncryptString |
| 01236ff4 / 0125c9a8 | send_connect_server / IGateService_Stub.connect_server | Five tuple arguments mapped to protobuf type/device/entity/auth/destination, index 2 |
| 012378b0 | send_entity_message | Entity ID, raw/index method, parameters, reliable flag into protobuf EntityMessage |
| 0128a4cc | rpc_channel.CallMethod | Native LE32 length, LE16 method index, protobuf, converters, virtual native write |
| 0128c2b0 / 0128c290 | rpc_request_parser.parse / rpc_request.size | Four-byte length parser; size directly reads native uint32 |
| 01289ff0 / 0128a29c | handle_data / on_request | Inverse transforms, partial request parsing, service method descriptor lookup and protobuf parse |
| 0123b044 | queued gate call_method | Defers callback via service_manager when necessary |
| 0123a77c / 0123a858 | create_entity / boost Python helper | Converts raw string, index int, id bytes, info bytes for Python create_entity |
| 0123a3f8, 0123a41a | seed_reply and seed extraction instruction | Reads 64-bit scalar at request +0x10; calls longlong conversion helper, whereas Python expects seed.seed |
| 01166d60 / 011715d0 | init_packer / init_unpacker | Native MessagePack extension entry points imported by the recovered cmsgpack wrapper; fallback source also inspected |
| 0117cfb0 / 011fc070 | async_add_timer / async_timer_manager.add_timer | Timeout is a double delay passed by TimerProxy; native integral/fractional timer construction |
| 01289c28 / 0120772c | enable_encrypter / arc4_crypter | Two independent ARC4 converter directions |
| 01289998 / 0129b874 / 0129b9dc | enable_compressor / zlib constructor/compress | Stateful zlib, output flush mode 2 |
| 0128c130 / 0128bfbc | converter output/input | Compress then encrypt; decrypt then decompress |
| 01252640 / 012076ec / 0129cbe4 | server session_key / login RSA wrapper / public encrypt | Compiled server expects RSA decryption, public encrypt padding argument 4. Active client-side RSA wrap not identified |
| 01258a68 -> 01e120e5 | native client gate descriptor, size 0x65f | Authoritative native service order differs from Python schema |
| 0125fc08 -> 01f41cc8 | native common descriptor, size 0x878 | Protobuf message field/type definitions used for frame examples |
| 00efc530 case 3 / 0100176c | archive reader / fixed EXPK RC4 PRGA | Config archive compression is Oodle after EXPK transform; config values unresolved |

Every substantial decompilation is saved as `native/decompile_<address>.json`; related instruction pages, call graph and xref outputs are saved beside them. Decompiled C sometimes shifts `this` and argument labels and omits template arguments. Claims about header bytes and create/seed callback types use instruction/helper evidence as well as pseudocode.

Example normalized pseudocode, explanatory only:

```c
// CallMethod, from serializer and ARM instruction evidence
write_native_u32(0);
write_native_u16(method_descriptor_index);
serialize_protobuf(request);
backpatch_u32(total_bytes - 4);
apply_enabled_output_converters();
native_connection_write();
```

```c
// Initial KCP connect, confirmed ARM stores at 011c7688 onward
unsigned char sync1[22] = {{1}};
direct_udp_send(sync1, 22);
```

Direct binary descriptor extraction is implemented in inspect_assets.py with ELF program-header mapping and a checked rebase. It rejects a wrong descriptor name; it does not execute any ARM instructions. Packed configs and descriptor files are derived copies inside analysis/protocol-login. No original file is rewritten.
''')
print('Built reference documents, endpoint/flow/catalog JSON, indices and synthetic packet examples.')
