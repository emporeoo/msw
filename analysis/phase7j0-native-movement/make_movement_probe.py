"""Phase 7J-0 Stage A: build the client-native AI-movement probe through the overlay.

Generates one overlay probe in the 7C-9 ``_phase7c9_mapper_oracle`` style. The probe runs
inside the exact installed ARM64 client in ``RUN_ENV_SERVER`` and prints one JSON line per
frame: the mapper's authoritative position plus every movement-info record it would emit.

The probe follows the recovered source's own frame order (``UpdateAIMovement4Server``):
``mapper.Update(dt)`` then ``GetCurrentPositionInfo`` then ``GetAllMovementInfo`` for each
faction then ``CleanupMovementInfoPool()``.

Usage: .venv/Scripts/python.exe analysis/phase7j0-native-movement/make_movement_probe.py
"""
import importlib.util
import json
from pathlib import Path
import sys

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT / 'dev-overrides'))
PREVIOUS = ROOT / 'analysis/phase7c9-collision-replication'
spec = importlib.util.spec_from_file_location('prepare_overlay', ROOT / 'dev-overrides/prepare.py')
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)
build = prepare.build

PROBE = r'''
def _phase7j0_movement():
    import mapper, json, game3d, os
    buildings = __BUILDINGS__
    cases = __CASES__
    result = dict(cases=[], errors=[], constants={}, isolation='fresh mapper per case')
    def save(name, text):
        with open(os.path.join(game3d.get_doc_dir(), 'phase7j0-' + name), 'w') as stream:
            stream.write(text)
    def info_of(row):
        info = dict(row)
        info['shape'] = mapper.SHAPE_CIRCLE if info['shape'] == 'circle' else mapper.SHAPE_OBB
        return info
    def add_unit(guid, faction, x, z, speed, model_radius, sight, hero):
        info = dict(id=guid, faction=faction, x=float(x), z=float(z), radius=2.0 if hero else 3.0,
                    model_radius=model_radius, sight_day=sight, sight_night=sight, o=0.0,
                    speed=float(speed), priority=0 if hero else 2,
                    map_class=0 if faction == 1 else 1,
                    obstacle_class=10 if faction == 1 else 11,
                    flying=False, steering_speed=999.0, walkable_angle=999.0,
                    enable_portal=bool(hero), tile_id=0)
        mapper.AddUnit(info)
        if hero:
            mapper.SetNoObstacle(guid, True)
    def drain(faction):
        return [dict(record) for record in mapper.GetAllMovementInfo(faction)]
    def create():
        if not mapper.Create('', '5v5_marvel', 0):
            raise ValueError('mapper create failed')
        mapper.SetFPS(30)
        mapper.SetObstacleTable({(0, 12): 0, (1, 13): 0})
        mapper.SetUseWorldCoor(False)
        mapper.SetRunEnv(mapper.RUN_ENV_SERVER)
        mapper.SetMessageMode(mapper.MESSAGE_REMOTE)
        mapper.EnableSightMap(True, True)
        mapper.CreateSubTile(3, 0, 0, 0, 0., '5v5_marvel_inquanshui', 0.)
        mapper.SetObstacleTableByTile(3, {(0, 12): 0, (1, 13): 0})
        for building in buildings:
            mapper.AddBuilding(info_of(building['mapper']))
    for case in cases:
        # Every case runs in its own mapper instance: the mapper keeps per-unit trace and
        # movement-pool state that survives RemoveUnit/AddUnit, so reuse would let one case
        # perturb the next.
        try:
            create()
            if not result['constants']:
                for name in ('MOVEMENT_NONE', 'MOVEMENT_WALK', 'MOVEMENT_STOP', 'MOVEMENT_TELE',
                             'MOVEMENT_AOI', 'MOVEMENT_TRANS', 'RUN_ENV_SERVER'):
                    result['constants'][name] = getattr(mapper, name, None)
            faction = case['mover_faction']
            start = case['start']
            add_unit(900001, faction, start[0], start[1], case['speed'], case['model_radius'],
                     case['sight'], False)
            observer = case.get('observer')
            if observer:
                add_unit(900002, observer['faction'], observer['start'][0],
                         observer['start'][1], observer['speed'], observer['model_radius'],
                         observer['sight'], True)
            frames = []
            events = dict((entry['frame'], entry) for entry in case.get('events', []))
            issued = None
            for index in range(case['frames']):
                dt = ((index + 1) * 1000 // 15) - (index * 1000 // 15)
                action = events.get(index)
                if action is not None:
                    kind = action['kind']
                    try:
                        if kind == 'move':
                            issued = mapper.MovePathPoints(900001, action['points'])
                        elif kind == 'repeat':
                            issued = mapper.MovePathPoints(900001, action['points'])
                        elif kind == 'stop':
                            issued = mapper.StopMove(900001)
                        elif kind == 'remove':
                            issued = mapper.RemoveUnit(900001)
                    except Exception as error:
                        issued = 'error: ' + repr(error)
                mapper.Update(dt)
                info = mapper.GetCurrentPositionInfo(900001)
                position = None if not info else dict(x=info['x'], y=info['y'], z=info['z'],
                                                      o=info.get('o'))
                records = {1: drain(1), 2: drain(2), 0: drain(0)}
                observer_info = None
                if observer:
                    observed = mapper.GetCurrentPositionInfo(900002)
                    observer_info = None if not observed else dict(x=observed['x'], z=observed['z'])
                mapper.CleanupMovementInfoPool()
                frames.append(dict(frame=index, elapsed=(index + 1) * 1000 // 15, dt=dt,
                                   action=action, issued=issued, position=position,
                                   records=records, observer=observer_info))
            result['cases'].append(dict(case=case, frames=frames))
        except Exception as error:
            result['errors'].append(dict(case=case.get('name'), error=repr(error)))
        finally:
            try:
                mapper.Terminate()
            except Exception:
                pass
    save('movement.json', json.dumps(result, default=repr))
    print('PHASE7J0_MOVEMENT_OK %d %d' % (len(result['cases']), len(result['errors'])))
_phase7j0_movement()
'''


