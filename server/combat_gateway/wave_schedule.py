"""Source event scheduling and creation-time soldier passives for continuous waves."""
from copy import deepcopy
import json
from pathlib import Path

from .hero_attributes import AttrMod

DATA = json.loads(Path(__file__).with_name('wave_schedule_data.json').read_text(encoding='utf-8'))


class SoldierAttributes:
    def __init__(self, attrs):
        self.mods = {name: AttrMod(value) for name, value in attrs.items()}

    def effective(self, name):
        mod = self.mods.get(name)
        return mod.result if mod else 0

    def matches(self, unit):
        return (unit.max_health == self.effective('max_health')
                and unit.attack_damage == self.effective('atk_damage')
                and unit.attack_speed == self.effective('atk_speed'))


class WaveSchedule:
    def __init__(self, waves):
        self.waves = waves
        self.level = 0
        self.next_time = min(row['due_ms'] for row in DATA['events'])
        self.events = {}
        self.triggers = {}
        self.pending_enhance = {}
        for row in DATA['events']:
            event = deepcopy(row)
            event['spawned'] = 0
            self.events[event['event_id']] = event
            if event.get('super_minion_trigger'):
                self.triggers.setdefault(event['super_minion_trigger'], []).append(event['event_id'])

    def push_due(self, now):
        if now < self.next_time:
            return
        complete = []
        for key, event in self.events.items():
            if event['due_ms'] > now:
                continue
            self.level = max(self.level, event['spawned'])
            event['spawned'] += 1
            event['last_due_ms'] = event['due_ms']
            queue = self.waves.queues[event['way_point_id'] - 1]
            (queue.appendleft if event['faction'] == 1 else queue.append)(event)
            self.waves.trace.append(dict(event='due', event_id=key, tick=now,
                due_ms=event['due_ms'], faction=event['faction'], way=event['way_point_id'],
                unit_id=event['unit_id'], level=min(self.level, 50)))
            if 0 < event['spawn_times'] <= event['spawned']:
                complete.append(key)
        for key in complete:
            del self.events[key]
        for event in self.events.values():
            if event['due_ms'] <= now:
                event['due_ms'] += event['spawn_diff'] * 1000
        self.next_time = min((row['due_ms'] for row in self.events.values()), default=float('inf'))

    def on_building_die(self, guid):
        combat = self.waves.combat
        unit_id = combat.towers.buildings.catalog[guid]['unit_id']
        for event_id in self.triggers.get(unit_id, ()):
            event = self.events.get(event_id)
            if event is not None:
                event['unit_id'] = event['super_minion_id']

    def tower_count(self, faction, way=None, *, tier3=False):
        towers = self.waves.combat.towers
        if towers is None:
            return 0
        count = 0
        for guid, record in towers.buildings.units.items():
            row = DATA['way_buildings'].get(str(record['unit_id']), {})
            if (record['faction'] == faction and not record['is_dead']
                    and (row.get('sub_type') == 633 if tier3 else row.get('waypoint_id') == way)):
                count += 1
        return count

    def on_create(self, unit, now, way):
        owner = self.waves.combat
        unit.waypoint_list_id = way
        unit.enhance_ratio = 1.0
        unit.reduce_ratio = 1.0
        unit.super_enhanced = unit.sub_type == 43 and self.tower_count(3 - unit.faction, tier3=True) == 0
        if unit.super_enhanced:
            from .building_entities import unit_ref
            from .hero_select import notify_frame
            from .match_economy import OPCODES
            for attr, ratio in (('max_health', .3), ('atk_damage', 1.0)):
                unit.attributes.mods[attr].add('pct', ratio)
                owner.economy.queue_mod(unit.guid, attr)
            unit.health = unit.max_health = unit.attributes.effective('max_health')
            unit.attack_damage = unit.attributes.effective('atk_damage')
            owner.events.append(('NotifyUnitHealth', notify_frame(unit_ref(unit.guid), unit.health,
                OPCODES['NotifyUnitHealth'])))
        self.pending_enhance[unit.guid] = now

    def advance_passives(self, now):
        owner = self.waves.combat
        for guid, created in list(self.pending_enhance.items()):
            if now <= created:
                continue
            del self.pending_enhance[guid]
            unit = owner.wave_units.get(guid)
            if unit is None or unit.is_dead or unit.health <= 0:
                continue
            faction = unit.faction
            buildings = self.tower_count(faction, unit.waypoint_list_id) - self.tower_count(3 - faction, unit.waypoint_list_id)
            economy = owner.economy
            levels = getattr(economy, 'hero_average_level_f%d' % faction) - getattr(economy, 'hero_average_level_f%d' % (3 - faction))
            if buildings < 1 and levels < 1:
                continue
            unit.enhance_ratio, unit.reduce_ratio = ((1.9, .7) if buildings >= 2 and levels >= 2
                else (1.2, .9) if buildings >= 1 and levels >= 1 else (1.1, .95))
            # EventComponent discards _OnTakeDamage's return; reduce_ratio never alters damage.

    def remove(self, guid):
        self.pending_enhance.pop(guid, None)

    def close(self):
        self.events.clear()
        self.triggers.clear()
        self.pending_enhance.clear()
