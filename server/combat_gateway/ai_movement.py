"""Native-exact clear-segment fixture movement with explicit server visibility grants."""
from dataclasses import dataclass, field
import math

from .collision import f32, native_sincos
from .hero_select import notify_frame


@dataclass
class Mover:
    unit: object
    command: tuple = ()
    points: list = field(default_factory=list)
    target: int = 0
    heading: tuple | None = None
    moving: bool = False
    pending: bool = False
    viewers: dict = field(default_factory=dict)
    entering: set = field(default_factory=set)


class AIMovement:
    def __init__(self, combat):
        self.combat = combat
        self.movers = {}
        self.queued = []
        self.elapsed = 0
        self.consumed = 0

    def _unit(self, guid):
        owner = self.combat
        if owner.closed or owner.game_over or type(guid) is not int:
            return None
        unit = owner.units.get(guid)
        if (unit is not owner.target or unit is None or unit.is_dead or unit.unit_id != 4039
                or unit.layer != 0 or guid not in owner.mapper_units):
            return None
        return unit

    def _grid(self, unit):
        runtime = self.combat.runtime
        if runtime is not None:
            for lane in runtime.lanes.values():
                if lane.assets is not None:
                    return lane.assets.grid(unit.faction, unit.layer)
        return None

    def _mover(self, unit):
        if unit.guid not in self.movers:
            unit.x, unit.z, unit.yaw = f32(unit.x), f32(unit.z), f32(unit.yaw)
            self.movers[unit.guid] = Mover(unit)
        return self.movers[unit.guid]

    @staticmethod
    def _trim(points, pos):
        nearest = min(range(len(points)), key=lambda i: f32(sum(
            f32(f32(a - b) ** 2) for a, b in zip(points[i], pos))))
        if nearest + 1 < len(points):
            a, b = points[nearest:nearest + 2]
            if sum((a[i] - pos[i]) * (b[i] - a[i]) for i in (0, 1)) < 0:
                nearest += 1
        return list(points[nearest:])

    def move_path(self, guid, points):
        with self.combat.lock:
            unit = self._unit(guid)
            if unit is None or not isinstance(points, list) or not points:
                return False
            converted = []
            try:
                for point in points:
                    if (not isinstance(point, dict) or set(point) != {'x', 'z'}
                            or any(type(point[k]) not in (int, float) or not math.isfinite(point[k])
                                   for k in ('x', 'z'))):
                        return False
                    converted.append((f32(point['x']), f32(point['z'])))
            except (OverflowError, ValueError):
                return False
            grid = self._grid(unit)
            previous = (unit.x, unit.z)
            for point in converted:
                if grid is None or not grid.line_clear(previous, point):
                    return False
                previous = point
            trimmed = self._trim(converted, (unit.x, unit.z))
            if not grid.line_clear((unit.x, unit.z), trimmed[0]):
                return False
            mover = self._mover(unit)
            command = tuple(converted)
            if mover.moving and command == mover.command:
                return True
            mover.command, mover.target = command, 0
            mover.points = trimmed
            mover.moving, mover.pending, mover.heading = True, False, None
            self._emit(mover, self._walk(mover))
            self._mirror(mover)
            return True

    def stop(self, guid):
        with self.combat.lock:
            if self._unit(guid) is None:
                return False
            mover = self.movers.get(guid)
            if mover is not None and mover.moving:
                mover.moving, mover.pending = False, False
                self._emit(mover, self._stop(mover))
                self._mirror(mover)
            return True

    def grant_visibility(self, guid, observer_guid):
        with self.combat.lock:
            unit = self._unit(guid)
            if type(observer_guid) is not int:
                return False
            observer = self.combat.heroes.get(observer_guid)
            if (unit is None or observer is None
                    or not observer.human or observer.is_dead or observer.exclusive_owner is not None
                    or observer.faction == unit.faction):
                return False
            mover = self._mover(unit)
            if observer_guid in mover.viewers:
                return True
            already_visible = observer.faction in mover.viewers.values()
            mover.viewers[observer_guid] = observer.faction
            if already_visible:
                return True
            mover.entering.add(observer.faction)
            self.combat.event_factions[len(self.combat.events)] = observer.faction
            self.combat.events.append(('NotifyUnitSight', notify_frame(guid, observer.faction, 143)))
            return True

    def remove(self, guid):
        with self.combat.lock:
            self.movers.pop(guid, None)
            self.queued = [(f, r) for f, r in self.queued if r[0] != guid]

    def clear(self):
        with self.combat.lock:
            self.movers.clear()
            self.queued.clear()

    @staticmethod
    def _walk(mover):
        unit = mover.unit
        a = mover.points[mover.target]
        b = mover.points[min(mover.target + 1, len(mover.points) - 1)]
        return [unit.guid, 1, int(100 * unit.x), int(100 * unit.z),
                int(100 * a[0]), int(100 * a[1]), int(100 * b[0]), int(100 * b[1]), 2200]

    @staticmethod
    def _stop(mover):
        unit = mover.unit
        return [unit.guid, 2, int(100 * unit.x), int(100 * unit.z)]

    def _emit(self, mover, record):
        factions = {mover.unit.faction} | (set(mover.viewers.values()) - mover.entering)
        self.queued.extend((f, list(record)) for f in sorted(factions))

    def _mirror(self, mover):
        unit = mover.unit
        self.combat.mapper_units[unit.guid].update(x=unit.x, z=unit.z, moving=mover.moving)

    def step(self, delta):
        with self.combat.lock:
            if self.combat.closed or self.combat.game_over:
                return []
            self.elapsed += delta
            count = (self.elapsed - self.consumed) // 33
            self.consumed += count * 33
            for guid, mover in list(self.movers.items()):
                if self._unit(guid) is None:
                    self.remove(guid)
                    continue
                unit = mover.unit
                if mover.pending:
                    mover.pending, mover.heading = False, None
                    self._emit(mover, self._walk(mover))
                for _ in range(count):
                    if not mover.moving or mover.pending:
                        continue
                    tx, tz = mover.points[mover.target]
                    dx, dz = f32(tx - unit.x), f32(tz - unit.z)
                    if f32(f32(dx * dx) + f32(dz * dz)) < 1.0:
                        if mover.target + 1 < len(mover.points):
                            mover.target += 1
                            mover.pending = True
                        else:
                            mover.moving = False
                            self._emit(mover, self._stop(mover))
                        continue
                    if mover.heading is None:
                        angle = f32(math.atan2(dz, dx))
                        unit.yaw = f32(angle + math.tau) if angle < 0 else angle
                        mover.heading = native_sincos(unit.yaw)
                    co, si = mover.heading
                    distance = f32(f32(22.0) / 30)
                    unit.x = f32(unit.x + f32(co * distance))
                    unit.z = f32(unit.z + f32(si * distance))
                for faction in sorted(mover.entering):
                    self.queued.append((faction, [guid, 4, int(100 * unit.x), int(100 * unit.z), 1]))
                    self.queued.append((faction, self._walk(mover) if mover.moving else self._stop(mover)))
                mover.entering.clear()
                self._mirror(mover)
            by_faction = {}
            for faction, record in self.queued:
                by_faction.setdefault(faction, []).append(record)
            self.queued.clear()
            return sorted(by_faction.items())
