"""Derive publishable Phase 7A artifacts from private captures; the device udid is redacted."""
import hashlib
import json
from pathlib import Path
import sys

import msgpack

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
PRIVATE = OUT / 'private'
sys.path.insert(0, str(ROOT))
from server.dev_gateway.protocol import decode

RUNS = ('passive-01', 'handoff-02', 'handoff-03')
MATCH = {'team_CreateTeam': 'GROUP', 'team_LeaveTeam': 'GROUP', 'RequestMatch': 'MATCHING',
         'CancelMatch': 'MATCHING', 'ConfirmMatch': 'ALLOCATION'}
HALL = {'HallPing', 'GetHallActs', 'RequestServerTime'}
TELEMETRY = ('ngpush_', 'AF_', 'GmLog', 'action_Upload', 'badge_Upload', 'UploadCCVoiceState',
             'act_OnClientMessage', 'EventOnClientLoginHall')


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf8')


def names():
    index = json.loads((PRIVATE / 'rpc_names.json').read_text())
    catalog = json.loads((OUT.parent / 'phase6a-hall-bootstrap/hall_request_catalog.json').read_text())
    for row in catalog['unique_methods']:
        index.setdefault(str(row['method_index']), row['method_name'])
    return index


def subsystem(name):
    if name in MATCH:
        return MATCH[name]
    if name == 'SyncCombatServerPingData':
        return 'GAME SERVER'
    if name and name.startswith(TELEMETRY):
        return 'TELEMETRY'
    return 'HALL'


def events(run):
    return [json.loads(line) for line in (PRIVATE / run / 'events.jsonl').read_text().splitlines()]


def decoded_parameters(frame_hex):
    raw = decode(bytes.fromhex(frame_hex)[6:], 'EntityMessage').get('parameters', b'')
    value = msgpack.unpackb(raw, raw=False, strict_map_key=False) if raw else {}
    return value


def match_responses(run):
    rows = []
    for event in events(run):
        if event['event'] != 'match_response':
            continue
        params = decoded_parameters(event['plain_frame_hex'])
        if isinstance(params.get('combat_info', {}).get('gate_ip'), bytes):
            params['combat_info']['gate_ip'] = {'msgpack_bin_ascii': params['combat_info']['gate_ip'].decode()}
        rows.append(dict(response=event['response'], request_order=event['request_order'],
            timestamp_utc=event['timestamp_utc'], gate_index=event['method_index'], target='PlayerAvatar 4d53574c4f47494e30303031',
            entity_method_index=decode(bytes.fromhex(event['plain_frame_hex'])[6:], 'EntityMessage')['method']['index'],
            parameters=params, plain_frame_hex=event['plain_frame_hex'], wire_length=event['length']))
    return rows


