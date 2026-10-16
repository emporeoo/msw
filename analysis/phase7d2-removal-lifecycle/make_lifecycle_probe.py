"""Phase 7D-2 native lifecycle probe for the exact ARM64 client mapper (RUN_ENV_SERVER).

Part A — authentic tower cure (unit 4999, MAP_CURE 73): the six tier-1 towers in the
startup catalog have delay_show_time, so building_system._TowerCureCreate creates a
cure 20 units behind each (position - direction*20, direction=(cos o, sin o)) and
UnitComponent.unitInitForMapper registers it with the exact dict below. Records
AddBuilding/duplicate/SetDisableQuery/RemoveBuilding/repeat-remove returns and
full-map and windowed cell masks, a positive-control radius-2 add, and movement
across each cure position with cures present vs absent.

Part B — mapper mutation WITHOUT InitUnitTrace on building 27 (mechanism only):
mid-run remove/restore, restore while moving, restore over a stopped unit and a
non-moving-target observer walking elsewhere, each with no trace reset anywhere.
"""
import json
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent
PREVIOUS = OUT.parent / 'phase7c9-collision-replication'
BUILDINGS = json.loads((PREVIOUS / 'mapper_buildings.json').read_text())
CURE_SUBTYPE_PARENT = 631
SPEEDS = (36., 34.5, 56.6)


def cures():
    rows = []
    for index, row in enumerate(BUILDINGS):
        if row['sub_type'] != CURE_SUBTYPE_PARENT:
            continue
        m = row['mapper']
        x = m['x'] - math.cos(m['o']) * 20
        z = m['z'] - math.sin(m['o']) * 20
        rows.append(dict(tower_id=m['id'], tower_unit=row['unit_id'], faction=m['faction'],
            mapper=dict(id=950000 + len(rows), faction=m['faction'], x=float(x), z=float(z),
                radius=0.0, sight_day=70.0, sight_night=70.0, model_radius=7.0,
                o=float(m['o']), obstacle_class=10 if m['faction'] == 1 else 11,
                shape='circle', unobstructed_sight=False, tile_id=0)))
    return rows


def movement_cases(cure_rows):
    cases = []
    for cure in cure_rows:
        cx, cz, o = cure['mapper']['x'], cure['mapper']['z'], cure['mapper']['o']
        for label, heading in (('axis', o + math.pi), ('cross', o + math.pi / 2)):
            for faction in (1, 2):
                for state in ('present', 'absent'):
                    cases.append(dict(name='cure%d-%s-f%d-%s' % (cure['mapper']['id'], label, faction, state),
                        cure=cure['mapper']['id'], state=state, faction=faction, speed=36., frames=30,
                        angle=math.remainder(heading, math.tau),
                        start=[cx - 24 * math.cos(heading), cz - 24 * math.sin(heading)]))
    return cases


def mutation_cases():
    base = next(r['mapper'] for r in BUILDINGS if r['mapper']['id'] == 27)
    bx, bz = base['x'], base['z']
    cases = []
    for faction in (1, 2):
        for speed in SPEEDS:
            for direction in range(4):
                approach = direction * math.pi / 2
                angle = math.remainder(approach + math.pi, math.tau)
                cases.append(dict(name='noreset-midrun-d%d-f%d-s%s' % (direction, faction, speed),
                    kind='midrun', initial='present', faction=faction, speed=speed, frames=90, angle=angle,
                    start=[bx + 40 * math.cos(approach), bz + 40 * math.sin(approach)],
                    mutations=[dict(frame=20, operation='remove'), dict(frame=45, operation='restore')]))
                cases.append(dict(name='noreset-restore-moving-d%d-f%d-s%s' % (direction, faction, speed),
                    kind='restore-moving', initial='removed', faction=faction, speed=speed, frames=75, angle=angle,
                    start=[bx + 56 * math.cos(approach), bz + 56 * math.sin(approach)],
                    mutations=[dict(frame=25, operation='restore')]))
        for direction in range(4):
            approach = direction * math.pi / 2 + math.pi / 4
            cases.append(dict(name='noreset-stopped-restore-d%d-f%d' % (direction, faction),
                kind='stopped-restore', initial='removed', faction=faction, speed=36., frames=45,
                angle=math.remainder(approach, math.tau), move_from=15,
                start=[bx + 20 * math.cos(approach), bz + 20 * math.sin(approach)],
                mutations=[dict(frame=5, operation='restore')]))
        for direction in range(2):
            approach = direction * math.pi
            for mutate in (True, False):
                cases.append(dict(name='noreset-observer-d%d-f%d-%s' % (direction, faction, 'mutated' if mutate else 'control'),
                    kind='observer', initial='present', faction=faction, speed=36., frames=75,
                    angle=math.remainder(approach + math.pi, math.tau),
                    start=[bx + 40 * math.cos(approach), bz + 40 * math.sin(approach)],
                    observer=dict(start=[-495., -519.], angle=0.0, speed=34.5),
                    mutations=[dict(frame=20, operation='remove'), dict(frame=45, operation='restore')] if mutate else []))
    return base, cases


