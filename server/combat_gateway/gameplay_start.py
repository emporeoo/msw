"""One-shot gameplay entry after the proven pre-228 startup boundary."""
from dataclasses import dataclass
import time

from .frame_loop import FrameLoop
from .hero_select import notify_frame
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

    def check_owner(self, session, hall):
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
        return dict(self.game_loaded)

    def start_loop(self, session, hall, now_ms, movement=False):
        self.check_owner(session, hall)
        if self.game_loaded is None or self.loop is not None:
            raise ValueError('frame loop must follow post-start bookkeeping exactly once')
        self.loop = FrameLoop(now_ms)
        self.wall_start_ms = time.time_ns() // 1000000
        self.sync = Sync.create(session)
        if movement:
            self.movement = Movement.create(session)

    def update(self, session, hall, now_ms):
        self.check_owner(session, hall)
        if self.loop is None:
            raise ValueError('frame loop has not started')
        frames = []
        for delta_ms in self.loop.advance(now_ms):
            startup = session.startup
            startup.current_tick += delta_ms
            startup.total_tick += delta_ms
            if self.movement is not None:
                frame_ms = self.loop.start_ms + startup.total_tick
                frames.append(('NotifyPosToAllList', self.movement.update(
                    delta_ms, frame_ms, self.wall_start_ms + startup.total_tick)))
            frame = self.sync.update(delta_ms, startup.total_tick, startup.multi_tick_times)
            if frame is not None:
                frames.append(('NotifyTickTimeSync', frame))
        return frames

    def receive(self, frame, session, hall):
        self.check_owner(session, hall)
        if self.sync is None:
            raise ValueError('gameplay requests require an active loop')
        request, response = self.sync.receive(frame, session)
        if request is None and self.movement is not None:
            request = self.movement.receive(frame, time.monotonic_ns() // 1000000)
        return request, response

    def snapshot(self, session):
        return dict(sent=self.sent, post_start_sent=self.post_start_sent, game_loaded=self.game_loaded,
                    frame_index=self.loop.frame_index if self.loop else 0,
                    current_tick=session.startup.current_tick, total_tick=session.startup.total_tick,
                    sync=self.sync.snapshot() if self.sync else None,
                    movement=self.movement.snapshot() if self.movement else None, persisted=False)

    def close(self):
        self.sent = self.post_start_sent = False
        self.game_loaded = None
        if self.movement is not None:
            self.movement.close()
        self.movement = None
        self.wall_start_ms = None
        self.loop = self.sync = None
