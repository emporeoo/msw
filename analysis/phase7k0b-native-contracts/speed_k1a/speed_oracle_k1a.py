"""Prospective native oracle for the 7K-1A speed path: ``mapper.SetSpeed`` against ``StaticMapper``.

Source consumer (pinned): ``attr_trigger._ModUnitAttr_Speed`` calls
``mapper.SetSpeed(unit.guid, max(round(unit.speed, 2), 1e-05))``. The replacement's human mover is
``collision.StaticMapper`` (7C-9 native oracle: speed 36 only, maximum error 0.0). This tool freezes
replacement predictions for held-out speed schedules before any capture, builds a hash-gated probe
for the exact ARM64 client in RUN_ENV_SERVER, and compares the capture exactly.

Modes: freeze | build | compare | check. Raw captures stay under ignored private/.
"""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
C9 = ROOT / 'analysis/phase7c9-collision-replication'
sys.path.insert(0, str(ROOT))
from server.combat_gateway.collision import StaticMapper  # noqa: E402
from server.combat_gateway.mapper import DATA as MAPPER_DATA, MapperAssets  # noqa: E402

NATIVE = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'
FROZEN = HERE / 'speed_frozen_k1a.json'
PRIVATE = HERE / 'private/session0'
CAPTURE = PRIVATE / 'phase7k0-k1a-speed-oracle.json'
COMPARISON = HERE / 'speed_comparison_k1a.json'
BUILD = HERE / 'build-speed-k1a.json'
SEED = 61873
# 110 frames reach elapsed 7000 ms, so fountain runs exercise both 0->3 and 3->0 tile switches.
FRAMES = 110
# Each schedule: initial AddUnit speed, then {frame index: SetSpeed value applied before that frame's step}.
SCHEDULES = {
    'boost-fountain-cap': (36., {10: 56.6, 30: 36.}),
    'captain-passive': (36., {5: 48.6}),
    'slow-floor-restore': (36., {7: 23.4, 21: 1e-05, 28: 36.}),
    'add-unit-nondefault': (25.2, {}),
    'rapid-two-decimal': (36., {12: 52., 13: 61.3, 14: 36.01}),
    'ironman-base-boost': (34.5, {3: 46.58, 40: 34.5}),
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def assets():
    return MapperAssets(C9 / 'private/maps')


def cases():
    """Held-out root-tile starts plus the three named 7C-9 geometries and two fountain layer runs."""
    grid = assets().grid(1, 0)
    rng = random.Random(SEED)
    names = list(SCHEDULES)
    rows = []
    for name, start, angle in (('free', [-495., -519.], 0.), ('wall', [-495., -519.], math.pi),
                               ('edge', [-535., -519.], 3 * math.pi / 4)):
        for schedule in names:
            rows.append(dict(name='%s-%s' % (name, schedule), start=start, angle=angle, reset=True,
                             layers=False, schedule=schedule))
    while len(rows) < 3 * len(names) + 24:
        x, z = round(rng.uniform(-520, 520), 3), round(rng.uniform(-520, 520), 3)
        if not grid.clear(x, z):
            continue
        index = len(rows) - 3 * len(names)
        rows.append(dict(name='held-%02d' % index, start=[x, z], angle=round(rng.uniform(-math.pi, math.pi), 6),
                         reset=bool(index % 2), layers=False, schedule=names[index % len(names)]))
    for index, angle in enumerate((0., -math.pi / 2)):
        rows.append(dict(name='fountain-%d' % index, start=[-495., -519.], angle=angle, reset=True,
                         layers=True, schedule='boost-fountain-cap'))
    return rows


def forecast():
    loaded = assets()
    rows = []
    for case in cases():
        initial, changes = SCHEDULES[case['schedule']]
        mapper = StaticMapper(loaded.grid(1, 0), *case['start'], initial)
        positions = []
        for frame in range(FRAMES):
            elapsed = (frame + 1) * 1000 // 15
            if case['layers'] and elapsed in (1000, 7000):
                mapper.set_grid(loaded.grid(1, 3 if elapsed == 1000 else 0))
            if frame in changes:
                mapper.speed = changes[frame]
            if case['reset']:
                mapper.reset_trace()
            x, z = mapper.step(case['angle'], elapsed - frame * 1000 // 15)
            positions.append(dict(x=x, z=z))
        rows.append(dict(case=case, initial_speed=initial,
                         changes={str(k): v for k, v in sorted(changes.items())}, positions=positions))
    deps = {p.relative_to(ROOT).as_posix(): sha(p) for p in (
        Path(__file__), HERE / 'device_session_k1a.py', ROOT / 'server/combat_gateway/collision.py',
        ROOT / 'server/combat_gateway/mapper.py', ROOT / 'server/combat_gateway/mapper_data.json',
        C9 / 'mapper_buildings.json', ROOT / 'analysis/phase7k0-kit-contract/live/device_session.py',
        ROOT / 'analysis/phase7d2-removal-lifecycle/device_probe.py', ROOT / 'dev-overrides/prepare.py',
        ROOT / 'dev-overrides/build_nxs.py')}
    return dict(seed=SEED, frames=FRAMES, schedules={k: [v[0], {str(f): s for f, s in v[1].items()}]
                                                     for k, v in SCHEDULES.items()},
                cases=rows, dependencies=deps, native_sha256=NATIVE, map_sha256=[m['sha256'] for m in MAPPER_DATA['maps']],
                criterion='GX: every frame position exactly equal (as the accepted 7C-9 oracle)',
                owner_approved=False)


PROBE = r'''
def _phase7k1a_speed_oracle():
    import mapper, game3d, json, os, traceback
    result = dict(version=1, run_env=mapper.RUN_ENV_SERVER, fps=30, repetitions=2,
        native_sha256='63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f', cases=[], errors=[])
    buildings = __BUILDINGS__
    cases = __CASES__
    for repetition in range(2):
        for case in cases:
            row = dict(name=case['name'], repetition=repetition, returns=[], positions=[], tile_returns=[],
                       inputs=dict(start=case['start'], angle=case['angle'], reset=case['reset'], layers=case['layers'],
                                   initial_speed=case['initial_speed'], changes=case['changes'], frames=case['frames']))
            try:
                if not mapper.Create('', '5v5_marvel', 0):
                    raise ValueError('mapper create failed')
                mapper.SetFPS(30)
                mapper.SetObstacleTable({(0, 12): 0, (1, 13): 0})
                mapper.SetUseWorldCoor(False)
                mapper.SetRunEnv(mapper.RUN_ENV_SERVER)
                mapper.CreateSubTile(3, 0, 0, 0, 0., '5v5_marvel_inquanshui', 0.)
                mapper.SetObstacleTableByTile(3, {(0, 12): 0, (1, 13): 0})
                for building in buildings:
                    info = dict(building['mapper'])
                    info['shape'] = mapper.SHAPE_CIRCLE if info['shape'] == 'circle' else mapper.SHAPE_OBB
                    mapper.AddBuilding(info)
                x, z = case['start']
                row['add'] = mapper.AddUnit(dict(id=900001, faction=1, x=x, z=z, radius=2., model_radius=5.5,
                    speed=case['initial_speed'], priority=0, map_class=0, obstacle_class=10, flying=False,
                    steering_speed=999., walkable_angle=999., enable_portal=True, tile_id=0))
                mapper.SetNoObstacle(900001, True)
                for frame in range(case['frames']):
                    elapsed = (frame + 1) * 1000 // 15
                    if case['layers'] and elapsed in (1000, 7000):
                        here = mapper.GetCurrentPositionInfo(900001)
                        row['tile_returns'].append([frame, mapper.SetParentTile(
                            900001, 3 if elapsed == 1000 else 0, here['x'], here['z'], case['angle'])])
                    if str(frame) in case['changes']:
                        row['returns'].append([frame, mapper.SetSpeed(900001, case['changes'][str(frame)])])
                    if case['reset']:
                        mapper.InitUnitTrace(900001)
                    pos = mapper.MoveOneStep(900001, case['angle'], elapsed - frame * 1000 // 15)
                    row['positions'].append(dict(pos) if isinstance(pos, dict) else pos)
                mapper.RemoveUnit(900001)
                result['cases'].append(row)
            except Exception:
                row['error'] = traceback.format_exc()
                result['errors'].append(row)
            finally:
                try:
                    mapper.Terminate()
                except Exception:
                    pass
    with open(os.path.join(game3d.get_doc_dir(), 'phase7k0-k1a-speed-oracle.json'), 'w') as stream:
        stream.write(json.dumps(result, default=repr))
    print('PHASE7K1A_SPEED_ORACLE_DONE %s %s' % (len(result['cases']), len(result['errors'])))
_phase7k1a_speed_oracle()
'''


def probe_source(frozen):
    buildings = json.loads((C9 / 'mapper_buildings.json').read_text())
    cases = [dict(row['case'], initial_speed=row['initial_speed'], changes=row['changes'], frames=FRAMES)
             for row in frozen['cases']]
    source = PROBE.replace('__BUILDINGS__', repr(buildings)).replace('__CASES__', repr(cases))
    assert '__BUILDINGS__' not in source and '__CASES__' not in source
    return source.encode('ascii')


def build():
    frozen = json.loads(FROZEN.read_text())
    assert frozen == forecast(), 'post-freeze dependency or prediction drift'
    assert sha(ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so') == NATIVE
    assert json.loads((PRIVATE / 'package-hashes-before.json').read_text())[1] == NATIVE
    source = probe_source(frozen)
    sys.path.insert(0, str(ROOT / 'dev-overrides'))
    spec = importlib.util.spec_from_file_location('speed_prepare', ROOT / 'dev-overrides/prepare.py')
    prepare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prepare)
    original = prepare.build
    prepare.build = lambda text, name: original(text + b'\n' + source, name)
    sys.argv = ['prepare.py', 'combat-observe']
    prepare.main()
    generated = ROOT / 'dev-overrides/generated/script/game_hall/__init__.nxs'
    (PRIVATE / 'observer.nxs').write_bytes(generated.read_bytes())
    with BUILD.open('x', encoding='utf-8') as stream:
        json.dump(dict(native_sha256=NATIVE, frozen_sha256=sha(FROZEN), overlay_sha256=sha(generated),
                       probe_source_sha256=hashlib.sha256(source).hexdigest()), stream, indent=2)
        stream.write('\n')
    print('Hash-gated speed oracle overlay built')


def compare(data, frozen):
    assert frozen == forecast(), 'post-freeze dependency or prediction drift'
    # ``fps`` is a constant echoed by the probe after ``SetFPS(30)``; it is not a native measurement.
    assert data['native_sha256'] == NATIVE and data['run_env'] == 0
    built = json.loads(BUILD.read_text())
    assert built['frozen_sha256'] == sha(FROZEN) and built['native_sha256'] == NATIVE
    assert built['probe_source_sha256'] == hashlib.sha256(probe_source(frozen)).hexdigest()
    assert sha(PRIVATE / 'observer.nxs') == built['overlay_sha256'], 'staged overlay differs from build record'
    assert data['version'] == 1 and data['repetitions'] == 2 and not data['errors']
    count = len(frozen['cases'])
    assert len(data['cases']) == 2 * count
    results = []
    for index, want in enumerate(frozen['cases']):
        row, again = data['cases'][index], data['cases'][index + count]
        assert row['repetition'] == 0 and again['repetition'] == 1
        strip = lambda value: {k: v for k, v in value.items() if k != 'repetition'}
        assert strip(row) == strip(again), 'nonidentical repetition'
        assert row['name'] == want['case']['name'] and row['add'] is True
        case = want['case']
        assert row['inputs'] == dict(start=case['start'], angle=case['angle'], reset=case['reset'],
                                     layers=case['layers'], initial_speed=want['initial_speed'],
                                     changes=want['changes'], frames=FRAMES), 'captured inputs differ from frozen'
        assert [r[0] for r in row['tile_returns']] == ([14, 104] if case['layers'] else []), 'tile switch frames'
        # SetSpeed return values are recorded and must be explained, not assumed.
        assert [r[0] for r in row['returns']] == [int(f) for f in want['changes']], 'SetSpeed call frames'
        assert len(row['positions']) == len(want['positions']) == FRAMES
        errors = []
        for got, predicted in zip(row['positions'], want['positions']):
            assert isinstance(got, dict) and all(type(got[k]) in (int, float) and math.isfinite(got[k])
                                                  for k in ('x', 'z')), 'malformed native position'
            errors.append(max(abs(got['x'] - predicted['x']), abs(got['z'] - predicted['z'])))
        first = next((i for i, e in enumerate(errors) if e), None)
        results.append(dict(name=row['name'], schedule=want['case']['schedule'], set_speed_returns=row['returns'],
                            set_parent_tile_returns=row['tile_returns'],
                            max_axis_error=max(errors),
                            first_mismatch_frame=first, exact=max(errors) == 0))
    return dict(cases=results, exact=all(r['exact'] for r in results), identical_repetitions=True,
                positions=sum(FRAMES for _ in results), capture_sha256=sha(CAPTURE), frozen_sha256=sha(FROZEN),
                owner_approved=False, classification='GX candidate only if exact; otherwise evidence for a proposal')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['freeze', 'build', 'compare', 'check'])
    mode = parser.parse_args().mode
    if mode == 'freeze':
        assert not CAPTURE.exists()
        with FROZEN.open('x', encoding='utf-8') as stream:
            json.dump(forecast(), stream, indent=2)
            stream.write('\n')
        print('Frozen', len(cases()), 'held-out speed cases before capture')
    elif mode == 'build':
        build()
    else:
        result = compare(json.loads(CAPTURE.read_text()), json.loads(FROZEN.read_text()))
        text = json.dumps(result, indent=2) + '\n'
        if mode == 'check':
            assert COMPARISON.read_text() == text
        else:
            with COMPARISON.open('x', encoding='utf-8') as stream:
                stream.write(text)
        print(json.dumps({k: v for k, v in result.items() if k != 'cases'}, indent=2))
