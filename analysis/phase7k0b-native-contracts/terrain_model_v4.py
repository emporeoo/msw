"""Root-map height and region candidates from read-only ARM64 implementations."""
from collections import deque
import hashlib
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from server.combat_gateway.collision import MapGrid, f32

MAP_SHA = '190000b02d3aa430010c21171dc2012355eca7ab6f0c7f589d94bd24073ae51e'


class RootTerrain:
    def __init__(self):
        path = ROOT / 'analysis/phase7c9-collision-replication/private/maps/5v5_marvel.map'
        data = path.read_bytes()
        assert hashlib.sha256(data).hexdigest() == MAP_SHA
        assert data[:4] == b'VANT' and struct.unpack_from('<i', data, 4)[0] == 5
        assert struct.unpack_from('<i', data, 0x24)[0] == 1
        self.xmin, self.zmin = struct.unpack_from('<2i', data, 8)
        nx, nz = struct.unpack_from('<2i', data, 0x1c)
        self.cell = struct.unpack_from('<f', data, 0x28)[0]
        self.scale = f32(1 / self.cell)
        self.width, self.height = struct.unpack_from('<2i', data, 0x2c)
        self.values = struct.unpack_from('<%dh' % (self.width * self.height), data, 96 + nx * nz)
        self.values = tuple(-10000 if v == -32767 else v for v in self.values)
        self.minimum = min(v for v in self.values if v != -10000)
        self.grid = MapGrid.load(path)

    def sample(self, x, z):
        x, z = f32(x), f32(z)
        ix = int(f32(f32(x - self.xmin) * self.scale))
        iz = int(f32(f32(z - self.zmin) * self.scale))
        dx = f32(f32(f32(x - f32(self.cell * ix)) - f32(self.xmin + self.cell * .5)) * self.scale)
        dz = f32(f32(f32(z - f32(self.cell * iz)) - f32(self.zmin + self.cell * .5)) * self.scale)
        ix, iz = max(0, min(ix, self.width - 1)), max(0, min(iz, self.height - 1))
        at = lambda a, b: self.values[b * self.width + a]
        if ix in (0, self.width - 1) or iz in (0, self.height - 1):
            return float(at(ix, iz))
        nx, nz = ix + (1 if dx >= 0 else -1), iz + (1 if dz >= 0 else -1)
        dx, dz = abs(dx), abs(dz)
        a, b, c, d = at(ix, iz), at(nx, iz), at(ix, nz), at(nx, nz)
        if -10000 in (a, b, c, d):
            return float(self.minimum)
        bottom = f32(a + f32(dx * f32(b - a)))
        top = f32(c + f32(dx * f32(d - c)))
        return f32(bottom + f32(dz * f32(top - bottom)))

    def regions(self):
        grid = self.grid
        regions = [0] * len(grid.cells)
        next_id = 0
        for index in range(len(regions)):
            if regions[index]:
                continue
            if grid.cells[index] >= 0x20:
                regions[index] = 0x7fff
                continue
            next_id += 1
            regions[index] = next_id
            queue = deque([index])
            while queue:
                current = queue.popleft()
                z, x = divmod(current, grid.width)
                for dx, dz in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                    nx, nz = x + dx, z + dz
                    if not (0 <= nx < grid.width and 0 <= nz < grid.height):
                        continue
                    other = nz * grid.width + nx
                    if not regions[other] and grid.cells[other] < 0x20:
                        regions[other] = next_id
                        queue.append(other)
        return regions
