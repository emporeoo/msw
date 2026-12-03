"""Arithmetic candidates derived from ARM64 exports and probe registration inputs."""
import math
from server.combat_gateway.collision import f32, native_sincos


def ray(grid, start, heading):
    co, si = native_sincos(heading)
    endpoint = [f32(start[0] + f32(co * 2000000.)), f32(start[1] + f32(si * 2000000.))]
    delta = [f32(endpoint[i] - start[i]) for i in range(2)]
    lo = [grid.x_min + 1.5 * grid.cell_size, grid.z_min + 1.5 * grid.cell_size]
    hi = [grid.x_min + (grid.width - 1.5) * grid.cell_size,
          grid.z_min + (grid.height - 1.5) * grid.cell_size]
    t = min([(hi[i] - start[i]) / delta[i] if delta[i] > 0 else
             (lo[i] - start[i]) / delta[i] for i in range(2) if delta[i]])
    end = [f32(start[i] + delta[i] * t) for i in range(2)]
    index = grid.index(*start)
    z, x = divmod(index, grid.width)
    step_x = 1 if end[0] > start[0] else -1
    step_z = 1 if end[1] > start[1] else -1
    dx, dz = abs(f32(end[0] - start[0])), abs(f32(end[1] - start[1]))
    tx = f32(abs(grid.x_min + (x + (step_x > 0)) * grid.cell_size - start[0]) / dx) if dx else math.inf
    tz = f32(abs(grid.z_min + (z + (step_z > 0)) * grid.cell_size - start[1]) / dz) if dz else math.inf
    inc_x, inc_z = f32(grid.cell_size / dx) if dx else math.inf, f32(grid.cell_size / dz) if dz else math.inf
    previous = index
    for _ in range(grid.width + grid.height):
        index = z * grid.width + x
        if not (0 <= x < grid.width and 0 <= z < grid.height) or grid.cells[index] & 0xf0:
            px, pz = grid.center(previous)
            return dict(x=px, z=pz)
        previous = index
        if tx <= tz:
            x += step_x
            tx = f32(tx + inc_x)
        else:
            z += step_z
            tz = f32(tz + inc_z)
    raise ValueError('ray did not terminate')


def shape_members(row):
    spec = row['input']
    sx, sz, a, b, angle, _ = row['args']
    if spec['kind'] == 'fan':
        angle, b = b, angle
    co, si = native_sincos(angle if spec['kind'] == 'rectangle' else 0.)
    selected = []
    for point in row['points']:
        x, z = map(f32, point['requested'])
        dx, dz = f32(x - f32(sx)), f32(z - f32(sz))
        if spec['kind'] == 'rectangle':
            local_x = f32(f32(dx * co) + f32(dz * si))
            local_z = f32(f32(-dx * si) + f32(dz * co))
            inside = abs(local_x) <= a + 5.5 and abs(local_z) <= b + 5.5
        else:
            diff = angle - math.atan2(dz, dx)
            while diff <= -math.pi:
                diff += 2 * math.pi
            while diff > math.pi:
                diff -= 2 * math.pi
            inside = math.hypot(dx, dz) <= a + 5.5 and abs(diff) <= b
        if inside:
            selected.append(point['id'])
    return selected


def expression(row):
    e = row['expression']
    sx, sz = row['input']['start']
    co, si = native_sincos(e['orientation'])
    out = []
    for i in range(len(row['frames'])):
        elapsed = (i + 1) * 1000 // 30
        t = min(elapsed // 33 * 33 / 1000., e['duration'])
        distance = e['start_speed'] * t + e['acceleration'] * t * t / 2
        x, z = f32(sx + f32(distance * co)), f32(sz + f32(distance * si))
        events = []
        if i == 0:
            events.append((5, 2, sx, sz))
        if i <= 12:
            events.append((5, 3, x, z))
        if i == 12:
            events.append((5, 6, x, z))
        out.append(dict(x=x, z=z, events=events))
    return out


def force_destination(spec, grid):
    start = list(map(f32, spec['start']))
    theta, distance = spec['heading'], spec['distance']
    target = [f32(start[0] + math.cos(theta) * distance), f32(start[1] + math.sin(theta) * distance)]

    def delta(a, b):
        return [f32(b[i] - a[i]) for i in range(2)]

    def length_squared(v):
        return f32(f32(v[0] * v[0]) + f32(v[1] * v[1]))

    def heading(a, b):
        v = delta(a, b)
        length = f32(math.sqrt(length_squared(v)))
        v = [f32(c / length) for c in v]
        return math.atan2(v[1], v[0])

    hit = ray(grid, start, heading(start, target))
    p = [hit['x'], hit['z']]
    if math.hypot(p[0] - start[0], p[1] - start[1]) >= math.sqrt(length_squared(delta(start, target))):
        p = target
    if length_squared(delta(start, p)) >= length_squared(delta(start, target)) * .49:
        return p, 'ray-at-least-70-percent'
    v = delta(start, target)
    length = f32(math.sqrt(length_squared(v)))
    if not length:
        return p, 'zero-direction'
    v = [f32(c / length) for c in v]
    off = f32(spec['target_pos_offset'] * spec['yard_to_meter'])
    shift = [f32(-v[1] * off), f32(v[0] * off)]

    def side(sign):
        return ([f32(start[i] + sign * shift[i]) for i in range(2)],
                [f32(target[i] + sign * shift[i]) for i in range(2)])

    def blocked(a, b):
        hit = ray(grid, a, heading(a, b))
        d = delta(a, b)
        length = f32(math.sqrt(length_squared(d)))
        return (hit['x'] - a[0]) ** 2 + (hit['z'] - a[1]) ** 2 < length ** 2 - .5

    a, b = side(1)
    branch = 'positive-side'
    if blocked(a, b):
        a, b = side(-1)
        branch = 'negative-side'
        if blocked(a, b):
            return p, 'both-sides-blocked'
    if grid.clear(*target):
        return target, branch + '-target-clear'
    return b, branch
