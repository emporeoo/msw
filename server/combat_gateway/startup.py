"""One-shot all-loaded transition and initial tick synchronization."""
from dataclasses import dataclass, field

from .hero_select import notify_frame


@dataclass
class Startup:
    startup_started: bool = False
    current_tick: int = 0
    total_tick: int = 0
    multi_tick_times: int = 1
    tick_sync_sent: bool = False
    actors: dict = field(default_factory=dict)
    world: object = None
    map_init_sent: bool = False
    post_map_init_boundary: bool = False
    pregame: object = None

    @classmethod
    def create(cls, session, hall):
        if session.startup is not None:
            raise ValueError('startup already allocated')
        if session.loading is None or not session.loading.all_loaded(session, hall):
            raise ValueError('startup requires all-loaded readiness')
        if session.loading.completion is None or not session.loading.completion['acknowledged']:
            raise ValueError('startup requires applied loading completion')
        startup = cls()
        session.startup = startup
        return startup

    def start(self, session, hall):
        session.selection.check_owner(session, hall)
        if session.startup is not self or self.startup_started:
            raise ValueError('duplicate or detached startup')
        if not session.loading.all_loaded(session, hall):
            raise ValueError('startup lost loading readiness')
        self.startup_started = True
        session.state = 'PLAYING'
        session.bootstrap.game_info[b'stat'] = 4
        self.current_tick = self.total_tick = 0
        self.tick_sync_sent = True
        return notify_frame(self.total_tick, (), True, self.multi_tick_times, 235)

    def check_playing(self, session, hall):
        session.selection.check_owner(session, hall)
        if (session.startup is not self or not self.tick_sync_sent or session.state != 'PLAYING'
                or session.bootstrap.game_info[b'stat'] != 4):
            raise ValueError('startup is not the active playing session')

    def snapshot(self):
        return dict(startup_started=self.startup_started, playing_status=4 if self.startup_started else 3,
                    current_tick=self.current_tick, total_tick=self.total_tick,
                    multi_tick_times=self.multi_tick_times, tick_sync_sent=self.tick_sync_sent,
                    actors=[actor.snapshot() for actor in self.actors.values()],
                    world=self.world.snapshot() if self.world else None,
                    map_init_sent=self.map_init_sent, post_map_init_boundary=self.post_map_init_boundary,
                    pregame=self.pregame.snapshot() if self.pregame else None,
                    recurring_sync=False, persisted=False)

    def close(self):
        self.startup_started = self.tick_sync_sent = False
        self.current_tick = self.total_tick = 0
        self.actors.clear()
        if self.world is not None:
            self.world.close()
        self.world = None
        if self.pregame is not None:
            self.pregame.close()
        self.pregame = None
        self.map_init_sent = self.post_map_init_boundary = False
