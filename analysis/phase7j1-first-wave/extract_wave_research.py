"""Phase 7J-1 research extraction: first-wave data from recovered client tables.

Research-only. Reads recovered data modules as *text* through the 7I-1 restricted
literal reader (``ast`` only, no import or ``eval`` of recovered code). Every source is
hash-gated against ``source_hashes.json`` in this folder before it is read.

Output: ``wave_research_data.json`` (derived values only, regenerable). This file is a
research record for the 7J-1 implementation handoff, not a production data file. The
implementation should regenerate its own production projection with a hash-locked
extractor of the same shape.

Usage: ``.venv\\Scripts\\python.exe analysis/phase7j1-first-wave/extract_wave_research.py
[--write-hashes]``.
"""
import ast
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
PY = ROOT / 'recovered-client/original/py'
P4 = ROOT / 'dump/script-decoder/p4-folded-constants-v1/original/py'
ACTIVE = PHASE / 'private/active-source'
HELPER = ROOT / 'analysis/phase7i1-tower-combat/extract_tower_data.py'

MAP_NAME = 'pvp_5v5_match_pre_com'

SOURCES = {
    'literal-helper': HELPER,
    'MapInfoProto': PY / '02cb45cc.py',
    'MapRuleProto': PY / 'd1454dd4.py',
    'MapEventProto_sub_5v5': PY / '32d4e442.py',
    'MapEventProto_sub_dld': PY / '2a16bb47.py',
    'MapEventProto_sub_newbie': PY / '2bf19c40.py',
    'MapEventProto_sub_test': PY / '8b25979e.py',
    'waypoint_5v5_marvel': PY / '18282fa3.py',
    'MapUnitProto': PY / '8f9ea8a0.py',
    'MapUnitSpellProto_base': PY / '480f4d08.py',
    'MapUnitSpellProto_active': ACTIVE / '480f4d08/MapUnitSpellProto.py',
    'MapUnitGoldProto': PY / 'bf801c07.py',
    'MapUnitExpProto': PY / '47d4bd29.py',
    'ExpGoldShareProto': PY / '6419e6df.py',
    'AIProto': PY / '54ff167e.py',
    'AnimSkDataProto_base': PY / '88bd78fe.py',
    'AnimSkDataProto_active': ACTIVE / '88bd78fe/AnimSkDataProto.py',
    # Recovered code cited by RESEARCH.md / SOL_IMPLEMENTATION_HANDOFF.md (read as text
    # only; hash-recorded so later readers can tell if the cited source moved).
    'code:map_spawn_component': PY / '037393b6.py',
    'code:spawn_soldier_event': PY / '419d053a.py',
    'code:unit_system(P4)': P4 / '6832c884.py',
    'code:ai_system(P4)': P4 / '1c5f43ae.py',
    'code:soldier_ai': PY / '7d9b9e3f.py',
    'code:soldier_nodes': PY / '6026da12.py',
    'code:ai_comp': PY / 'ab306e84.py',
    'code:api_func': PY / 'd01ff6bd.py',
    'code:cmd_system': PY / '6618fc92.py',
    'code:move_system': PY / '32acf5e0.py',
    'code:combat_update': PY / '61ccb70a.py',
    'code:combat_env': PY / '49a0d5ef.py',
    'code:soldier_atk': PY / 'cd2eae89.py',
    'code:bullet_system': PY / '688b555f.py',
    'code:building_system': PY / '1a331826.py',
    'code:trigger_system': PY / '2a7b0d3f.py',
    'code:spell_notify(client)': PY / '4734ca0b.py',
    'code:soldier_event_notify(client)': PY / 'eeeec4e9.py',
    'code:unit_notify(client)': PY / '01913d0a.py',
    'code:switches(active)': ROOT / 'recovered-client/runtime-3.23.1327/9a11f3f6/switches.py',
    'code:consts(active)': ROOT / 'recovered-client/runtime-3.23.1327/d52f40e4/consts.py',
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_helper():
    spec = importlib.util.spec_from_file_location('j1_literal_reader', HELPER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def gate(write):
    pins_path = PHASE / 'source_hashes.json'
    current = {name: dict(path=str(path.relative_to(ROOT)).replace('\\', '/'), sha256=sha(path))
               for name, path in SOURCES.items()}
    if write:
        pins_path.write_text(json.dumps(current, indent=2) + '\n', encoding='utf-8')
        return
    pins = json.loads(pins_path.read_text(encoding='utf-8'))
    for name, row in current.items():
        if pins.get(name) != row:
            raise SystemExit('source hash changed or unpinned: %s' % name)


def table(lit, path):
    """``DataList`` dict of one data module (absolute path accepted)."""
    consts = lit.load_consts(path)
    tree = ast.parse(lit.read_source_text(path))
    for node in tree.body:
        if (isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == 'DataList'):
            if isinstance(node.value, ast.Dict):
                return {lit.literal(k, consts): v for k, v in zip(node.value.keys, node.value.values)}, consts
            return lit.literal(node.value, consts), consts
    raise ValueError('DataList not found in %s' % path)


def expand(lit, key, rows, consts, depth=0):
    """Inheritance resolution like the 7I-1 reader, but parents may be string keys.

    MapInfoProto rows inherit from string-keyed parents (``'pvp_5v5_match'``); the
    7I-1 reader accepts only integer parents. Row shapes are the same two documented
    there: ``(head, names, body)`` and ``(parent, body)``.
    """
    if depth > 20:
        raise ValueError('inheritance too deep')
    row = lit.resolve(rows[key], consts)
    if not isinstance(row, ast.Tuple):
        raise ValueError('unexpected row %r' % (key,))
    elts = row.elts
    if len(elts) == 1:
        parent = lit.literal(elts[0], consts)
        proto = expand(lit, parent, rows, consts, depth + 1)
        proto['_id'] = key
        return proto
    if len(elts) == 2:
        head, body = (lit.literal(e, consts) for e in elts)
        if isinstance(head, tuple) and all(isinstance(n, str) for n in head):
            proto, names = {}, head
        elif head in rows:
            proto = expand(lit, head, rows, consts, depth + 1)
            names = proto['_names']
        else:
            raise ValueError('two-element row without layout %r' % (key,))
    elif len(elts) == 3:
        head, names, body = (lit.literal(e, consts) for e in elts)
        proto = {}
        if not isinstance(head, (tuple, list, dict)) and head in rows:
            proto.update(expand(lit, head, rows, consts, depth + 1))
        elif isinstance(head, tuple):
            for item in head:
                if isinstance(item, dict):
                    proto.update(item)
    else:
        raise ValueError('unexpected row length %r' % (key,))
    if len(names) != len(body):
        raise ValueError('field/value mismatch %r' % (key,))
    proto.update(zip(names, body))
    proto['_names'] = names
    proto['_id'] = key
    return proto


def clean(proto):
    return {k: v for k, v in proto.items() if not k.startswith('_')}


def jsonable(value):
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    return value


def main():
    gate('--write-hashes' in sys.argv)
    lit = load_helper()
    out = dict(status='research record; derived from recovered client data as text; '
                      'no recovered code imported or executed', map_name=MAP_NAME)

    infos, info_consts = table(lit, SOURCES['MapInfoProto'])
    info = clean(expand(lit, MAP_NAME, infos, info_consts))
    out['map_info'] = info
    rules, rule_consts = table(lit, SOURCES['MapRuleProto'])
    out['map_rule'] = clean(expand(lit, info['rule_id'], rules, rule_consts))
    event_name = info.get('event_name')
    out['event_name'] = event_name

    events = {}
    for key in ('MapEventProto_sub_5v5', 'MapEventProto_sub_dld', 'MapEventProto_sub_newbie',
                'MapEventProto_sub_test'):
        rows, consts = table(lit, SOURCES[key])
        for event_id in rows:
            proto = clean(expand(lit, event_id, rows, consts))
            if proto.get('event') == event_name:
                proto['_module'] = key
                events[event_id] = proto
    out['events'] = {str(k): events[k] for k in sorted(events)}

    waypoints, _ = table(lit, SOURCES['waypoint_5v5_marvel'])
    out['waypoints'] = {str(row['id']): row['pos_list'] for row in waypoints}

    units, unit_consts = table(lit, SOURCES['MapUnitProto'])
    spawn_ids = set()
    for proto in events.values():
        for name in ('unit_id', 'super_minion_id'):
            if isinstance(proto.get(name), int):
                spawn_ids.add(proto[name])
    unit_rows = {}
    for unit_id in sorted(spawn_ids):
        if unit_id in units:
            unit_rows[str(unit_id)] = clean(expand(lit, unit_id, units, unit_consts))
        else:
            unit_rows[str(unit_id)] = None
    out['units'] = unit_rows

    spell_ids = set()
    for proto in unit_rows.values():
        if proto:
            for name in ('atk1',):
                if isinstance(proto.get(name), int):
                    spell_ids.add(proto[name])
            for spell in proto.get('spells', ()) or ():
                if isinstance(spell, int):
                    spell_ids.add(spell)
    spells = {}
    for variant in ('base', 'active'):
        rows, consts = table(lit, SOURCES['MapUnitSpellProto_' + variant])
        spells[variant] = {str(s): (clean(expand(lit, s, rows, consts)) if s in rows else None)
                           for s in sorted(spell_ids)}
    out['spells'] = spells
    out['spells_active_equals_base'] = spells['base'] == spells['active']

    for key in ('MapUnitGoldProto', 'MapUnitExpProto'):
        rows, consts = table(lit, SOURCES[key])
        out[key] = {str(u): (clean(expand(lit, u, rows, consts)) if u in rows else None)
                    for u in sorted(spawn_ids)}
    rows, consts = table(lit, SOURCES['ExpGoldShareProto'])
    out['ExpGoldShareProto'] = {str(k): clean(expand(lit, k, rows, consts)) for k in rows}
    rows, consts = table(lit, SOURCES['AIProto'])
    ai_ids = {proto.get('ai_id') for proto in events.values()}
    out['ai'] = {str(a): clean(expand(lit, a, rows, consts)) for a in sorted(i for i in ai_ids if i)}

    model_ids = sorted({u['model_id'] for u in unit_rows.values() if u and 'model_id' in u})
    anims = {}
    for variant in ('base', 'active'):
        rows, _ = table(lit, SOURCES['AnimSkDataProto_' + variant])
        by_id = {row['id']: row for row in rows if isinstance(row, dict) and 'id' in row}
        anims[variant] = {}
        for model_id in model_ids:
            row = by_id.get(model_id)
            if row is None:
                anims[variant][str(model_id)] = None
                continue
            anims[variant][str(model_id)] = {
                a['name']: dict(len=a.get('len'), events=[list(e) for e in a.get('events', ())])
                for a in row['anims'] if isinstance(a, dict)
                and a.get('name') in ('attack1', 'attack2', 'run', 'idle', 'die', 'born')}
    out['anims'] = anims
    out['anims_active_equals_base'] = anims['base'] == anims['active']

    out['sources'] = json.loads((PHASE / 'source_hashes.json').read_text(encoding='utf-8'))
    target = PHASE / 'wave_research_data.json'
    target.write_text(json.dumps(jsonable(out), indent=1, ensure_ascii=False, sort_keys=True) + '\n',
                      encoding='utf-8')
    print('wrote', target.relative_to(ROOT), 'events', len(events), 'units', len(unit_rows))


if __name__ == '__main__':
    main()
