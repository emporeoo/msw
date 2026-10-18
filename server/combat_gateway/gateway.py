"""Dedicated combat listener with explicit selection and loading stop boundaries."""
import selectors
from collections import deque
import socket
import time
import zlib

from server.dev_gateway.framing import Frame
from server.dev_gateway.protocol import serialize_connect_reply
from .rpc import player_login, session_callback
from .session import Sessions, connect_request
from .transport import CombatTransport
from .battle_bootstrap import BattleBootstrap
from .hero_select import HeroSelection
from .roster import fill_roster
from .loading import Loading
from .startup import Startup
from .actors import create_actors
from .static_world import StaticWorld
from .map_init import map_init_frame
from .pregame import Pregame, start_game_go_frame
from .gameplay_start import GameplayStart


class CombatGateway:
    def __init__(self, bind, port, hall, emit, save, stage='connect', mapper_assets=None):
        self.bind, self.port, self.hall = bind, port, hall
        self.emit, self.save, self.stage = emit, save, stage
        self.sessions = Sessions(hall)
        self.tcp = self.client = None
        self.transport = None
        self.first_frame = None
        self.stop_at = None
        self.stop_reason = None
        self.records = deque(maxlen=256)
        self.event_count = 0
        self.selector = None
        self.capture_at = None
        self.gameplay_snapshot_at = None
        self.mapper_assets = mapper_assets
        self.ending = None
        self.ending_clock = None
        self.shared_match = getattr(hall,'shared_match',None)
        if self.shared_match is not None:
            self.shared_match.register_gateway(self)

    def event(self, name, **values):
        event = self.emit(name, **values)
        self.records.append(event)
        self.event_count += 1
        now = time.monotonic()
        if (name in ('combat_disconnected', 'combat_protocol_or_transport_error')
                or self.capture_at is None or now - self.capture_at >= 10):
            self.save_capture()
            self.capture_at = now
        return event

    def save_capture(self):
        self.save('combat_capture.json', dict(stage=self.stage, records=list(self.records),
                  event_count=self.event_count, retained_records=len(self.records),
                  complete_event_log='events.jsonl'))

    def open(self, selector):
        self.selector = selector
        self.tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.tcp.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        self.tcp.bind((self.bind, self.port))
        self.tcp.listen(1)
        self.tcp.setblocking(False)
        selector.register(self.tcp, selectors.EVENT_READ, 'combat_tcp')
        self.event('combat_listener_bound', bind=self.bind, port=self.tcp.getsockname()[1], stage=self.stage)

    def send(self, name, frame):
        self.send_local(name,frame)
        if self.shared_match is not None:
            self.shared_match.sent(self,name,frame)

    def send_local(self, name, frame):
        wire = self.transport.encode(frame)
        self.client.settimeout(2)
        try:
            self.client.sendall(wire)
        finally:
            self.client.setblocking(False)
        self.event('combat_response', method=name, gate_index=frame.method_index,
                   plain_frame_hex=frame.encode().hex(), wire_hex=wire.hex(), wire_length=len(wire))

    def handle(self, selector, sock, kind):
        if kind == 'combat_tcp':
            client, peer = self.tcp.accept()
            if self.client is not None or self.stop_reason:
                client.close()
                self.event('combat_duplicate_connection_rejected')
                return False
            self.client = client
            self.transport = CombatTransport()
            client.setblocking(False)
            selector.register(client, selectors.EVENT_READ, 'combat_client')
            self.event('combat_tcp_accept', source=list(peer))
            return False
        try:
            data = sock.recv(65536)
            if not data:
                self.transport.finish()
                self.disconnect('client_closed')
                return False
            self.event('combat_tcp_bytes', hex=data.hex(), length=len(data))
            for frame in self.transport.feed(data):
                self.event('combat_frame', method_index=frame.method_index, frame_hex=frame.encode().hex())
                if self.stop_reason == 'gameplay_active':
                    session = self.sessions.current
                    self.update_gameplay()
                    if self.sessions.current is not session:
                        break
                    request = (None if session.gameplay.match_end is not None and session.gameplay.match_end.is_gameover
                               else session.startup.pregame.receive(frame, session, self.hall))
                    response = None
                    if request is None:
                        request, response = session.gameplay.receive(frame, session, self.hall)
                    if response is not None:
                        self.send('NotifyPong', response)
                    self.event('gameplay_request' if request else 'gameplay_unhandled_capture',
                               method_index=frame.method_index, request=request)
                    continue
                if self.stop_reason == 'gameplay_entry':
                    self.event('gameplay_entry_packet_captured', method_index=frame.method_index,
                               frame_hex=frame.encode().hex())
                    continue
                if self.stop_reason == 'pregame_boundary':
                    session = self.sessions.current
                    request = session.startup.pregame.receive(frame, session, self.hall)
                    if request is None:
                        self.event('combat_boundary_packet_ignored', method_index=frame.method_index)
                    else:
                        self.event('pregame_request_applied', **request)
                        self.save('startup.json', session.startup.snapshot())
                    continue
                if self.stop_reason in ('player_login_combat_captured', 'battle_bootstrap_sent',
                                        'first_selection_request_captured', 'confirmation_request_captured',
                                        'human_lock_accepted', 'first_loading_request_captured',
                                        'loading_completion_captured', 'map_init_dependency_captured',
                                        'startup_pending', 'initial_tick_sync_sent', 'startup_actors_sent', 'map_visual_init_sent'):
                    self.event('combat_boundary_packet_ignored', method_index=frame.method_index)
                    continue
                if self.sessions.current is None:
                    entity_id = getattr(self.hall,'player_entity_id',None)
                    session = self.sessions.connect(connect_request(frame,entity_id) if entity_id else connect_request(frame))
                    self.first_frame = self.event('combat_connect_validated', **session.snapshot())
                    self.save('combat_session.json', session.snapshot())
                    self.send('connect_reply', Frame(2, serialize_connect_reply()))
                    self.stop_at = time.monotonic() + 20
                    if self.stage in ('session', 'observe', 'bootstrap', 'select', 'period', 'accept', 'lock', 'loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame', 'entry', 'sync', 'move'):
                        self.send('ConnectCombatSuccCb', session_callback(session, time.time_ns() // 1000000))
                        session.state = 'SESSION_SENT'
                else:
                    if frame.method_index == 2:
                        raise ValueError('duplicate connect_server on established combat stream')
                    if self.sessions.current.loading is not None:
                        loading = self.sessions.current.loading
                        if self.stage in ('progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame', 'entry', 'sync', 'move'):
                            request, response = loading.receive(frame, self.sessions.current, self.hall,
                                                                complete=self.stage != 'progress')
                            if response is not None:
                                self.send('NotifyLoadingPercent', response)
                            if request is not None:
                                self.event('loading_request', **request)
                                if request['opcode'] == 487:
                                    if self.shared_match is not None:
                                        self.shared_match.loaded(self)
                                    self.save('loading_complete_request.json', request)
                                    ready = loading.all_loaded(self.sessions.current, self.hall)
                                    self.save('map_init_boundary.json', dict(all_required_loaded=ready,
                                        next_action='CoreGameUpdate -> PLAYING/ticks reset -> StartServerGame',
                                        first_notification='NotifyTickTimeSync', opcode=235,
                                        map_init_sent=False, reason='actors/heroes/buildings/grass precede409'))
                                    self.stop_reason = ('startup_pending' if ready and self.stage in ('tick', 'actors', 'mapinit', 'pregame', 'entry', 'sync', 'move')
                                                        else 'map_init_dependency_captured' if ready
                                                        else 'loading_completion_captured')
                                    if self.shared_match is not None and not ready:
                                        self.stop_reason = 'loading_active'
                                    self.event(self.stop_reason, all_required_loaded=ready,
                                               **loading.snapshot())
                                    self.stop_at = time.monotonic() + 8
                                    if self.shared_match is not None and not ready:
                                        self.stop_at = time.monotonic()+120
                                self.save('loading.json', loading.snapshot())
                            else:
                                self.event('combat_unanswered_rpc', method_index=frame.method_index)
                            continue
                        request = loading.capture(frame, self.sessions.current, self.hall)
                        if request is not None:
                            self.save('first_loading_request.json', request)
                            self.save('loading.json', loading.snapshot())
                            self.event('first_loading_request_captured', **request)
                            self.stop_reason = 'first_loading_request_captured'
                            self.stop_at = time.monotonic() + 3
                        else:
                            self.event('combat_unanswered_rpc', method_index=frame.method_index)
                        continue
                    if self.sessions.current.selection is not None:
                        selection = self.sessions.current.selection
                        if self.stage in ('period', 'accept', 'lock', 'loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame', 'entry', 'sync', 'move'):
                            request, response = selection.receive(frame, self.sessions.current, self.hall,
                                time.monotonic_ns() // 1000000, self.stage in ('accept', 'lock', 'loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame', 'entry', 'sync', 'move'),
                                confirm=self.stage in ('lock', 'loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame', 'entry', 'sync', 'move'))
                            if response is not None:
                                self.send('NotifyConfirmSelectHero' if request['opcode'] == 1453 else 'NotifySelectHero', response)
                            if request is not None:
                                confirm = request['opcode'] == 1453
                                self.save('confirm_request.json' if confirm else 'first_selection_request.json', request)
                                self.save('hero_selection.json', selection.snapshot())
                                self.event('confirmation_request_captured' if confirm else 'human_selection_received',
                                           **selection.snapshot())
                                if confirm and self.stage not in ('loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame', 'entry', 'sync', 'move') or self.stage == 'period':
                                    self.stop_reason = ('human_lock_accepted' if confirm and self.stage == 'lock'
                                                        else 'confirmation_request_captured' if confirm
                                                        else 'first_selection_request_captured')
                                    self.stop_at = time.monotonic() + 10
                            else:
                                self.event('combat_unanswered_rpc', method_index=frame.method_index)
                            continue
                        request = selection.capture(frame, self.sessions.current)
                        if request is not None:
                            self.save('first_selection_request.json', request)
                            self.save('hero_selection.json', selection.snapshot())
                            self.event('first_selection_request_captured', opcode=request['opcode'])
                            self.stop_reason = 'first_selection_request_captured'
                            self.stop_at = time.monotonic() + 10
                        else:
                            self.event('combat_unanswered_rpc', method_index=frame.method_index)
                        continue
                    login = player_login(frame, self.sessions.current)
                    if login is not None:
                        self.save('player_login_combat_private.json', login)
                        self.save('combat_session.json', self.sessions.current.snapshot())
                        self.event('player_login_combat_captured', method_index=login['method_index'])
                        if self.stage in ('bootstrap', 'select', 'period', 'accept', 'lock', 'loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame', 'entry', 'sync', 'move'):
                            battle = BattleBootstrap.create(self.sessions.current, self.hall)
                            if self.stage in ('select', 'period', 'accept', 'lock', 'loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame', 'entry', 'sync', 'move'):
                                if self.shared_match is not None:
                                    self.shared_match.fill_roster(battle)
                                else:
                                    fill_roster(battle)
                            self.send('NotifyInitCombatGame', battle.frame())
                            battle.sent(self.sessions.current)
                            self.save('battle_bootstrap.json', battle.snapshot())
                            self.save('combat_session.json', self.sessions.current.snapshot())
                            self.event('battle_bootstrap_sent', **battle.snapshot())
                            if self.stage in ('select', 'period', 'accept', 'lock', 'loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame', 'entry', 'sync', 'move'):
                                selection = HeroSelection.create(self.sessions.current, self.hall)
                                self.send('NotifyStartHeroSelect', selection.frame())
                                selection.sent(self.sessions.current)
                                self.save('hero_selection.json', selection.snapshot())
                                self.event('hero_selection_sent', **selection.snapshot())
                                self.stop_reason = 'hero_selection_sent'
                                self.stop_at = time.monotonic() + 300
                                if self.stage in ('period', 'accept', 'lock', 'loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame', 'entry', 'sync', 'move'):
                                    self.send('NotifyUpdatePeriod', selection.enter_waiting(self.sessions.current, self.hall))
                                    self.stop_reason = 'selection_waiting'
                                continue
                            self.stop_reason = 'battle_bootstrap_sent'
                            self.stop_at = time.monotonic() + 20
                            continue
                        # Freeze application dispatch at the boundary; retain the socket briefly for observation.
                        self.stop_reason = 'player_login_combat_captured'
                        self.stop_at = time.monotonic() + (75 if self.stage == 'observe' else 3)
                        continue
                    self.event('combat_unanswered_rpc', method_index=frame.method_index)
        except (ValueError, OSError, zlib.error, UnicodeError) as error:
            self.event('combat_protocol_or_transport_error', error=str(error))
            self.disconnect('protocol_or_transport_error')
        return False

    def poll(self):
        if self.ending is not None and self.sessions.current is None:
            self.ending.advance(time.monotonic_ns() // 1000000 - self.ending_clock)
            self.finish_match_end()
        if self.shared_match is not None:
            try:
                self.shared_match.flush(self)
            except (ValueError,OSError) as error:
                self.event('combat_protocol_or_transport_error',error=str(error))
                self.disconnect('protocol_or_transport_error')
                return None
        session = self.sessions.current
        if session is not None and self.stop_reason == 'gameplay_active':
            # Timer-driven sends must fail like handle(): close combat only, never the hall loop.
            try:
                self.update_gameplay()
            except (ValueError, OSError) as error:
                self.event('combat_protocol_or_transport_error', error=str(error))
                self.disconnect('protocol_or_transport_error')
                return None
        if session is not None and self.stop_reason == 'startup_pending':
            startup = Startup.create(session, self.hall)
            self.send('NotifyTickTimeSync', startup.start(session, self.hall))
            self.save('startup.json', startup.snapshot())
            self.event('initial_tick_sync_sent', **startup.snapshot())
            self.stop_reason = 'initial_tick_sync_sent'
            if self.stage in ('actors', 'mapinit', 'pregame', 'entry', 'sync', 'move'):
                for actor in create_actors(session, self.hall):
                    self.send('NotifyCreateActor', actor.frame())
                self.save('startup.json', startup.snapshot())
                self.event('startup_actors_sent', **startup.snapshot())
                self.stop_reason = 'startup_actors_sent'
            if self.stage in ('mapinit', 'pregame', 'entry', 'sync', 'move'):
                world = StaticWorld.create(session, self.hall)
                for name, frame in world.create_heroes(session, self.hall):
                    self.send(name, frame)
                for name, frame in world.create_buildings(session, self.hall):
                    self.send(name, frame)
                for name, frame in world.init_grasses(session, self.hall):
                    self.send(name, frame)
                self.save('static_world.json', world.snapshot())
                self.send('NotifyInitMapVisual', map_init_frame(session, self.hall))
                self.save('startup.json', startup.snapshot())
                self.event('map_visual_init_sent', **startup.snapshot())
                self.stop_reason = 'map_visual_init_sent'
            if self.stage in ('pregame', 'entry', 'sync', 'move'):
                # Same synchronous StartServerGame call: post-409 components/subsystems, then withhold228.
                pregame = Pregame.create(session, self.hall)
                for name, frame in pregame.continue_startup(session, self.hall):
                    self.send(name, frame)
                boundary = dict(missing_prerequisites=pregame.start_prerequisites(session, self.hall),
                                next_source_action='NotifyAll(NotifyStartGameGo) opcode228',
                                start_game_go_plain_frame_hex=start_game_go_frame().encode().hex(),
                                start_game_go_sent=False)
                self.save('startup.json', startup.snapshot())
                self.save('pregame_boundary.json', boundary)
                self.event('pregame_boundary_reached', **boundary)
                self.stop_reason = 'pregame_boundary'
                if self.stage in ('entry', 'sync', 'move'):
                    session.gameplay = GameplayStart()
                    self.send('NotifyStartGameGo', session.gameplay.release(session, self.hall))
                    self.event('gameplay_entry_sent', recurring_frames=False, recurring_sync=False)
                    self.stop_reason = 'gameplay_entry'
                    if self.stage in ('sync', 'move'):
                        self.send('NotifyStartCombatVX', session.gameplay.post_start(session, self.hall))
                        self.event('game_loaded_bookkeeping', **session.gameplay.loaded(session, self.hall))
                        session.gameplay.start_loop(session, self.hall, time.monotonic_ns() // 1000000,
                            movement=self.stage == 'move', mapper_assets=self.mapper_assets)
                        self.stop_reason = 'gameplay_active'
            self.stop_at = time.monotonic() + (180 if self.stage in ('entry', 'sync', 'move') else 30 if self.stage == 'pregame' else 8)
        if session is not None and self.stop_reason == 'selection_waiting':
            selection = session.selection
            select_ms = time.monotonic_ns() // 1000000
            if self.shared_match is not None:
                select_ms = self.shared_match.selection_time(select_ms)
                if select_ms is None:
                    return None
            self.send('NotifyUpdatePeriod', selection.start_select(session, self.hall,
                      select_ms))
            self.save('hero_selection.json', selection.snapshot())
            self.event('selection_period_activated', **selection.snapshot())
            self.stop_reason = 'selection_period_active'
            self.stop_at = selection.deadline_ms / 1000
            if self.stage in ('loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame', 'entry', 'sync', 'move'):
                selection.schedule_ai(time.monotonic_ns() // 1000000)
        if session is not None and self.stage in ('loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame', 'entry', 'sync', 'move') and self.stop_reason == 'selection_period_active':
            selection = session.selection
            now_ms = time.monotonic_ns() // 1000000
            if selection.info[b'select_period'] == 3:
                updates = (selection.update_ai(session,self.hall,now_ms)
                           if self.shared_match is None or self.shared_match.is_leader(self) else [])
                for name, frame in updates:
                    self.send(name, frame)
                    self.event('ai_selection_updated', **selection.snapshot())
                if selection.all_confirmed():
                    if self.shared_match is not None:
                        now_ms = self.shared_match.final_prepare_time(now_ms)
                    self.send('NotifyUpdatePeriod', selection.finish_selection(session, self.hall, now_ms))
                    self.event('selection_completed', **selection.snapshot())
                    self.stop_at = selection.deadline_ms / 1000
            elif selection.state == 'FINAL_PREPARE' and selection.expired(now_ms):
                end = selection.enter_end(session, self.hall, now_ms)
                loading, frame = Loading.start(session, self.hall, now_ms)
                self.send('NotifyStartLoading', frame)
                self.send('NotifyUpdatePeriod', end)
                self.save('loading.json', loading.snapshot())
                self.event('loading_started', **selection.snapshot())
                self.stop_reason = 'loading_active'
                self.stop_at = time.monotonic() + (30 if self.stage == 'loading' else 120)
            self.save('hero_selection.json', selection.snapshot())
        final_prepare = (session is not None and session.selection is not None
                         and session.selection.state == 'FINAL_PREPARE'
                         and self.stage in ('loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame', 'entry', 'sync', 'move'))
        # FINAL_PREPARE expiry is the loading transition above; a clock read between the two
        # checks must not turn the same deadline into an experiment stop.
        if self.stop_reason == 'selection_period_active' and not final_prepare and time.monotonic() >= self.stop_at:
            # Expiry is an experiment stop, never an implicit confirmation/loading transition.
            self.stop_reason = 'selection_period_expired'
        if self.stop_reason in ('player_login_combat_captured', 'battle_bootstrap_sent',
                                'hero_selection_sent', 'first_selection_request_captured',
                                'confirmation_request_captured', 'human_lock_accepted',
                                'first_loading_request_captured', 'loading_active', 'loading_completion_captured',
                                'map_init_dependency_captured', 'initial_tick_sync_sent', 'startup_actors_sent', 'map_visual_init_sent', 'pregame_boundary', 'gameplay_entry', 'gameplay_active', 'selection_period_expired'):
            if self.client and time.monotonic() >= self.stop_at:
                self.disconnect('boundary_close')
                self.stop_at = time.monotonic() + 12
            elif not self.client and time.monotonic() >= self.stop_at:
                return self.stop_reason
        elif self.first_frame and time.monotonic() >= self.stop_at:
            return 'combat_handshake_observed'
        return None

    def poll_interval(self):
        return .01 if self.stop_reason == 'gameplay_active' else .25

    def update_gameplay(self):
        session = self.sessions.current
        frames = session.gameplay.update(session, self.hall, time.monotonic_ns() // 1000000)
        for name, frame in frames:
            self.send(name, frame)
        end = session.gameplay.match_end
        if end is not None and end.is_gameover:
            self.ending, self.ending_clock = end, session.gameplay.loop.start_ms
            self.report_match_end()
            if end.shutdown:
                self.finish_match_end()
                return
        now = time.monotonic()
        if frames and (self.gameplay_snapshot_at is None or now - self.gameplay_snapshot_at >= 1):
            snapshot = session.gameplay.snapshot(session)
            self.save('gameplay.json', snapshot)
            self.event('gameplay_frame_progress', **snapshot)
            self.gameplay_snapshot_at = now

    def match_end_peers(self):
        if self.shared_match is None:
            return [self]
        with self.shared_match.lock:
            return list(self.shared_match.gateways.values()) + list(self.shared_match.retired_gateways.values())

    def report_match_end(self):
        end = self.ending
        with end.lock:
            if end.hall_reported:
                return
            end.hall_reported = True
            result = end.result
        for peer in self.match_end_peers():
            if self.shared_match is None:
                peer.ending, peer.ending_clock = end, self.ending_clock
                peer.hall.match_results.game_over(end.map_guid, result)
                continue

            def deliver(peer=peer):
                # S5: the peer's own owner thread writes its ending state.
                peer.ending, peer.ending_clock = end, self.ending_clock
                peer.hall.match_results.game_over(end.map_guid, result)
            # A departed peer's hall loop is gone; it has no results to bill.
            self.shared_match.post(peer.hall.player_entity_id, deliver)
        self.event('match_game_over', **end.snapshot())

    def finish_match_end(self):
        end = self.ending
        with end.lock:
            if not end.shutdown or end.shutdown_claimed:
                return
            end.shutdown_claimed = True
        final = end.snapshot()
        for peer in self.match_end_peers():
            callback = lambda peer=peer: peer.shutdown_ended_match(end, final)
            if self.shared_match is None:
                callback()
            else:
                # Departed peers are excluded from the teardown barrier instead.
                self.shared_match.post(peer.hall.player_entity_id, callback)

    def shutdown_ended_match(self, end, final):
        session = self.sessions.current
        if session is not None and session.gameplay is not None and session.gameplay.match_end is end:
            gameplay = session.gameplay
            faction = session.startup.actors[gameplay.movement.actor_guid].faction
            gameplay.match_end_cursor, frames = end.frames_since(gameplay.match_end_cursor, faction)
            for name, frame in frames:
                self.send_local(name, frame)
        self.event('match_shutdown', **final)
        self.disconnect('match_shutdown')
        self.ending = self.ending_clock = None
        self.stop_reason = self.stop_at = self.first_frame = None
        self.gameplay_snapshot_at = None
        if self.shared_match is None:
            self.hall.match_results.combat_shutdown(final['map_guid'])
            end.close()
        else:
            self.shared_match.peer_shutdown(self, final['map_guid'])

    def disconnect(self, reason):
        session = self.sessions.current
        try:
            had_client = self.client is not None
            if self.client:
                self.selector.unregister(self.client)
                self.client.close()
                self.client = None
            if session is not None and session.gameplay is not None:
                self.save('gameplay.json', session.gameplay.snapshot(session))
            if had_client:
                self.event('combat_disconnected', reason=reason, state=session.state if session else None)
        finally:
            if (self.shared_match is not None and self.ending is None):
                self.shared_match.disconnect_gateway(self,session)
            self.sessions.close()

    def close(self):
        try:
            self.disconnect('gateway_cleanup')
            self.save_capture()
        finally:
            if self.tcp:
                self.tcp.close()
                self.tcp = None
