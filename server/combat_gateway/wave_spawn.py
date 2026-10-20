"""Source first-pass spawn queues. Later waves are deliberately capped."""
from collections import deque
from copy import deepcopy
import json
import math
from pathlib import Path

from .hero_select import notify_frame
from .building_entities import unit_ref

DATA = json.loads(Path(__file__).with_name('wave_data.json').read_text())


class WaveSpawn:
    def __init__(self, combat, *, max_waves=1):
        if type(max_waves) is not int or max_waves != 1:
            raise ValueError('only the source first wave is supported')
        self.combat = combat
        self.max_waves = max_waves
        self.events = list(DATA['events'])
        self.queues = [deque() for _ in range(3)]
        self.index = 0
        self.notified = set()
        self.trace = []
        self.direct_kill_damage = 0

    def push_due(self, now):
        for event in list(self.events):
            if now < event['due_ms']:
                continue
            queue = self.queues[event['way_point_id'] - 1]
            (queue.appendleft if event['faction'] == 1 else queue.append)(event)
            self.events.remove(event)
            self.trace.append(dict(event='due', event_id=event['event_id'], tick=now))

    def create_queued(self, now):
        for _ in range(3):
            queue = self.queues[self.index]
            self.index = (self.index + 1) % 3
            if queue:
                break
        else:
            return
        self.create(queue.pop(), now)
        if queue:
            self.create(queue.popleft(), now)

    def create(self, event, now):
        from .basic_attack import DATA as ATTACK
        from .combat_damage import SoldierState, _TowerAttributes
        owner = self.combat
        row = DATA['units'].get(str(event['unit_id']))
        if row is None or event['faction'] not in (1, 2) or event['way_point_id'] not in (1, 2, 3):
            raise ValueError('invalid wave event')
        attrs = row['attrs']
        x, rotation, z = event['pos']
        unit = SoldierState(owner.guids.allocate(), event['faction'], float(x), float(z),
                            -math.radians(rotation), unit_id=event['unit_id'],
                            sub_type=row['sub_type'], health=attrs['max_health'],
                            max_health=attrs['max_health'])
        unit.speed = attrs['speed']
        unit.sight = row['sight']
        unit.attack_sight = row['attack_sight']
        unit.attack_damage = attrs['atk_damage']
        unit.attack_speed = attrs['atk_speed']
        unit.atk_spell = row['atk1']
        unit.modifiers = dict(ATTACK['defaults'])
        unit.attributes = _TowerAttributes(unit.max_health, unit.attack_damage)
        unit.damage_made = unit.last_make_damage_tick = 0
        unit.enter_combat_status = False
        unit.is_tower = False
        unit.kill_soldier_cnt = unit.kill_any_unit_cnt = unit.destroy_building_count = 0
        unit.assist_building_count = 0
        owner.units[unit.guid] = owner.wave_units[unit.guid] = unit
        owner.mapper_units[unit.guid] = dict(x=unit.x, z=unit.z, layer=0, moving=False,
                                              radius=3, sight=unit.sight)
        visible = owner.wave_sight.register(unit, now)
        template = deepcopy(row['template'])
        base = {int(k): v for k, v in template['base'].items()}
        base[6] = {int(k): v for k, v in base[6].items()}
        mods = {int(k): v for k, v in template['mods'].items()}
        owner.events.append(('NotifyCreateUnit', notify_frame(unit.guid, unit.unit_id, unit.faction,
            unit.x, unit.z, round(unit.yaw, 2), visible, base, mods, False, 0, True,
            template['summoner_spells'], None, None, 0, None, 0, True, 0, True, 245)))
        key = unit.faction, unit.sub_type
        if key not in self.notified:
            self.notified.add(key)
            owner.events.append(('NotifySoldierEvent', notify_frame(unit_ref(unit.guid), 472)))
        if unit.sub_type == 42:
            self.direct_kill_damage = unit.attack_damage
        points = DATA['waypoints'][str(event['way_point_id'])]
        if unit.faction == 2:
            points = list(reversed(points))
        points = [dict(x=x, z=z) for x, z in points]
        unit.attack_trigger_guid = owner.guids.allocate()
        owner.soldier_ai.register(unit, points)
        self.trace.append(dict(event='create', event_id=event['event_id'], guid=unit.guid,
                               faction=unit.faction, way=event['way_point_id'], tick=now,
                               visible=visible))
        return unit

    def close(self):
        self.events.clear()
        for queue in self.queues:
            queue.clear()
