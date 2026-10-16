"""Post-409 one-shot startup up to the withheld NotifyStartGameGo228 boundary.

Source: CombatSystem.StartServerGame runs synchronously after the initial235. MapSystem
.MapInit sends409 first, then constructs six 5v5 PlayComponents in a plain dict and calls
Play_Init in CPython 2.7 hash order. StartServerGame then runs quanshui triggers, faction
spells, rules, world-view sound, dynamic data, MVP and hero interaction before
NotifyAll('NotifyStartGameGo'). Only one-shot client-facing notifications are emitted here;
timers, coroutines, buffs, immunity, passive casts and AI are deferred, and228 is withheld.
"""
from dataclasses import dataclass, field
import json
from pathlib import Path

import msgpack

from server.dev_gateway.activities import rpc_index
from server.dev_gateway.protocol import decode
from .hero_select import notify_frame
from .static_world import unit_frame

DATA = json.loads(Path(__file__).with_name('pregame_data.json').read_text())
# CPython 2.7 dict order of play_comps for these six string keys (32- and 64-bit agree).
COMPONENT_ORDER = ('spawn', 'monster', 'res_buffer', 'res_occupy', 'building_boom', 'river')
HELPER_FIRST_GUID = 63  # isolated allocation after heroes11..20 and buildings21..62
BATTLE_SETTINGS = ('low_health_first', 'free_target_mod', 'cast_spell_by_rocker', 'accurate_select')
REDUNDANCY_INDEX = rpc_index('SetRedundancyCnt')
START_GAME_GO = 228

# (step, kind, client packets emitted here, deferred original effects)
POST_MAP_INIT_STEPS = (
    ('spawn.Play_Init', 'server-only', (), 'event subscription, 44 soldier spawn events (first wave at 38s)'),
    ('monster.Play_Init', 'client-facing', (591, 556) * 3, 'spawn/mark timers, countdown timers, _PartMonsterEvent coroutine'),
    ('res_buffer.Play_Init', 'server-only', (), 'returns: event_name is not yule'),
    ('res_occupy.Play_Init', 'server-only', (), 'returns: event_name is not yule'),
    ('building_boom.Play_Init', 'static-unit', (245, 245), 'kill subscription, spell208001 learn, NotifyAddImmune102'),
    ('river.Play_Init', 'server-only', (), 'river speed-buff configuration'),
    ('trigger.InitMapQuanshuiTrigger', 'server-only', (), 'two spring trigger circles; no sfx key'),
    ('building.InitMapFactionSpell', 'deferred-gameplay', (), 'F1 base spell10016: buff100161 + 2s soldier timer'),
    ('rule.InitGameStart', 'static-unit', (245,), 'NotifyAddImmune102, game-over timer; no send_gold_sec'),
    ('worldview_sound.WorldViewSoundSystemStart', 'server-only', (), 'switch IS_USE_WORLD_VIEW_SOUND False'),
    ('dynamic_data.GameStart_DynamicSys', 'deferred-recurring', (), '10s GlobalStatisticTimer coroutine'),
    ('gaming_mvp.GamingMvpSystemStart', 'server-only', (), 'show_gaming_mvp flag only'),
    ('hero_interact.HeroInteractSystemStart', 'server-only', (), 'interaction manager construction'),
)


def start_game_go_frame():
    """Exact encoding of NotifyAll('NotifyStartGameGo'); Phase 7C-7 never sends it."""
    return notify_frame(START_GAME_GO)


def client_values(frame):
    try:
        values = msgpack.unpackb(decode(frame.payload, 'NotifyMessage')['message'], raw=False, strict_map_key=False)
    except (ValueError, TypeError, msgpack.UnpackException) as error:
        raise ValueError('malformed pregame notification') from error
    if not isinstance(values, list) or not values or type(values[-1]) is not int:
        raise ValueError('invalid pregame notification wrapper')
    return values


