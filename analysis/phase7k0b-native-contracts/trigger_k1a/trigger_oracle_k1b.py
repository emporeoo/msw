"""Prospective native oracle for C-TRIGGER unit triggers against ``kit_triggers.TriggerMapper``.

Static chain: STATIC_BINDING_K1B.md (independent scrutiny: REVIEW_STATIC_BINDING_K1B.md).
Tooling reviews: REVIEW_TOOLING_K1B.md, _V2.md and _V3.md (all required items addressed in v4).
This tool freezes replacement predictions for a held-out matrix before any capture, builds a
hash-gated probe for the exact ARM64 client in RUN_ENV_SERVER, and compares the capture
exactly. A fully exact result is a GX candidate on these fixtures only; any residual is
evidence for an owner proposal, never a self-approved bound.

Each case creates and terminates its own mapper (``Create`` failure raises, as in the speed and
7K-0 probes). Units are placed with ``AddUnit`` and moved with ``SimpleTransport``;
``SetNoObstacle`` keeps them off the obstacle solver. Every native call made by the probe is
recorded as ``[name, id-or-None, return]``, including setters, the final ``RemoveUnit`` and
``Terminate``. After each ``RemoveUnit`` the probe records ``GetCurrentPositionInfo`` of the
removed id (``RemovedEcho``). After every step it calls ``UpdateTrigger`` and records its raw
result and ``GetCurrentPositionInfo`` for each live unit.

Per-case status: ``exact`` | ``membership residual`` (an UpdateTrigger row list differs) |
``gadget return residual`` (an AddGadgets/RemoveGadgets return differs in type or value) |
``inconclusive placement`` (a unit echo differs from its intended float32 input) |
``inconclusive setup`` (a Create/AddUnit/AddBuilding return, CONFIRMED True by precedent, was
anything else, or a removed unit's echo was not one of the INFERRED "absent" values). A native
shape surprise raises instead of passing.

Modes: preview | freeze | build | compare | check. Raw captures stay under ignored private/.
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
PHASE = HERE.parent
ROOT = HERE.parents[2]
C9 = ROOT / 'analysis/phase7c9-collision-replication'
sys.path.insert(0, str(ROOT))
from server.combat_gateway import kit_triggers  # noqa: E402
from server.combat_gateway.kit_triggers import TriggerMapper, f32  # noqa: E402

NATIVE = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'
FROZEN = HERE / 'trigger_frozen_k1b.json'
PRIVATE = PHASE / 'private/trigger-session0'
CAPTURE_NAME = 'phase7k0-k1b-trigger-oracle.json'
CAPTURE = PRIVATE / CAPTURE_NAME
COMPARISON = HERE / 'trigger_comparison_k1b.json'
BUILD = HERE / 'build-trigger-k1b.json'
SEED = 70215
FRIENDLY, HOSTILE = kit_triggers.FRIENDLY_BIT, kit_triggers.HOSTILE_BIT
HERO = dict(radius=2.0, model_radius=5.5)
SOLDIER = dict(radius=1.0, model_radius=2.5)
CRITERION = ('exact equality of every UpdateTrigger row list, every AddGadgets/RemoveGadgets '
             'return and every placement echo; GX candidate only if every case is exact')
#: Calls whose native return is CONFIRMED True by accepted captures (7K-0, crash). AddGadgets
#: and RemoveGadgets returns are predicted by the model; every other call is reported by value.
EXPECTED_TRUE = ('Create', 'AddUnit', 'AddBuilding')
#: ``repr`` of a ``GetCurrentPositionInfo`` result that means "no such unit" (INFERRED).
REMOVED_ECHOES = ('None', '{}', 'False')
DEPENDENCIES = (
    'server/combat_gateway/kit_triggers.py',
    'analysis/phase7c9-collision-replication/mapper_buildings.json',
    'analysis/phase7k0b-native-contracts/trigger_k1a/device_session_k1b.py',
    'analysis/phase7k0b-native-contracts/trigger_k1a/test_kit_triggers_k1b.py',
    'analysis/phase7k0b-native-contracts/trigger_k1a/test_trigger_checker_k1b.py',
    'analysis/phase7k0-kit-contract/live/device_session.py',
    'analysis/phase7d2-removal-lifecycle/device_probe.py',
    'dev-overrides/prepare.py',
    'dev-overrides/build_nxs.py',
)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def map_buildings():
    return json.loads((C9 / 'mapper_buildings.json').read_text())


def unit(guid, x, z, faction=1, kind=HERO, **extra):
    return dict(dict(id=guid, x=float(x), z=float(z), faction=faction, **kind), **extra)


def building(guid, x, z, model_radius, radius, faction=1):
    return dict(id=guid, x=float(x), z=float(z), model_radius=float(model_radius),
                radius=float(radius), faction=faction)


def trig(trigger_id, owner, r=0, sub_type=0):
    return dict(id=trigger_id, owner=owner, r=r, sub_type=sub_type)


def step(**changes):
    keys = ('moves', 'add_units', 'remove_units', 'add_triggers', 'remove_triggers')
    assert set(changes) <= set(keys)
    return {key: changes.get(key, []) for key in keys}


def boundary_cases():
    """Axis and diagonal boundaries.

    On each axis one candidate sits at exactly ``d == r + c`` (strict, excluded) and one sits
    ``2**-14`` inside (between 2 and 128 float32 ulps at these magnitudes, so float32 and double
    agree on the axes). Only the four diagonal cases separate float32 from double arithmetic;
    ``tower-29-axis`` is an exact float32 boundary that both arithmetics exclude.
    """
    rows = []
    for name, base in (('mid', (0., 0.)), ('lane', (-300., -450.))):
        bx, bz = base
        for r in (0, 3, 10):
            for kind_name, kind in (('hero', HERO), ('soldier', SOLDIER)):
                reach = r + kind['model_radius']
                inside = float(f32(bx + reach) - 2 ** -14)
                rows.append(dict(name='axis-%s-r%d-%s' % (name, r, kind_name), map=False,
                    units=[unit(900001, bx, bz), unit(900010, bx + reach, bz, kind=kind),
                           unit(900011, inside, bz, kind=kind), unit(900012, bx, bz - reach, kind=kind)],
                    buildings=[], steps=[step(add_triggers=[trig(700001, 900001, r)]),
                                         step(moves=[[900010, bx + reach - 0.5, bz]]),
                                         step(moves=[[900010, bx + reach + 0.5, bz], [900012, bx, bz - reach + 0.001]])]))
        for r in (0, 4):
            reach = r + HERO['model_radius']
            points = [(bx + reach * 0.6, bz + reach * 0.8), (bx - reach * 0.8, bz + reach * 0.6),
                      (bx + reach * 0.28, bz - reach * 0.96), (bx - reach * 0.96, bz - reach * 0.28)]
            rows.append(dict(name='diag-%s-r%d' % (name, r), map=False,
                units=[unit(900001, bx, bz)] + [unit(900020 + i, x, z) for i, (x, z) in enumerate(points)],
                buildings=[], steps=[step(add_triggers=[trig(700001, 900001, r)])]))
    return rows


def structure_cases():
    bx, bz = 0., 0.
    rows = []
    rows.append(dict(name='owner-radius-ignored', map=False,
        units=[unit(900001, bx, bz, model_radius=20.0, radius=8.0), unit(900002, bx + 6.0, bz, kind=SOLDIER),
               unit(900003, bx + 5.0, bz, kind=HERO)],
        buildings=[], steps=[step(add_triggers=[trig(700001, 900001)])]))
    # Fallback to the collision radius (INFERRED binding: unit +0x30 is the AddUnit ``radius``).
    # 2.9 vs 3.1 at radius 3.0 separates "fallback absent" from "derived radius differs".
    rows.append(dict(name='unit-radius-fallback', map=False,
        units=[unit(900001, bx, bz), unit(900002, bx + 2.9, bz, model_radius=0.0, radius=3.0),
               unit(900003, bx - 3.1, bz, model_radius=0.0, radius=3.0),
               unit(900004, bx, bz + 3.5, model_radius=-1.0, radius=4.0),
               unit(900005, bx, bz - 2.5, model_radius=0.0, radius=3.0)],
        buildings=[], steps=[step(add_triggers=[trig(700001, 900001)])]))
    # Building grid: model radius; |model_radius| < 0.001 fallback (0.0 and 0.0005, each at 5.5
    # so the fallback decides membership); a negative model radius that does not fall back; 60.0.
    rows.append(dict(name='building-grid', map=False,
        units=[unit(900001, bx, bz, radius=0.5)],
        # r = 2 keeps the owner outside every building's collision disk (review v2, item A):
        # with the fallback 800003/800004 reach 6 > 5.5, without it 2; 800005 reaches 4 only if
        # a negative model radius fell back, else 1, at distance 3.
        buildings=[building(800001, bx + 14.0, bz, 15.0, 6.0), building(800002, bx - 18.0, bz, 15.0, 6.0),
                   building(800003, bx, bz + 5.5, 0.0, 4.0), building(800004, bx, bz - 5.5, 0.0005, 4.0),
                   building(800005, bx + 3.0, bz, -1.0, 2.0), building(800006, bx - 9.0, bz - 9.0, 60.0, 3.0)],
        steps=[step(add_triggers=[trig(700001, 900001, 2)]),
               step(moves=[[900001, bx - 1.0, bz]]), step(moves=[[900001, bx - 40.0, bz]])]))
    rows.append(dict(name='building-owner', map=False,
        units=[unit(900001, bx + 10.0, bz), unit(900002, bx + 30.0, bz)],
        buildings=[building(800001, bx, bz, 15.0, 6.0), building(800002, bx + 12.0, bz + 12.0, 3.0, 3.0)],
        steps=[step(add_triggers=[trig(700001, 800001, 5)]), step(moves=[[900002, bx + 24.0, bz]])]))
    group = [unit(900001, bx, bz, faction=1), unit(900002, bx + 2., bz, faction=1),
             unit(900003, bx - 2., bz, faction=2), unit(900005, bx, bz - 2., faction=0)]
    for label, sub in (('none', 0), ('friendly', FRIENDLY), ('hostile', HOSTILE), ('both', FRIENDLY | HOSTILE)):
        rows.append(dict(name='faction-%s' % label, map=False, units=list(group), buildings=[],
            steps=[step(add_triggers=[trig(700001, 900001, 1, sub)])]))
    # Signed clamp: -1 is kept (differs from owner faction 0); 5 and 7 clamp to 0.
    for label, sub in (('friendly', FRIENDLY), ('hostile', HOSTILE)):
        rows.append(dict(name='faction-range-%s' % label, map=False,
            units=[unit(900001, bx, bz, faction=0), unit(900002, bx + 2., bz, faction=-1),
                   unit(900003, bx - 2., bz, faction=5), unit(900004, bx, bz + 2., faction=0)],
            buildings=[], steps=[step(add_triggers=[trig(700001, 900001, 1, sub)])]))
    rows.append(dict(name='faction-clamped-owner', map=False,
        units=[unit(900001, bx, bz, faction=7), unit(900002, bx + 2., bz, faction=0),
               unit(900003, bx - 2., bz, faction=1)],
        buildings=[], steps=[step(add_triggers=[trig(700001, 900001, 1, FRIENDLY)])]))
    rows.append(dict(name='ordering', map=False,
        units=[unit(900001, bx, bz), unit(900050, bx + 30., bz), unit(900007, bx - 30., bz),
               unit(900033, bx, bz + 30.), unit(900002, bx + 3., bz)],
        buildings=[], steps=[
            step(add_triggers=[trig(700001, 900001, 2)]),
            step(moves=[[900050, bx + 3., bz + 1.], [900007, bx - 3., bz], [900033, bx, bz + 3.]]),
            step(),
            step(moves=[[900050, bx + 30., bz], [900002, bx + 30., bz + 5.]]),
            step(moves=[[900007, bx - 30., bz], [900033, bx, bz + 30.], [900002, bx + 1., bz]])]))
    rows.append(dict(name='multi-trigger', map=False,
        units=[unit(900001, bx, bz), unit(900002, bx + 20., bz), unit(900003, bx + 4., bz),
               unit(900004, bx + 22., bz)],
        buildings=[], steps=[
            step(add_triggers=[trig(700009, 900002), trig(700001, 900001), trig(700005, 900003)]),
            step(moves=[[900004, bx + 4., bz + 1.]]),
            step(remove_triggers=[700001]),
            step(moves=[[900004, bx + 22., bz], [900003, bx + 20., bz + 2.]]),
            step(add_triggers=[trig(700002, 900004)])]))
    rows.append(dict(name='duplicate-trigger-id', map=False,
        units=[unit(900001, bx, bz), unit(900002, bx + 2., bz), unit(900003, bx + 40., bz),
               unit(900004, bx + 41., bz)],
        buildings=[], steps=[step(add_triggers=[trig(700001, 900001)]),
                             step(add_triggers=[trig(700001, 900003)]),
                             step(remove_triggers=[700001, 700001])]))
    rows.append(dict(name='removal', map=False,
        units=[unit(900001, bx, bz), unit(900002, bx + 2., bz), unit(900003, bx - 2., bz),
               unit(900004, bx + 40., bz), unit(900005, bx + 42., bz)],
        buildings=[], steps=[
            step(add_triggers=[trig(700001, 900001), trig(700002, 900004)]),
            step(remove_units=[900002]),
            step(remove_units=[900004]),
            step(add_units=[unit(900002, bx + 1., bz)]),
            step(add_units=[unit(900004, bx + 40., bz)])]))
    # Grid freshness: candidate 900002 moves from x = 400 (outside the r + 64 box unless a grid
    # cell is wider than about 336 units, an UNKNOWN cell-size assumption) straight into range.
    # The owner's long moves only exercise candidate lookup around a live-read owner position;
    # they are not a freshness test.
    rows.append(dict(name='grid-freshness', map=False,
        units=[unit(900001, bx, bz), unit(900002, bx + 400., bz), unit(900003, -300., -460.)],
        buildings=[building(800001, -300., -430., 15.0, 3.0)],
        steps=[step(add_triggers=[trig(700001, 900001)]),
               step(moves=[[900002, bx + 3., bz]]),
               step(moves=[[900001, -300., -455.]]),
               step(moves=[[900001, -300., -418.]]),
               step(moves=[[900002, bx + 400., bz], [900001, bx, bz]])]))
    # A unit and a building sharing one id collapse into one member (static: set keyed by id).
    rows.append(dict(name='id-collision', map=False,
        units=[unit(900001, bx, bz), unit(900060, bx + 2., bz)],
        buildings=[building(900060, bx - 10., bz, 15.0, 3.0)],
        steps=[step(add_triggers=[trig(700001, 900001)]), step(moves=[[900060, bx + 40., bz]])]))
    return rows


def tower_cases():
    """``home_speed_refresh`` geometry: hero owner, r = 0, against the map's own buildings."""
    from server.combat_gateway.mapper import MapperAssets
    grid = MapperAssets(C9 / 'private/maps').grid(1, 0)
    rows = []
    towers = {row['mapper']['id']: row['mapper'] for row in map_buildings()}
    rng = random.Random(SEED)
    for tower_id in (29, 22, 36, 39):
        tower = towers[tower_id]
        tx, tz = tower['x'], tower['z']
        reach = tower['model_radius']
        path = [reach + 4., reach + 0.25, reach, reach - 0.25, reach - 3., reach + 0.5]
        # Seeded radial direction, redrawn until every intended point is clear 7C-9 terrain.
        while True:
            angle = rng.uniform(0, 6.283185307179586)
            ux, uz = math.cos(angle), math.sin(angle)
            if all(grid.clear(round(tx + ux * d, 4), round(tz + uz * d, 4)) for d in path + [reach + 8.]):
                break
        steps = [step(add_triggers=[trig(700001, 900001)])]
        steps += [step(moves=[[900001, round(tx + ux * d, 4), round(tz + uz * d, 4)]]) for d in path]
        rows.append(dict(name='tower-%d' % tower_id, map=True,
            units=[unit(900001, round(tx + ux * (reach + 8.), 4), round(tz + uz * (reach + 8.), 4),
                        faction=tower['faction'])],
            buildings=[], steps=steps))
    tower = towers[29]
    # ``f32(tx) + 15`` is exactly representable, so the float32 difference is exactly 15.0.
    exact = float(f32(tower['x'])) + 15.0
    assert f32(exact) == exact and f32(exact - f32(tower['x'])) == 15.0
    rows.append(dict(name='tower-29-axis', map=True,
        units=[unit(900001, tower['x'] + 20., tower['z'], faction=1)], buildings=[],
        steps=[step(add_triggers=[trig(700001, 900001)]),
               step(moves=[[900001, exact, tower['z']]]),
               step(moves=[[900001, exact - 2 ** -12, tower['z']]])]))
    return rows


