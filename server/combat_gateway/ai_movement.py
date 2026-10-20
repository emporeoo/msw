"""Exact fixture movement and bounded first-wave movement from ARM64 measurements."""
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
    snap_points: set = field(default_factory=set)
    chase_guid: int = 0
    chase_distance: float = 0
    repath_at: int = 0
    pending_emitted: bool = False
    chase_position: tuple | None = None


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
        wave = getattr(owner, 'wave_units', {}).get(guid)
        if (unit is wave and unit is not None and not unit.is_dead
                and unit.faction in (1, 2) and unit.layer == 0 and guid in owner.mapper_units):
            return unit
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
            if unit.guid in getattr(self.combat, 'wave_units', {}):
                sight = getattr(self.combat, 'wave_sight', None)
                for faction in getattr(sight, 'masks', {}).get(unit.guid, set()):
                    if faction != unit.faction:
                        self.movers[unit.guid].viewers[-faction] = faction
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
            wave = unit is getattr(self.combat, 'wave_units', {}).get(guid)
            trimmed = self._trim(converted, (unit.x, unit.z))
            snaps = set()
            if wave:
                routed = self._lane_route(unit, trimmed, grid)
                if routed is None:
                    return False
                trimmed, snaps = routed
            previous = (unit.x, unit.z)
            for point in trimmed if wave else converted:
                if grid is None or not grid.line_clear(previous, point):
                    return False
                previous = point
            if not grid.line_clear((unit.x, unit.z), trimmed[0]):
                return False
            mover = self._mover(unit)
            command = tuple(converted)
            if mover.moving and command == mover.command:
                return True
            mover.command, mover.target = command, 0
            mover.points = trimmed
            mover.snap_points, mover.chase_guid = snaps, 0
            mover.pending_emitted = False
            mover.moving, mover.pending, mover.heading = True, False, None
            self._emit(mover, self._walk(mover))
            self._mirror(mover)
            return True

    @staticmethod
    def _lane_route(unit, points, grid):
        if grid is None:
            return None
        result, snaps = [], set()
        previous = (unit.x, unit.z)
        # These are the measured ARM64 way-2 obstacle corners, not a general pathfinder.
        corners = {(-275., -275.): (-302., -278.), (275., 275.): (278., 302.),
                   (-351., -351.): (-302., -278.), (351., 351.): (278., 302.)}
        for point in points:
            if not grid.line_clear(previous, point):
                corner = corners.get(point)
                if (corner is None or not grid.line_clear(previous, corner)
                        or not grid.line_clear(corner, point)):
                    return None
                snaps.add(len(result))
                result.append(corner)
            result.append(point)
            previous = point
        return result, snaps

    def move_to(self, guid, x, z, distance=0):
        with self.combat.lock:
            unit = self._unit(guid)
            if (unit is None or any(type(v) not in (int, float) or not math.isfinite(v)
                                    for v in (x, z, distance)) or distance < 0):
                return False
            return self.move_path(guid, [dict(x=x, z=z)])

    def set_target(self, guid, target_guid, distance=0):
        with self.combat.lock:
            unit = self._unit(guid)
            if type(target_guid) is not int:
                return False
            target = self.combat.units.get(target_guid) or self.combat.heroes.get(target_guid)
            if (unit is None or target is None or target.is_dead or target.faction == unit.faction
                    or target.health <= 0 or target.layer != unit.layer or type(distance) not in (int, float)
                    or not math.isfinite(distance) or distance < 0):
                return False
            mover = self.movers.get(guid)
            if mover is not None and mover.chase_guid == target_guid and mover.moving:
                return True
            dx, dz = target.x - unit.x, target.z - unit.z
            length = math.hypot(dx, dz)
            # Native stationary-soldier chase stops at the two navigation radii (4 + 4).
            stop_distance = distance + 8.
            if length <= stop_distance:
                return self.stop(guid)
            scale = (length - stop_distance) / length
            if not self.move_path(guid, [dict(x=unit.x + dx * scale, z=unit.z + dz * scale)]):
                return False
            mover = self.movers[guid]
            mover.chase_guid, mover.chase_distance = target_guid, distance
            mover.chase_position = (target.x, target.z)
            mover.repath_at = self.elapsed + 300
            mover.snap_points = {0}
            return True

    def set_visibility(self, guid, faction, visible):
        with self.combat.lock:
            unit = self._unit(guid)
            if (unit is None or guid not in getattr(self.combat, 'wave_units', {})
                    or faction not in (1, 2) or type(visible) is not bool):
                return False
            if faction == unit.faction:
                return visible
            mover = self._mover(unit)
            present = faction in mover.viewers.values() or faction in mover.entering
            if visible and not present:
                mover.viewers[-faction] = faction
                mover.entering.add(faction)
            elif not visible and present:
                mover.viewers = {key: value for key, value in mover.viewers.items() if value != faction}
                mover.entering.discard(faction)
                self.queued.append((faction, [guid, 4, int(100 * unit.x), int(100 * unit.z), 0]))
            return True

    def stop(self, guid):
        with self.combat.lock:
            if self._unit(guid) is None:
                return False
            mover = self.movers.get(guid)
            if mover is not None:
                mover.chase_guid = 0
            if mover is not None and mover.moving:
                mover.moving, mover.pending = False, False
                mover.chase_guid = 0
                self._emit(mover, self._stop(mover))
                self._mirror(mover)
            return True

    def grant_visibility(self, guid, observer_guid):
        with self.combat.lock:
            unit = self._unit(guid)
            if guid in getattr(self.combat, 'wave_units', {}):
                return False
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
        following = min(mover.target + 1, len(mover.points) - 1)
        if following in mover.snap_points and following + 1 < len(mover.points):
            following += 1
        b = mover.points[following]
        return [unit.guid, 1, int(100 * unit.x), int(100 * unit.z),
                int(100 * a[0]), int(100 * a[1]), int(100 * b[0]), int(100 * b[1]),
                int(100 * getattr(unit, 'speed', 22.))]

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
            order = {guid: i for i, guid in enumerate(self.combat.mapper_units)}
            for guid, mover in sorted(list(self.movers.items()), key=lambda item: order.get(item[0], -1)):
                if self._unit(guid) is None:
                    self.remove(guid)
                    continue
                unit = mover.unit
                if mover.chase_guid and self.elapsed >= mover.repath_at:
                    target_guid, distance = mover.chase_guid, mover.chase_distance
                    target = self.combat.units.get(target_guid) or self.combat.heroes.get(target_guid)
                    if target is None or target.is_dead:
                        self.stop(guid)
                    elif getattr(mover, 'chase_position', None) != (target.x, target.z):
                        mover.chase_guid = 0
                        self.set_target(guid, target_guid, distance)
                    mover.repath_at = self.elapsed + 300
                if mover.pending:
                    mover.pending, mover.heading = False, None
                    if not mover.pending_emitted:
                        self._emit(mover, self._walk(mover))
                    mover.pending_emitted = False
                for _ in range(count):
                    if not mover.moving or mover.pending:
                        continue
                    tx, tz = mover.points[mover.target]
                    dx, dz = f32(tx - unit.x), f32(tz - unit.z)
                    distance = f32(f32(getattr(unit, 'speed', 22.)) / 30)
                    if (mover.target in mover.snap_points
                            and f32(f32(dx * dx) + f32(dz * dz)) < max(1., f32(distance * distance))):
                        unit.x, unit.z = tx, tz
                        if mover.target + 1 < len(mover.points):
                            mover.target += 1
                            mover.pending, mover.heading, mover.pending_emitted = True, None, True
                            self._emit(mover, self._walk(mover))
                        else:
                            mover.moving, mover.chase_guid = False, 0
                            self._emit(mover, self._stop(mover))
                        break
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
