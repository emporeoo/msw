"""Source-traced session callback and bounded PlayerLoginCombat decoding."""
import msgpack

from server.dev_gateway.activities import player_callback, rpc_index
from server.dev_gateway.framing import Frame
from server.dev_gateway.player import PLAYER_ENTITY_ID
from server.dev_gateway.player import callback_target
from server.dev_gateway.protocol import bytes_field, decode
from server.dev_gateway.matchmaking import plain

LOGIN_INDEX = rpc_index('PlayerLoginCombat')
CALLBACK_INDEX = rpc_index('ConnectCombatSuccCb')


def session_callback(session, server_time):
    frame = player_callback('ConnectCombatSuccCb', {})
    parameters = msgpack.packb({'map': session.allocation.map_guid.encode('ascii'),
        'stub': session.allocation.endpoint.subid, 'code': session.verify_code, 'time': server_time}, use_bin_type=True)
    return callback_target(Frame(5, frame.payload[:-len(bytes_field(4, b'\x80'))] + bytes_field(4, parameters)),session.entity_id)


def player_login(frame, session):
    if frame.method_index != 4:
        return None
    service = decode(frame.payload, 'ServiceMessage')
    entity = service['entity_msg']
    if entity['method'] != {'index': LOGIN_INDEX}:
        return None
    if session.state != 'SESSION_SENT':
        raise ValueError('PlayerLoginCombat before session callback or duplicate login')
    if entity.get('id') != session.entity_id or entity.get('reliable', True) is not True:
        raise ValueError('invalid combat login entity or reliability')
    if service.get('service_id') != {'service_type': b'CombatService',
                                      'service_guid': session.allocation.endpoint.subid}:
        raise ValueError('combat login service does not match allocation')
    if service.get('hash_key', 0) != 0:
        raise ValueError('unexpected combat login hash routing')
    parameters = plain(msgpack.unpackb(entity.get('parameters', b''), raw=False, strict_map_key=False))
    if not isinstance(parameters, dict) or set(parameters) != {'data'}:
        raise ValueError('invalid combat login envelope')
    data = parameters['data']
    if not isinstance(data, dict) or set(data) != {'map_guid', 'is_reconnect', 'is_watch', 'watch_guid', 'd_i', 'hs', 'use_kcp'}:
        raise ValueError('invalid combat login fields')
    if (data['map_guid'] != session.allocation.map_guid or data['is_reconnect'] is not False
            or data['is_watch'] is not False or data['watch_guid'] is not None
            or data['hs'] != session.player.profile['base_comp']['hall_stub']
            or data['use_kcp'] is not False or not isinstance(data['d_i'], dict)
            or data['d_i'].get('udid') != session.udid.decode('ascii')):
        raise ValueError('combat login does not match the current fresh TCP session')
    session.state = 'LOGIN_CAPTURED'
    return dict(gate_index=4, method='PlayerLoginCombat', method_index=LOGIN_INDEX,
        entity_id_hex=entity['id'].hex(), service_type='CombatService',
        service_subid=service['service_id']['service_guid'], hash_key=service.get('hash_key', 0),
        parameters=parameters)