def cases():
    rows = boundary_cases() + structure_cases() + tower_cases()
    assert len({row['name'] for row in rows}) == len(rows)
    return rows


def terrain_clear(rows):
    """Host-side 7C-9 clear-cell check of every intended unit position (recommendation 4)."""
    from server.combat_gateway.mapper import MapperAssets
    grid = MapperAssets(C9 / 'private/maps').grid(1, 0)
    blocked = []
    for case in rows:
        points = [(u['id'], u['x'], u['z']) for u in case['units']]
        for change in case['steps']:
            points += [tuple(move) for move in change['moves']]
            points += [(u['id'], u['x'], u['z']) for u in change['add_units']]
        blocked += [[case['name'], guid, x, z] for guid, x, z in points if not grid.clear(x, z)]
    return blocked


def predict(case):
    model = TriggerMapper()
    if case['map']:
        for row in map_buildings():
            info = row['mapper']
            model.add_building(info['id'], info['x'], info['z'], info['model_radius'], info['radius'],
                               info['faction'])
    for row in case['buildings']:
        model.add_building(row['id'], row['x'], row['z'], row['model_radius'], row['radius'], row['faction'])
    for row in case['units']:
        model.add_unit(row['id'], row['x'], row['z'], row['model_radius'], row['radius'], row['faction'])
    out = []
    for now, change in enumerate(case['steps']):
        for guid, x, z in change['moves']:
            model.move_unit(guid, x, z)
        for guid in change['remove_units']:
            model.remove_unit(guid)
        for row in change['add_units']:
            model.add_unit(row['id'], row['x'], row['z'], row['model_radius'], row['radius'], row['faction'])
        removed = [model.remove_trigger(trigger_id) for trigger_id in change['remove_triggers']]
        added = [model.add_unit_trigger(row['id'], row['owner'], row['r'], row['sub_type'])
                 for row in change['add_triggers']]
        out.append(dict(rows=[dict(id=trigger_id, enter=enter, leave=leave)
                              for trigger_id, enter, leave in model.update(now)],
                        add_gadgets=added, remove_gadgets=removed))
    return out


