"""Derive 7J-2 research tables from the committed 7J-1 research extract.

Reads only ``analysis/phase7j1-first-wave/wave_research_data.json`` (hash-gated). That
file was produced by the 7J-1 hash-gated literal extractor; no recovered client code is
imported or executed here. Unit formulas are evaluated by a restricted AST evaluator that
accepts only numbers, the formula argument, ``+ - * /`` (Python 2 integer division for two
ints), ``int`` and ``min``/``max``.

The spawn timeline mirrors ``map_spawn_component._UpdateMapSpawnSoldierEvent`` (037393b6)
and ``SpawnSoldierEvent.Init`` (419d053a). It is a research oracle for the implementer,
not production data.
"""
import ast
import hashlib
import json
from pathlib import Path
import sys

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
SOURCE = ROOT / 'analysis/phase7j1-first-wave/wave_research_data.json'
SOURCE_SHA256 = 'e1d48ab058c7c48ac69ce16bd4cb01cb9c1c89c78d8232cdea01337471d79fb1'
OUT = PHASE / 'wave2_research_tables.json'

COMBAT_VX_TIME = 8000          # map_info combat_vx_time (CONFIRMED, 7J-1 extract)
YARD_TO_METER = 0.1            # both/consts2.py:74, active runtime copy identical
SOLDIER_MAX_SPEED = 300 * YARD_TO_METER     # combat_env 49a0d5ef:328 default 300
SOLDIER_SPEED_RATIO = 4 * YARD_TO_METER     # combat_env 49a0d5ef:329 default 4
SOLDIER_SPEED_MIN_LEVEL = 9                 # combat_env 49a0d5ef:330 default 9
SOLDIER_MAX_LEVEL = 50                      # both/consts.py EUnitMaxLevel.SOLDIER
SIMULATE_MS = 1_800_000 + COMBAT_VX_TIME    # thirty minutes of spawning


def evaluate(formula, value):
    tree = ast.parse(formula, mode='eval').body
    if not isinstance(tree, ast.Lambda) or len(tree.args.args) != 1:
        raise ValueError('unsupported formula shape: ' + formula)
    name = tree.args.args[0].arg

    def walk(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.Name) and node.id == name:
            return value
        if isinstance(node, ast.BinOp):
            left, right = walk(node.left), walk(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                # Python 2.7 semantics: int / int floors.
                return left // right if type(left) is int and type(right) is int else left / right
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in ('int', 'min', 'max') and not node.keywords):
            args = [walk(arg) for arg in node.args]
            return {'int': lambda *a: int(a[0]), 'min': min, 'max': max}[node.func.id](*args)
        raise ValueError('unsupported formula node: ' + ast.dump(node))

    return walk(tree.body)


def speed_at(base, level):
    """``_CreateAndInitPvpSoldier`` speed scaling (6832c884:1881-1885)."""
    if level <= SOLDIER_SPEED_MIN_LEVEL:
        return base
    add = SOLDIER_SPEED_RATIO * (level - SOLDIER_SPEED_MIN_LEVEL)
    return min(SOLDIER_MAX_SPEED, base + add)