if __name__ == '__main__':
    index = names()
    catalog, counts = [], {}
    for run in RUNS:
        responses = {}
        for row in match_responses(run):
            responses.setdefault(row['request_order'], []).append(row['response'])
        for event in events(run):
            if event['event'] != 'hall_request':
                continue
            method = event['entity_method_index']
            name = index.get(str(method)) if method is not None else (
                'IGateService.service_message' if event['gate_index'] == 4 else None)
            params = event['parameters'] if name in MATCH else (
                sorted(event['parameters']) if isinstance(event['parameters'], dict) else type(event['parameters']).__name__)
            catalog.append(dict(run=run, order=event['order'], timestamp_utc=event['timestamp_utc'],
                gate_index=event['gate_index'], target_entity_hex=event['entity_id_hex'] or None,
                method_index=method, method_name=name, subsystem=subsystem(name),
                parameters=params if name in MATCH else None, parameter_keys=None if name in MATCH else params,
                responses=responses.get(event['order'], []),
                blocking='awaits CLIENT_STUB callback' if name in ('team_CreateTeam', 'RequestMatch', 'ConfirmMatch')
                    else 'non-blocking/unanswered or proven hall reply'))
            counts[name or str(method)] = counts.get(name or str(method), 0) + 1
    save('request_catalog.json', dict(runs=list(RUNS), total_requests=len(catalog), distinct_methods=len(counts),
        counts=dict(sorted(counts.items())), source_names='static recovered CallServerMethod scan + Phase 6A catalogue',
        parameter_policy='full parameters only for audited match RPCs; key names only otherwise', requests=catalog))

    responses = match_responses('handoff-03')
    save('response_catalog.json', dict(run='handoff-03', transport='S->C IGateClient.entity_message gate index 5, '
        'EntityMessage id=PlayerAvatar, method Md5OrIndex.index, MessagePack parameters; same persistent zlib stream',
        encoding_rule='msgpack str for every proven callback; CombatGameStart.combat_info.gate_ip only as msgpack bin '
                      '(client unpack encoding=utf-8 maps bin->Python2 str); see attempts handoff-02/03',
        responses=responses))

    run = PRIVATE / 'handoff-03'
    capture = json.loads((run / 'combat_capture.json').read_text())
    frame = json.loads((run / 'first_combat_frame.json').read_text())
    decoded = frame['decoded']
    udid = bytes.fromhex(decoded['authmsg']['hex'])
    plain = bytes.fromhex(frame['frame_hex'])
    assert plain.count(udid) == 1 and udid.isascii() and len(udid) == 16
    redacted_hex = plain.hex().replace(udid.hex(), '<authmsg:16 bytes redacted>')
    start = next(r for r in responses if r['response'] == 'CombatGameStart')
    accept = next(r for r in capture['records'] if r['event'] == 'combat_tcp_accept')
    first_bytes = next(r for r in capture['records'] if r['event'] == 'combat_tcp_bytes')
    save('first_combat_packet.json', dict(run='handoff-03', classification='CONFIRMED',
        transport='TCP (new socket, ChannelClient2/TcpClient2); no UDP/KCP probe; USE_KCP=False inherited from hall fallback',
        destination='192.168.1.42:22105 (project combat endpoint)', source=accept['source'],
        timing=dict(combat_game_start_sent_utc=start['timestamp_utc'], tcp_accept_utc=accept['timestamp_utc'],
                    first_bytes_utc=first_bytes['timestamp_utc'], client_yield_ms=1000),
        packet_boundaries='one 74-byte TCP chunk == one complete plain frame; no further bytes in 20 s observation',
        framing=dict(length_le32=len(plain) - 4, method_index_le16=2, method='IGateService.connect_server',
                     message='mobile.server.ConnectServerRequest', compression='none for this frame; zipped_enable=1 '
                     'so the client enables persistent zlib immediately after sending it (as on the hall gate)',
                     encryption='none (enforce_encryption=False, no seed_request)'),
        plain_frame_hex_redacted=redacted_hex,
        decoded=dict(type=dict(value=decoded['type'], name='NEW_CONNECTION'),
            deviceid=dict(ascii=bytes.fromhex(decoded['deviceid']['hex']).decode(), note='fresh IdManager.genid() per gate client; differs from hall deviceid'),
            entityid=dict(hex=decoded['entityid']['hex'], raw_ascii='MSWLOGIN0001', meaning='genv.player.id (PlayerAvatar)'),
            authmsg=dict(length=len(udid), sha256=hashlib.sha256(udid).hexdigest(),
                         meaning='GetDeviceInfo().udid passed by ConnectGate start_game(10, name, player.id, udid); raw value private'),
            dstn=dict(ascii=bytes.fromhex(decoded['dstn']['hex']).decode(), meaning="'game_%s' % combat_info['subid']")),
        server_replies_sent=0, hall_connection='remained connected; hall RPCs (SyncCombatServerPingData, HallPing) continued'))
    save('combat_endpoint.json', dict(callback='CombatGameStart', index=start['entity_method_index'],
        combat_info=start['parameters']['combat_info'], fields={
            'subid': 'CONFIRMED read by YieldConnectCombat -> dstn game_<subid>; value 1 is a project routing handle (INFERRED semantics: combat service subid)',
            'gate_ip': 'CONFIRMED native connect host; must be Python 2 str (msgpack bin)',
            'gate_port': 'CONFIRMED native connect port (int)',
            'is_room': 'optional, omitted -> False -> 1000 ms yield before connect (CONFIRMED by timing)'},
        absent_by_source=['no token, session key or verify code in CombatGameStart; verify code arrives later in ConnectCombatSuccCb(map, stub, code, time)'],
        later_fields_unknown=['ConnectCombatSuccCb.stub/code/time semantics and sender (Phase 7B)']))
    save('attempts.json', dict(total_live_attempts=3, attempts=[
        dict(run='passive-01', starting_state='fresh backup; match-observe staged; same persisted guest LOAD; 120 tests pass',
             observed_blocker='team_CreateTeam unanswered; GROUP FSM left mid-edge [16,15]; re-entry blocked by prompt; no automatic retry',
             hypothesis='team_EnterTeamResult(ret=0, group_data) is the first blocking callback', change='none (passive)',
             expected_result='capture first match request only', actual_result='team_CreateTeam {mode_id:121, invite_list:[]} order 40',
             next_conclusion='implement full source-traced hall chain (each callback CONFIRMED by source)'),
        dict(run='handoff-02', starting_state='same guest; responses enabled through CombatGameStart',
             observed_blocker='client SIGABRT 3 ms after combat TcpClient2.async_connect: Scudo misaligned free 0xfffffffe',
             hypothesis='gate_ip delivered as unicode (client unpack encoding=utf-8 of msgpack str) breaks native asiocore connect; '
                        'client framework packs Python 2 str as bin',
             change='none in this run; team/request/confirm callbacks all accepted by original UI',
             expected_result='combat connect_server', actual_result='team UI, FIND MATCH confirm panel, ConfirmMatchResult, '
                 'CombatGameStart accepted; YieldConnectCombat -> TryConnectServer -> crash; hall socket closed by process exit',
             next_conclusion='encode only combat_info.gate_ip as msgpack bin (one variable)'),
        dict(run='handoff-03', starting_state='same guest; only gate_ip encoding changed; 120 tests pass',
             observed_blocker='none before boundary', hypothesis='str gate_ip lets native connect proceed',
             change='CombatGameStart combat_info.gate_ip msgpack bin', expected_result='new combat gate connection and connect_server',
             actual_result='client log shows gate_ip str; TCP accept 192.168.1.42:22105 1.06 s after CombatGameStart; '
                 '74-byte plain connect_server captured; no reply sent; hall stayed connected',
             next_conclusion='Phase 7A boundary reached; stop')]))
    print('published', len(catalog), 'requests,', len(responses), 'responses')