def forecast():
    rows = cases()
    return dict(version=2, native_sha256=NATIVE, oracle_sha256=sha(Path(__file__)), seed=SEED,
                dependencies={name: sha(ROOT / name) for name in DEPENDENCIES},
                criterion=CRITERION, owner_approved=False, terrain_blocked=terrain_clear(rows),
                expected_done='PHASE7K1B_TRIGGER_ORACLE_DONE %d 0' % (2 * len(rows)),
                cases=[dict(case=case, predicted=predict(case)) for case in rows])


PROBE = r'''
def _phase7k1b_trigger_oracle():
    import json, os, traceback
    import game3d, mapper
    buildings = __BUILDINGS__
    cases = __CASES__
    result = dict(version=2, native_sha256='__NATIVE__', frozen_sha256='__FROZEN_SHA__', repetitions=2,
                  run_env=mapper.RUN_ENV_SERVER, gadget_trigger_unit=mapper.GADGET_TRIGGER_UNIT,
                  faction_constants=dict(friendly=getattr(mapper, 'AGGREGATE_FACTION_FRIENDLY', None),
                                         hostile=getattr(mapper, 'AGGREGATE_FACTION_HOSTILE', None),
                                         both=getattr(mapper, 'AGGREGATE_FACTION_BOTH', None)),
                  cases=[], errors=[])

    def add_unit(calls, row):
        calls.append(['AddUnit', row['id'], mapper.AddUnit(dict(id=row['id'], faction=row['faction'],
            x=row['x'], z=row['z'], radius=row['radius'], model_radius=row['model_radius'], speed=36.,
            priority=0, map_class=0, obstacle_class=10, flying=False, steering_speed=999.,
            walkable_angle=999., enable_portal=True, tile_id=0))])
        calls.append(['SetNoObstacle', row['id'], mapper.SetNoObstacle(row['id'], True)])

    for repetition in range(2):
        for case in cases:
            row = dict(name=case['name'], repetition=repetition, inputs=case, setup=[], steps=[], teardown=[])
            live = []
            try:
                created = mapper.Create('', '5v5_marvel', 0)
                row['setup'].append(['Create', None, created])
                if created is not True:
                    raise ValueError('mapper create failed')
                row['setup'].append(['SetFPS', None, mapper.SetFPS(30)])
                row['setup'].append(['SetObstacleTable', None, mapper.SetObstacleTable({(0, 12): 0, (1, 13): 0})])
                row['setup'].append(['SetUseWorldCoor', None, mapper.SetUseWorldCoor(False)])
                row['setup'].append(['SetRunEnv', None, mapper.SetRunEnv(mapper.RUN_ENV_SERVER)])
                if case['map']:
                    for item in buildings:
                        info = dict(item['mapper'])
                        info['shape'] = mapper.SHAPE_CIRCLE if info['shape'] == 'circle' else mapper.SHAPE_OBB
                        row['setup'].append(['AddBuilding', info['id'], mapper.AddBuilding(info)])
                for item in case['buildings']:
                    info = dict(id=item['id'], faction=item['faction'], x=item['x'], z=item['z'], o=0.,
                                radius=item['radius'], model_radius=item['model_radius'], obstacle_class=10,
                                unobstructed_sight=False, tile_id=0, shape=mapper.SHAPE_CIRCLE)
                    row['setup'].append(['AddBuilding', item['id'], mapper.AddBuilding(info)])
                for item in case['units']:
                    add_unit(row['setup'], item)
                    live.append(item['id'])
                for change in case['steps']:
                    calls = []
                    for guid, x, z in change['moves']:
                        calls.append(['SimpleTransport', guid, mapper.SimpleTransport(guid, x, z, 0.)])
                    for guid in change['remove_units']:
                        calls.append(['RemoveUnit', guid, mapper.RemoveUnit(guid)])
                        try:
                            echo = repr(mapper.GetCurrentPositionInfo(guid))
                        except Exception:
                            echo = 'raised: ' + traceback.format_exc().splitlines()[-1]
                        calls.append(['RemovedEcho', guid, echo])
                        live.remove(guid)
                    for item in change['add_units']:
                        add_unit(calls, item)
                        live.append(item['id'])
                    for trigger_id in change['remove_triggers']:
                        calls.append(['RemoveGadgets', trigger_id, mapper.RemoveGadgets(trigger_id)])
                    for item in change['add_triggers']:
                        calls.append(['AddGadgets', item['id'], mapper.AddGadgets(dict(id=item['id'],
                            type=mapper.GADGET_TRIGGER_UNIT, r=item['r'], int_param=item['owner'],
                            int_param2=0, sub_type=item['sub_type']))])
                    update = mapper.UpdateTrigger()
                    positions = {}
                    for guid in live:
                        info = mapper.GetCurrentPositionInfo(guid)
                        positions[str(guid)] = [info['x'], info['z']] if isinstance(info, dict) else repr(info)
                    row['steps'].append(dict(calls=calls, update=update, positions=positions))
                for guid in live:
                    row['teardown'].append(['RemoveUnit', guid, mapper.RemoveUnit(guid)])
                result['cases'].append(row)
            except Exception:
                row['error'] = traceback.format_exc()
                result['errors'].append(row)
            finally:
                try:
                    row['teardown'].append(['Terminate', None, mapper.Terminate()])
                except Exception:
                    row['teardown'].append(['Terminate', None, traceback.format_exc()])
    with open(os.path.join(game3d.get_doc_dir(), '__CAPTURE__'), 'w') as stream:
        stream.write(json.dumps(result, default=repr))
    print('PHASE7K1B_TRIGGER_ORACLE_DONE %s %s' % (len(result['cases']), len(result['errors'])))
_phase7k1b_trigger_oracle()
'''


