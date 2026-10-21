"""Source-backed delay-show and tower-cure lifecycle; no attacks or damage simulation."""
from copy import deepcopy
from dataclasses import asdict
import json
import math
from pathlib import Path
from threading import RLock

import msgpack

from .building_lifecycle import BUILDING, cure_position, match_placements, release, tower_cure_positions
from .hero_select import notify_frame
from .runtime_guids import RuntimeGuids

DATA = json.loads(Path(__file__).with_name('lifecycle_data.json').read_text())
STARTUP = json.loads(Path(__file__).with_name('startup_data.json').read_text())
TOWERS = frozenset((631, 632, 633))


def unit_ref(guid):
    return msgpack.ExtType(43, str(guid).encode()) if guid is not None else None


class BuildingEntities:
    def __init__(self, buildings, placements, *, now=0, is_autocard=False, guids=None):
        catalog = DATA['buildings']
        matched = match_placements(catalog, placements)
        tower_cure_positions(catalog, placements)
        expected = {b['mapper']['id']: b for b in catalog}
        if len(buildings) != len(expected) or {b['guid'] for b in buildings} != set(expected):
            raise ValueError('runtime building identities do not match catalog')
        for b in buildings:
            source = expected[b['guid']]
            m = source['mapper']
            if (b['unit_id'], b['faction'], b['map_building_id'], b['x'], b['z'], b['yaw']) != (
                    source['unit_id'], m['faction'], source['map_id'], round(m['x'], 2),
                    round(m['z'], 2), round(m['o'], 2)):
                raise ValueError('runtime building does not match source placement')
        self.lock = RLock()
        self.units = {b['guid']: dict(b, is_dead=False) for b in buildings}
        self.templates = DATA['unit_templates']
        # Phase 7I-1 authoritative building HP, initialised from the same pinned startup
        # template the client received (``base[2]`` is HP x 100, the hero convention).
        self.hp = {b['guid']: STARTUP['unit_templates'][str(b['unit_id'])]['base']['2'] / 100.0
                   for b in buildings}
        self.mapper_buildings = {guid: deepcopy(b['mapper']) for guid, b in expected.items()}
        self.catalog = expected
        self.delay = {}
        if not is_autocard:
            for b, p in matched:
                if p.get('delay_show_time'):
                    self.delay[b['mapper']['id']] = dict(
                        due=now + p['delay_show_time'] * 1000, remaining={1, 2} - {p['faction']},
                        distance=p.get('delay_show_distance', 800) * .1, timer_done=False)
        self.cures = {}
        self.building_spell_dict = {}
        self.on_building_die = None
        self.building_die_subscribers = []
        self.combat_attackers = {}
        self.events = []
        self.pending_delete = []
        self.effects = []
        self.guids = guids if guids is not None else RuntimeGuids()
        self.tick = now
        self.closed = False

    def start_frame(self):
        return notify_frame([(guid, d['due'] - self.tick) for guid, d in self.delay.items()], 350)

    def _emit(self, name, frame, faction=None):
        self.events.append((faction, name, frame))

    def _create_cure(self, tower_id):
        if self.catalog[tower_id]['sub_type'] != 631 or tower_id in self.cures:
            return
        tower = self.units.get(tower_id)
        if tower is None:
            return
        position = cure_position(self.mapper_buildings[tower_id])
        from .static_world import unit_frame
        guid = self.guids.allocate()
        record = dict(guid=guid, unit_id=4999, faction=position['faction'], actor_guid=0,
                      x=round(position['x'], 2), z=round(position['z'], 2),
                      yaw=round(position['o'], 2), is_dead=False)
        frame = unit_frame(record, DATA['unit_templates'])
        m = DATA['cure']
        self.mapper_buildings[guid] = dict(id=guid, x=position['x'], z=position['z'],
            o=position['o'], faction=position['faction'], radius=0.0,
            sight_day=m['sight'], sight_night=m['sight'], model_radius=m['model_radius'],
            tile_id=0, shape='circle', obstacle_class=10 if position['faction'] == 1 else 11,
            unobstructed_sight=False)
        self.units[guid] = record
        self.cures[tower_id] = guid
        self._emit('NotifyCreateUnit', frame)

    def _show(self, guid, factions):
        # Validate before changing audience or emitting any part of the transition.
        if self.catalog[guid]['sub_type'] == 631 and guid not in self.cures and guid in self.units:
            cure_position(self.mapper_buildings[guid])
        for faction in sorted(factions):
            self._emit('NotifyBuildingStopDelayShow', notify_frame((guid,), 351), faction)
        self._create_cure(guid)

    def advance(self, now, heroes=()):
        with self.lock:
            if self.closed:
                raise ValueError('building lifecycle is closed')
            if type(now) is not int or now < 0:
                raise ValueError('invalid lifecycle clock')
            if now <= self.tick:
                return
            self.tick = now
            pending, self.pending_delete = self.pending_delete, []
            for due, guid in pending:
                if due > now:
                    self.pending_delete.append((due, guid))
                    continue
                self._emit('NotifyDelUnit', notify_frame(unit_ref(guid), 249))
                self.units.pop(guid, None)
            for guid, delay in self.delay.items():
                if delay['timer_done']:
                    continue
                if now >= delay['due']:
                    self._show(guid, delay['remaining'] | {self.catalog[guid]['mapper']['faction']})
                    delay['remaining'].clear()
                    delay['timer_done'] = True
                    continue
                m = self.mapper_buildings[guid]
                for hero in heroes:
                    if (hero.get('is_dead') or hero.get('unit_type', 1) != 1
                            or hero['faction'] not in delay['remaining']):
                        continue
                    if math.hypot(hero['x'] - m['x'], hero['z'] - m['z']) <= delay['distance']:
                        self._show(guid, {hero['faction']})
                        delay['remaining'].discard(hero['faction'])

    def frames_since(self, cursor, faction):
        with self.lock:
            if faction not in (1, 2) or not 0 <= cursor <= len(self.events):
                raise ValueError('invalid lifecycle recipient')
            return len(self.events), [(name, frame) for audience, name, frame in self.events[cursor:]
                                     if audience is None or audience == faction]

    def events_since(self, cursor):
        """Unfiltered copy for the match journal: (audience faction or None, name, frame)."""
        with self.lock:
            if type(cursor) is not int or not 0 <= cursor <= len(self.events):
                raise ValueError('invalid lifecycle event cursor')
            return len(self.events), list(self.events[cursor:])

    def hp_max(self, guid):
        """The pinned maximum HP of one building (``base[2] / 100``)."""
        return STARTUP['unit_templates'][str(self.units[guid]['unit_id'])]['base']['2'] / 100.0

    def register_tower_spell(self, tower_id, spell_id):
        """Accept the tower-spell ownership hook without running targeting or attacks."""
        with self.lock:
            source = self.catalog.get(tower_id)
            if (source is None or source['sub_type'] not in TOWERS | {61, 64}
                    or not spell_id or spell_id != source['tower_spell']
                    or tower_id not in self.units or self.units[tower_id]['is_dead']):
                raise ValueError('invalid source tower-spell association')
            self.building_spell_dict[tower_id] = spell_id

    def remove(self, identity):
        if identity in self.catalog:
            raise ValueError('static building removal is teardown-only')
        return self.mapper_buildings.pop(identity, None) is not None

    def _death_remove(self, guid, attacker, sub_type, gold_infos=None, exp_infos=None):
        unit = self.units[guid]
        mapper = self.mapper_buildings[guid]
        mapper['sight_day'] = mapper['sight_night'] = 0
        effect = release(self, guid, BUILDING, sub_type, mapper['radius'])
        unit['is_dead'] = True
        self.effects.append(dict(guid=guid, tick=self.tick, **asdict(effect)))
        self._emit('NotifyUnitDie', notify_frame(unit_ref(attacker), unit_ref(guid),
                   False, gold_infos, exp_infos, True, False, False, False, 248))
        self.pending_delete.append((self.tick + 1, guid))

    def kill_tower(self, tower_id, attacker=None, *, gold_infos=None, exp_infos=None):
        """Lifecycle transition for a future damage caller or an opt-in analysis trigger."""
        if self.catalog.get(tower_id, {}).get('sub_type') not in TOWERS:
            raise ValueError('only catalog tower lifecycle is supported')
        return self._kill_building(tower_id, attacker, gold_infos, exp_infos)

    def kill_base(self, base_id, attacker, *, gold_infos=None, exp_infos=None):
        if self.catalog.get(base_id, {}).get('sub_type') != 61:
            raise ValueError('only catalog base lifecycle is supported')
        return self._kill_building(base_id, attacker, gold_infos, exp_infos)

    def _kill_building(self, tower_id, attacker, gold_infos, exp_infos):
        with self.lock:
            source = self.catalog.get(tower_id)
            if self.closed or source is None or source['sub_type'] not in TOWERS | {61}:
                raise ValueError('only catalog tower lifecycle is supported')
            tower = self.units.get(tower_id)
            if tower is None or tower['is_dead']:
                return False
            if attacker is not None and attacker not in self.units and attacker not in range(11, 21):
                unit = self.combat_attackers.get(attacker)
                if (unit is None or unit.guid != attacker or unit.unit_type != 4
                        or unit.faction not in (1, 2) or unit.faction == tower['faction']):
                    raise ValueError('unknown lifecycle attacker')
            tower['is_dead'] = True
            spell = self.building_spell_dict.pop(tower_id, None)
            if spell and source['sub_type'] == 631:
                cure = self.cures.pop(tower_id, None)
                if cure is not None:
                    self._death_remove(cure, tower_id, 73)
                    self._emit('NotifyShowTowerCureCd', notify_frame([cure], False, True, 362))
            if self.on_building_die is not None:
                self.on_building_die(tower_id)
            for callback in self.building_die_subscribers:
                callback(tower_id)
            self._death_remove(tower_id, attacker, source['sub_type'], gold_infos, exp_infos)
            if source['sub_type'] == 61:
                self.pending_delete = [(tick, guid) for tick, guid in self.pending_delete
                                       if guid != tower_id]
            return True

    def snapshot(self):
        with self.lock:
            return dict(delay_count=len(self.delay), timers_completed=sum(d['timer_done'] for d in self.delay.values()),
                        cures=dict(self.cures), units=deepcopy(list(self.units.values())),
                        mapper_buildings=deepcopy(list(self.mapper_buildings.values())),
                        effects=deepcopy(self.effects), event_count=len(self.events), persisted=False)

    def close(self):
        with self.lock:
            self.closed = True
            self.units.clear()
            self.building_die_subscribers.clear()
            self.mapper_buildings.clear()
            self.delay.clear()
            self.cures.clear()
            self.building_spell_dict.clear()
            self.combat_attackers = {}
            self.events.clear()
            self.pending_delete.clear()
            self.effects.clear()
