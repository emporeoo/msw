"""Bounded static-grid reconstruction of the matched ARM64 mapper."""
from dataclasses import dataclass
from contextlib import nullcontext
import math
from pathlib import Path
import struct


def f32(value):
    return struct.unpack('<f', struct.pack('<f', value))[0]


def native_sincos(angle):
    # The client libm's float polynomial can differ by one ulp from rounded double trig.
    angle = f32(angle)
    quadrant = round(angle * 0.6366197723675814)
    x = math.fma(-quadrant, 1.5707963267948966, angle)
    z = x * x
    sine = math.fma(z * z * x,
        math.fma(z, -0.00019517298981385725, 0.008332178146138854),
        math.fma(z * x, -0.16666654943701084, x))
    cosine = math.fma(z * z * z,
        math.fma(z, 2.4390450703564542e-05, -0.001388676379437604),
        math.fma(z * z, 0.041666623324344516, math.fma(z, -0.49999999725108224, 1.)))
    return tuple(f32(value) for value in
                 ((cosine, sine), (-sine, cosine), (-cosine, -sine), (sine, -cosine))[quadrant % 4])


@dataclass
class MapGrid:
    x_min: float
    z_min: float
    cell_size: int
    width: int
    height: int
    cells: bytes
    search_limit: int = 32
    layer: int = 0
    revision: int = 0
    lock: object = None

    @classmethod
    def load(cls, path, layer=0):
        data = Path(path).read_bytes()
        if len(data) < 96 or data[:4] != b'VANT':
            raise ValueError('invalid mapper header')
        version, xmin, zmin, xmax, zmax, cell, nx, nz = struct.unpack_from('<8i', data, 4)
        if (version != 5 or not 0 < cell <= 100 or not 4 <= nx <= 4096 or not 4 <= nz <= 4096
                or xmax <= xmin or zmax <= zmin or 96 + nx * nz > len(data)):
            raise ValueError('unsupported mapper dimensions or version')
        if data[62] & 1:
            xmin += cell * .5
            zmin += cell * .5
        cells = bytearray(data[96:96 + nx * nz])
        for z in range(nz):
            for x in range(nx):
                if x < 2 or z < 2 or x >= nx - 2 or z >= nz - 2:
                    cells[z * nx + x] = 128
        return cls(xmin, zmin, cell, nx, nz, bytes(cells), layer=layer)

    def index(self, x, z):
        ix = int(f32(f32(x - self.x_min) * f32(1 / self.cell_size)))
        iz = int(f32(f32(z - self.z_min) * f32(1 / self.cell_size)))
        if not 0 <= ix < self.width or not 0 <= iz < self.height:
            return None
        return iz * self.width + ix

    def center(self, index):
        z, x = divmod(index, self.width)
        return (self.x_min + (x + .5) * self.cell_size,
                self.z_min + (z + .5) * self.cell_size)

    def clear(self, x, z):
        index = self.index(x, z)
        return index is not None and not self.cells[index] & 0xf0

    def line_clear(self, a, b):
        # Native smoothing walks grid crossings from the destination back to the source.
        ix = self.index(*b)
        stop = self.index(*a)
        if ix is None or stop is None:
            return False
        z, x = divmod(ix, self.width)
        end_z, end_x = divmod(stop, self.width)
        dx, dz = a[0] - b[0], a[1] - b[1]
        sx = 1 if dx > 0 else -1
        sz = 1 if dz > 0 else -1
        tx = ((self.x_min + (x + (sx > 0)) * self.cell_size - b[0]) / dx
              if dx else math.inf)
        tz = ((self.z_min + (z + (sz > 0)) * self.cell_size - b[1]) / dz
              if dz else math.inf)
        for _ in range(self.width + self.height):
            if self.cells[z * self.width + x] & 0xf0:
                return False
            if (x, z) == (end_x, end_z):
                return True
            if tx <= tz:
                x += sx
                tx += self.cell_size / abs(dx)
            else:
                z += sz
                tz += self.cell_size / abs(dz)
            if not 0 <= x < self.width or not 0 <= z < self.height:
                return False
        return False

    def grid_line_clear(self, a, b):
        z0, x0 = divmod(a, self.width)
        z1, x1 = divmod(b, self.width)
        if x0 > x1:
            x0, x1, z0, z1 = x1, x0, z1, z0
        dx, dz = x1 - x0, abs(z1 - z0)
        sz = 1 if z1 >= z0 else -1
        if dx >= dz:
            error = 2 * dz - dx
            for x in range(x0, x1 + 1):
                if self.cells[z0 * self.width + x] & 0xf0:
                    return False
                if error > 0:
                    z0 += sz
                    error -= 2 * dx
                error += 2 * dz
        else:
            error = 2 * dx - dz
            for z in range(z0, z1 + sz, sz):
                if self.cells[z * self.width + x0] & 0xf0:
                    return False
                if error > 0:
                    x0 += 1
                    error -= 2 * dz
                error += 2 * dx
        return True

    def steering_path(self, x, z, angle):
        start = self.index(x, z)
        if start is None or not self.clear(x, z):
            raise ValueError('mapper unit must start on walkable terrain')
        nz, nx = divmod(start, self.width)
        co, si = native_sincos(angle)
        def heuristic(index):
            iz, ix = divmod(index, self.width)
            projection = f32(f32((ix - nx) * co) + f32((iz - nz) * si))
            return int(f32(30 + f32(projection * -10)))

        costs, parents = {start: 0}, {start: None}
        scores, heap = {start: heuristic(start)}, [start]
        best = start

        def push(index):
            if index in heap:
                i = heap.index(index)
            else:
                i = len(heap)
                heap.append(index)
            while i > 0:
                parent = (i - 1) // 2
                if scores[heap[parent]] <= scores[index]:
                    break
                heap[i] = heap[parent]
                i = parent
            heap[i] = index

        steps = ((-1, 1, 14), (0, 1, 10), (1, 1, 14), (1, 0, 10),
                 (1, -1, 14), (0, -1, 10), (-1, -1, 14), (-1, 0, 10))
        while heap:
            cur = heap[0]
            last = heap.pop()
            if heap:
                i = 0
                while i * 2 + 1 < len(heap):
                    child = i * 2 + 1
                    if child + 1 < len(heap) and scores[heap[child + 1]] < scores[heap[child]]:
                        child += 1
                    heap[i] = heap[child]
                    i = child
                while i > 0:
                    parent = (i - 1) // 2
                    if scores[heap[parent]] <= scores[last]:
                        break
                    heap[i] = heap[parent]
                    i = parent
                heap[i] = last
            if heuristic(cur) <= 6:
                best = cur
                break
            iz, ix = divmod(cur, self.width)
            for dx, dz, cost in steps:
                tx, tz = ix + dx, iz + dz
                if not 0 <= tx < self.width or not 0 <= tz < self.height:
                    continue
                dest = tz * self.width + tx
                if dest == parents[cur] or self.cells[dest] & 0xf0:
                    continue
                if dx and dz and (self.cells[iz * self.width + tx] | self.cells[tz * self.width + ix]) & 0xf0:
                    continue
                g = costs[cur] + cost
                if dest in costs and costs[dest] <= g:
                    continue
                if dest not in costs and len(costs) >= self.search_limit:
                    continue
                costs[dest], parents[dest] = g, cur
                scores[dest] = g + heuristic(dest)
                push(dest)
                if heuristic(dest) < heuristic(best):
                    best = dest
        path = [best]
        while parents[path[-1]] is not None:
            path.append(parents[path[-1]])
        path.reverse()
        if len(path) == 1:
            return [self.center(best)]
        points, i = [], 0
        while i < len(path) - 1:
            j = i + 2
            while j < len(path) and path[i+1] - path[i] == path[j] - path[j-1]:
                j += 1
            if j < len(path) and self.grid_line_clear(path[i], path[j]):
                j += 1
                while j < len(path) and self.grid_line_clear(path[i], path[j]):
                    j += 1
            origin = (x, z) if i == 0 else self.center(path[i])
            j -= 1
            while j > i + 1 and not self.line_clear(origin, self.center(path[j])):
                j -= 1
            i = j
            points.append(self.center(path[i]))
        result, previous, distance = [], (x, z), 0
        for point in points:
            dx, dz = point[0] - previous[0], point[1] - previous[1]
            length = math.hypot(dx, dz)
            distance += length
            if distance > self.cell_size * 100:
                break
            deviation = math.degrees(math.acos(max(-1, min(1, (dx * co + dz * si) / length)))) if length else 0
            if any(length > self.cell_size * scale and deviation > degrees
                   for scale, degrees in ((2, 150), (4, 120), (8, 90))):
                break
            result.append(point)
            previous = point
        return result


