"""Build the bounded 7J-1 ARM64 movement oracle using the accepted overlay pattern."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import os

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
PATTERN = ROOT / 'analysis/phase7j0-native-movement/make_movement_probe.py'
assert hashlib.sha256(PATTERN.read_bytes()).hexdigest() == '650fdd089a87a1314306b3fd718c70a1edf9b6a4a3143a1ab4e5e5b644a3154d'
spec = importlib.util.spec_from_file_location('j1_native_pattern', PATTERN)
pattern = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pattern)


def point(x, z):
    return dict(x=float(x), z=float(z))


def cases():
    ways = json.loads((PHASE / 'wave_research_data.json').read_text(encoding='utf8'))['waypoints']
    common = dict(mover_faction=1, speed=22., model_radius=2.5, sight=100.)
    result = []
    for faction in (1, 2):
        points = ways['2'] if faction == 1 else ways['2'][::-1]
        result.append(dict(common, name='M1-mid-F%d' % faction, mover_faction=faction,
            start=[-344., -344.] if faction == 1 else [344., 344.], frames=900,
            events=[dict(frame=0, kind='move', points=[point(*p) for p in points])]))
    observer = dict(faction=2, start=[50., 0.], speed=22., model_radius=2.5, sight=100.)
    result.append(dict(common, name='M2-stationary-chase', start=[0., 0.], frames=100,
        observer=observer, events=[dict(frame=0, kind='target')]))
    result.append(dict(common, name='M3-moving-target-chase', start=[-50., 0.], frames=140,
        observer=observer, events=[dict(frame=0, kind='observer_move', points=[point(-100, 0)]),
                                  dict(frame=1, kind='target')]))
    result.append(dict(common, name='M4-check-location', start=[60., 0.], frames=130,
        events=[dict(frame=0, kind='location', x=0., z=0., distance=0.)]))
    for ordering in ('forward', 'reverse'):
        result.append(dict(common, name='M5-two-movers-' + ordering, start=[0., 0.], frames=70,
            observer=dict(faction=1, start=[0., 20.], speed=22., model_radius=2.5, sight=100.),
            events=[dict(frame=0, kind='two_move', order=ordering)]))
    if os.environ.get('NATIVE_WAVE_RUN') == '1':
        near = dict(faction=2, start=[-442., -310.], speed=22., model_radius=2.5, sight=100.)
        result = [dict(common, name='M6-clear-stationary-chase', start=[-442., -360.], frames=100,
            observer=near, events=[dict(frame=0, kind='target')]),
            dict(common, name='M7-clear-moving-chase', start=[-442., -390.], frames=140,
            observer=near, events=[dict(frame=0, kind='observer_move', points=[point(-442., -420.)]),
                                       dict(frame=1, kind='target')]),
            dict(common, name='M8-clear-location-distance', start=[-442., -390.], frames=100,
                events=[dict(frame=0, kind='location', x=-442., z=-310., distance=10.)])]
    return result


def main():
    buildings_path = ROOT / 'analysis/phase7c9-collision-replication/mapper_buildings.json'
    assert hashlib.sha256(buildings_path.read_bytes()).hexdigest() == 'e8fe5859089baa854692a67dba47150f1462b4ec55744d8f9bd4b49ecaf0a696'
    probe = pattern.PROBE.replace('_phase7j0_movement', '_phase7j1_movement').replace('phase7j0-', 'phase7j1-').replace('PHASE7J0_', 'PHASE7J1_')
    probe = probe.replace("'MOVEMENT_AOI', 'MOVEMENT_TRANS', 'RUN_ENV_SERVER'", "'MOVEMENT_AOI', 'MOVEMENT_TRANS', 'RUN_ENV_SERVER', 'CHECK_PROCESS_AI_STATE_PREPARE'")
    # The second soldier must have its real obstacle behaviour, unlike the old hero observer.
    probe = probe.replace("observer['sight'], True)", "observer['sight'], False)")
    probe = probe.replace("if kind == 'move':", """if kind == 'target':
                            issued = mapper.SetTarget(900001, 900002, 0.)
                        elif kind == 'location':
                            issued = mapper.CheckMoveLocation(900001, action['x'], action['z'], action['distance'])
                        elif kind == 'observer_move':
                            issued = mapper.MovePathPoints(900002, action['points'])
                        elif kind == 'two_move':
                            ids = [900001, 900002] if action['order'] == 'forward' else [900002, 900001]
                            issued = [mapper.MovePathPoints(guid, [dict(x=30., z=0. if guid == 900001 else 20.)]) for guid in ids]
                        elif kind == 'move':""")
    rows = cases()
    probe = probe.replace('__BUILDINGS__', repr(json.loads(buildings_path.read_text()))).replace('__CASES__', repr(rows))
    private = PHASE / 'private'
    private.mkdir(exist_ok=True)
    (private / 'native_wave_probe.py').write_text(probe, encoding='utf8')
    (PHASE / 'native_wave_probe_inputs.json').write_text(json.dumps(dict(cases=rows, buildings=42), indent=2) + '\n')
    pattern.prepare.build = lambda source, name: pattern.build(source + probe.encode('utf8'), name)
    sys.argv = [sys.argv[0], 'combat-observe']
    pattern.prepare.main()
    observer = (ROOT / 'dev-overrides/generated/script/game_hall/__init__.nxs').read_bytes()
    client = private / ('native-client' + os.environ.get('NATIVE_WAVE_RUN', '0'))
    client.mkdir(exist_ok=True)
    (client / 'observer.nxs').write_bytes(observer)
    (client / 'probe_hashes.json').write_text(json.dumps(dict(
        probe_sha256=hashlib.sha256(probe.encode('utf8')).hexdigest(),
        observer_sha256=hashlib.sha256(observer).hexdigest(), cases=len(rows)), indent=2) + '\n')


if __name__ == '__main__':
    main()
