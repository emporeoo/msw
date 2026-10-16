"""Proven development login with an optional bounded minimal hall session."""
import argparse
from datetime import datetime, timezone
import ipaddress
import json
from pathlib import Path
import selectors
import socket
import time
import zlib
from queue import SimpleQueue

from .framing import Frame, FrameParser
from .protocol import (BINARY_SHA256, METHOD_INDEX, SCHEMA, json_fields,
                       parse_connect_server, serialize_connect_reply, validate_fresh_request)
from .transport import CompressedStream
from .bootstrap import ACCOUNT_CLASS, ACCOUNT_CLASS_INDEX, ACCOUNT_ENTITY_ID, account_create_frame
from .promotion import PromotionOrder, become_player_frame
from .login_experiment import LoginExperiment
from .success_experiment import LoginSuccessExperiment
from .hall import HallExperiment
from .capture import EvidenceWriter

ROOT = Path(__file__).resolve().parents[2]
EXPECTED_PROBE = b'\x01' + bytes(21)


def run(bind, port, out, duration, observation, traffic_origin, account_avatar=False, become_player=False, login_bootstrap=False, login_success=False, hall_bootstrap=False, hall_passive=False, persistent=None, practice=False, match=None, combat_tail=20, combat_factory=None, player_entity_id=None, shared_match=None):
    out.mkdir(parents=True, exist_ok=False)
    start = time.monotonic_ns()
    capture = None
    events = None if combat_factory else (out / 'events.jsonl').open('w', encoding='utf8', buffering=1)
    selector = selectors.DefaultSelector()
    request, response = None, None
    post, udp_packets, chunks = [], [], []
    client = udp = tcp = None
    reason = 'duration_expired'
    stop_at = time.monotonic() + duration
    parser = FrameParser()
    transport = CompressedStream()
    reply_sent_at = None
    entity_response = None
    entity_sent_at = None
    promotion_response = None
    promotion_sent_at = None
    order = PromotionOrder()
    client_ended = False
    inbox = SimpleQueue()

    def emit(kind, **values):
        event = {'event': kind, 'timestamp_utc': datetime.now(timezone.utc).isoformat(),
                 'elapsed_ms': (time.monotonic_ns() - start) / 1e6, **values}
        if capture:
            capture.event(event)
        else:
            events.write(json.dumps(event) + '\n')
            print(json.dumps(event), flush=True)
        return event

    def save(name, value):
        if capture:
            capture.save(name, value)
        else:
            (out / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf8')

    def send(frame):
        wire = transport.encode(frame.encode())
        client.settimeout(2)
        client.sendall(wire)
        client.setblocking(False)
        return wire

    def send_pair(frames):
        wires = [transport.encode(frame.encode()) for frame in frames]
        client.settimeout(2)
        client.sendall(b''.join(wires))
        client.setblocking(False)
        return wires

    experiment = (HallExperiment(out, emit, save, send, send_pair, hall_passive) if hall_bootstrap else
                  LoginSuccessExperiment(out, emit, save, send, send_pair) if login_success else
                  LoginExperiment(out, emit, save, send) if login_bootstrap else None)
    if persistent:
        from .accounts import PersistentHallExperiment
        repository, bridge = persistent
        experiment_class = PersistentHallExperiment
        if practice:
            from .practice import PracticeExperiment
            experiment_class = PracticeExperiment
        if match:
            from .match_experiment import MatchExperiment
            from .allocation import CombatEndpoint
            stage, combat_port = match
            experiment_class = type('ConfiguredMatchExperiment', (MatchExperiment,),
                                    dict(stage=stage, endpoint=CombatEndpoint(1, bind, combat_port)))
        experiment = experiment_class(out, emit, save, send, send_pair, repository, bridge.credential)
        if player_entity_id is not None:
            experiment.player_entity_id = player_entity_id
        experiment.shared_match = shared_match
        if shared_match is not None:
            shared_match.register_hall(experiment,inbox.put)
    combat = None
    if combat_factory:
        combat = combat_factory(experiment, emit, save)
    elif match:
        from .combat_capture import CombatCapture
        combat = CombatCapture(bind, match[1], emit, save)

    if combat_factory:
        capture = EvidenceWriter(out)
    try:
        udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            for sock in (udp, tcp):
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        udp.bind((bind, port))
        tcp.bind((bind, port))
        tcp.listen(1)
        for sock, kind in ((udp, 'udp'), (tcp, 'tcp')):
            sock.setblocking(False)
            selector.register(sock, selectors.EVENT_READ, kind)
        emit('listeners_bound', bind=bind, port=port, traffic_origin=traffic_origin,
             binary_sha256=BINARY_SHA256)
        if combat:
            combat.open(selector)
        done = False
        while not done and time.monotonic() < stop_at:
            while not inbox.empty():
                inbox.get()()
            if combat_factory:
                combat_reason = combat.poll()
                if combat_reason:
                    reason = combat_reason
                    break
            proof_path = out / 'connected.json'
            if become_player and promotion_response is not None and order.state == 'PROMOTION_SENT' and (out / 'promoted.json').exists():
                order.confirm_promoted(json.loads((out / 'promoted.json').read_text()))
                emit('gateway_state', state=order.state)
                if client_ended:
                    done = True
                    break
            if experiment and experiment.poll(order.state):
                reason = 'lobby_boundary_observed'
                break
            if account_avatar and response is not None and entity_response is None and proof_path.exists():
                proof = json.loads(proof_path.read_text())
                expected = {'status': 5, 'con_type': 1, 'compressor': True, 'encrypted': False,
                            'class_index': ACCOUNT_CLASS_INDEX, 'class_name': ACCOUNT_CLASS,
                            'received_seq': 0, 'registry_empty': True}
                if any(proof.get(k) != v for k, v in expected.items()):
                    raise ValueError('runtime proof does not establish the audited fresh CONNECTED state')
                frame = account_create_frame()
                plain = frame.encode()
                wire = transport.encode(plain)
                client.settimeout(2)
                client.sendall(wire)
                client.setblocking(False)
                entity_response = emit('create_entity_sent', entity_id_hex=ACCOUNT_ENTITY_ID.hex(),
                    entity_id_objectid=ACCOUNT_ENTITY_ID.hex(), class_name=ACCOUNT_CLASS,
                    class_index=ACCOUNT_CLASS_INDEX, init_dict={}, msgpack_hex='80',
                    plain_frame_hex=plain.hex(), protobuf_hex=frame.payload.hex(),
                    hex=wire.hex(), length=len(wire), method_index=frame.method_index,
                    transport='same-zlib-stream-sync-flush', traffic_origin=traffic_origin)
                save('live_create_entity.json', entity_response)
                order.creation_sent()
                emit('gateway_state', state=order.state)
                entity_sent_at = time.monotonic()
                stop_at = entity_sent_at + observation
            if become_player and entity_response is not None and promotion_response is None and (out / 'created.json').exists():
                order.confirm_created(json.loads((out / 'created.json').read_text()))
                emit('gateway_state', state=order.state)
                frame = become_player_frame()
                plain = frame.encode()
                wire = transport.encode(plain)
                client.settimeout(2)
                client.sendall(wire)
                client.setblocking(False)
                promotion_response = emit('become_player_sent', entity_id_hex=ACCOUNT_ENTITY_ID.hex(),
                    method_index=frame.method_index, entity_method_index=1487976255,
                    protobuf_hex=frame.payload.hex(), plain_frame_hex=plain.hex(),
                    hex=wire.hex(), length=len(wire), parameters_omitted=True, reliable_default=True,
                    transport='same-zlib-stream-sync-flush', traffic_origin=traffic_origin)
                save('live_become_player.json', promotion_response)
                order.promotion_sent()
                emit('gateway_state', state=order.state)
                promotion_sent_at = time.monotonic()
                stop_at = promotion_sent_at + observation
            for key, _ in selector.select(min(combat.poll_interval() if combat_factory else .25, max(0, stop_at - time.monotonic()))):
                sock, kind = key.fileobj, key.data
                if kind.startswith('combat'):
                    if combat.handle(selector, sock, kind) and not combat_factory:
                        # Phase 7A boundary: first combat frame; observe retries briefly, never reply.
                        stop_at = min(stop_at, time.monotonic() + combat_tail)
                        reason = 'first_combat_packet_captured'
                    continue
                if kind == 'udp':
                    data, peer = sock.recvfrom(65535)
                    udp_packets.append(emit('udp_packet', source=list(peer), hex=data.hex(),
                                            length=len(data), expected_probe=data == EXPECTED_PROBE))
                    continue
                if kind == 'tcp':
                    if client is not None:
                        reason, done = 'unexpected_second_connection', True
                        emit(reason)
                        break
                    client, peer = sock.accept()
                    client.setblocking(False)
                    selector.register(client, selectors.EVENT_READ, 'client')
                    emit('tcp_accept', source=list(peer))
                    continue
                try:
                    data = sock.recv(65536)
                except ConnectionResetError:
                    reason, done = 'client_reset', True
                    emit(reason)
                    break
                if not data:
                    parser.finish()
                    reason, done = 'client_closed', True
                    emit(reason)
                    if become_player and promotion_response is not None and order.state == 'PROMOTION_SENT':
                        selector.unregister(client)
                        client_ended, done = True, False
                    break
                chunk = emit('tcp_bytes', length=len(data), hex=data.hex(), after_reply=response is not None)
                chunks.append(chunk)
                plain = transport.decode(data) if response is not None else data
                if response is not None:
                    emit('decompressed_tcp_bytes', hex=plain.hex(), length=len(plain))
                frames = parser.feed(plain)
                for frame in frames:
                    packet = {'frame_hex': frame.encode().hex(), 'method_index': frame.method_index,
                              'body_length': len(frame.payload) + 2, 'frame_length': len(frame.payload) + 6,
                              'protobuf_hex': frame.payload.hex(), 'protobuf_length': len(frame.payload)}
                    if request is None:
                        decoded = parse_connect_server(frame)
                        validate_fresh_request(decoded)
                        if persistent:
                            bridge.verify(decoded['deviceid'])
                        if len(frames) != 1 or parser.buffer:
                            raise ValueError('unexpected traffic accompanying initial request')
                        request = {**emit('connect_server', **packet, decoded=json_fields(decoded)),
                                   'traffic_origin': traffic_origin, 'binary_sha256': BINARY_SHA256}
                        save('live_request.json', request)
                        reply = Frame(METHOD_INDEX, serialize_connect_reply()).encode()
                        wire_reply = transport.encode(reply)
                        client.settimeout(2)
                        client.sendall(wire_reply)
                        client.setblocking(False)
                        response = {**emit('connect_reply_sent', hex=wire_reply.hex(), length=len(wire_reply),
                                           plain_frame_hex=reply.hex(), plain_frame_length=len(reply),
                                           transport='zlib-stream-sync-flush',
                                           method_index=METHOD_INDEX, protobuf_hex=reply[6:].hex(),
                                           body_length=len(reply) - 4, decoded={'type': 1}),
                                    'traffic_origin': traffic_origin}
                        save('live_response.json', response)
                        order.connected()
                        emit('gateway_state', state=order.state)
                        reply_sent_at = time.monotonic()
                        stop_at = reply_sent_at + observation
                    else:
                        method = next((m for m in SCHEMA['services']['IGateService']
                                       if m['index'] == frame.method_index), None)
                        post.append(emit('post_reply_rpc', **packet,
                                         method_name=method['name'] if method else None))
                        reason, done = 'next_rpc_captured', True
                        if experiment:
                            done = experiment.request(frame)
                            if done:
                                reason = 'post_login_boundary_captured'
                if done:
                    break
        if hall_bootstrap and reply_sent_at is not None and not done and time.monotonic() >= stop_at:
            reason = 'hall_observation_complete'
        if combat and combat.first_frame and not done and not combat_factory:
            reason = 'first_combat_packet_captured'
        if reply_sent_at is not None and reason == 'duration_expired':
            reason = ('post_promotion_observation_complete' if promotion_response else
                      'created_proof_timeout' if become_player and entity_response else
                      'post_create_observation_complete' if entity_response else
                      'connected_proof_timeout' if account_avatar else 'post_reply_observation_complete')
    except (ValueError, OSError, zlib.error) as error:
        reason = 'protocol_or_transport_error'
        emit(reason, error=str(error), incomplete_hex=parser.buffer.hex())
    except KeyboardInterrupt:
        reason = 'interrupted'
    except RuntimeError as error:
        reason = 'persistent_guest_error'
        emit(reason, error=str(error))
    finally:
        try:
            try:
                if shared_match is not None:
                    shared_match.disconnect_hall(experiment)
                if practice and experiment:
                    experiment.close()
            finally:
                if combat:
                    combat.close()
            if combat_factory and combat.stop_reason:
                emit('combat_boundary_retained', transport_stop_reason=reason)
            emit('stopped', reason=reason)
            save('post_reply_capture.json', {'traffic_origin': traffic_origin, 'stop_reason': reason,
                 'frames': post, 'chunks_after_reply': [c for c in chunks if c['after_reply']],
                 'incomplete_hex': parser.buffer.hex(), 'client_close_observed': reason in ('client_closed', 'client_reset'),
                 'closed_by_gateway': reason not in ('client_closed', 'client_reset'),
                 'observation_seconds': time.monotonic() - reply_sent_at if reply_sent_at else None})
            save('udp_capture.json', {'traffic_origin': traffic_origin, 'packets': udp_packets, 'sent_datagrams': 0})
            if account_avatar:
                save('post_create_capture.json', {'traffic_origin': traffic_origin, 'stop_reason': reason,
                     'frames': post, 'creation_sent': entity_response is not None,
                     'client_close_observed': reason in ('client_closed', 'client_reset'),
                     'closed_by_gateway': reason not in ('client_closed', 'client_reset'),
                     'observation_seconds': time.monotonic() - entity_sent_at if entity_sent_at else None})
            if become_player:
                save('post_promotion_capture.json', {'traffic_origin': traffic_origin, 'stop_reason': reason,
                     'frames': post, 'promotion_sent': promotion_response is not None,
                     'promotion_proven': order.state == 'ACCOUNT_PROMOTED', 'gateway_state': order.state,
                     'client_close_observed': reason in ('client_closed', 'client_reset'),
                     'observation_seconds': time.monotonic() - promotion_sent_at if promotion_sent_at else None})
            save('run.json', {'stop_reason': reason, 'application_bytes_sent':
                              (response['length'] if response else 0) + (entity_response['length'] if entity_response else 0) + (promotion_response['length'] if promotion_response else 0) + (experiment.sent_bytes if experiment else 0),
                              'response_count': int(response is not None) + int(entity_response is not None) + int(promotion_response is not None) + (experiment.sent_count if experiment else 0), 'traffic_origin': traffic_origin,
                              'gateway_state': order.state,
                              'login_state': experiment.flow.state if experiment else None,
                              'combat_boundary': combat.stop_reason if combat_factory else None,
                              'tcp_chunks': chunks})
        finally:
            for sock in (client, udp, tcp):
                if sock is not None:
                    sock.close()
            selector.close()
            if capture:
                capture.close()
            else:
                events.close()
    success = response is not None and (not account_avatar or entity_response is not None) and (not become_player or promotion_response is not None)
    if combat_factory and combat.stop_reason in ('player_login_combat_captured', 'battle_bootstrap_sent',
                                               'human_lock_accepted', 'first_loading_request_captured',
                                               'loading_completion_captured', 'map_init_dependency_captured',
                                               'initial_tick_sync_sent', 'startup_actors_sent', 'map_visual_init_sent'):
        return 0 if success else 1
    return 0 if success and (reason in ('combat_handshake_observed', 'player_login_combat_captured', 'first_combat_packet_captured', 'hall_observation_complete', 'next_rpc_captured', 'post_login_boundary_captured', 'lobby_boundary_observed', 'post_reply_observation_complete', 'post_create_observation_complete', 'post_promotion_observation_complete') or become_player and reason == 'client_closed' and order.state == 'ACCOUNT_PROMOTED') else 1


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--bind', required=True)
    cli.add_argument('--port', type=int, default=22104)
    cli.add_argument('--out', type=Path, required=True)
    cli.add_argument('--duration', type=float, default=600)
    cli.add_argument('--observation', type=float, default=15)
    cli.add_argument('--traffic-origin', choices=('live-client', 'synthetic-test'), default='live-client')
    cli.add_argument('--account-avatar', action='store_true', help='send one creation after out/connected.json runtime proof')
    cli.add_argument('--become-player', action='store_true', help='create then promote once after created.json proof; answer no next RPC')
    cli.add_argument('--login-bootstrap', action='store_true', help='experimental PlayerAvatar login bootstrap; stop at first post-login boundary')
    cli.add_argument('--login-success', action='store_true', help='send proven player creation/promotion in one TCP write, then capture without replies')
    cli.add_argument('--hall-bootstrap', action='store_true', help='bounded hall session with proven empty activities and HallPong')
    cli.add_argument('--hall-passive', action='store_true', help='capture hall traffic without hall responses')
    cli.add_argument('--project-guest-device', help='persistent hall through trusted local ADB association')
    cli.add_argument('--practice', action='store_true', help='original local Hero Training catalogue and ephemeral bookkeeping')
    cli.add_argument('--match-stage', choices=('passive', 'team', 'request', 'confirm', 'handoff'),
                     help='Phase 7A vs-computer hall match flow; responses enabled up to this stage')
    cli.add_argument('--combat-port', type=int, default=22105, help='passive combat endpoint capture port')
    args = cli.parse_args()
    persistent = None
    if args.match_stage:
        args.practice = True
        if args.combat_port == args.port or not 1 <= args.combat_port <= 65535:
            cli.error('--combat-port must be a separate valid port')
    if args.practice and not args.project_guest_device:
        cli.error('--practice requires the persisted project guest')
    if args.project_guest_device:
        if args.hall_passive or args.login_bootstrap or args.login_success:
            cli.error('persistent guest requires responsive hall mode')
        from server.persistence.db import PersistenceError, database_url, migrate
        from server.persistence.guests import GuestRepository
        from .guest_bridge import GuestBridge
        try:
            dsn = database_url()
            migrate(dsn)
            persistent = (GuestRepository(dsn), GuestBridge(args.project_guest_device))
        except PersistenceError as error:
            cli.error(str(error))
        args.hall_bootstrap = True
    addr = ipaddress.IPv4Address(args.bind)
    private = any(addr in ipaddress.IPv4Network(n) for n in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16'))
    if not (private or addr.is_loopback):
        cli.error('bind must be an explicit private LAN or loopback address')
    if args.hall_passive and not args.hall_bootstrap:
        cli.error('--hall-passive requires --hall-bootstrap')
    observation_limit = 900 if args.practice else 300 if args.hall_bootstrap else 60
    if not 1 <= args.port <= 65535 or not 0 < args.duration <= 3600 or not 0 < args.observation <= observation_limit:
        cli.error('invalid port or bounded observation duration')
    out = args.out.resolve()
    capture_root = ROOT / ('analysis/phase5d-become-player' if args.become_player else 'analysis/phase5c-account-avatar' if args.account_avatar else 'analysis/phase5b-connect-reply')
    login_root = ROOT / 'analysis/login-completion'
    success_root = ROOT / 'analysis/phase5-login-success'
    hall_root = ROOT / 'analysis/phase6a-hall-bootstrap'
    persistent_root = ROOT / 'analysis/phase6b-persistence'
    practice_root = ROOT / 'analysis/phase6c-practice/private'
    match_root = ROOT / 'analysis/phase7a-match-handoff/private'
    if not ((out.is_relative_to(capture_root) and out != capture_root) or
            (out.is_relative_to(login_root) and out != login_root) or
            (out.is_relative_to(success_root) and out != success_root) or
            (out.is_relative_to(hall_root) and out != hall_root) or
            (out.is_relative_to(persistent_root / 'private') and out != persistent_root / 'private') or
            (out.is_relative_to(practice_root) and out != practice_root and not args.match_stage) or
            (out.is_relative_to(match_root) and out != match_root and args.match_stage)):
        cli.error('out must be a new directory under ' + str(capture_root))
    return run(str(addr), args.port, out, args.duration, args.observation, args.traffic_origin,
               args.account_avatar or args.become_player or args.login_bootstrap or args.login_success or args.hall_bootstrap,
               args.become_player or args.login_bootstrap or args.login_success or args.hall_bootstrap, args.login_bootstrap,
               args.login_success, args.hall_bootstrap, args.hall_passive, persistent, args.practice,
               match=(args.match_stage, args.combat_port) if args.match_stage else None)


if __name__ == '__main__':
    raise SystemExit(main())