class StaticMapper:
    def __init__(self, grid, x, z, speed):
        self.grid, self.x, self.z, self.speed = grid, f32(x), f32(z), speed
        self.path = []
        self.path_angle = None
        self.grid_revision = grid.revision

    def reset_trace(self):
        self.path.clear()
        self.path_angle = None

    def set_grid(self, grid):
        with grid.lock or nullcontext():
            self._set_grid(grid)

    def _set_grid(self, grid):
        self.grid = grid
        self.grid_revision = grid.revision
        self.reset_trace()
        xmin, zmin = grid.x_min + grid.cell_size * 1.5, grid.z_min + grid.cell_size * 1.5
        xmax = grid.x_min + (grid.width - 2.5) * grid.cell_size
        zmax = grid.z_min + (grid.height - 2.5) * grid.cell_size
        if not xmin <= self.x <= xmax or not zmin <= self.z <= zmax:
            cx, cz = (xmin + xmax) / 2, (zmin + zmax) / 2
            dx, dz = self.x - cx, self.z - cz
            scales = [1.]
            if dx:
                scales.append(((xmax if dx > 0 else xmin) - cx) / dx)
            if dz:
                scales.append(((zmax if dz > 0 else zmin) - cz) / dz)
            scale = min(scales)
            self.x, self.z = f32(cx + dx * scale), f32(cz + dz * scale)
        if grid.clear(self.x, self.z):
            return
        self._correct_position(16)

    def _correct_position(self, distance):
        grid = self.grid
        index = grid.index(self.x, self.z)
        if index is None:
            raise ValueError('mapper reparenting outside map')
        z, x = divmod(index, grid.width)
        for radius in range(1, int(distance / grid.cell_size) + 1):
            left, right = max(0, x - radius), min(grid.width - 1, x + radius)
            top, bottom = max(0, z - radius), min(grid.height - 1, z + radius)
            candidates = [(ix, top) for ix in range(left, right + 1)]
            candidates += [(ix, bottom) for ix in range(left, right + 1)]
            candidates += [(left, iz) for iz in range(top + 1, bottom)]
            candidates += [(right, iz) for iz in range(top + 1, bottom)]
            for ix, iz in candidates:
                index = iz * grid.width + ix
                if not grid.cells[index] & 0xf0:
                    self.x, self.z = grid.center(index)
                    return True
        return False

    def step(self, angle, delta_ms):
        if type(delta_ms) is not int or delta_ms < 0:
            raise ValueError('invalid mapper delta')
        with self.grid.lock or nullcontext():
            return self._advance(angle, delta_ms)

    def _advance(self, angle, delta_ms):
        if self.grid_revision != self.grid.revision:
            self.reset_trace()
            self.grid_revision = self.grid.revision
        angle = f32(angle)
        full, remainder = divmod(delta_ms, 33)
        for scale in [1.] * full + ([f32(remainder / 33)] if remainder else []):
            self._step(angle, f32(f32(f32(self.speed) / 30) * scale))
        return self.x, self.z

    def _step(self, angle, distance):
        if distance < .001:
            return
        grid = self.grid
        if not grid.clear(self.x, self.z):
            if not self._correct_position(1000):
                raise ValueError('no source-bounded walkable movement point')
        co, si = native_sincos(angle)
        if self.path_angle is None or abs(math.remainder(angle - self.path_angle, 2 * math.pi)) > math.radians(5):
            self.reset_trace()
            self.path_angle = angle
        lookahead = int(2 * grid.cell_size / distance) * (5 if grid.layer else 1)
        if not self.path:
            direct = all(grid.clear(f32(self.x + f32(co * f32(i * distance))),
                                    f32(self.z + f32(si * f32(i * distance))))
                         for i in range(1, max(1, lookahead) + 1))
            if direct:
                self.x = f32(self.x + f32(co * distance))
                self.z = f32(self.z + f32(si * distance))
                return
            self.path = grid.steering_path(self.x, self.z, angle)
        x, z = self.x, self.z
        while self.path and distance > .01:
            tx, tz = self.path[0]
            dx, dz = f32(tx - x), f32(tz - z)
            length = f32(math.sqrt(f32(f32(dx * dx) + f32(dz * dz))))
            if length < .01:
                if len(self.path) == 1:
                    self.reset_trace()
                    break
                x, z = tx, tz
                distance = max(0, f32(distance - length))
                self.path.pop(0)
                continue
            if length < distance:
                x, z = tx, tz
            else:
                ratio = f32(distance / length)
                x, z = f32(x + f32(ratio * dx)), f32(z + f32(ratio * dz))
            distance = max(0, f32(distance - length))
        if grid.clear(x, z):
            self.x, self.z = x, z
        else:
            self.reset_trace()
