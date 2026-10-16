"""Build deterministic speed/faction/turn/re-press probes for the exact client."""
from copy import deepcopy
import json
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent
PREVIOUS = OUT.parent / 'phase7c9-collision-replication'


def cases():
    old = json.loads((PREVIOUS / 'native_oracle_inputs.json').read_text())
    result = []
    buildings = json.loads((PREVIOUS / 'mapper_buildings.json').read_text())
    for faction in (1, 2):
        for speed in (36., 34.5, 56.6):
            for original in old:
                case = deepcopy(original)
                case.update(name='%s-f%d-s%s' % (case['name'], faction, speed),
                            faction=faction, speed=speed, kind='constant')
                result.append(case)
            for original in old[3:13]:
                for kind in ('turn', 'release-repress'):
                    case = deepcopy(original)
                    case.update(name='%s-%s-f%d-s%s' % (original['name'], kind, faction, speed),
                        faction=faction, speed=speed, kind=kind, frames=75, reset=False)
                    angle = original['angle']
                    case['controls'] = ([dict(frame=0, angle=angle),
                        dict(frame=20, angle=math.remainder(angle + .06, math.tau)),
                        dict(frame=30, angle=math.remainder(angle + .6, math.tau)),
                        dict(frame=50, angle=math.remainder(angle - 1.2, math.tau))]
                        if kind == 'turn' else [dict(frame=0, angle=angle),
                        dict(frame=20, angle=None), dict(frame=35, angle=angle),
                        dict(frame=50, angle=None), dict(frame=60, angle=-angle)])
                    result.append(case)
            for index in (0, 5, 10, 20, 30, 40):
                building = buildings[index]['mapper']
                result.append(dict(name='blocked-%d-f%d-s%s' % (index, faction, speed),
                    start=[building['x'], building['z']], angle=.7, frames=45,
                    reset=False, speed=speed, faction=faction, kind='blocked-start'))
    return result


PROBE = '''
def _phase7d1_oracle():
    import mapper, json, game3d, os
    rows = []
    try:
        if not mapper.Create('', '5v5_marvel', 0):
            raise ValueError('mapper create failed')
        mapper.SetFPS(30)
        mapper.SetObstacleTable({(0,12):0, (1,13):0})
        mapper.SetUseWorldCoor(False)
        mapper.SetRunEnv(mapper.RUN_ENV_SERVER)
        mapper.CreateSubTile(3, 0, 0, 0, 0., '5v5_marvel_inquanshui', 0.)
        mapper.SetObstacleTableByTile(3, {(0,12):0, (1,13):0})
        for row in __BUILDINGS__:
            info = dict(row['mapper'])
            info['shape'] = mapper.SHAPE_CIRCLE if info['shape']=='circle' else mapper.SHAPE_OBB
            mapper.AddBuilding(info)
        for case in __CASES__:
            try:
                x,z = case['start']
                faction = case['faction']
                mapper.AddUnit(dict(id=900001, faction=faction, x=x, z=z, radius=2.,
                    model_radius=5.5, speed=case['speed'], priority=0, map_class=faction-1,
                    obstacle_class=9+faction, flying=False, steering_speed=999.,
                    walkable_angle=999., enable_portal=True, tile_id=0))
                mapper.SetNoObstacle(900001, True)
                positions = []
                angle = case['angle']
                controls = dict((c['frame'],c['angle']) for c in case.get('controls',[]))
                for i in range(case['frames']):
                    elapsed = (i+1)*1000//15
                    if case.get('layers') and elapsed in (1000,7000):
                        here = mapper.GetCurrentPositionInfo(900001)
                        mapper.SetParentTile(900001,3 if elapsed==1000 else 0,here['x'],here['z'],angle or 0.)
                    if i in controls:
                        angle = controls[i]
                        if angle is not None:
                            mapper.InitUnitTrace(900001)
                    if angle is None:
                        pos = mapper.GetCurrentPositionInfo(900001)
                    else:
                        if case['reset']:
                            mapper.InitUnitTrace(900001)
                        pos = mapper.MoveOneStep(900001,angle,elapsed-i*1000//15)
                    positions.append(dict(x=pos['x'],z=pos['z']))
                rows.append(dict(case=case, positions=positions))
            except Exception as error:
                rows.append(dict(case=case, error=str(error)))
            finally:
                mapper.RemoveUnit(900001)
        with open(os.path.join(game3d.get_doc_dir(),'phase7d1-oracle.json'),'w') as stream:
            json.dump(rows,stream)
        print('PHASE7D1_ORACLE_OK '+str(len(rows)))
    except Exception as error:
        print('PHASE7D1_ORACLE_ERROR '+str(error))
    finally:
        mapper.Terminate()
_phase7d1_oracle()
'''


if __name__ == '__main__':
    inputs = cases()
    (OUT / 'native_oracle_inputs.json').write_text(json.dumps(inputs, indent=2) + '\n')
    buildings = json.loads((PREVIOUS / 'mapper_buildings.json').read_text())
    source = PROBE.replace('__BUILDINGS__', repr(buildings)).replace('__CASES__', repr(inputs))
    (OUT / 'private/oracle_probe.py').write_text(source)
    print(len(inputs), 'cases', sum(case['frames'] for case in inputs), 'sample positions')
