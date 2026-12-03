"""OD-A1 approved ordered selection (``mapper.Aggregate``) for 7K-1A consumers.

Production port of analysis/phase7k0b-native-contracts/selection_model_v8.py and
selection_shapes_v9.py (GX within the asserted domain of DOMAIN_PROPOSAL_v11.md, owner
acceptance OWNER_ACCEPTANCE_v11.md). Outside that domain every call raises UnsupportedCombat.
"""
import math
import hashlib
from pathlib import Path

from .collision import MapGrid, f32, native_sincos
from .building_entities import DATA as BUILDING_DATA
from .mapper import DATA as MAP_DATA

UNIT_CELL, BUILDING_CELL = 50, 100
UNIT_CAP, BUILDING_CAP = 256, 128
POOL_CAPACITY = 1024
MEASURED_UNIT_RADIUS = 5.5
EPSILON = f32(1e-6)
TWO_PI32, PI32, TEN_PI32 = f32(2 * math.pi), f32(math.pi), f32(10 * math.pi)
HOSTILE, FRIENDLY, BOTH = 'hostile', 'friendly', 'both'


def _unsupported(reason):
    from .combat_damage import UnsupportedCombat
    raise UnsupportedCombat(reason)


def bucket(x, z):
    return ((x * 0x466f45d) ^ (z * 0x127409f)) & 255


def cells(x, z, radius, cell):
    scale = f32(1 / cell)
    x0, x1 = math.floor(f32(f32(x - radius) * scale)), math.floor(f32(f32(x + radius) * scale))
    z0, z1 = math.floor(f32(f32(z - radius) * scale)), math.floor(f32(f32(z + radius) * scale))
    return [(ix, iz) for iz in range(z0, z1 + 1) for ix in range(x0, x1 + 1)]


class SpatialHash:
    def __init__(self, cell):
        self.cell = cell
        self.chains = {}
        self.entries = 0

    def insert(self, guid, x, z, radius):
        covered = cells(x, z, radius, self.cell)
        if self.entries + len(covered) > POOL_CAPACITY:
            _unsupported('native hash pool overflow is outside the approved domain')
        for ix, iz in covered:
            self.chains.setdefault(bucket(ix, iz), []).insert(0, guid)
        self.entries += len(covered)

    def remove(self, guid, x, z, radius):
        for ix, iz in cells(x, z, radius, self.cell):
            chain = self.chains.get(bucket(ix, iz), [])
            if guid in chain:
                chain.remove(guid)
                self.entries -= 1

    def traverse(self, x, z, radius, member, cap):
        found = []
        for ix, iz in cells(x, z, radius, self.cell):
            for guid in self.chains.get(bucket(ix, iz), []):
                if member(guid) and guid not in found:
                    if len(found) >= cap:
                        return found
                    found.append(guid)
        return found


def changed(old, new):
    if old == new:
        return False
    return f32(abs(f32(old - new))) > f32(f32(abs(old) + 1.0) * EPSILON)


def fan_angle(dx, dz):
    angle = f32(math.atan2(dz, dx))
    if angle < 0:
        angle = f32(angle + 2 * math.pi)
    return angle if angle <= TEN_PI32 else TWO_PI32


def inside(kind, entry, center, a, b, angle):
    x, z, pad = entry
    cx, cz = center
    if kind in ('circle', 'fan'):
        dx, dz = f32(cx - x), f32(cz - z)
        limit = f32(a + pad)
        if f32(f32(dx * dx) + f32(dz * dz)) > f32(limit * limit):
            return False
        if kind == 'circle':
            return True
        theta = b if b <= TEN_PI32 else TWO_PI32
        diff = f32(f32(theta) - fan_angle(f32(x - cx), f32(z - cz)))
        while diff <= -PI32:
            diff = f32(diff + TWO_PI32)
        while diff > PI32:
            diff = f32(diff - TWO_PI32)
        return abs(diff) <= f32(angle)
    co, si = native_sincos(angle)
    dx, dz = f32(x - cx), f32(z - cz)
    local_x = f32(f32(dx * co) + f32(dz * si))
    local_z = f32(f32(-dx * si) + f32(dz * co))
    return abs(local_x) <= f32(a + pad) and abs(local_z) <= f32(b + pad)


def distance_heap(order, positions, center):
    def key(guid):
        x, z = positions[guid]
        dx, dz = f32(x - center[0]), f32(z - center[1])
        return f32(f32(dx * dx) + f32(dz * dz))

    heap = []
    for guid in order:
        index = len(heap)
        heap.append(guid)
        while index:
            parent = (index - 1) // 2
            if key(guid) >= key(heap[parent]):
                break
            heap[index] = heap[parent]
            index = parent
        heap[index] = guid
    result = []
    while heap:
        result.append(heap[0])
        last = heap.pop()
        if not heap:
            break
        index = 0
        while index * 2 + 1 < len(heap):
            child = index * 2 + 1
            if child + 1 < len(heap) and key(heap[child + 1]) < key(heap[child]):
                child += 1
            if key(heap[child]) > key(last):
                break
            heap[index] = heap[child]
            index = child
        heap[index] = last
    return result


