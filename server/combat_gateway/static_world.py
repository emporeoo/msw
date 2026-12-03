"""Bounded hero, building and system-grass construction before map initialization."""
from dataclasses import dataclass, field
import copy
import json
import math
from pathlib import Path

import msgpack

from .hero_select import notify_frame

DATA = json.loads(Path(__file__).with_name('startup_data.json').read_text())


def vector(position):
    values = tuple(int(float(v) * 100) for v in position)
    return msgpack.ExtType(44, msgpack.packb(values, use_bin_type=True))


def unit_frame(record, templates=None, *, tile_id=0):
    template = (templates or DATA['unit_templates'])[str(record['unit_id'])]
    base = {int(k): v for k, v in template['base'].items()}
    base[6] = {int(k): v for k, v in base[6].items()}
    base[17] = base[18] = tile_id
    mods = {int(k): v for k, v in template['mods'].items()}
    return notify_frame(record['guid'], record['unit_id'], record['faction'],
        record['x'], record['z'], record['yaw'], [True, True], base, mods, False,
        record['actor_guid'], True, template['summoner_spells'], None, None, 0, None,
        0, True, tile_id, True, 245)


@dataclass
class StaticWorld:
    heroes: list = field(default_factory=list)
    buildings: list = field(default_factory=list)
    grasses: list = field(default_factory=list)
    buildings_initialized: bool = False
    grasses_initialized: bool = False
    lifecycle: object = None
    shared_lifecycle: bool = False
    combat: object = None
    roster_shells: bool = False

    @classmethod
    def create(cls, session, hall):
        startup = session.startup
        if startup is None:
            raise ValueError('static world requires startup')
        startup.check_playing(session, hall)
        if startup.world is not None or len(startup.actors) != 10:
            raise ValueError('static world requires exactly ten actors and no existing world')
        world = cls()
        session.startup.world = world
        return world

    def check_owner(self, session, hall):
        if session.startup is None:
            raise ValueError('static world has no active startup')
        session.startup.check_playing(session, hall)
        if session.startup.world is not self:
            raise ValueError('static world is detached from the active startup')

    def create_heroes(self, session, hall, *, roster_shells=False):
        self.check_owner(session, hall)
        if self.heroes:
            raise ValueError('heroes already created')
        if type(roster_shells) is not bool or roster_shells and getattr(hall, 'shared_match', None) is not None:
            raise ValueError('source roster birth requires an isolated world')
        templates = None
        if roster_shells:
            from .roster_birth import TEMPLATES
            templates = TEMPLATES
        records, frames = [], []
        for actor in session.startup.actors.values():
            member = session.selection.members[actor.member_guid]
            if member[7] != actor.hero_id or member[5] != actor.position or member[11] != actor.faction:
                raise ValueError('hero actor no longer matches its selected member')
            x, angle, z = DATA['born'][actor.position - 1]
            record = dict(guid=10 + actor.position, unit_id=actor.hero_id, faction=actor.faction,
                          actor_guid=actor.guid, member_guid=actor.member_guid.decode(),
                          x=round(float(x), 2), z=round(float(z), 2), yaw=round(-math.radians(angle), 2))
            records.append(record)
            frames.append(('NotifyCreateUnit', unit_frame(record, templates)))
            if not actor.is_computer and actor.member_guid == session.member_guid:
                frames.append(('NotifySetMainUnit', notify_frame(msgpack.ExtType(43, str(record['guid']).encode()), 246)))
        self.heroes = records
        self.roster_shells = roster_shells
        return frames

    def create_buildings(self, session, hall, *, is_autocard=False):
        self.check_owner(session, hall)
        if len(self.heroes) != 10 or self.buildings_initialized:
            raise ValueError('building construction must follow ten heroes exactly once')
        if is_autocard:
            self.buildings_initialized = True
            return []
        frames = []
        for i, proto in enumerate(DATA['buildings']):
            record = dict(guid=21 + i, unit_id=proto['unit_id'], faction=proto['faction'], actor_guid=0,
                          x=round(float(proto['pos'][0]), 2), z=round(float(proto['pos'][2]), 2),
                          yaw=round(-math.radians(proto.get('facing', 0)), 2), map_building_id=proto['id'])
            self.buildings.append(record)
            frames.append(('NotifyCreateUnit', unit_frame(record)))
        from .building_entities import BuildingEntities
        shared = getattr(hall, 'shared_match', None)
        if shared is None:
            self.lifecycle = BuildingEntities(self.buildings, DATA['buildings'], now=session.startup.total_tick)
        else:
            self.lifecycle = shared.bind_building_entities(self.buildings, DATA['buildings'])
            self.shared_lifecycle = True
        frames.append(('NotifyBuildingStartDelayShow', self.lifecycle.start_frame()))
        self.buildings_initialized = True
        return frames

    def init_grasses(self, session, hall):
        self.check_owner(session, hall)
        if not self.buildings_initialized or self.grasses_initialized:
            raise ValueError('grass initialization must follow buildings exactly once')
        frames = [('NotifyCreateGrass', notify_frame(g['guid'], 1, vector(g['position']),
                                                    g['proto_id'].encode(), 16, 325))
                  for g in DATA['grasses']]
        self.grasses = copy.deepcopy(DATA['grasses'])
        self.grasses_initialized = True
        return frames

    def init_combat(self, session, hall, *, origin_ms=0):
        self.check_owner(session, hall)
        if self.lifecycle is None:
            raise ValueError('combat state requires the ordinary world lifecycle')
        humans = {10 + a.position for a in session.startup.actors.values() if not a.is_computer}
        shared = getattr(hall, 'shared_match', None)
        if shared is not None:
            self.combat = shared.bind_combat(
                self.heroes, humans, origin_ms=origin_ms,
                multi_tick_times=session.startup.multi_tick_times,
                waves_enabled=getattr(hall, 'waves_enabled', False),
                wave_schedule=getattr(hall, 'wave_schedule', 'first'),
                tower_levels_enabled=getattr(hall, 'tower_levels_enabled', False))
        elif self.combat is None:
            from .combat_damage import CombatDamage
            from .match_runtime import MatchRuntime
            self.combat = CombatDamage(self.heroes, humans, self.lifecycle.guids,
                roster_shells=self.roster_shells,
                                       waves_enabled=getattr(hall, 'waves_enabled', False),
                wave_schedule=getattr(hall, 'wave_schedule', 'first'),
                tower_levels_enabled=getattr(hall, 'tower_levels_enabled', False))
            self.combat.attacks.world = self.lifecycle
            self.combat.runtime = MatchRuntime(
                self.combat, origin_ms, lifecycle=self.lifecycle,
                gold_rows=self.combat.gold_rows(),
                multi_tick_times=session.startup.multi_tick_times)
        self.combat.attacks.world = self.lifecycle
        if self.combat.towers is None:
            from .tower_combat import TowerCombat
            self.combat.towers = TowerCombat(self.combat, self.lifecycle)
            self.combat.towers.start(origin_ms)
            self.combat.towers.start_objectives()
        if getattr(hall, 'kits_enabled', False):
            self.combat.enable_kits()
        return self.combat

    def snapshot(self):
        return dict(heroes=self.heroes, buildings=self.buildings, system_grass_count=len(self.grasses),
                    buildings_initialized=self.buildings_initialized, grasses_initialized=self.grasses_initialized,
                    static_grass_source='client installed mapper; no server notification',
                    lifecycle=self.lifecycle.snapshot() if self.lifecycle else None, persisted=False)

    def close(self):
        if self.combat is not None and not self.shared_lifecycle:
            self.combat.close()
        self.combat = None
        if self.lifecycle is not None and not self.shared_lifecycle:
            self.lifecycle.close()
        self.lifecycle = None
        self.heroes.clear()
        self.buildings.clear()
        self.grasses.clear()
        self.buildings_initialized = self.grasses_initialized = False
        self.roster_shells = False
