"""Spatial-hash/min-heap candidate, derived after the v1 independent review."""
import math
from server.combat_gateway.collision import f32


def cells(x, z, radius, scale=f32(1 / 50)):
    x0, x1 = math.floor(f32(f32(x - radius) * scale)), math.floor(f32(f32(x + radius) * scale))
    z0, z1 = math.floor(f32(f32(z - radius) * scale)), math.floor(f32(f32(z + radius) * scale))
    return [(ix, iz) for iz in range(z0, z1 + 1) for ix in range(x0, x1 + 1)]


def bucket(x, z):
    return ((x * 0x466f45d) ^ (z * 0x127409f)) & 255


def query_order(registrations, center, radius, allowed, cell_size=50):
    buckets = {}
    scale = f32(1 / cell_size)
    for item in registrations:
        for x, z in cells(item['x'], item['z'], item['radius'], scale):
            buckets.setdefault(bucket(x, z), []).insert(0, item['id'])
    result = []
    for x, z in cells(center[0], center[1], radius, scale):
        for guid in buckets.get(bucket(x, z), []):
            if guid in allowed and guid not in result:
                result.append(guid)
    return result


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