def probe_source(frozen, frozen_sha):
    source = (PROBE.replace('__BUILDINGS__', repr(map_buildings()))
              .replace('__CASES__', repr([row['case'] for row in frozen['cases']]))
              .replace('__NATIVE__', NATIVE).replace('__FROZEN_SHA__', frozen_sha)
              .replace('__CAPTURE__', CAPTURE_NAME))
    assert '__' + 'BUILDINGS__' not in source and '__' + 'CASES__' not in source
    return source.encode('ascii')


def build():
    frozen = json.loads(FROZEN.read_text())
    assert frozen == forecast(), 'post-freeze dependency or prediction drift'
    assert not frozen['terrain_blocked'], 'intended position on blocked terrain'
    assert sha(ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so') == NATIVE
    assert json.loads((PRIVATE / 'package-hashes-before.json').read_text())[1] == NATIVE
    source = probe_source(frozen, sha(FROZEN))
    sys.path.insert(0, str(ROOT / 'dev-overrides'))
    spec = importlib.util.spec_from_file_location('trigger_prepare', ROOT / 'dev-overrides/prepare.py')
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
                       oracle_sha256=sha(Path(__file__)),
                       probe_source_sha256=hashlib.sha256(source).hexdigest()), stream, indent=2)
        stream.write('\n')
    print('Hash-gated trigger oracle overlay built')


