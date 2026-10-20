"""INFERRED radius eligibility with the measured faction AOI lifecycle."""
import math

from .wave_spawn import DATA


class WaveSight:
    REFRESH_MS = 100
    FADE_MS = 350

    def __init__(self, combat):
        self.combat = combat
        self.masks = {}
        self.last_seen = {}
        self.next_refresh = 0

    def eligible(self, faction, unit):
        if faction == unit.faction:
            return True
        owner = self.combat
        for observer in (*owner.heroes.values(), *owner.wave_units.values()):
            if (observer.faction != faction or observer.is_dead or observer.health <= 0
                    or observer.layer != unit.layer):
                continue
            radius = (DATA['hero_sight'][str(observer.unit_id)]
                      if observer.unit_type == 1 else observer.sight)
            if math.hypot(observer.x - unit.x, observer.z - unit.z) <= radius:
                return True
        if owner.towers is not None:
            buildings = owner.towers.buildings
            for guid, record in buildings.units.items():
                if record['faction'] != faction or record.get('is_dead'):
                    continue
                mapper = buildings.mapper_buildings.get(guid) or {}
                radius = float(mapper.get('sight_day') or 0)
                if math.hypot(record['x'] - unit.x, record['z'] - unit.z) <= radius:
                    return True
        return False

    def register(self, unit, now):
        mask = {f for f in (1, 2) if self.eligible(f, unit)}
        self.masks[unit.guid] = mask
        for faction in mask:
            self.last_seen[unit.guid, faction] = now
        return [f in mask for f in (1, 2)]

    def visible(self, faction, unit):
        if unit.guid in self.masks:
            return faction in self.masks[unit.guid]
        return self.eligible(faction, unit)

    def advance(self, now):
        if now < self.next_refresh:
            return
        self.next_refresh = now + self.REFRESH_MS
        for guid, unit in self.combat.wave_units.items():
            if unit.is_dead:
                continue
            mask = self.masks[guid]
            for faction in (1, 2):
                if self.eligible(faction, unit):
                    self.last_seen[guid, faction] = now
                    if faction not in mask:
                        mask.add(faction)
                        self.combat.ai_movement.set_visibility(guid, faction, True)
                elif faction in mask and now - self.last_seen[guid, faction] >= self.FADE_MS:
                    mask.remove(faction)
                    self.combat.ai_movement.set_visibility(guid, faction, False)

    def remove(self, guid):
        self.masks.pop(guid, None)
        for key in list(self.last_seen):
            if key[0] == guid:
                del self.last_seen[key]

    def close(self):
        self.masks.clear()
        self.last_seen.clear()
