"""Generate first-wave data from hash-gated recovered sources read as AST only."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
OUT = ROOT / 'server/combat_gateway/wave_data.json'
RESEARCH = PHASE / 'extract_wave_research.py'
RESEARCH_SHA256 = '42de46cdedf14604654e254c0dc5e5de16f42afc3b8bb17d6d0f2e8183e8624d'
CONSTS3 = ROOT / 'recovered-client/runtime-3.23.1327/cce81169/consts3.py'
CONSTS3_SHA256 = 'ab58a55ec568367bbd4bcb4b744cf65b6db60db8d384710f6d66a646cf5ed3d8'
HERO_ACTIVE = ROOT / 'analysis/phase7c4-loading-boundary/private/active-source/e4d49ebc/HeroUnitProto.py'
HERO_ACTIVE_SHA256 = '52a82d46fa038f72c4bf3a5ff8b4df0c01a9264d9d62f5be73efaf16cfe8ad6e'
HERO_BASE = ROOT / 'recovered-client/original/py/e4d49ebc.py'
HERO_BASE_SHA256 = '59db4c1535856c9fbe8c5c17f9f42a65a4c29322a7c350d389b3b29ec3fef458'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def research_reader():
    if (sha(RESEARCH) != RESEARCH_SHA256 or sha(CONSTS3) != CONSTS3_SHA256
            or sha(HERO_ACTIVE) != HERO_ACTIVE_SHA256 or sha(HERO_BASE) != HERO_BASE_SHA256):
        raise ValueError('wave extractor dependency hash mismatch')
    spec = importlib.util.spec_from_file_location('phase7j1_wave_research_reader', RESEARCH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.gate(False)
    return module, module.load_helper()


def arithmetic(node, name, value):
    """Interpret only numeric expressions present in the level-zero formulas."""
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.Name) and node.id == name:
        return value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -arithmetic(node.operand, name, value)
    if isinstance(node, ast.BinOp):
        left, right = arithmetic(node.left, name, value), arithmetic(node.right, name, value)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            return left / right
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
        args = [arithmetic(arg, name, value) for arg in node.args]
        if node.func.id == 'int' and len(args) == 1:
            return int(args[0])
        if node.func.id == 'min' and len(args) >= 2:
            return min(args)
        if node.func.id == 'max' and len(args) >= 2:
            return max(args)
    raise ValueError('unsupported wave arithmetic: ' + ast.dump(node))


def at_level_zero(value):
    if isinstance(value, dict):
        if set(value) == {'lambda'}:
            node = ast.parse(value['lambda'], mode='eval').body
            if not isinstance(node, ast.Lambda) or len(node.args.args) != 1:
                raise ValueError('unexpected wave lambda')
            return arithmetic(node.body, node.args.args[0].arg, 0)
        return {key: at_level_zero(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [at_level_zero(item) for item in value]
    return value


def template(proto, defaults, codes, packed):
    attrs = proto['attrs']
    mods = {}
    for name in packed:
        if name not in attrs and name + '_pct' not in attrs:
            continue
        default = defaults.get(name) or [0]
        org = attrs.get(name, default[0])
        calc = org * (1 + attrs.get(name + '_pct', 0))
        if len(default) > 1:
            calc = min(calc, default[1])
        org, calc = int(org * 1000), int(calc * 1000)
        mods[codes[name]] = org if org == calc else [org, calc]
    mods[codes['max_res']] = attrs.get('max_res', 0)
    return dict(base={2: int(attrs.get('max_health', 0) * 100), 7: 2,
                      10: proto['unit_type'], 8: proto['sub_type'], 12: None,
                      17: 0, 18: 0, 6: {0: False, 1: 0}},
                mods=mods, summoner_spells=[])


def derive():
    research, lit = research_reader()

    def rows(name):
        return research.table(lit, research.SOURCES[name])

    def proto(name, key):
        table, consts = rows(name)
        return research.clean(research.expand(lit, key, table, consts))

    info = proto('MapInfoProto', research.MAP_NAME)
    event_rows, event_consts = rows('MapEventProto_sub_5v5')
    events = []
    for event_id in sorted(event_rows):
        event = research.clean(research.expand(lit, event_id, event_rows, event_consts))
        if (event.get('event') != info['event_name']
                or event.get('init_spawn_time', float('inf')) >= event.get('spawn_diff', 0)):
            continue
        event.pop('_module', None)
        event['event_id'] = event_id
        event['due_ms'] = event['init_spawn_time'] * 1000 + info['combat_vx_time']
        events.append(event)
    if len(events) != 24:
        raise ValueError('source first wave must contain 24 soldiers')

    consts = lit.load_consts(research.SOURCES['code:consts(active)'])
    defaults = lit.literal(consts['ATTR_DICT'], consts)
    codes_node = consts['DUAL_NOTIFY_ATTR']
    if not (isinstance(codes_node, ast.Call) and len(codes_node.args) == 1
            and isinstance(codes_node.func, ast.Attribute) and codes_node.func.attr == 'DualMap'):
        raise ValueError('unsupported attribute-code wrapper')
    codes = lit.literal(codes_node.args[0], consts)
    consts3 = lit.load_consts(CONSTS3)
    packed = lit.literal(consts3['PACK_NOT_HERO_MOD'], consts3)

    units, templates, rewards = {}, {}, {}
    spell_ids, models = set(), set()
    for unit_id in sorted({event['unit_id'] for event in events}):
        unit = proto('MapUnitProto', unit_id)
        unit['level'] = 0
        unit['attrs'] = dict(unit.get('attr', {}))
        unit['attrs'].update(at_level_zero(unit.get('lambda', {})))
        unit['template'] = template(unit, defaults, codes, packed)
        units[str(unit_id)] = unit
        templates[str(unit_id)] = unit['template']
        spell_ids.add(unit['atk1'])
        spell_ids.update(unit.get('spells', ()))
        models.add(unit['model_id'])
        rewards[str(unit_id)] = dict(gold=proto('MapUnitGoldProto', unit_id)['time_diff_0'],
                                     exp=proto('MapUnitExpProto', unit_id)['time_diff_0'])

    variants = {}
    for variant in ('base', 'active'):
        variants[variant] = {str(key): proto('MapUnitSpellProto_' + variant, key)
                             for key in sorted(spell_ids)}
    if variants['base'] != variants['active']:
        raise ValueError('used active soldier spells differ from base')

    anim_variants = {}
    for variant in ('base', 'active'):
        animation_rows, _ = rows('AnimSkDataProto_' + variant)
        by_id = {row['id']: row for row in animation_rows}
        anim_variants[variant] = {
            str(model): {anim['name']: dict(len=anim.get('len'), events=anim.get('events', ()))
                         for anim in by_id[model]['anims'] if isinstance(anim, dict)
                         and anim.get('name') in ('attack1', 'attack2', 'run', 'idle', 'die', 'born')}
            for model in sorted(models)}
    if anim_variants['base'] != anim_variants['active']:
        raise ValueError('used active soldier animations differ from base')

    share_rows, share_consts = rows('ExpGoldShareProto')
    shares = {}
    for key in sorted(share_rows):
        row = research.clean(research.expand(lit, key, share_rows, share_consts))
        if row['unit_type'] == 4:
            shares[str(key)] = row
    waypoint_rows, _ = rows('waypoint_5v5_marvel')
    hero_sight = {}
    for path in (HERO_BASE, HERO_ACTIVE):
        hero_rows, hero_consts = research.table(lit, path)
        sight = {str(key): lit.literal(hero_rows[key], hero_consts)['sight']
                 for key in (1001, 1002, 1004, 1013, 1018)}
        if hero_sight and hero_sight != sight:
            raise ValueError('used active hero sight differs from base')
        hero_sight = sight

    enums = {}
    for node in ast.parse(lit.read_source_text(research.SOURCES['code:consts(active)'])).body:
        if isinstance(node, ast.ClassDef) and node.name in ('EUnitType', 'EUnitSubtype', 'EAIConsts'):
            enums[node.name] = {item.targets[0].id: lit.literal(item.value, consts)
                                for item in node.body if isinstance(item, ast.Assign)
                                and len(item.targets) == 1 and isinstance(item.targets[0], ast.Name)
                                and isinstance(item.value, ast.Constant)}
    priority_nodes = lit.load_consts(research.SOURCES['code:soldier_nodes'])['COM_SOLDIER_PRIORITY_DICT']
    priorities = {}
    for key, value in zip(priority_nodes.keys, priority_nodes.values):
        if not isinstance(key, ast.Attribute) or not isinstance(key.value, ast.Attribute):
            raise ValueError('unsupported soldier priority key')
        priorities[str(enums[key.value.attr][key.attr])] = lit.literal(value, {})

    pins = json.loads((PHASE / 'source_hashes.json').read_text(encoding='utf-8'))
    pins['production-research-reader'] = dict(path=RESEARCH.relative_to(ROOT).as_posix(), sha256=RESEARCH_SHA256)
    pins['production-consts3'] = dict(path=CONSTS3.relative_to(ROOT).as_posix(), sha256=CONSTS3_SHA256)
    pins['production-hero-active'] = dict(path=HERO_ACTIVE.relative_to(ROOT).as_posix(), sha256=HERO_ACTIVE_SHA256)
    pins['production-hero-base'] = dict(path=HERO_BASE.relative_to(ROOT).as_posix(), sha256=HERO_BASE_SHA256)
    data = dict(map_name=research.MAP_NAME, event_name=info['event_name'],
                combat_vx_time=info['combat_vx_time'], level=0, max_waves=1,
                scheduling_deviation='Only the first firing of events with init_spawn_time < spawn_diff.',
                events=events, waypoints={str(row['id']): row['pos_list'] for row in waypoint_rows
                                          if row['id'] in (1, 2, 3)},
                units=units, unit_templates=templates,
                spells=at_level_zero(variants['active']), spell_formulas=variants['active'],
                anims=anim_variants['active'], rewards=rewards, shares=shares,
                priorities=priorities, ai={'1003': proto('AIProto', 1003)}, hero_sight=hero_sight,
                constants=dict(SOLDIER_HATE_TIME=enums['EAIConsts']['SOLDIER_HATE_TIME'],
                               reward_distance=103, sight_refresh_ms=100, sight_fade_ms=350,
                               ai_tick_ms=300, ai_frame_divisor=5, leash_distance=60,
                               leash_check_ms=1500, attack_trigger_tick_ms=100,
                               lane_queue_start_index=0, direct_kill_health_ratio=0.2,
                               AI_SOLDIER_ATK_MODE_2=True),
                spells_active_equals_base=True, anims_active_equals_base=True,
                origin=dict(evidence='CONFIRMED source reconstruction; no dedicated-server parity claim',
                            reader='hash-gated restricted AST literal/arithmetic; recovered code never executed',
                            sources=pins))
    return research.jsonable(data)


def render(data):
    return (json.dumps(data, indent=2, sort_keys=True, ensure_ascii=True) + '\n').encode('utf-8')


if __name__ == '__main__':
    data = derive()
    OUT.write_bytes(render(data))
    print('wrote', OUT.relative_to(ROOT), 'events', len(data['events']), 'units', len(data['units']))
