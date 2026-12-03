"""Ordered-selection lifecycle candidate v8, derived from read-only ARM64 exports.

Static chain (sight-export-spatial-update-v8.json, sight-export-spatial-rehash-v8.json,
sight-export-aggregate-order.json):

- a2e92c inserts a unit into every covered cell (floor, z-major/x-minor) by prepending
  to the bucket chain; a2e7e0 removes the first matching entry per covered cell.
- a2e05c (map Update) snapshots every unit position/radius, runs movement (a60b54), then
  walks the unit map in key order and, for each unit whose x, z or radius changed by more
  than (|old| + 1) * 1e-6, removes it at the old position and reinserts it at the new one.
- a31eac collects at most 256 units (cell 50 hash) then at most 128 buildings (cell 100
  hash) in traversal order with the membership callback applied during collection, pushes
  each into one distance-squared min-heap in that order, and pops it.

Hypothesis labels name the alternatives v8 discriminates; nothing here is owner approved.
"""
import math

from server.combat_gateway.collision import f32

UNIT_CELL, BUILDING_CELL = 50, 100
UNIT_CAP, BUILDING_CAP = 256, 128
EPSILON = f32(1e-6)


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

    def insert(self, guid, x, z, radius):
        for ix, iz in cells(x, z, radius, self.cell):
            self.chains.setdefault(bucket(ix, iz), []).insert(0, guid)

    def remove(self, guid, x, z, radius):
        for ix, iz in cells(x, z, radius, self.cell):
            chain = self.chains.get(bucket(ix, iz), [])
            if guid in chain:
                chain.remove(guid)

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
    tolerance = f32(f32(abs(old) + 1.0) * EPSILON)
    return f32(abs(f32(old - new))) > tolerance


class World:
    """Unit and building registrations with the native hash lifecycle."""

    def __init__(self, update_order='key', transport='immediate'):
        self.units, self.buildings, self.registration = {}, {}, []
        self.unit_hash, self.building_hash = SpatialHash(UNIT_CELL), SpatialHash(BUILDING_CELL)
        self.update_order, self.transport_mode, self.pending = update_order, transport, {}

    def add_building(self, guid, x, z, model_radius):
        self.buildings[guid] = (f32(x), f32(z), f32(model_radius))
        self.building_hash.insert(guid, *self.buildings[guid])

    def add_unit(self, guid, x, z, model_radius=5.5):
        self.units[guid] = (f32(x), f32(z), f32(model_radius))
        self.registration.append(guid)
        self.unit_hash.insert(guid, *self.units[guid])

    def remove_unit(self, guid):
        self.unit_hash.remove(guid, *self.units.pop(guid))
        self.registration.remove(guid)

    def transport(self, guid, x, z):
        if self.transport_mode == 'immediate':
            old = self.units[guid]
            self.unit_hash.remove(guid, *old)
            self.units[guid] = (f32(x), f32(z), old[2])
            self.unit_hash.insert(guid, *self.units[guid])
        else:
            self.pending[guid] = (f32(x), f32(z))

    def update(self, positions=None):
        """One map Update; positions maps moved guids to their post-movement xz."""
        snapshot = dict(self.units)
        moves = dict(self.pending)
        moves.update(positions or {})
        self.pending = {}
        for guid, (x, z) in moves.items():
            self.units[guid] = (f32(x), f32(z), self.units[guid][2])
        order = sorted(self.units) if self.update_order == 'key' else list(self.registration)
        for guid in order:
            old, new = snapshot[guid], self.units[guid]
            if any(changed(a, b) for a, b in zip(old, new)):
                self.unit_hash.remove(guid, *old)
                self.unit_hash.insert(guid, *new)

    def circle(self, center, radius, hostile_units, hostile_buildings, buildings_first=False,
               unit_cap=UNIT_CAP):
        cx, cz = f32(center[0]), f32(center[1])

        def inside(entry, pad):
            x, z, r = entry
            dx, dz = f32(cx - x), f32(cz - z)
            limit = f32(f32(radius) + r) if pad else f32(radius)
            return f32(f32(dx * dx) + f32(dz * dz)) <= f32(limit * limit)

        units = self.unit_hash.traverse(cx, cz, radius, lambda g: g in hostile_units and
                                        inside(self.units[g], True), unit_cap)
        buildings = self.building_hash.traverse(cx, cz, radius, lambda g: g in hostile_buildings
                                                and inside(self.buildings[g], True), BUILDING_CAP)
        positions = {g: self.units[g][:2] for g in units}
        positions.update({g: self.buildings[g][:2] for g in buildings})
        order = buildings + units if buildings_first else units + buildings
        return distance_heap(order, positions, (cx, cz))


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
