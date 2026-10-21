"""Opus review checks: projection limits of the 7K-0 native oracle. No recorded-output lookup.

Reads the four sealed captures, cases.json and hash-gated source text only. Candidate models use
registration inputs and arithmetic; native rows are only compared against, never copied.
"""
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from phase import PHASE, ROOT, sha
from extract import encoded
import source as s

CAPTURES = ['session0/native-4.json', 'session5/geometry-1.json', 'session7/extremes-1.json',
            'session8/grazing-1.json']
BUILDINGS = ROOT / 'analysis/phase7c9-collision-replication/mapper_buildings.json'


def f32(v):
    return struct.unpack('<f', struct.pack('<f', v))[0]


def ulp(v):
    a = abs(f32(v))
    return 2.0 ** (math.frexp(a)[1] - 24) if a else 2.0 ** -149


def rows():
    out = {}
    for name in CAPTURES:
        path = PHASE / 'private' / name
        raw = json.loads(path.read_text(encoding='utf-8'))
        n = len(raw['cases']) // 2
        for r in raw['cases'][:n]:
            out[r['id']] = r
    return out


def entities(row, buildings, faction=2):
    """Registered query candidates from probe inputs: units plus hostile static buildings."""
    sx, sz = row['input'].get('start', [-320., -350.])
    units = [(900002, f32(sx + 60), f32(sz), 5.5)]
    units += [(p['id'], f32(sx + p['x']), f32(sz + p['z']), 5.5) for p in row['points']]
    static = [(b['mapper']['id'], b['mapper']['x'], b['mapper']['z'], b['mapper']['model_radius'])
              for b in buildings if b['mapper']['faction'] == faction]
    return (sx, sz), units, static


def shape_candidate(row, buildings, grid):
    typ = row['input']['parameters'].get('type', 1)
    a, b, _ = row['parameters_native']
    (sx, sz), units, static = entities(row, buildings)
    cx = sx + a * .5 if typ == 3 else sx
    chosen = []
    for gid, x, z, radius in units + static:
        dx, dz = x - cx, z - sz
        d = math.hypot(dx, dz)
        if typ == 3:
            inside = abs(dx) <= a / 2 + radius and abs(dz) <= b / 2 + radius
        elif typ == 4:
            inside = b - radius <= d <= a + radius
        elif typ == 2:
            inside = d <= a + radius and abs(math.atan2(dz, dx)) <= b / 360 * math.pi
        else:
            inside = d <= a + radius
        if inside:
            chosen.append(dict(id=gid, key=d, on_grid=grid.index(x, z) is not None))
    return chosen


def shape_review(data, grid):
    buildings = json.loads(BUILDINGS.read_text(encoding='utf-8'))
    cases = []
    for cid, row in data.items():
        if row['input']['kind'] != 'shape':
            continue
        frames = row['frames']
        native = frames[0]['members']
        flag_effect = any(f['members'] != native for f in frames)
        if frames[0].get('source_guard_skipped'):
            cases.append(dict(id=cid, source_guard_skipped=True, model_radius_flag_changed_members=flag_effect))
            continue
        cand = shape_candidate(row, buildings, grid)
        on = {c['id'] for c in cand if c['on_grid']}
        off = {c['id'] for c in cand if not c['on_grid']}
        key = {c['id']: c['key'] for c in cand}
        domain_native = [g for g in native if g not in off]
        native_off = sorted(set(native) - on)
        membership = sorted(domain_native) == sorted(on)
        ordered = [key[g] for g in domain_native if g in key]
        monotone = all(ordered[i] <= ordered[i + 1] for i in range(len(ordered) - 1))
        ties = defaultdict(list)
        for g in domain_native:
            if g in key:
                ties[key[g]].append(g)
        tie_groups = [v for v in ties.values() if len(v) > 1]
        cases.append(dict(
            id=cid, orientation=0., static_buildings_in_native=sorted(g for g in native if g < 900000),
            model_radius_flag_changed_members=flag_effect,
            on_grid_membership_exact=membership, on_grid_distance_order_monotone=monotone,
            exact_distance_tie_groups=tie_groups,
            off_grid_candidates=sorted(off), off_grid_returned_by_native=sorted(set(native) & off),
            native_members_unexplained=native_off if not set(native_off) <= off else []))
    measured = [c for c in cases if not c.get('source_guard_skipped')]
    tie_pairs = Counter()
    for c in measured:
        for g in c['exact_distance_tie_groups']:
            if len(g) == 2 and all(x < 900000 for x in g):
                tie_pairs[(min(g), max(g), g[0] == min(g))] += 1
    return dict(
        candidate='Centre distance <= r + model_radius (5.5 units; static building model_radius), '
                  'fan = radial test then centre-angle test, rectangle = per-axis half extent + radius; '
                  'hostile faction-2 static buildings included; order key = centre distance '
                  '(source point for circle/fan/ring, rectangle centre for rectangles).',
        cases=cases, measured_queries=len(measured),
        on_grid_membership_exact=sum(c['on_grid_membership_exact'] for c in measured),
        on_grid_order_monotone=sum(c['on_grid_distance_order_monotone'] for c in measured),
        queries_with_exact_ties=sum(bool(c['exact_distance_tie_groups']) for c in measured),
        model_radius_flag_effect_cases=sum(c['model_radius_flag_changed_members'] for c in cases),
        orientations_tested=sorted({c.get('orientation', 0.) for c in measured}),
        duplicate_static_tie_order=[dict(pair=[a, b], lower_id_first=first, count=n)
                                   for (a, b, first), n in sorted(tie_pairs.items())],
        off_grid_inconsistency=[c['id'] for c in measured if c['off_grid_candidates']
                                and set(c['off_grid_candidates']) != set(c['off_grid_returned_by_native'])],
        original_model_mismatches=[c['id'] for c in measured if not c['on_grid_membership_exact']] or
                                  'none within the collision-grid domain')