def native_rows(update):
    """``UpdateTrigger`` -> ``[{'id', 'enter', 'leave'}]``; anything but the exact shape raises."""
    assert isinstance(update, dict) and set(update) == {'triggers'}, 'unexpected UpdateTrigger shape'
    assert isinstance(update['triggers'], list), 'UpdateTrigger triggers is not a list'
    rows = []
    for item in update['triggers']:
        assert isinstance(item, dict) and set(item) == {'id', 'enter', 'leave'}, 'unexpected trigger row'
        assert type(item['id']) is int, 'non-integer trigger id'
        for key in ('enter', 'leave'):
            assert isinstance(item[key], list) and all(type(g) is int for g in item[key]), 'bad id list'
        rows.append(dict(id=item['id'], enter=list(item['enter']), leave=list(item['leave'])))
    return rows


def expected_calls(case, number):
    change = case['steps'][number]
    calls = [['SimpleTransport', guid] for guid, _, _ in change['moves']]
    for guid in change['remove_units']:
        calls += [['RemoveUnit', guid], ['RemovedEcho', guid]]
    for item in change['add_units']:
        calls += [['AddUnit', item['id']], ['SetNoObstacle', item['id']]]
    calls += [['RemoveGadgets', trigger_id] for trigger_id in change['remove_triggers']]
    calls += [['AddGadgets', item['id']] for item in change['add_triggers']]
    return calls


