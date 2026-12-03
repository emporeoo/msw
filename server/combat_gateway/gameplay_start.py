"""One-shot gameplay entry after the proven pre-228 startup boundary.

Phase 7G-2A: this object owns no simulation clock. It registers its human unit
as a *lane* on the match's single :class:`MatchRuntime`, drives that runtime by
supplying wall time, and drains its own journal cursor after the runtime
returns. Sends happen on the owner thread, outside every simulation lock.
"""
from contextlib import nullcontext
from dataclasses import dataclass
import time

from .fountain import Fountain
from .hero_select import notify_frame
from .mapper import IntroLayers
from .match_runtime import MatchRuntime
from .movement import Movement
from .pregame import start_game_go_frame
from .sync import Sync


@dataclass
class GameplayStart:
    sent: bool = False
    post_start_sent: bool = False
    game_loaded: dict | None = None
    loop: object = None
    sync: object = None
    movement: object = None
    mapper_assets: object = None
    intro_layers: object = None
    fountain: object = None
    lifecycle_cursor: int = 0
    combat_cursor: int = 0
    match_end: object = None
    match_end_cursor: int = 0
    runtime: object = None
    journal_cursor: int = 0
    faction: int | None = None
    _wall_start_ms: int | None = None
    _lane: object = None

    @property
    def wall_start_ms(self):
        return self._wall_start_ms

    @wall_start_ms.setter
    def wall_start_ms(self, value):
        self._wall_start_ms = value
        if self._lane is not None:
            self._lane.wall_origin = value if value is not None else 0

    def check_owner(self, session, hall):
        if self.match_end is not None and self.match_end.is_gameover:
            if (session.allocation is not hall.allocations.current or hall.player is not session.player
                    or session.startup is None or session.startup.world.combat.match_end is not self.match_end):
                raise ValueError('detached OVER session')
        else:
            session.startup.check_playing(session, hall)
        if session.gameplay is not self:
            raise ValueError('detached gameplay session')

    def release(self, session, hall):
        self.check_owner(session, hall)
        if self.sent:
            raise ValueError('duplicate or detached gameplay entry')
        missing = session.startup.pregame.start_prerequisites(session, hall)
        if missing:
            raise ValueError('gameplay entry prerequisites missing: ' + ', '.join(missing))
        self.sent = True
        return start_game_go_frame()

    def post_start(self, session, hall):
        self.check_owner(session, hall)
        if not self.sent or self.post_start_sent:
            raise ValueError('post-start must follow exactly one 228')
        self.post_start_sent = True
        heroes = session.startup.world.heroes
        return notify_frame([h['guid'] for h in heroes], 388)

    def loaded(self, session, hall):
        self.check_owner(session, hall)
        if not self.post_start_sent or self.game_loaded is not None:
            raise ValueError('SendGameLoaded must follow 388 exactly once')
        # The original server supplies this callback; its external implementation is absent.
        self.game_loaded = dict(map_guid=session.allocation.map_guid, is_game_start_go=True,
                                external_callback_implemented=False, persisted=False)
        if hasattr(hall, 'match_results'):
            hall.match_results.loaded(session.allocation)
            self.game_loaded['project_callback_implemented'] = True
        return dict(self.game_loaded)

    def start_loop(self, session, hall, now_ms, movement=False, mapper_assets=None):
        self.check_owner(session, hall)
        if self.game_loaded is None or self.loop is not None:
            raise ValueError('frame loop must follow post-start bookkeeping exactly once')
        self._wall_start_ms = time.time_ns() // 1000000
        shared = getattr(hall, 'shared_match', None)
        if shared is not None:
            now_ms, self._wall_start_ms = shared.gameplay_clock(now_ms)
        combat = None
        if movement:
            combat = session.startup.world.init_combat(session, hall, origin_ms=now_ms)
        self.sync = Sync.create(session)
        if movement:
            self.movement = Movement.create(session, mapper_assets)
            combat.attacks.bind_owner(self.movement)
            from .match_end import bind_match_end
            shared = getattr(hall, 'shared_match', None)
            if shared is not None:
                with shared.lock:
                    self.match_end = bind_match_end(session, hall)
                    self.match_end.bind(self.movement)
            else:
                self.match_end = bind_match_end(session, hall)
                self.match_end.bind(self.movement)
            self.faction = session.startup.actors[self.movement.actor_guid].faction
            if mapper_assets is not None:
                self.mapper_assets = mapper_assets
                self.intro_layers = IntroLayers()
                self.fountain = Fountain(self.faction, self.movement.speed)
        runtime = combat.runtime if combat is not None else None
        if runtime is None:
            # Clock-only entry (no combat state): still one runtime per entry point.
            runtime = MatchRuntime(None, now_ms, gold_rows=self.sync.gold,
                                   multi_tick_times=session.startup.multi_tick_times)
        self.runtime = runtime
        self.loop = runtime.loop
        if self.movement is not None:
            self._lane = runtime.register_lane(
                self.movement, self.faction, intro_layers=self.intro_layers,
                fountain=self.fountain, wall_origin=self._wall_start_ms,
                assets=self.mapper_assets)
            self.journal_cursor = runtime.journal_base

    def update(self, session, hall, now_ms):
        self.check_owner(session, hall)
        if self.loop is None or self.runtime is None:
            raise ValueError('frame loop has not started')
        runtime = self.runtime
        # The mirrored cursors must describe exactly what this drain returns: a peer
        # advancing between them would let shutdown_ended_match resend drained frames.
        with runtime.lock:
            runtime.advance_to(now_ms)
            startup = session.startup
            startup.current_tick = runtime.current_tick
            startup.total_tick = runtime.over_tick if runtime.over_tick is not None else runtime.total_tick
            if runtime.over_tick is not None:
                end = runtime.match_end
                if end is not None:
                    session.state = 'OVER'
                    session.bootstrap.game_info[b'stat'] = end.status
            self.lifecycle_cursor = runtime.lifecycle_cursor
            self.combat_cursor = runtime.combat_cursor
            self.match_end_cursor = runtime.match_end_cursor
            self.journal_cursor, frames = runtime.drain(self.journal_cursor, self.faction,
                                                        self.movement.unit_guid if self.movement else None)
            if self.sync is not None:
                self.sync.accumulator = runtime.phase_1000
                self.sync.sent = runtime.sync_sent
                self.sync.gold = runtime.gold_rows()
        return frames

    def receive(self, frame, session, hall):
        self.check_owner(session, hall)
        if self.sync is None:
            raise ValueError('gameplay requests require an active loop')
        if self.match_end is not None:
            request = self.match_end.receive(frame, self.movement)
            if request is not None:
                return request, None
            if self.match_end.is_gameover:
                return dict(method='OVER', applied=False, persisted=False), None
        request, response = self.sync.receive(frame, session)
        combat = session.startup.world.combat
        if request is None and self.movement is not None and combat is not None and combat.kits is not None:
            from .kit_input import receive as kit_receive
            request = kit_receive(frame, self.movement, combat)
        if request is None and self.movement is not None:
            from .attack_input import receive
            request = receive(frame, self.movement, combat)
        if request is None and self.movement is not None:
            request = combat.equipment.receive(frame, self.movement)
        if request is None and self.movement is not None:
            # S6: steering intent is match state, so apply it under the match lock.
            with (combat.lock if combat is not None else nullcontext()):
                if combat is not None and combat.heroes[self.movement.unit_guid].is_dead:
                    return dict(method='dead_unit', applied=False, persisted=False), None
                request = self.movement.receive(frame, time.monotonic_ns() // 1000000)
            if request and request.get('applied') and request.get('action') == 1:
                if combat.kits is not None:
                    with combat.lock:
                        combat.kits.move_input(self.movement.unit_guid)
                combat.attacks.enqueue(self.movement, 'move')
            elif request and request.get('applied') and request.get('action') == 2 and combat is not None:
                # A rocker release only affects a hero chase; auto-attack repeats keep running.
                combat.attacks.enqueue(self.movement, 'release')
        return request, response

    def snapshot(self, session):
        return dict(sent=self.sent, post_start_sent=self.post_start_sent, game_loaded=self.game_loaded,
                    frame_index=self.loop.frame_index if self.loop else 0,
                    dropped_frames=self.loop.dropped_frames if self.loop else 0,
                    dropped_ms=self.loop.dropped_ms if self.loop else 0,
                    in_well=self.fountain.in_well if self.fountain else None,
                    current_tick=session.startup.current_tick, total_tick=session.startup.total_tick,
                    sync=self.sync.snapshot() if self.sync else None,
                    movement=self.movement.snapshot() if self.movement else None,
                    building_lifecycle=session.startup.world.lifecycle.snapshot()
                        if session.startup.world.lifecycle else None,
                    combat=session.startup.world.combat.snapshot() if session.startup.world.combat else None,
                    match_end=self.match_end.snapshot() if self.match_end else None,
                    runtime=self.runtime.snapshot() if self.runtime else None,
                    persisted=False)

    def close(self):
        self.sent = self.post_start_sent = False
        self.game_loaded = None
        if self.runtime is not None and self._lane is not None:
            self.runtime.unregister_lane(self._lane.unit_guid)
        self._lane = None
        if self.movement is not None:
            self.movement.close()
        self.movement = None
        self._wall_start_ms = None
        self.loop = self.sync = None
        self.mapper_assets = self.intro_layers = None
        self.fountain = None
        self.lifecycle_cursor = 0
        self.combat_cursor = 0
        self.match_end = None
        self.match_end_cursor = 0
        self.runtime = None
        self.journal_cursor = 0
        self.faction = None
