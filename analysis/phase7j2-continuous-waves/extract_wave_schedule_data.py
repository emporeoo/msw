"""Generate continuous-wave data from hash-gated recovered AST, never recovered code."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
OUT = ROOT / 'server/combat_gateway/wave_schedule_data.json'
HELPER = ROOT / 'analysis/phase7j1-first-wave/extract_wave_data.py'
HELPER_SHA256 = '65f14a258a91c76eaf179d43bb9c9a6141eea8dd5a924da54c3b096735841faf'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_helper():
    if sha(HELPER) != HELPER_SHA256:
        raise ValueError('continuous-wave extractor dependency hash mismatch')
    spec = importlib.util.spec_from_file_location('j2_first_wave_reader', HELPER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def arithmetic(node, argument, level):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.Name) and node.id == argument:
        return level
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -arithmetic(node.operand, argument, level)
    if isinstance(node, ast.BinOp):
        left = arithmetic(node.left, argument, level)
        right = arithmetic(node.right, argument, level)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            return left // right if type(left) is int and type(right) is int else left / right
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
        args = [arithmetic(arg, argument, level) for arg in node.args]
        if node.func.id == 'int' and len(args) == 1:
            return int(args[0])
        if node.func.id == 'min' and len(args) >= 2:
            return min(args)
        if node.func.id == 'max' and len(args) >= 2:
            return max(args)
    raise ValueError('unsupported continuous-wave arithmetic: ' + ast.dump(node))


def at_level(value, level):
    if isinstance(value, dict):
        if set(value) == {'lambda'}:
            node = ast.parse(value['lambda'], mode='eval').body
            if not isinstance(node, ast.Lambda) or len(node.args.args) != 1:
                raise ValueError('unsupported continuous-wave lambda')
            return arithmetic(node.body, node.args.args[0].arg, level)
        return {key: at_level(item, level) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [at_level(item, level) for item in value]
    return value


def derive():
    helper = load_helper()
    research, lit = helper.research_reader()
    data = helper.derive()

    def rows(name):
        return research.table(lit, research.SOURCES[name])

    def proto(name, key):
        table, consts = rows(name)
        return research.clean(research.expand(lit, key, table, consts))

    consts = lit.load_consts(research.SOURCES['code:consts(active)'])
    defaults = lit.literal(consts['ATTR_DICT'], consts)
    codes = lit.literal(consts['DUAL_NOTIFY_ATTR'].args[0], consts)
    consts3 = lit.load_consts(helper.CONSTS3)
    packed = lit.literal(consts3['PACK_NOT_HERO_MOD'], consts3)
    table, consts = rows('MapEventProto_sub_5v5')
    events = []
    for event_id in sorted(table):
        event = research.clean(research.expand(lit, event_id, table, consts))
        if event.get('event') != data['event_name']:
            continue
        if 'replace' in event:
            raise ValueError('unsupported replacement event')
        event.update(event_id=event_id,
                     due_ms=event['init_spawn_time'] * 1000 + data['combat_vx_time'])
        events.append(event)
    if len(events) != 44:
        raise ValueError('expected 44 continuous-wave events')
    ids = {event['unit_id'] for event in events}
    ids.update(event['super_minion_id'] for event in events if 'super_minion_id' in event)
    if len(ids) != 16:
        raise ValueError('expected 16 continuous-wave soldier units')
    units, templates, rewards = {}, {}, {}
    spells, models = set(), set()
    for unit_id in sorted(ids):
        unit = proto('MapUnitProto', unit_id)
        gold, exp = proto('MapUnitGoldProto', unit_id), proto('MapUnitExpProto', unit_id)
        levels = []
        for level in range(51):
            attrs = dict(unit.get('attr', {}))
            attrs.update(at_level(unit.get('lambda', {}), level))
            scaled_speed = attrs['speed']
            if level > 9:
                scaled_speed = min(30.0, scaled_speed + 0.4 * (level - 9))
            reward = dict(gold=gold.get('time_diff_%d' % min(level * 30, 1500), 0),
                          exp=exp.get('time_diff_%d' % min(level * 30, 840), 0))
            template = helper.template(dict(unit, attrs=attrs), defaults, codes, packed)
            levels.append(dict(level=level, attrs=attrs, template=template, reward=reward,
                               scaled_speed=scaled_speed))
        unit.update(level=0, attrs=levels[0]['attrs'], template=levels[0]['template'], levels=levels)
        units[str(unit_id)] = unit
        templates[str(unit_id)] = unit['template']
        rewards[str(unit_id)] = levels[0]['reward']
        spells.add(unit['atk1'])
        spells.update(unit.get('spells', ()))
        models.add(unit['model_id'])
    variants = {variant: {str(key): proto('MapUnitSpellProto_' + variant, key)
                          for key in sorted(spells)} for variant in ('base', 'active')}
    if variants['base'] != variants['active']:
        raise ValueError('active continuous soldier spells differ from base')
    animations = {}
    for variant in ('base', 'active'):
        anim_rows, _ = rows('AnimSkDataProto_' + variant)
        by_id = {row['id']: row for row in anim_rows}
        animations[variant] = {
            str(model): {anim['name']: dict(len=anim.get('len'), events=anim.get('events', ()))
                         for anim in by_id[model]['anims'] if isinstance(anim, dict)
                         and anim.get('name') in ('attack1', 'attack2', 'run', 'idle', 'die', 'born')}
            for model in sorted(models)}
    if animations['base'] != animations['active']:
        raise ValueError('active continuous soldier animations differ from base')
    unit_rows, unit_consts = rows('MapUnitProto')
    way_buildings = {}
    for key in sorted(unit_rows):
        row = research.clean(research.expand(lit, key, unit_rows, unit_consts))
        if row.get('unit_type') == 6 and ('waypoint_id' in row or row.get('sub_type') == 633):
            way_buildings[str(key)] = dict(waypoint_id=row.get('waypoint_id'),
                                            sub_type=row['sub_type'])
    data.update(events=events, max_waves=None, units=units, unit_templates=templates,
                rewards=rewards, spells=at_level(variants['active'], 0),
                spell_formulas=variants['active'], anims=animations['active'],
                way_buildings=way_buildings)
    data.pop('scheduling_deviation')
    data['constants'].update(soldier_max_speed=30.0, soldier_speed_ratio=0.4,
                             soldier_speed_min_level=9, soldier_max_level=50)
    data['origin']['sources']['continuous-production-helper'] = dict(
        path=HELPER.relative_to(ROOT).as_posix(), sha256=HELPER_SHA256)
    return research.jsonable(data)


def render(data):
    return (json.dumps(data, indent=2, sort_keys=True, ensure_ascii=True) + '\n').encode('utf-8')


if __name__ == '__main__':
    output = render(derive())
    if '--check' in sys.argv:
        if OUT.read_bytes() != output:
            raise SystemExit('continuous-wave production data differs')
    else:
        OUT.write_bytes(output)
    print(json.dumps(dict(path=OUT.relative_to(ROOT).as_posix(), sha256=hashlib.sha256(output).hexdigest())))