def compare_case(row, want):
    """Classify one captured case against its frozen prediction."""
    case = want['case']
    assert row['name'] == case['name'] and row['inputs'] == case, 'captured inputs differ from frozen'
    assert len(row['steps']) == len(case['steps']) == len(want['predicted'])
    expected_setup = (['Create', 'SetFPS', 'SetObstacleTable', 'SetUseWorldCoor', 'SetRunEnv']
                      + ['AddBuilding'] * (len(map_buildings()) * case['map'] + len(case['buildings']))
                      + ['AddUnit', 'SetNoObstacle'] * len(case['units']))
    assert [call[0] for call in row['setup']] == expected_setup, 'setup call list differs'
    setup_failures = [call for call in row['setup'] if call[0] in EXPECTED_TRUE and call[2] is not True]
    mismatches, placement, returns = [], [], []
    expected = {item['id']: (item['x'], item['z']) for item in case['units']}
    live = [item['id'] for item in case['units']]
    for number, (got, predicted) in enumerate(zip(row['steps'], want['predicted'])):
        change = case['steps'][number]
        assert [call[:2] for call in got['calls']] == expected_calls(case, number), 'step call list differs'
        for guid, x, z in change['moves']:
            expected[guid] = (x, z)
        for guid in change['remove_units']:
            live.remove(guid)
            expected.pop(guid)
        for item in change['add_units']:
            live.append(item['id'])
            expected[item['id']] = (item['x'], item['z'])
        assert set(got['positions']) == {str(guid) for guid in live}, 'live unit set differs'
        setup_failures += [call for call in got['calls'] if call[0] in EXPECTED_TRUE and call[2] is not True]
        # A removed unit must no longer have a position (INFERRED: a falsy echo means removed).
        setup_failures += [call for call in got['calls'] if call[0] == 'RemovedEcho'
                           and call[2] not in REMOVED_ECHOES]
        native_add = [call[2] for call in got['calls'] if call[0] == 'AddGadgets']
        native_remove = [call[2] for call in got['calls'] if call[0] == 'RemoveGadgets']
        typed = lambda values: [(type(v).__name__, v) for v in values]
        if (typed(native_add) != typed(predicted['add_gadgets'])
                or typed(native_remove) != typed(predicted['remove_gadgets'])):
            returns.append(dict(step=number, add_gadgets=native_add, remove_gadgets=native_remove,
                                predicted_add=predicted['add_gadgets'],
                                predicted_remove=predicted['remove_gadgets']))
        native = native_rows(got['update'])
        if native != predicted['rows']:
            mismatches.append(dict(step=number, native=native, predicted=predicted['rows']))
        for guid, position in got['positions'].items():
            x, z = expected[int(guid)]
            if position != [f32(x), f32(z)]:
                placement.append(dict(step=number, unit=int(guid), native=position, intended=[f32(x), f32(z)]))
    assert [call[0] for call in row['teardown']] == ['RemoveUnit'] * len(live) + ['Terminate']
    if setup_failures:
        status = 'inconclusive setup'
    elif placement:
        status = 'inconclusive placement'
    elif mismatches:
        status = 'membership residual'
    elif returns:
        status = 'gadget return residual'
    else:
        status = 'exact'
    other = {}
    for call in row['setup'] + [c for s in row['steps'] for c in s['calls']] + row['teardown']:
        if call[0] not in EXPECTED_TRUE + ('AddGadgets', 'RemoveGadgets', 'RemovedEcho'):
            other.setdefault(call[0], set()).add(repr(call[2]))
    return dict(name=case['name'], steps=len(case['steps']), status=status, exact=status == 'exact',
                membership_mismatches=mismatches, gadget_return_mismatches=returns,
                placement_mismatches=placement, setup_failures=setup_failures,
                observed_other_returns={k: sorted(v) for k, v in sorted(other.items())})