class SelectionIndex:
    """Native-equivalent unit/building registrations and the per-Update rehash lifecycle."""

    def __init__(self):
        root = next(row for row in MAP_DATA['maps'] if row['layer'] == 0)
        path = Path(__file__).resolve().parents[2] / 'analysis/phase7c9-collision-replication/private/maps' / root['file']
        if hashlib.sha256(path.read_bytes()).hexdigest() != root['sha256']:
            _unsupported('selection root map provenance mismatch')
        self.root_grid = MapGrid.load(path)
        self.building_catalog = {row['mapper']['id']: row['mapper'] for row in BUILDING_DATA['buildings']}
        self.units, self.buildings, self.factions = {}, {}, {}
        self.unit_hash, self.building_hash = SpatialHash(UNIT_CELL), SpatialHash(BUILDING_CELL)

    def add_building(self, guid, faction, x, z, model_radius, shape='circle'):
        if shape != 'circle':
            _unsupported('OBB buildings are outside the approved domain')
        row = self.building_catalog.get(guid)
        if (guid in self.buildings or len(self.buildings) >= BUILDING_CAP or row is None
                or (faction, x, z, model_radius) !=
                (row['faction'], row['x'], row['z'], row['model_radius'])):
            _unsupported('selection requires original circle building registrations')
        entry = (f32(x), f32(z), f32(model_radius))
        self.building_hash.insert(guid, *entry)
        self.buildings[guid] = entry
        self.factions['b', guid] = faction

    def add_unit(self, guid, faction, x, z, model_radius):
        if model_radius != MEASURED_UNIT_RADIUS:
            _unsupported('unit model radius %s is outside the approved domain' % model_radius)
        if guid in self.units:
            _unsupported('duplicate unit registration')
        entry = (f32(x), f32(z), f32(model_radius))
        if not all(math.isfinite(v) for v in entry):
            _unsupported('non-finite selection position')
        self.unit_hash.insert(guid, *entry)
        self.units[guid] = entry
        self.factions['u', guid] = faction

    def remove_unit(self, guid):
        self.unit_hash.remove(guid, *self.units.pop(guid))
        self.factions.pop(('u', guid), None)

    def transport(self, guid, x, z):
        """``SimpleTransport``-style direct setter: immediate rehash."""
        old = self.units[guid]
        self.unit_hash.remove(guid, *old)
        self.units[guid] = (f32(x), f32(z), old[2])
        self.unit_hash.insert(guid, *self.units[guid])

    def update(self, positions):
        """One map Update: rehash moved units in unit-id order (``a2e05c``)."""
        snapshot = dict(self.units)
        for guid, (x, z) in positions.items():
            self.units[guid] = (f32(x), f32(z), self.units[guid][2])
        for guid in sorted(self.units):
            old, new = snapshot[guid], self.units[guid]
            if any(changed(a, b) for a, b in zip(old, new)):
                self.unit_hash.remove(guid, *old)
                self.unit_hash.insert(guid, *new)

    def aggregate(self, kind, x, z, a, b, angle, caster_faction, mode):
        """``mapper.Aggregate`` with type nibble 15, DIST_SORT and no IS_SIGHT/MODEL_RADIUS."""
        if kind not in ('circle', 'rectangle', 'fan'):
            _unsupported('shape %s is outside the approved domain' % kind)
        if kind == 'fan' and (b < -TEN_PI32 or b > TEN_PI32):
            _unsupported('fan heading outside [-10pi, 10pi]')
        center = (f32(x), f32(z))
        a, b, angle = f32(a), f32(b), f32(angle)
        if not all(math.isfinite(v) for v in (*center, a, b, angle)):
            _unsupported('non-finite selection query')
        if not self.root_grid.clear(*center):
            _unsupported('selection centre outside measured clear root cells')
        if set(self.buildings) != set(self.building_catalog):
            _unsupported('selection requires the complete original building registry')
        if kind == 'rectangle':
            radius = f32(math.sqrt(f32(f32(a * a) + f32(b * b))))
        else:
            radius = f32(a + 10.) if kind == 'fan' else a
        if mode == HOSTILE:
            keep = lambda faction: faction != caster_faction
        elif mode == FRIENDLY:
            keep = lambda faction: faction == caster_faction
        elif mode == BOTH:
            keep = lambda faction: True
        else:
            _unsupported('faction mode %s' % mode)
        units = self.unit_hash.traverse(center[0], center[1], radius, lambda g: keep(self.factions['u', g])
                                        and inside(kind, self.units[g], center, a, b, angle), UNIT_CAP)
        buildings = self.building_hash.traverse(center[0], center[1], radius, lambda g: keep(self.factions['b', g])
                                                and inside(kind, self.buildings[g], center, a, b, angle),
                                                BUILDING_CAP)
        positions = {g: self.units[g][:2] for g in units}
        positions.update({g: self.buildings[g][:2] for g in buildings})
        return self._tagged(units, buildings, positions, center)

    @staticmethod
    def _tagged(units, buildings, positions, center):
        order = distance_heap(units + buildings, positions, center)
        unit_set = set(units)
        if unit_set & set(buildings):
            _unsupported('unit and building GUIDs collide')
        return [('unit' if g in unit_set else 'building', g) for g in order]
