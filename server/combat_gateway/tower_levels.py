"""Source map-unit level timer and building attribute coroutine on the match clock."""
from types import SimpleNamespace

from .hero_attributes import AttrMod
from .hero_select import notify_frame
from .pregame import DATA as PREGAME


class TowerLevels:
    def __init__(self, towers):
        self.towers = towers
        self.current_map_level = 0
        self.start_salary_tick = -1
        self.combat_vx_time = PREGAME['combat_vx_time']
        self.levels = {}
        self.mods = {}
        self.pending = []
        for guid in towers.buildings.units:
            proto = towers.pinned(guid)
            if proto is not None:
                self.levels[guid] = proto['base_level']
                self.mods[guid] = {key:AttrMod(value) for key, value in self.values(proto, proto['base_level']).items()}

    @staticmethod
    def values(proto, level):
        from .tower_combat import calc_lambda
        carrier = SimpleNamespace(level=level)
        return {key:calc_lambda(node, carrier) for key, node in proto['attr_lambda'].items()}

    def update(self, now):
        level = int((now - self.start_salary_tick - 10000 - self.combat_vx_time) / 30000.0)
        if level <= self.current_map_level:
            return
        if level <= 50:
            self.current_map_level = level
            self.towers.combat.events.append(('NotifyMonsterLevelUp', notify_frame(level, 267)))
            self._run(self._buildings(level), now)

    def _buildings(self, add_level):
        count = 0
        # These integer GUIDs occupy distinct CPython2 dict slots, hence ascending order.
        for guid in sorted(self.towers.spells):
            unit = self.towers.buildings.units.get(guid)
            if unit is None or unit['is_dead']:
                continue
            proto = self.towers.pinned(guid)
            level = proto['base_level'] + add_level
            self.levels[guid] = min(level, 50)
            if level > 50:
                continue
            count += 1
            if count >= 5:
                count = 0
                yield 1
            for attr, value in self.values(proto, self.levels[guid]).items():
                self.mods[guid][attr].org = value
                self.towers.combat.economy.queue_mod(guid, attr)

    def _run(self, job, now):
        try:
            delay = next(job)
        except StopIteration:
            return
        self.pending.append((now + delay, job))

    def resume(self, now):
        jobs, self.pending = self.pending, []
        for due, job in jobs:
            if due <= now:
                self._run(job, now)
            else:
                self.pending.append((due, job))

    def close(self):
        for _, job in self.pending:
            job.close()
        self.pending.clear()
        self.levels.clear()
        self.mods.clear()
        self.towers = None
