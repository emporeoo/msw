"""Narrow circle-building raster candidate from ARM64 a54f2c; OBBs stay open."""
from dataclasses import replace
from server.combat_gateway.collision import f32


def with_circles(grid, buildings):
    cells = bytearray(grid.cells)
    for building in buildings:
        b = building['mapper']
        if b['shape'] != 'circle' or b['radius'] < 2 or b['obstacle_class'] == 12:
            continue
        x, z = f32(b['x']), f32(b['z'])
        radius = f32(f32(grid.cell_size + grid.cell_size) + f32(b['radius']))
        r2 = f32(radius * radius)
        for index in range(len(cells)):
            px, pz = grid.center(index)
            dx, dz = f32(px-x), f32(pz-z)
            if f32(f32(dx*dx) + f32(dz*dz)) < r2:
                cells[index] |= 0x10
    return replace(grid, cells=bytes(cells))


def same_region(terrain, a, b):
    grid = terrain.grid
    lo = [grid.x_min+1.5*grid.cell_size,grid.z_min+1.5*grid.cell_size]
    hi = [grid.x_min+(grid.width-1.5)*grid.cell_size,grid.z_min+(grid.height-1.5)*grid.cell_size]
    if any(not lo[i] <= point[i] <= hi[i] for point in [a,b] for i in [0,1]):
        return False
    regions = terrain.regions()
    left, right = regions[grid.index(*a)],regions[grid.index(*b)]
    return left & 0x7fff != 0x7fff and left == right and right & 0x7fff != 0x7fff
