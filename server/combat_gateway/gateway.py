"""Dedicated combat listener with explicit selection and loading stop boundaries."""
import selectors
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


class CombatGateway:
    def __init__(self, bind, port, hall, emit, save, stage='connect'):
        self.bind, self.port, self.hall = bind, port, hall
        self.emit, self.save, self.stage = emit, save, stage
        self.sessions = Sessions(hall)
        self.tcp = self.client = None
        self.transport = None
        self.first_frame = None
        self.stop_at = None
        self.stop_reason = None
        self.records = []
        self.selector = None

    def event(self, name, **values):
        event = self.emit(name, **values)
        self.records.append(event)
        self.save('combat_capture.json', dict(stage=self.stage, records=self.records))
        return event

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
                    session = self.sessions.connect(connect_request(frame))
                    self.first_frame = self.event('combat_connect_validated', **session.snapshot())
                    self.save('combat_session.json', session.snapshot())
                    self.send('connect_reply', Frame(2, serialize_connect_reply()))
                    self.stop_at = time.monotonic() + 20
                    if self.stage in ('session', 'observe', 'bootstrap', 'select', 'period', 'accept', 'lock', 'loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame'):
                        self.send('ConnectCombatSuccCb', session_callback(session, time.time_ns() // 1000000))
                        session.state = 'SESSION_SENT'
                else:
                    if frame.method_index == 2:
                        raise ValueError('duplicate connect_server on established combat stream')
                    if self.sessions.current.loading is not None:
                        loading = self.sessions.current.loading
                        if self.stage in ('progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame'):
                            request, response = loading.receive(frame, self.sessions.current, self.hall,
                                                                complete=self.stage != 'progress')
                            if response is not None:
                                self.send('NotifyLoadingPercent', response)
                            if request is not None:
                                self.event('loading_request', **request)
                                if request['opcode'] == 487:
                                    self.save('loading_complete_request.json', request)
                                    ready = loading.all_loaded(self.sessions.current, self.hall)
                                    self.save('map_init_boundary.json', dict(all_required_loaded=ready,
                                        next_action='CoreGameUpdate -> PLAYING/ticks reset -> StartServerGame',
                                        first_notification='NotifyTickTimeSync', opcode=235,
                                        map_init_sent=False, reason='actors/heroes/buildings/grass precede409'))
                                    self.stop_reason = ('startup_pending' if ready and self.stage in ('tick', 'actors', 'mapinit', 'pregame')
                                                        else 'map_init_dependency_captured' if ready
                                                        else 'loading_completion_captured')
                                    self.event(self.stop_reason, all_required_loaded=ready,
                                               **loading.snapshot())
                                    self.stop_at = time.monotonic() + 8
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
                        if self.stage in ('period', 'accept', 'lock', 'loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame'):
                            request, response = selection.receive(frame, self.sessions.current, self.hall,
                                time.monotonic_ns() // 1000000, self.stage in ('accept', 'lock', 'loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame'),
                                confirm=self.stage in ('lock', 'loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame'))
                            if response is not None:
                                self.send('NotifyConfirmSelectHero' if request['opcode'] == 1453 else 'NotifySelectHero', response)
                            if request is not None:
                                confirm = request['opcode'] == 1453
                                self.save('confirm_request.json' if confirm else 'first_selection_request.json', request)
                                self.save('hero_selection.json', selection.snapshot())
                                self.event('confirmation_request_captured' if confirm else 'human_selection_received',
                                           **selection.snapshot())
                                if confirm and self.stage not in ('loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame') or self.stage == 'period':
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
                        if self.stage in ('bootstrap', 'select', 'period', 'accept', 'lock', 'loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame'):
                            battle = BattleBootstrap.create(self.sessions.current, self.hall)
                            if self.stage in ('select', 'period', 'accept', 'lock', 'loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame'):
                                fill_roster(battle)
                            self.send('NotifyInitCombatGame', battle.frame())
                            battle.sent(self.sessions.current)
                            self.save('battle_bootstrap.json', battle.snapshot())
                            self.save('combat_session.json', self.sessions.current.snapshot())
                            self.event('battle_bootstrap_sent', **battle.snapshot())
                            if self.stage in ('select', 'period', 'accept', 'lock', 'loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame'):
                                selection = HeroSelection.create(self.sessions.current, self.hall)
                                self.send('NotifyStartHeroSelect', selection.frame())
                                selection.sent(self.sessions.current)
                                self.save('hero_selection.json', selection.snapshot())
                                self.event('hero_selection_sent', **selection.snapshot())
                                self.stop_reason = 'hero_selection_sent'
                                self.stop_at = time.monotonic() + 300
                                if self.stage in ('period', 'accept', 'lock', 'loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame'):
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
        session = self.sessions.current
        if session is not None and self.stop_reason == 'startup_pending':
            startup = Startup.create(session, self.hall)
            self.send('NotifyTickTimeSync', startup.start(session, self.hall))
            self.save('startup.json', startup.snapshot())
            self.event('initial_tick_sync_sent', **startup.snapshot())
            self.stop_reason = 'initial_tick_sync_sent'
            if self.stage in ('actors', 'mapinit', 'pregame'):
                for actor in create_actors(session, self.hall):
                    self.send('NotifyCreateActor', actor.frame())
                self.save('startup.json', startup.snapshot())
                self.event('startup_actors_sent', **startup.snapshot())
                self.stop_reason = 'startup_actors_sent'
            if self.stage in ('mapinit', 'pregame'):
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
            if self.stage == 'pregame':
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
            self.stop_at = time.monotonic() + (30 if self.stage == 'pregame' else 8)
        if session is not None and self.stop_reason == 'selection_waiting':
            selection = session.selection
            self.send('NotifyUpdatePeriod', selection.start_select(session, self.hall,
                      time.monotonic_ns() // 1000000))
            self.save('hero_selection.json', selection.snapshot())
            self.event('selection_period_activated', **selection.snapshot())
            self.stop_reason = 'selection_period_active'
            self.stop_at = selection.deadline_ms / 1000
            if self.stage in ('loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame'):
                selection.schedule_ai(time.monotonic_ns() // 1000000)
        if session is not None and self.stage in ('loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame') and self.stop_reason == 'selection_period_active':
            selection = session.selection
            now_ms = time.monotonic_ns() // 1000000
            if selection.info[b'select_period'] == 3:
                for name, frame in selection.update_ai(session, self.hall, now_ms):
                    self.send(name, frame)
                    self.event('ai_selection_updated', **selection.snapshot())
                if selection.all_confirmed():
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
                         and self.stage in ('loading', 'progress', 'complete', 'tick', 'actors', 'mapinit', 'pregame'))
        # FINAL_PREPARE expiry is the loading transition above; a clock read between the two
        # checks must not turn the same deadline into an experiment stop.
        if self.stop_reason == 'selection_period_active' and not final_prepare and time.monotonic() >= self.stop_at:
            # Expiry is an experiment stop, never an implicit confirmation/loading transition.
            self.stop_reason = 'selection_period_expired'
        if self.stop_reason in ('player_login_combat_captured', 'battle_bootstrap_sent',
                                'hero_selection_sent', 'first_selection_request_captured',
                                'confirmation_request_captured', 'human_lock_accepted',
                                'first_loading_request_captured', 'loading_active', 'loading_completion_captured',
                                'map_init_dependency_captured', 'initial_tick_sync_sent', 'startup_actors_sent', 'map_visual_init_sent', 'pregame_boundary', 'selection_period_expired'):
            if self.client and time.monotonic() >= self.stop_at:
                self.disconnect('boundary_close')
                self.stop_at = time.monotonic() + 12
            elif not self.client and time.monotonic() >= self.stop_at:
                return self.stop_reason
        elif self.first_frame and time.monotonic() >= self.stop_at:
            return 'combat_handshake_observed'
        return None

    def disconnect(self, reason):
        if self.client:
            self.selector.unregister(self.client)
            self.client.close()
            self.client = None
            self.event('combat_disconnected', reason=reason,
                       state=self.sessions.current.state if self.sessions.current else None)
        self.sessions.close()

    def close(self):
        self.disconnect('gateway_cleanup')
        if self.tcp:
            self.tcp.close()
            self.tcp = None