def compare(data, frozen, frozen_sha):
    """Compare a capture; build/overlay gates are checked separately by ``gates``."""
    assert frozen == forecast(), 'post-freeze dependency or prediction drift'
    assert data['native_sha256'] == NATIVE and data['frozen_sha256'] == frozen_sha
    assert data['run_env'] == 0 and data['gadget_trigger_unit'] == 5
    assert data['faction_constants'] == dict(friendly=FRIENDLY, hostile=HOSTILE, both=FRIENDLY | HOSTILE)
    assert data['version'] == 2 and data['repetitions'] == 2 and not data['errors'], 'probe errors'
    count = len(frozen['cases'])
    assert len(data['cases']) == 2 * count
    results = []
    for index, want in enumerate(frozen['cases']):
        row, again = data['cases'][index], data['cases'][index + count]
        assert row['repetition'] == 0 and again['repetition'] == 1
        strip = lambda value: {k: v for k, v in value.items() if k != 'repetition'}
        assert strip(row) == strip(again), 'nonidentical repetition'
        results.append(compare_case(row, want))
    statuses, other = {}, {}
    for result in results:
        statuses[result['status']] = statuses.get(result['status'], 0) + 1
        for name, values in result['observed_other_returns'].items():
            other.setdefault(name, set()).update(values)
    return dict(cases=results, exact=all(r['exact'] for r in results), statuses=statuses,
                membership_exact=all(not r['membership_mismatches'] for r in results),
                observed_other_returns={k: sorted(v) for k, v in sorted(other.items())},
                identical_repetitions=True, case_count=count, updates=sum(r['steps'] for r in results),
                faction_constants=data['faction_constants'], frozen_sha256=frozen_sha,
                criterion=CRITERION, owner_approved=False,
                classification='GX candidate only if exact; otherwise evidence for a proposal')


