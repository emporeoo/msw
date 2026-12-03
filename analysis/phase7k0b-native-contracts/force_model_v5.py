"""Independent source-arithmetic candidate, not an accepted geometry contract."""
import math
from server.combat_gateway.collision import f32, native_sincos
from reference_models_v1 import ray
from terrain_model_v4 import RootTerrain


def sub(a, b):
    return [f32(x - y) for x, y in zip(a, b)]


def squared(v):
    return f32(f32(f32(v[0] * v[0]) + f32(v[1] * v[1])) + f32(v[2] * v[2]))


def destination(spec, terrain):
    x, z = spec['start']
    start = [f32(x), terrain.sample(x, z), f32(z)]
    angle, distance = spec['heading'], spec['distance']
    tx, tz = f32(x + math.cos(angle) * distance), f32(z + math.sin(angle) * distance)
    target = [tx, terrain.sample(tx, tz), tz]

    def heading(a, b):
        d = sub(b, a)
        d[1] = 0.
        length = f32(math.sqrt(squared(d)))
        return math.atan2(f32(d[2] / length), f32(d[0] / length)), length

    theta, length = heading(start, target)
    hit = ray(terrain.grid, [start[0], start[2]], theta)
    reached = math.hypot(hit['x'] - start[0], hit['z'] - start[2]) >= length
    pos = target[:] if reached else [hit['x'], target[1], hit['z']]
    actual, requested = squared(sub(pos, start)), squared(sub(target, start))
    decision = dict(actual_squared=actual, requested_squared=requested,
                    planar_actual_squared=squared([pos[0]-start[0], 0., pos[2]-start[2]]),
                    planar_requested_squared=squared([target[0]-start[0], 0., target[2]-start[2]]))
    if actual >= requested * .49:
        return start, target, pos, 'ray-at-least-70-percent', decision
    d = sub(target, start)
    d[1] = 0.
    length = f32(math.sqrt(squared(d)))
    if not length:
        return start, target, pos, 'zero-direction', decision
    d = [f32(v / length) for v in d]
    offset = f32(spec['target_pos_offset'] * spec['yard_to_meter'])
    shift = [f32(-d[2] * offset), 0., f32(d[0] * offset)]

    def side(sign):
        return ([f32(a + sign*b) for a,b in zip(start, shift)],
                [f32(a + sign*b) for a,b in zip(target, shift)])

    def blocked(a, b):
        theta, length = heading(a, b)
        if length < .5:
            return False
        hit = ray(terrain.grid, [a[0], a[2]], theta)
        return (hit['x']-a[0])**2 + (hit['z']-a[2])**2 < length**2-.5

    a, b = side(1)
    branch = 'positive-side'
    if blocked(a, b):
        a, b = side(-1)
        branch = 'negative-side'
        if blocked(a, b):
            return start, target, pos, 'both-sides-blocked', decision
    if terrain.grid.clear(target[0], target[2]):
        return start, target, target, branch+'-target-clear', decision
    return start, target, b, branch, decision


def expression(start, target, spec):
    duration = spec['time_ms'] / 1000.
    distance = math.hypot(target[0]-start[0], target[2]-start[2])
    speed = 2*(distance/duration)/(spec['speed_rate']+1)
    acceleration = (speed*spec['speed_rate']-speed)/duration
    delta = target[1]-start[1]
    if delta > 0:
        height_acc, height_speed = -2*delta/(duration*duration), 2*delta/duration
    else:
        height_acc, height_speed = 2*delta/(duration*duration), 0.
    return dict(duration=duration, start_speed=speed, acceleration=acceleration,
                height_acc=height_acc, height_speed=height_speed,
                orientation=math.atan2(target[2]-start[2], target[0]-start[0]))


def predict(spec, terrain):
    start, requested, target, branch, decision = destination(spec, terrain)
    e = expression(start, target, spec)
    co, si = native_sincos(e['orientation'])
    frames = []
    for frame in range(18):
        t = min(((frame+1)*1000//30)//33*33/1000., e['duration'])
        distance = e['start_speed']*t + e['acceleration']*t*t/2
        x, z = f32(start[0]+f32(distance*co)), f32(start[2]+f32(distance*si))
        relative = e['height_speed']*t + (e['height_acc']*.5-1./10000.)*t*t
        height = terrain.sample(x,z)
        absolute = f32(start[1]+relative)
        frames.append(dict(frame=frame, x=x, z=z, terrain=height,
                           absolute_y=absolute, terrain_relative_y=f32(height+relative),
                           absolute_grounded_y=max(height,absolute),
                           terminal_reset_y=height if frame>=12 else max(height,absolute),
                           events=([2] if frame==0 else []) + ([3] if frame<=12 else []) + ([6] if frame==12 else [])))
    return dict(input=spec, start=start, requested=requested, resolved=target,
                branch=branch, branch_arithmetic=decision, expression=e,
                frames=frames, vertical_candidates='UNVERIFIED hypotheses, not criteria')