def headings(data):
    out = Counter()
    for r in data.values():
        if r['input']['kind'] != 'bullet':
            continue
        g = r['registration']
        d = (round(g['target_x'] - g['x'], 3), round(g['target_y'] - g['z'], 3))
        if r['input']['mode'] == 'moving':
            d = 'moving target, +x then +z'
        elif g['type'] == 14:
            d = 'unit target +x'
        out[str(d)] += 1
    return dict(sorted(out.items()))


def residual_scaling(data, comparison, grid):
    out = []
    for c in comparison['cases']:
        if c['proposed_class'] != 'GB' or 'max_coordinate_error' not in c:
            continue
        r = data[c['id']]
        coords = [abs(f['position'][k]) for f in r['frames'] for k in 'xyz' if f.get('position')]
        top = max(coords)
        bound = ulp(top)
        err = max(c['max_coordinate_error'], c.get('max_event_coordinate_error', 0.))
        out.append(dict(id=c['id'], max_position_residual=err, max_abs_coordinate=top,
                        float32_ulp_at_max=bound, residual_over_ulp=err / bound))
    return dict(cases=out, max_ratio=max(x['residual_over_ulp'] for x in out),
                magnitudes_tested=[min(x['max_abs_coordinate'] for x in out), max(x['max_abs_coordinate'] for x in out)],
                map_extent_from_collision_grid=dict(x=[grid.x_min, grid.x_min + grid.width * grid.cell_size],
                                                   z=[grid.z_min, grid.z_min + grid.height * grid.cell_size]),
                ulp_at_map_extent=ulp(max(abs(grid.x_min), abs(grid.x_min + grid.width * grid.cell_size),
                                          abs(grid.z_min), abs(grid.z_min + grid.height * grid.cell_size))))


def crowding(data):
    a, b = data['path-position'], data['path-crowding']
    own = lambda r: [[v for v in f['records']['1'] if v['id'] == 900001] for f in r['frames']]
    return dict(positions_equal_path_position=[f['position'] for f in a['frames']] == [f['position'] for f in b['frames']],
                own_records_equal_path_position=own(a) == own(b),
                crowd_registration='add(...) default hero=True calls SetNoObstacle(guid, True)',
                verdict='Not crowding evidence. C-PATH crowding is unmeasured.')


def type7(data):
    r2, r7 = data['bullet-2-clear'], data['bullet-7-clear']
    extra = r7['frames'][0]['position']['x'] - r2['frames'][0]['position']['x']
    speeds = sorted({r['registration']['speed'] for r in data.values() if r['input']['kind'] == 'bullet' and r['registration']['type'] == 7})
    return dict(first_frame_extra_x=extra, registered_speeds=speeds,
                verdict='Single-speed fit. v/10, speed/300 and a constant 1/3 are indistinguishable; '
                        'no cited ARM64 export derives it. GX limited to speed 100.')


def force_paths():
    cases = json.loads((PHASE / 'cases.json').read_text(encoding='utf-8'))['cases']
    text = s.text('gcore/action/move_action.py')
    assert 'def _CalcNoPenetrateFMPos' in text and 'if not is_penetrate:' in text
    assert "mapper.TranslateByTrack(target.guid, path, time, distance, height)" in text
    out = {}
    for c in cases:
        if not (c['id'].startswith('force_move') or c['id'].startswith('knockup')):
            continue
        uses = c['source_uses']
        non = sorted({u['hero'] for u in uses if not u['parameters'].get('penetrate')})
        out[c['id']] = dict(rows=len(uses),
                            non_penetrate_rows=sum(not u['parameters'].get('penetrate') for u in uses),
                            non_penetrate_heroes=non if c['id'].startswith('force_move') else 'n/a (knock uses RayCastByPos)',
                            target_pos_offset_rows=sum(bool(u['parameters'].get('target_pos_offset')) for u in uses),
                            target_pos_offset_heroes=sorted({u['hero'] for u in uses if u['parameters'].get('target_pos_offset')}),
                            track_rows=sum(bool(u['parameters'].get('trk')) for u in uses),
                            track_heroes=sorted({u['hero'] for u in uses if u['parameters'].get('trk')}))
    spl2 = sorted({u['spell'] for c in cases if c['id'] == 'force_move-LEAP' for u in c['source_uses']
                   if u['hero'] == 1001 and not u['parameters'].get('penetrate')})
    return dict(rows=out, hero_1001_non_penetrate_spells=spl2,
                measured_branch='Probe applied the penetrate _CalcForceMoveDest branches only (LEAP RayCastInverse, '
                                'LEAP1 GetNearestPoint2(50) fallback, TELR GetTeleportPosition(0.7)). Native supplied the '
                                'ray/nearest primitives; branch selection is source tier.',
                unmeasured='_CalcNoPenetrateFMPos: mapper_system.RayCast wrapper at arbitrary heading, '
                           'target_pos_offset side step with GetHitObstacle; source-built expressions; TranslateByTrack knock.')