def timeline(events):
    """Emulate the spawn component. Event dict order: ascending id (CPython 2.7 small-int
    dict of 44 consecutive keys in a 128-slot table; INFERRED, matches 7J-1's order)."""
    state = {}
    for event_id in sorted(events, key=int):
        row = events[event_id]
        state[int(event_id)] = dict(row=row, next=row['init_spawn_time'] * 1000 + COMBAT_VX_TIME,
                                    interval=row['spawn_diff'] * 1000, times=row['spawn_times'],
                                    spawned=0)
    level = 0
    pushes = []
    due_times = sorted({s['next'] + k * s['interval'] for s in state.values()
                        for k in range(0, SIMULATE_MS // s['interval'] + 2)})
    for now in due_times:
        if now > SIMULATE_MS:
            break
        fired = []
        for event_id in sorted(state):
            s = state[event_id]
            if s['next'] > now:
                continue
            if level < s['spawned']:
                level = s['spawned']
            s['spawned'] += 1
            fired.append(event_id)
            pushes.append(dict(due_ms=now, event_id=event_id, faction=s['row']['faction'],
                               way=s['row']['way_point_id'], unit_id=s['row']['unit_id'],
                               super_minion_id=s['row'].get('super_minion_id'),
                               super_minion_trigger=s['row'].get('super_minion_trigger'),
                               firing=s['spawned'] - 1, soldier_level=min(level, SOLDIER_MAX_LEVEL)))
        for event_id in fired:
            s = state[event_id]
            if 0 < s['times'] <= s['spawned']:
                del state[event_id]
        for s in state.values():
            if s['next'] <= now:
                s['next'] += s['interval']
    return pushes


def main():
    raw = SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError('research input hash mismatch')
    data = json.loads(raw.decode('utf-8'))
    pushes = timeline(data['events'])
    waves = {}
    for push in pushes:
        index = (push['due_ms'] - COMBAT_VX_TIME) // 30000
        waves.setdefault(index, []).append(push)
    per_wave = []
    for index in sorted(waves):
        rows = waves[index]
        per_wave.append(dict(
            wave=index, first_due_ms=min(r['due_ms'] for r in rows),
            last_due_ms=max(r['due_ms'] for r in rows), soldier_level=rows[0]['soldier_level'],
            count=len(rows),
            composition={'%d/%d' % (f, w): [r['unit_id'] for r in rows
                                            if r['faction'] == f and r['way'] == w]
                         for f in (1, 2) for w in (1, 2, 3)},
            super_capable_events=sorted(r['event_id'] for r in rows if r['super_minion_id'])))
    stats = {}
    for unit_id, unit in sorted(data['units'].items()):
        rows = []
        for level in range(0, SOLDIER_MAX_LEVEL + 1):
            row = {name: evaluate(spec['lambda'], level) for name, spec in sorted(unit['lambda'].items())}
            row['level'] = level
            row['speed'] = speed_at(unit['attr']['speed'], level)
            row['atk_speed'] = unit['attr']['atk_speed']
            rows.append(row)
        stats[unit_id] = dict(name=unit['name'], sub_type=unit['sub_type'], model_id=unit['model_id'],
                              atk1=unit['atk1'], passives=unit.get('spells', []),
                              radius=unit['radius'], model_radius=unit['model_radius'],
                              sight=unit['sight'], attack_sight=unit['attack_sight'], levels=rows)
    rewards = {}
    for unit_id in sorted(data['units']):
        gold_row = data['MapUnitGoldProto'].get(unit_id, {})
        exp_row = data['MapUnitExpProto'].get(unit_id, {})
        rewards[unit_id] = [dict(level=level,
                                 gold=gold_row.get('time_diff_%d' % min(level * 30, 1500), 0),
                                 exp=exp_row.get('time_diff_%d' % min(level * 30, 840), 0))
                            for level in range(0, SOLDIER_MAX_LEVEL + 1)]
    spells = {key: value for key, value in data['spells']['active'].items()}
    anims = {key: value for key, value in data['anims']['active'].items()}
    result = dict(
        evidence='Research oracle derived from the hash-pinned 7J-1 extract. Spawn rules CONFIRMED '
                 'source; dict iteration order INFERRED (CPython 2.7); not production data.',
        input=dict(path=str(SOURCE.relative_to(ROOT)).replace('\\', '/'), sha256=SOURCE_SHA256),
        constants=dict(combat_vx_time=COMBAT_VX_TIME, soldier_max_speed=SOLDIER_MAX_SPEED,
                       soldier_speed_ratio=SOLDIER_SPEED_RATIO,
                       soldier_speed_min_level=SOLDIER_SPEED_MIN_LEVEL,
                       soldier_max_level=SOLDIER_MAX_LEVEL, simulate_ms=SIMULATE_MS),
        waves=per_wave, pushes=pushes, stats=stats, rewards=rewards, spells=spells, anims=anims)
    text = json.dumps(result, indent=1, sort_keys=True, ensure_ascii=False) + '\n'
    if '--check' in sys.argv:
        if OUT.read_text(encoding='utf-8') != text:
            raise SystemExit('derived tables differ')
        return 0
    OUT.write_text(text, encoding='utf-8')
    print(json.dumps(dict(waves=len(per_wave), pushes=len(pushes),
                          sha256=hashlib.sha256(text.encode('utf-8')).hexdigest())))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