def path_dicts(points):
    """``mapper.MovePathPoints`` takes a list of dicts with exactly the keys x and z."""
    return [dict(x=float(p[0]), z=float(p[1])) for p in points]


def cases(movement):
    """The handoff's C1-C10 case set, in the documented order."""
    points = [tuple(p) for p in movement['path']]
    start = tuple(movement['staging']['fixture_start'])
    hero = tuple(movement['staging']['hero'])
    speed = movement['mover']['speed']
    common = dict(mover_faction=movement['mover']['faction'], speed=speed,
                  model_radius=movement['mover']['model_radius'],
                  sight=movement['mover']['sight'])
    near = dict(faction=1, start=[hero[0], hero[1]], speed=36.0, model_radius=5.5, sight=100.0)
    far = dict(faction=1, start=[hero[0] + 400.0, hero[1]], speed=36.0, model_radius=5.5, sight=100.0)
    straight = path_dicts([points[0]])
    corner = path_dicts([points[0], points[1]])
    full = path_dicts(points)
    rows = [
        dict(name='C1-straight', start=list(start), frames=90, events=[dict(frame=0, kind='move', points=straight)], **common),
        dict(name='C2-corner', start=list(start), frames=110, events=[dict(frame=0, kind='move', points=corner)], **common),
        dict(name='C3-three-segments', start=list(start), frames=190, events=[dict(frame=0, kind='move', points=full)], **common),
        # C4-C6 issue their second command at frame 10, i.e. mid-walk: at 22 units/s the
        # 38-unit first segment is reached at about frame 25, so frame 40 would be too late.
        dict(name='C4-stop-mid-segment', start=list(start), frames=120,
             events=[dict(frame=0, kind='move', points=full), dict(frame=10, kind='stop')], **common),
        dict(name='C5-repeat-same-path', start=list(start), frames=160,
             events=[dict(frame=0, kind='move', points=full), dict(frame=10, kind='repeat', points=full)], **common),
        dict(name='C6-new-path-while-moving', start=list(start), frames=160,
             events=[dict(frame=0, kind='move', points=full),
                     dict(frame=10, kind='move', points=path_dicts([points[1], points[2]]))], **common),
        dict(name='C7-first-point-behind', start=list(points[1]), frames=120,
             events=[dict(frame=0, kind='move', points=path_dicts([points[0], points[1], points[2]]))], **common),
        dict(name='C8-observer-near', start=list(start), frames=120,
             events=[dict(frame=0, kind='move', points=full)], observer=near, **common),
        dict(name='C8-observer-far', start=list(start), frames=120,
             events=[dict(frame=0, kind='move', points=full)], observer=far, **common),
        dict(name='C9-natural-end', start=list(start), frames=210,
             events=[dict(frame=0, kind='move', points=full)], **common),
        dict(name='C10-remove-mid-walk', start=list(start), frames=120,
             events=[dict(frame=0, kind='move', points=full), dict(frame=10, kind='remove')], **common),
    ]
    return rows


if __name__ == '__main__':
    movement = json.loads((PHASE / 'movement_path.json').read_text())
    if movement['verdict'] != 'PASS':
        raise SystemExit('movement_path.json did not pass its own checks')
    buildings = json.loads((PREVIOUS / 'mapper_buildings.json').read_text())
    case_rows = cases(movement)
    probe = (PROBE.replace('__PATH__', repr({'path': movement['path'], 'start': movement['staging']['fixture_start']}))
             .replace('__BUILDINGS__', repr(buildings))
             .replace('__CASES__', repr(case_rows)))
    private = PHASE / 'private'
    private.mkdir(parents=True, exist_ok=True)
    (private / 'movement_probe.py').write_text(probe)
    (PHASE / 'movement_probe_inputs.json').write_text(
        json.dumps(dict(cases=case_rows, buildings=len(buildings), movement=movement), indent=2) + '\n')
    prepare.build = lambda source, name: build(source + probe.encode('utf-8'), name)
    sys.argv = [sys.argv[0], 'combat-observe']
    prepare.main()
    generated = ROOT / 'dev-overrides/generated'
    nxs = (generated / 'script/game_hall/__init__.nxs').read_bytes()
    client0 = private / 'client0'
    client0.mkdir(parents=True, exist_ok=True)
    (client0 / 'observer.nxs').write_bytes(nxs)
    import hashlib
    (private / 'probe_hashes.json').write_text(json.dumps(dict(
        probe_sha256=hashlib.sha256(probe.encode('utf-8')).hexdigest(),
        observer_sha256=hashlib.sha256(nxs).hexdigest(),
        cases=len(case_rows),
        build=json.loads((generated / 'build.json').read_text())), indent=2) + '\n')
    (client0 / 'probe_hashes.json').write_text((private / 'probe_hashes.json').read_text())
    print(json.dumps(dict(cases=len(case_rows), observer=hashlib.sha256(nxs).hexdigest()[:16],
                          buildings=len(buildings))))
