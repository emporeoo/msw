"""Prepare actual-building movement differentials before, after and during mutation."""
import json
import math
from pathlib import Path

from make_oracle import PROBE

OUT = Path(__file__).resolve().parent
BUILDINGS = json.loads((OUT.parent / 'phase7c9-collision-replication/mapper_buildings.json').read_text())


if __name__ == '__main__':
    cases = []
    for faction in (1, 2):
        for speed in (36., 34.5, 56.6):
            for direction in range(8):
                approach = direction * math.pi / 4
                for state in ('present', 'removed', 'restored'):
                    cases.append(dict(name='base27-%s-d%d-f%d-s%s' % (state, direction, faction, speed),
                        state=state, faction=faction, speed=speed, kind=state, reset=False,
                        frames=60, angle=math.remainder(approach + math.pi, math.tau),
                        start=[-384.4 + 56 * math.cos(approach), -384.4 + 56 * math.sin(approach)]))
            for direction in range(4):
                approach = direction * math.pi / 2
                cases.append(dict(name='base27-midrun-d%d-f%d-s%s' % (direction, faction, speed),
                    state='present', faction=faction, speed=speed, kind='midrun', reset=False,
                    frames=90, angle=math.remainder(approach + math.pi, math.tau),
                    start=[-384.4 + 40 * math.cos(approach), -384.4 + 40 * math.sin(approach)],
                    mutations=[dict(frame=20, operation='remove'), dict(frame=45, operation='restore')]))
    (OUT / 'mutation_oracle_inputs.json').write_text(json.dumps(cases, indent=2) + '\n')
    source = PROBE.replace("name, (x,z), angle = case['name'], case['start'], case['angle']", '')
    source = source.replace("                x,z = case['start']", """                mapper.RemoveBuilding(27)
                if case['state'] != 'removed':
                    info = dict(__TARGET__)
                    info['shape'] = mapper.SHAPE_CIRCLE
                    mapper.AddBuilding(info)
                x,z = case['start']""")
    source = source.replace("                    elapsed = (i+1)*1000//15", """                    for mutation in case.get('mutations',[]):
                        if mutation['frame'] == i:
                            if mutation['operation'] == 'remove':
                                mapper.RemoveBuilding(27)
                            else:
                                info = dict(__TARGET__)
                                info['shape'] = mapper.SHAPE_CIRCLE
                                mapper.AddBuilding(info)
                            mapper.InitUnitTrace(900001)
                    elapsed = (i+1)*1000//15""")
    source = source.replace('phase7d1-oracle.json', 'phase7d1-mutation-oracle.json')
    source = source.replace('PHASE7D1_ORACLE_', 'PHASE7D1_MUTATION_ORACLE_')
    source = source.replace('__BUILDINGS__', repr(BUILDINGS)).replace('__CASES__', repr(cases))
    source = source.replace('__TARGET__', repr(next(row['mapper'] for row in BUILDINGS if row['mapper']['id'] == 27)))
    (OUT / 'private/mutation_probe.py').write_text(source)
    print(len(cases), 'dynamic movement cases', sum(case['frames'] for case in cases), 'positions')
