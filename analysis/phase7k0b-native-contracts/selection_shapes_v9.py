"""Circle/rectangle/fan Aggregate candidate over the frozen v8 lifecycle model.

Membership callbacks (sight-export-aggregate-order.json): a3266c/a311ac circle,
a318d0/a31bbc rectangle, a324a0/a32788 fan. Every callback pads by the entry's own
radius (+0x34, model radius for units). Broad radius: circle r, rectangle
sqrt(a^2 + b^2), fan r + 10 (a31eac). The fan angle path uses atan2f, adds 2*pi in
double when negative, keeps values not above 10*pi, then wraps theta - angle into
(-pi, pi] with float32 2*pi steps (constants 1dc8b70, 1dc8b60, 1da82f4, 1db480c,
1da6aa8, 1db4804 read from the installed image). Rectangle axes follow the v1 GX
reference arithmetic. Not owner approved.
"""
import math

from server.combat_gateway.collision import f32, native_sincos
from selection_model_v8 import BUILDING_CAP, UNIT_CAP, distance_heap

TWO_PI32, PI32, TEN_PI32 = f32(2 * math.pi), f32(math.pi), f32(10 * math.pi)


def fan_angle(dx, dz):
    angle = f32(math.atan2(dz, dx))
    if angle < 0:
        angle = f32(angle + 2 * math.pi)
    return angle if angle <= TEN_PI32 else TWO_PI32


def inside(kind, entry, center, a, b, angle):
    x, z, pad = entry
    cx, cz = center
    if kind == 'circle' or kind == 'fan':
        dx, dz = f32(cx - x), f32(cz - z)
        limit = f32(a + pad)
        if f32(f32(dx * dx) + f32(dz * dz)) > f32(limit * limit):
            return False
        if kind == 'circle':
            return True
        # Fan Aggregate arguments: radius a, heading b (4th), half-angle `angle` (5th).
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


def broad_radius(kind, a, b):
    if kind == 'rectangle':
        return f32(math.sqrt(f32(f32(a * a) + f32(b * b))))
    return f32(a + 10.) if kind == 'fan' else f32(a)


def aggregate(world, kind, x, z, a, b, angle, hostile_units, hostile_buildings):
    center = (f32(x), f32(z))
    a, b, angle = f32(a), f32(b), f32(angle)
    radius = broad_radius(kind, a, b)
    units = world.unit_hash.traverse(center[0], center[1], radius, lambda g: g in hostile_units and
                                     inside(kind, world.units[g], center, a, b, angle), UNIT_CAP)
    buildings = world.building_hash.traverse(center[0], center[1], radius, lambda g: g in hostile_buildings
                                             and inside(kind, world.buildings[g], center, a, b, angle),
                                             BUILDING_CAP)
    positions = {g: world.units[g][:2] for g in units}
    positions.update({g: world.buildings[g][:2] for g in buildings})
    return distance_heap(units + buildings, positions, center)