def select_source():
    sel = s.text('gcore/action/select_action.py')
    sys_ = s.text('gcore/systems/select_system.py')
    facts = {
        'fan_half_angle_matches_probe': "/ 360.0 * math.pi" in sel,
        'rect_length_guard_matches_probe': 'if length < 0.001:' in sel,
        'fan_orientation_live': 'ori = math.atan2(direction.z, direction.x)' in sel,
        'rect_orientation_live': '-u_dir.y, caster.guid, aggregate_type)' in sys_,
        'server_only_is_sight_flag': 'if is_sight and switches.IS_SERVER' in sys_,
        'model_radius_flag_used_by_source': 'AGGREGATE_MODEL_RADIUS' in sel + sys_,
        'dist_sort_always_set': sys_.count('aggregate_type |= mapper.AGGREGATE_DIST_SORT') >= 3,
    }
    return facts


def trace():
    t = json.loads((PHASE / 'trace_pilot.json').read_text(encoding='utf-8'))
    consts = s.text('both/consts.py')
    block = consts[consts.index('class ECbEvent(object):'):consts.index('class ECbEventPriority(object):')]
    names = {}
    for line in block.splitlines():
        part = line.strip().split(' = ')
        if len(part) == 2 and part[1].isdigit():
            names.setdefault(int(part[1]), part[0])
    out = []
    for p in t['pilots']:
        groups = defaultdict(list)
        for c in p['casts']:
            groups[c['level']].append(c)
        same = {lvl: dict(casts=len(cs),
                          notify_equal=all(c['notify_sequence'] == cs[0]['notify_sequence'] for c in cs),
                          events_equal=all(c['event_sequence'] == cs[0]['event_sequence'] for c in cs),
                          encoded_hp_mana_equal=all((c['encoded_health'], c['encoded_mana']) == (cs[0]['encoded_health'], cs[0]['encoded_mana']) for c in cs))
                for lvl, cs in groups.items() if len(cs) > 1}
        spread = defaultdict(list)
        for c in p['casts']:
            for n in c['notifications']:
                spread[n['name']].append(n['offset_ms'])
        events = sorted({e for c in p['casts'] for e in c['event_sequence']})
        out.append(dict(hero=p['hero'], same_level_groups=same,
                        offset_ms_range={k: [min(v), max(v)] for k, v in spread.items()},
                        event_names={e: names.get(e) for e in events}))
    return dict(pilots=out, enum_mapping='INFERRED: eventPublish IDs read against ECbEvent; every observed ID names a '
                                         'spell/force-move/buff callback consistent with the cast.')


def derive():
    sys.path.insert(0, str(ROOT))
    from server.combat_gateway.mapper import MapperAssets
    grid = MapperAssets(ROOT / 'analysis/phase7c9-collision-replication/private/maps').grid(1, 0)
    oracle = json.loads((PHASE / 'native_kit_oracle.json').read_text(encoding='utf-8'))
    for cap in oracle['captures']:
        assert sha(PHASE / cap['raw_path']) == cap['raw_sha256'], cap['raw_path']
    comparison = json.loads((PHASE / 'native_model_comparison.json').read_text(encoding='utf-8'))
    data = rows()
    return dict(
        reviewer='Opus independent review of 7K-0', evidence_tier='ARM64 client RUN_ENV_SERVER stand-in; source text',
        model_sha256=sha(PHASE / 'reference_models.py'), comparison_sha256=sha(PHASE / 'native_model_comparison.json'),
        buildings_sha256=sha(BUILDINGS), captures={c['raw_path']: c['raw_sha256'] for c in oracle['captures']},
        shape=shape_review(data, grid), select_source=select_source(), bullet_headings=headings(data),
        type7=type7(data), crowding=crowding(data), residual_scaling=residual_scaling(data, comparison, grid),
        force_and_knock=force_paths(), trace=trace(),
        approval='None. Every finding is a review proposal for owner decision.')


if __name__ == '__main__':
    out = derive()
    target = PHASE / 'review_checks.json'
    if '--check' in sys.argv:
        assert target.read_bytes() == encoded(out), 'review_checks.json'
    else:
        target.write_bytes(encoded(out))
    sh = out['shape']
    print('Review checks: shape on-grid membership %s/%s, order %s/%s; crowding equal=%s; max GB residual/ulp=%.3f'
          % (sh['on_grid_membership_exact'], sh['measured_queries'], sh['on_grid_order_monotone'],
             sh['measured_queries'], out['crowding']['positions_equal_path_position'], out['residual_scaling']['max_ratio']))