def gates():
    built = json.loads(BUILD.read_text())
    assert built['frozen_sha256'] == sha(FROZEN) and built['native_sha256'] == NATIVE
    frozen = json.loads(FROZEN.read_text())
    assert built['probe_source_sha256'] == hashlib.sha256(probe_source(frozen, sha(FROZEN))).hexdigest()
    assert sha(PRIVATE / 'observer.nxs') == built['overlay_sha256'], 'staged overlay differs from build record'
    # Cleanup pulls every extra device file into after/; the overlay that ran must be the staged one.
    pulled = PRIVATE / 'after/dev-phase5a/script/game_hall/__init__.nxs'
    assert pulled.is_file() and sha(pulled) == built['overlay_sha256'], 'device overlay differs from staged'
    return frozen


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['freeze', 'build', 'compare', 'check', 'preview'])
    mode = parser.parse_args().mode
    if mode == 'preview':
        value = forecast()
        print(len(value['cases']), 'cases;', sum(len(c['case']['steps']) for c in value['cases']), 'updates;',
              'blocked', value['terrain_blocked'], ';', value['expected_done'])
        for row in value['cases']:
            print(row['case']['name'], [p['rows'] for p in row['predicted']])
    elif mode == 'freeze':
        assert not CAPTURE.exists()
        value = forecast()
        assert not value['terrain_blocked'], value['terrain_blocked']
        with FROZEN.open('x', encoding='utf-8') as stream:
            json.dump(value, stream, indent=2)
            stream.write('\n')
        print('Frozen', len(value['cases']), 'held-out trigger cases before capture')
    elif mode == 'build':
        build()
    else:
        frozen = gates()
        result = compare(json.loads(CAPTURE.read_text()), frozen, sha(FROZEN))
        result['capture_sha256'] = sha(CAPTURE)
        text = json.dumps(result, indent=2) + '\n'
        if mode == 'check':
            assert COMPARISON.read_text() == text
        else:
            with COMPARISON.open('x', encoding='utf-8') as stream:
                stream.write(text)
        print(json.dumps({k: v for k, v in result.items() if k != 'cases'}, indent=2))