@dataclass
class Pregame:
    steps: list = field(default_factory=list)
    helpers: list = field(default_factory=list)
    boss_events: list = field(default_factory=list)
    complete: bool = False
    recommend_equips: list | None = None
    recommend_over: bool | None = None
    battle_settings: dict = field(default_factory=dict)
    redundancy_cnt: int | None = None
    requests: list = field(default_factory=list)

    @classmethod
    def create(cls, session, hall):
        startup = session.startup
        if startup is None:
            raise ValueError('pregame requires startup')
        startup.check_playing(session, hall)
        if not (startup.map_init_sent and startup.post_map_init_boundary) or startup.pregame is not None:
            raise ValueError('pregame must follow accepted409 exactly once')
        pregame = cls()
        startup.pregame = pregame
        return pregame

    def check_owner(self, session, hall):
        startup = session.startup
        if startup is None or startup.pregame is not self:
            raise ValueError('pregame is detached from the active startup')
        startup.check_playing(session, hall)

    def main_unit_guid(self, session):
        world = session.startup.world
        human = [h for h in world.heroes
                 if session.startup.actors[h['actor_guid']].member_guid == session.member_guid
                 and not session.startup.actors[h['actor_guid']].is_computer]
        if len(human) != 1:
            raise ValueError('pregame requires exactly one owned human main unit')
        return human[0]['guid']

    def helper(self, unit_id, faction, source):
        record = dict(guid=HELPER_FIRST_GUID + len(self.helpers), unit_id=unit_id, faction=faction, actor_guid=0,
                      x=999.0, z=999.0, yaw=1.0, source=source)
        self.helpers.append(record)
        return 'NotifyCreateUnit', unit_frame(record, DATA['unit_templates'])

    def continue_startup(self, session, hall):
        self.check_owner(session, hall)
        if self.complete or self.steps:
            raise ValueError('post-409 startup already ran')
        frames = []
        for step, kind, packets, deferred in POST_MAP_INIT_STEPS:
            emitted = []
            if step == 'monster.Play_Init':
                for event in DATA['boss_events']:
                    emitted.append(('NotifyUpdateSpawnEventStatus', notify_frame(event['event_id'], event['sub_type'],
                                    event['next_spawn_time'], event['spawn_id'], 591)))
                    emitted.append(('NotifyAddBossUnbornHead', notify_frame(event['spawn_id'], event['event_id'], 556)))
                    self.boss_events.append(dict(event))
            elif step == 'building_boom.Play_Init':
                emitted = [self.helper(4086, 1, 'building_boom F1'), self.helper(4099, 2, 'building_boom F2')]
            elif step == 'rule.InitGameStart':
                emitted = [self.helper(2085, 0, 'RuleSystem God_Id')]
            frames.extend(emitted)
            opcodes = [client_values(f)[-1] for _, f in emitted]
            if tuple(opcodes) != packets:
                raise ValueError('post-409 step emitted an unexpected packet sequence')
            self.steps.append(dict(step=step, kind=kind, opcodes=opcodes, deferred=deferred))
        self.complete = True
        return frames

    def receive(self, frame, session, hall):
        """Apply source-traced post-246 client requests in memory; none has a reply."""
        if frame.method_index == 4:
            return self.redundancy(frame, session, hall)
        if frame.method_index != 7:
            return None
        values = client_values(frame)
        opcode = values[-1]
        if opcode not in (515, 546):
            return None
        self.check_owner(session, hall)
        if not self.complete:
            raise ValueError('pregame request before post-409 startup')
        main = msgpack.ExtType(43, str(self.main_unit_guid(session)).encode('ascii'))
        if not values or values[0] != main:
            raise ValueError('pregame request does not reference the human main unit')
        if opcode == 546:
            equips = values[1] if len(values) == 3 else None
            if (not isinstance(equips, list) or len(equips) > 32
                    or any(type(e) is not int or e <= 0 for e in equips)):
                raise ValueError('invalid recommended equipment list')
            self.recommend_equips, self.recommend_over = list(equips), not equips
            method, parameters = 'NotifySetRecommendEquipments', [list(equips)]
        else:
            if len(values) != 4 or type(values[1]) is not bytes:
                raise ValueError('invalid battle setting shape')
            key = values[1].decode('ascii', 'replace')
            if key not in BATTLE_SETTINGS or type(values[2]) is not bool:
                raise ValueError('unsupported battle setting')
            self.battle_settings[key] = values[2]
            method, parameters = 'NotifyBattleSettingChange', [key, values[2]]
        request = dict(direction='C->S', gate_index=7, opcode=opcode, method=method, unit_guid=int(main.data),
                       parameters=parameters, applied=True, reply=None, persisted=False)
        self.requests.append(request)
        return request

    def redundancy(self, frame, session, hall):
        service = decode(frame.payload, 'ServiceMessage')
        entity = service['entity_msg']
        if entity.get('method') != {'index': REDUNDANCY_INDEX}:
            return None
        self.check_owner(session, hall)
        if service.get('service_id') != {'service_type': b'CombatService',
                                          'service_guid': session.allocation.endpoint.subid}:
            raise ValueError('redundancy request does not match allocation service')
        parameters = msgpack.unpackb(entity.get('parameters', b''), raw=False, strict_map_key=False)
        if (not isinstance(parameters, dict) or list(parameters) not in ([b'rdcnt'], ['rdcnt'])
                or list(parameters.values())[0] not in (0, 1)):
            raise ValueError('invalid SetRedundancyCnt parameters')
        self.redundancy_cnt = list(parameters.values())[0]
        request = dict(direction='C->S', gate_index=4, method='CombatService.SetRedundancyCnt',
                       method_index=REDUNDANCY_INDEX, parameters={'rdcnt': self.redundancy_cnt},
                       applied=True, reply=None, persisted=False)
        self.requests.append(request)
        return request

    def start_prerequisites(self, session, hall):
        """Unmet source prerequisites of NotifyStartGameGo; empty means only228 remains."""
        startup = session.startup
        missing = []
        checks = [
            (startup is not None and startup.startup_started and session.state == 'PLAYING'
             and session.bootstrap.game_info[b'stat'] == 4, 'server PLAYING4 with reset ticks'),
            (startup is not None and startup.tick_sync_sent, 'initial235'),
            (startup is not None and len(startup.actors) == 10, 'ten222 actors'),
            (startup is not None and startup.world is not None and len(startup.world.heroes) == 10, 'ten hero245/human246'),
            (startup is not None and startup.world is not None and startup.world.buildings_initialized
             and startup.world.grasses_initialized, 'buildings245/350 and grasses325'),
            (startup is not None and startup.map_init_sent, 'MapInit409'),
            (self.complete and [s['step'] for s in self.steps] == [s[0] for s in POST_MAP_INIT_STEPS],
             'post-409 components and StartServerGame subsystems'),
            (len(self.helpers) == 3, 'boom helpers4086/4099 and rule God2085'),
            (startup is not None and startup.current_tick == startup.total_tick == 0, 'server clocks still0'),
        ]
        for ok, name in checks:
            if not ok:
                missing.append(name)
        return missing

    def release_start_game_go(self):
        raise RuntimeError('NotifyStartGameGo228 is withheld at the Phase7C-7 pre-game boundary')

    def snapshot(self):
        return dict(component_order=list(COMPONENT_ORDER), steps=self.steps, helpers=self.helpers,
                    boss_events=self.boss_events, complete=self.complete,
                    recommend_equips=self.recommend_equips, recommend_over=self.recommend_over,
                    battle_settings=self.battle_settings, redundancy_cnt=self.redundancy_cnt,
                    requests=self.requests, start_game_go_sent=False, recurring_sync=False, persisted=False)

    def close(self):
        self.steps.clear()
        self.helpers.clear()
        self.boss_events.clear()
        self.complete = False
        self.recommend_equips = self.recommend_over = self.redundancy_cnt = None
        self.battle_settings.clear()
        self.requests.clear()