PROBE = r'''
def _phase7d2_lifecycle():
    import mapper, json, game3d, os, C_file, struct
    result = dict(cure=[], cure_all=None, control=None, movement=[], mutation=[], errors=[])
    def save(name, data):
        with open(os.path.join(game3d.get_doc_dir(), 'phase7d2-' + name), 'wb') as stream:
            stream.write(data)
    def info_of(row):
        info = dict(row)
        info['shape'] = mapper.SHAPE_CIRCLE if info['shape'] == 'circle' else mapper.SHAPE_OBB
        return info
    raws = {}
    def header(layer):
        if layer not in raws:
            raw = C_file.get_res_file('maps/5v5_marvel' + ('_inquanshui' if layer else '') + '.map', '')
            xmin, zmin = struct.unpack_from('<2i', raw, 8)
            cell, nx, nz = struct.unpack_from('<3i', raw, 24)
            raws[layer] = (xmin, zmin, cell, nx, nz)
        return raws[layer]
    def mask(faction, layer, window=None):
        guid = 900010 + faction
        mapper.SetParentTile(guid, layer, -495., -519., 0.)
        xmin, zmin, cell, nx, nz = header(layer)
        if window is None:
            xs, zs = range(nx), range(nz)
        else:
            cx, cz, r = window
            xs = range(max(0, int((cx - r - xmin) / cell)), min(nx, int((cx + r - xmin) / cell) + 1))
            zs = range(max(0, int((cz - r - zmin) / cell)), min(nz, int((cz + r - zmin) / cell) + 1))
        return ''.join(chr(128 if mapper.IsObstacle2(guid, float(xmin + (ix + .5) * cell), float(zmin + (iz + .5) * cell)) else 0)
                       for iz in zs for ix in xs)
    def masks(window=None):
        return dict(('%d-%d' % (f, l), mask(f, l, window)) for f in (1, 2) for l in (0, 3))
    def diff(a, b):
        return dict((k, sum(x != y for x, y in zip(a[k], b[k]))) for k in a)
    def add_unit(guid, faction, x, z, speed):
        mapper.AddUnit(dict(id=guid, faction=faction, x=x, z=z, radius=2., model_radius=5.5, speed=speed,
            priority=0, map_class=faction - 1, obstacle_class=9 + faction, flying=False, steering_speed=999.,
            walkable_angle=999., enable_portal=True, tile_id=0))
        mapper.SetNoObstacle(guid, True)
    def safe_info(guid):
        try:
            return mapper.GetCurrentPositionInfo(guid)
        except Exception as error:
            return 'error: ' + str(error)
    def pos(guid):
        p = mapper.GetCurrentPositionInfo(guid)
        return dict(x=p['x'], z=p['z'])
    try:
        if not mapper.Create('', '5v5_marvel', 0):
            raise ValueError('mapper create failed')
        mapper.SetFPS(30)
        mapper.SetObstacleTable({(0, 12): 0, (1, 13): 0})
        mapper.SetUseWorldCoor(False)
        mapper.SetRunEnv(mapper.RUN_ENV_SERVER)
        mapper.CreateSubTile(3, 0, 0, 0, 0., '5v5_marvel_inquanshui', 0.)
        mapper.SetObstacleTableByTile(3, {(0, 12): 0, (1, 13): 0})
        for row in __BUILDINGS__:
            mapper.AddBuilding(info_of(row['mapper']))
        for faction in (1, 2):
            add_unit(900010 + faction, faction, -495., -519., 36.)
        base_full = masks()
        try:
            for cure in __CURES__:
                c = cure['mapper']
                window = (c['x'], c['z'], 40.)
                tower_info = safe_info(cure['tower_id'])
                before = masks(window)
                added = mapper.AddBuilding(info_of(c))
                info = safe_info(c['id'])
                after_add = masks(window)
                duplicate = mapper.AddBuilding(info_of(c))
                disabled = mapper.SetDisableQuery(c['id'], True)
                sight = mapper.SetSightRange(c['id'], 0, 0)
                after_disable = masks(window)
                removed = mapper.RemoveBuilding(c['id'])
                info_after = safe_info(c['id'])
                after_remove = masks(window)
                removed_again = mapper.RemoveBuilding(c['id'])
                result['cure'].append(dict(id=c['id'], tower_id=cure['tower_id'],
                    tower_position_info=tower_info, add_return=added, registered_info=info,
                    duplicate_add_return=duplicate, disable_return=disabled, sight_return=sight,
                    remove_return=removed, info_after_remove=info_after, remove_again_return=removed_again,
                    window_cells=len(before['1-0']), add_changed=diff(before, after_add),
                    disable_changed=diff(before, after_disable), remove_changed=diff(before, after_remove)))
            for cure in __CURES__:
                mapper.AddBuilding(info_of(cure['mapper']))
            all_added = masks()
            for cure in __CURES__:
                mapper.RemoveBuilding(cure['mapper']['id'])
            all_removed = masks()
            result['cure_all'] = dict(cells=len(base_full['1-0']), added_changed=diff(base_full, all_added),
                removed_changed=diff(base_full, all_removed))
            c = dict(__CURES__[0]['mapper'])
            c['id'] = 959999
            c['radius'] = 2.0
            window = (c['x'], c['z'], 40.)
            before = masks(window)
            control_added = mapper.AddBuilding(info_of(c))
            after = masks(window)
            control_removed = mapper.RemoveBuilding(c['id'])
            restored = masks(window)
            result['control'] = dict(id=c['id'], radius=2.0, add_return=control_added, remove_return=control_removed,
                add_changed=diff(before, after), remove_changed=diff(before, restored))
        except Exception as error:
            result['errors'].append('cure: ' + str(error))
        for case in __MOVEMENT__:
            try:
                present = case['state'] == 'present'
                if present:
                    for cure in __CURES__:
                        mapper.AddBuilding(info_of(cure['mapper']))
                x, z = case['start']
                add_unit(900001, case['faction'], x, z, case['speed'])
                positions = []
                for i in range(case['frames']):
                    elapsed = (i + 1) * 1000 // 15
                    p = mapper.MoveOneStep(900001, case['angle'], elapsed - i * 1000 // 15)
                    positions.append(dict(x=p['x'], z=p['z']))
                result['movement'].append(dict(case=case, positions=positions))
            except Exception as error:
                result['movement'].append(dict(case=case, error=str(error)))
            finally:
                mapper.RemoveUnit(900001)
                if case['state'] == 'present':
                    for cure in __CURES__:
                        mapper.RemoveBuilding(cure['mapper']['id'])
        base27 = info_of(__BASE27__)
        for case in __MUTATION__:
            try:
                mapper.RemoveBuilding(27)
                if case['initial'] == 'present':
                    mapper.AddBuilding(dict(base27))
                x, z = case['start']
                add_unit(900001, case['faction'], x, z, case['speed'])
                observer = case.get('observer')
                if observer:
                    add_unit(900002, case['faction'], observer['start'][0], observer['start'][1], observer['speed'])
                mutations = dict((m['frame'], m['operation']) for m in case['mutations'])
                positions, observed, states = [], [], []
                for i in range(case['frames']):
                    if i in mutations:
                        if mutations[i] == 'remove':
                            states.append((i, 'remove', mapper.RemoveBuilding(27)))
                        else:
                            states.append((i, 'restore', mapper.AddBuilding(dict(base27))))
                    elapsed = (i + 1) * 1000 // 15
                    dt = elapsed - i * 1000 // 15
                    if i < case.get('move_from', 0):
                        positions.append(pos(900001))
                    else:
                        p = mapper.MoveOneStep(900001, case['angle'], dt)
                        positions.append(dict(x=p['x'], z=p['z']))
                    if observer:
                        p = mapper.MoveOneStep(900002, observer['angle'], dt)
                        observed.append(dict(x=p['x'], z=p['z']))
                result['mutation'].append(dict(case=case, positions=positions, observer_positions=observed,
                    mutation_returns=states, trace_resets=0))
            except Exception as error:
                result['mutation'].append(dict(case=case, error=str(error)))
            finally:
                mapper.RemoveUnit(900001)
                mapper.RemoveUnit(900002)
        mapper.RemoveBuilding(27)
        mapper.AddBuilding(dict(base27))
        save('lifecycle.json', json.dumps(result, default=repr))
        print('PHASE7D2_LIFECYCLE_OK %d %d %d' % (len(result['cure']), len(result['movement']), len(result['mutation'])))
    except Exception as error:
        save('lifecycle-error.txt', str(error))
        print('PHASE7D2_LIFECYCLE_ERROR ' + str(error))
    finally:
        mapper.Terminate()
_phase7d2_lifecycle()
'''


if __name__ == '__main__':
    cure_rows = cures()
    assert len(cure_rows) == 6, len(cure_rows)
    movement = movement_cases(cure_rows)
    base27, mutation = mutation_cases()
    inputs = dict(cures=cure_rows, movement=movement, mutation=mutation, base27=base27)
    (OUT / 'lifecycle_probe_inputs.json').write_text(json.dumps(inputs, indent=2) + '\n')
    source = (PROBE.replace('__BUILDINGS__', repr(BUILDINGS)).replace('__CURES__', repr(cure_rows))
              .replace('__MOVEMENT__', repr(movement)).replace('__MUTATION__', repr(mutation))
              .replace('__BASE27__', repr(base27)))
    (OUT / 'private').mkdir(exist_ok=True)
    (OUT / 'private/lifecycle_probe.py').write_text(source)
    frames = sum(c['frames'] for c in movement) + sum(c['frames'] for c in mutation)
    print(len(cure_rows), 'cures', len(movement), 'movement cases', len(mutation), 'mutation cases', frames, 'frames')
