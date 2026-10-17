"""One-shot gameplay entry after the proven pre-228 startup boundary."""
from dataclasses import dataclass
import time

import msgpack

from .frame_loop import FrameLoop
from .fountain import Fountain
from .hero_select import notify_frame
from .mapper import IntroLayers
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
    wall_start_ms: int | None = None
    mapper_assets: object = None
    intro_layers: object = None
    fountain: object = None
    lifecycle_cursor: int = 0
    combat_cursor: int = 0
    match_end: object = None
    match_end_cursor: int = 0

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
        self.wall_start_ms = time.time_ns() // 1000000
        shared = getattr(hall,'shared_match',None)
        if shared is not None:
            now_ms,self.wall_start_ms = shared.gameplay_clock(now_ms)
        self.loop = FrameLoop(now_ms)
        if movement:
            session.startup.world.init_combat(session, hall)
        self.sync = Sync.create(session)
        if movement:
            self.movement = Movement.create(session, mapper_assets)
            session.startup.world.combat.attacks.bind_owner(self.movement)
            from .match_end import bind_match_end
            shared = getattr(hall, 'shared_match', None)
            if shared is not None:
                with shared.lock:
                    self.match_end = bind_match_end(session, hall)
                    self.match_end.bind(self.movement)
            else:
                self.match_end = bind_match_end(session, hall)
                self.match_end.bind(self.movement)
            if mapper_assets is not None:
                self.mapper_assets = mapper_assets
                self.intro_layers = IntroLayers()
                faction = session.startup.actors[self.movement.actor_guid].faction
                self.fountain = Fountain(faction, self.movement.speed)

    def update(self, session, hall, now_ms):
        shared = getattr(hall, 'shared_match', None)
        if shared is not None:
            with shared.lock:
                return self._update(session, hall, now_ms)
        return self._update(session, hall, now_ms)

    def _update(self, session, hall, now_ms):
        self.check_owner(session, hall)
        if self.loop is None:
            raise ValueError('frame loop has not started')
        frames = []
        deltas = self.loop.advance(now_ms)
        before_frames = self.loop.total_tick - sum(deltas)
        skipped_ms = max(0, before_frames - session.startup.current_tick)
        if self.match_end is not None:
            self.match_end.advance(before_frames)
        session.startup.current_tick = before_frames
        if self.match_end is not None and self.match_end.is_gameover:
            session.startup.total_tick = self.match_end.over_tick
        else:
            session.startup.total_tick += skipped_ms
        # Keep the clock aligned after a stall without replaying missed economy syncs.
        self.sync.accumulator = min(1000, self.sync.accumulator + skipped_ms)
        for delta_ms in deltas:
            startup = session.startup
            startup.current_tick += delta_ms
            if self.match_end is not None:
                self.match_end.advance(startup.current_tick)
                if self.match_end.is_gameover:
                    startup.total_tick = self.match_end.over_tick
                    session.state = 'OVER'
                    session.bootstrap.game_info[b'stat'] = self.match_end.status
                    continue
            startup.total_tick += delta_ms
            if self.intro_layers is not None:
                for layer in self.intro_layers.advance(startup.total_tick):
                    movement = self.movement
                    previous_position = movement.x, movement.z
                    faction = startup.actors[movement.actor_guid].faction
                    movement.mapper.set_grid(self.mapper_assets.grid(faction, layer))
                    movement.x, movement.z = movement.mapper.x, movement.mapper.z
                    for hero in startup.world.heroes:
                        if (getattr(hall, 'shared_match', None) is not None
                                and hero['guid'] != movement.unit_guid
                                and not startup.actors[hero['actor_guid']].is_computer):
                            continue
                        x, z = (previous_position if hero['guid'] == movement.unit_guid
                                else (hero['x'], hero['z']))
                        frames.append(('NotifySetParentTile', notify_frame(
                            msgpack.ExtType(43,str(hero['guid']).encode()), layer, x, z, 4)))
            if self.movement is not None:
                frame_ms = self.loop.start_ms + startup.total_tick
                shared = getattr(hall, 'shared_match', None)
                if shared is None:
                    frame = startup.world.combat.attacks.update_movement(
                        self.movement, delta_ms, frame_ms, self.wall_start_ms + startup.total_tick)
                else:
                    with shared.lock:
                        frame = startup.world.combat.attacks.update_movement(
                            self.movement, delta_ms, frame_ms, self.wall_start_ms + startup.total_tick)
                if frame is not None:
                    frames.append(('NotifyPosToAllList', frame))
                if self.fountain is not None:
                    frames.extend(self.fountain.update(self.movement, startup.total_tick))
            lifecycle = startup.world.lifecycle if self.movement is not None else None
            if lifecycle is not None:
                heroes = [dict(h) for h in startup.world.heroes]
                if self.intro_layers is not None:
                    for hero in heroes:
                        hero['layer'] = self.intro_layers.layer
                shared = getattr(hall, 'shared_match', None)
                if shared is not None:
                    shared.update_lifecycle(startup.total_tick, heroes, delta_ms=delta_ms)
                else:
                    if self.movement is not None:
                        hero = next(h for h in heroes if h['guid'] == self.movement.unit_guid)
                        hero.update(x=self.movement.x, z=self.movement.z)
                    lifecycle.advance(startup.total_tick, heroes)
                    if startup.world.combat is not None:
                        startup.world.combat.advance(startup.total_tick, heroes, delta_ms=delta_ms)
                faction = next(a.faction for a in startup.actors.values() if a.member_guid == session.member_guid)
                self.lifecycle_cursor, events = lifecycle.frames_since(self.lifecycle_cursor, faction)
                frames.extend(events)
                combat = startup.world.combat
                if combat is not None:
                    self.combat_cursor, events = combat.frames_since(self.combat_cursor, faction)
                    frames.extend(events)
            frame = self.sync.update(delta_ms, startup.total_tick, startup.multi_tick_times)
            if frame is not None:
                frames.append(('NotifyTickTimeSync', frame))
        if self.match_end is not None:
            faction = session.startup.actors[self.movement.actor_guid].faction
            if self.match_end.is_gameover:
                lifecycle = session.startup.world.lifecycle
                self.lifecycle_cursor, events = lifecycle.frames_since(self.lifecycle_cursor, faction)
                frames.extend(events)
                self.combat_cursor, events = session.startup.world.combat.frames_since(self.combat_cursor, faction)
                frames.extend(events)
            self.match_end_cursor, events = self.match_end.frames_since(self.match_end_cursor, faction)
            frames.extend(events)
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
        if request is None and self.movement is not None:
            from .attack_input import receive
            combat = session.startup.world.combat
            request = receive(frame, self.movement, combat)
        if request is None and self.movement is not None:
            request = self.movement.receive(frame, time.monotonic_ns() // 1000000)
            if request and request.get('applied') and request.get('action') == 1:
                combat.attacks.enqueue(self.movement, 'move')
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
                    persisted=False)

    def close(self):
        self.sent = self.post_start_sent = False
        self.game_loaded = None
        if self.movement is not None:
            self.movement.close()
        self.movement = None
        self.wall_start_ms = None
        self.loop = self.sync = None
        self.mapper_assets = self.intro_layers = None
        self.fountain = None
        self.lifecycle_cursor = 0
        self.combat_cursor = 0
        self.match_end = None
        self.match_end_cursor = 0
