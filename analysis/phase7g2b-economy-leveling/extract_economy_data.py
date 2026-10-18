"""Extract Phase 7G-2B match-economy data from recovered tables as AST literals.

Never imports or executes recovered game modules: every value is read through
the project's constrained literal reader (``analysis/phase7c7-pre228-startup/
extract_pregame_data.py``), and the single accepted level-growth lambda shape is
matched structurally and cross-checked numerically against that reader.

Outputs (project-owned, safe to commit):

* ``match_economy_data.json`` -- the authoritative economy rows the server loads.
* ``source_hashes.json``      -- SHA-256 of every recovered source cited above.

Fail closed: any unexpected table, schema, coefficient or lambda shape aborts.
"""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
spec = importlib.util.spec_from_file_location(
    'pregame_reader', OUT.parent / 'phase7c7-pre228-startup/extract_pregame_data.py')
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)

MAP_NAME = 'pvp_5v5_match_pre_com'
HERO_IDS = (1001, 1002, 1004, 1013, 1018)
# Each installed hero's spells live in one per-hero table; 7F-1 established the
# atk1 table for every supported hero, and every slot is required to resolve in it.
HERO_SPELL_TABLES = {1001: 'csSpellProto', 1013: 'csSpellProto', 1018: 'czzSpellProto',
                     1004: 'lzySpellProto', 1002: 'kxrSpellProto'}
SPELL_SLOTS = ('atk1', 'spl1', 'spl2', 'spl3', 'spl4', 'splp')
SOLDIER_UNIT_TYPE = 4

# Cited recovered sources (virtual filename -> why it is cited).
CITED = {
    'gcore/systems/unit_system.py': 'salary rate points, gold/EXP grant, regen, average level',
    'gcore/systems/exp_system.py': 'AddUnitExp, AddUnitsSalaryExp, UnitLvlUp, AddSpellPoint',
    'gcore/components/mod_comp.py': 'attribute mods, modParseAttrType, PackNotifyData caller',
    'gcore/bases/mod_data.py': 'UpdateResult, PackNotifyData',
    'gcore/systems/mod_system.py': 'ModifyUnitHealth/Mana/Resource, combined 261 flush',
    'gcore/events/attr_trigger.py': 'max-HP/max-mana/atk-speed level-up triggers',
    'gcore/components/spell_comp.py': 'spellLearnFromProto, spellRefreshCanUpgrade',
    'gcore/components/unit_comp.py': 'unitAddGold',
    'gcore/notifys/unit_notify.py': '255/256/258/262/366/261 packers',
    'gcore/notifys/spell_notify.py': '92 NotifySpellLvState packer',
    'gcore/bases/notify.py': 'default PackParms and trailing-default trimming',
    'both/math_util.py': 'CalcValueFromLambda',
    'both/consts.py': 'UNIT_MAX_LEVEL, MAX_ATK_SPEED, EUnitResType, DUAL_NOTIFY_ATTR',
    'both/data/data_main.py': 'ExpBonusProto grouping by unit_type',
    'gcore/combat_env.py': 'GetLvExp level table key',
    'game_data/HeroUnitProto.py': 'hero attr and level-growth tables',
    'game_data/MapSalaryProto.py': 'salary rows 1 and 2',
    'game_data/MapRuleProto.py': 'salary row indices and init level',
    'game_data/MapInfoProto.py': 'combat_vx and combat_vx_time',
    'game_data/ExpConfigProto.py': 'exp_per_lv thresholds',
    'game_data/GlobalExpBonusProto.py': 'enemy-team level-difference EXP ratio',
    'game_data/MapUnitExpProto.py': 'soldier kill EXP',
    'game_data/MapUnitGoldProto.py': 'soldier kill gold',
    'game_data/ExpGoldShareProto.py': 'kill/share ratios',
    'game_data/csSpellProto.py': 'hero spell slots (Captain America, Quicksilver)',
    'game_data/czzSpellProto.py': 'hero spell slots (Cloak & Dagger)',
    'game_data/lzySpellProto.py': 'hero spell slots (Hawkeye)',
    'game_data/kxrSpellProto.py': 'hero spell slots (Iron Man)',
}

LEVEL_GROWTH_A = 0.7025
LEVEL_GROWTH_B = 0.0175


def manifest():
    return json.loads((ROOT / 'recovered-client/original_manifest.json').read_text())['inputs']


def stem_of(virtual):
    rows = [(key.removesuffix('.bin'), row) for key, row in manifest().items()
            if row['virtual_filename'].replace('\\', '/').endswith('/script/' + virtual)]
    if len(rows) != 1:
        raise ValueError(('expected exactly one recovered source', virtual, len(rows)))
    return rows[0][0]


def source_hashes():
    rows = {}
    for virtual in sorted(CITED):
        stem = stem_of(virtual)
        path = ROOT / 'recovered-client/original/py' / (stem + '.py')
        rows[str(path.relative_to(ROOT)).replace('\\', '/')] = dict(
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            virtual_filename=virtual, cited_for=CITED[virtual])
    return rows


def class_literals(virtual, class_name):
    """Read ``Name = <literal>`` assignments from a recovered class body."""
    import re
    source = (ROOT / 'recovered-client/original/py' / (stem_of(virtual) + '.py')).read_text(encoding='utf8')
    source = re.sub(r'(?<=\d)L\b', '', source)
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            return {item.targets[0].id: ast.literal_eval(item.value)
                    for item in node.body
                    if isinstance(item, ast.Assign) and isinstance(item.targets[0], ast.Name)
                    and isinstance(item.value, ast.Constant)}
    raise ValueError(('missing recovered class', virtual, class_name))


def _constant(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    raise ValueError('unsupported constant: ' + ast.dump(node))


def growth_coefficient(node):
    """Accept only ``c * (0.7025 + 0.0175 * (2 * level - 3))`` and return ``c``.

    The scope restricts level growth to this single expression. Anything else
    (a different offset, a call, an extra term, a different name) is rejected.
    """
    if not isinstance(node, ast.Lambda) or len(node.args.args) != 1 or node.args.args[0].arg != 'level':
        raise ValueError('level growth must be a single-argument lambda on level')
    body = node.body
    if not (isinstance(body, ast.BinOp) and isinstance(body.op, ast.Mult)):
        raise ValueError('level growth must be c * (a + b * (2 * level - 3))')
    scale = _constant(body.left)
    inner = body.right
    if not (isinstance(inner, ast.BinOp) and isinstance(inner.op, ast.Add)):
        raise ValueError('level growth inner term must be a + b * (2 * level - 3)')
    if _constant(inner.left) != LEVEL_GROWTH_A:
        raise ValueError('unexpected level-growth offset')
    slope = inner.right
    if not (isinstance(slope, ast.BinOp) and isinstance(slope.op, ast.Mult)):
        raise ValueError('level growth slope must be b * (2 * level - 3)')
    if _constant(slope.left) != LEVEL_GROWTH_B:
        raise ValueError('unexpected level-growth slope')
    span = slope.right
    if not (isinstance(span, ast.BinOp) and isinstance(span.op, ast.Sub)):
        raise ValueError('level growth span must be 2 * level - 3')
    double = span.left
    if not (isinstance(double, ast.BinOp) and isinstance(double.op, ast.Mult)
            and _constant(double.left) == 2 and isinstance(double.right, ast.Name)
            and double.right.id == 'level'):
        raise ValueError('level growth span must start from 2 * level')
    if _constant(span.right) != 3:
        raise ValueError('level growth span must subtract 3')
    return scale


def growth_table(hero):
    growth = {}
    for key, node in hero.get('lv', {}).items():
        scale = growth_coefficient(node)
        # Cross-check the structural match against the project's literal evaluator
        # on every level the server can reach.
        for level in range(1, 19):
            expected = scale * (LEVEL_GROWTH_A + LEVEL_GROWTH_B * (2 * level - 3))
            if reader.arithmetic(node, level) != expected:
                raise ValueError(('level growth evaluation mismatch', key, level))
        growth[key] = scale
    return growth


def attribute_table(hero):
    """Split the template attribute dict into ``org`` and ``pct`` fields."""
    attrs = dict(hero.get('attr', {}))
    org, pct = {}, {}
    for key, value in attrs.items():
        if not value:
            continue
        if key.endswith('_pct'):
            pct[key[:-4]] = value
        elif key.endswith('_pct_r'):
            raise ValueError('unexpected percentage-reduction attribute in a hero template')
        else:
            org[key] = value
    return dict(org=org, pct=pct)


def spell_table(hero_id, spells):
    slots = {}
    for slot in SPELL_SLOTS:
        spell_id = spells.get(slot)
        if not spell_id:
            continue
        proto = spells['_table'].get(spell_id)
        if proto is None:
            raise ValueError(('spell slot missing from its hero table', hero_id, slot, spell_id))
        need_lv = proto.get('need_lv')
        next_id = proto.get('next_learn_spell')
        next_need = None
        if next_id is not None:
            next_proto = spells['_table'].get(next_id)
            if next_proto is None:
                raise ValueError(('next-learn spell missing', hero_id, slot, next_id))
            next_need = next_proto.get('need_lv')
        slots[slot] = dict(spell_id=spell_id, need_lv=need_lv, next_learn_spell=next_id,
                           next_need_lv=next_need, spell_type=proto.get('spell_type'))
    return slots


def hero_rows():
    heroes = reader.table('HeroUnitProto')
    rows = {}
    for hero_id in HERO_IDS:
        hero = heroes[hero_id]
        table_name = HERO_SPELL_TABLES[hero_id]
        spells = {slot: hero.get(slot) for slot in SPELL_SLOTS}
        spells['_table'] = reader.table(table_name)
        rows[str(hero_id)] = dict(
            name=hero['name'], res_type=hero['res_type'], unit_type=hero['unit_type'],
            attr=attribute_table(hero), growth=growth_table(hero),
            spells=spell_table(hero_id, spells), spell_table=table_name,
            spell_max_lv=list(hero.get('spell_max_lv', [])))
    return rows


def salary_rows():
    salary = reader.table('MapSalaryProto')
    rules = reader.table('MapRuleProto')
    info = reader.table('MapInfoProto')[MAP_NAME]
    rule = rules[info['rule_id']]
    gold_idx = rule.get('salary_gold', 1)
    exp_idx = rule.get('salary_exp', 2)
    init_lv = rule.get('init_lv', 1)
    combat_vx = info['combat_vx']
    combat_vx_time = info['combat_vx_time']

    def row(index):
        proto = salary[index]
        points = [value * 1000 for value in proto.get('time_point', ())]
        if points and combat_vx == 1:
            points[0] += combat_vx_time
        return dict(init_val=proto['init_val'], source_type=proto.get('source_type'),
                    time_point=list(proto.get('time_point', ())),
                    val_per_sec=list(proto.get('val_per_sec', ())),
                    change_points_ms=points,
                    distance_bonus='val_per_sec_dis' in proto)

    return dict(gold=row(gold_idx), exp=row(exp_idx), gold_row=gold_idx, exp_row=exp_idx,
                init_lv=init_lv, combat_vx=combat_vx, combat_vx_time=combat_vx_time,
                newbie_ratio=1.0)


def exp_rows():
    config = reader.table('ExpConfigProto')
    per_level = {str(level): config[level]['exp_per_lv'] for level in range(1, 19)}
    expected = [180, 290, 400, 510, 620, 730, 840, 950, 1060, 1170, 1280, 1390, 1500, 1610,
                1720, 1830, 1940, 2050]
    if [per_level[str(level)] for level in range(1, 19)] != expected:
        raise ValueError('exp_per_lv table changed')
    bonus = reader.table('GlobalExpBonusProto')
    rows = [value for value in bonus.values() if value['unit_type'] == SOLDIER_UNIT_TYPE]
    rows.sort(key=lambda row: row['enemy_avg_lv'])
    if not rows:
        raise ValueError('no level-difference EXP rows for the soldier unit type')
    return dict(exp_per_lv=per_level, unit_max_level=18, lv_exp_key='exp_per_lv',
                level_diff=dict(unit_type=SOLDIER_UNIT_TYPE, rows=[
                    dict(enemy_avg_lv=row['enemy_avg_lv'],
                         lv_max=[dict(diff=item['diff'], ratio=item['ratio'])
                                 for item in row['lv_max']]) for row in rows]))


def constants():
    consts = reader.Literals('both/consts.py')
    codes = consts.value('DUAL_NOTIFY_ATTR')
    wanted = ('atk_damage', 'atk_speed', 'max_health', 'max_mana', 'phy_armor', 'mgc_resist',
              'health_regen', 'mana_regen', 'max_res', 'res_regen', 'speed')
    res = class_literals('both/consts.py', 'EUnitResType')
    return dict(attr_codes={name: codes[name] for name in wanted},
                unit_max_level=consts.value('UNIT_MAX_LEVEL'),
                max_atk_speed=consts.value('MAX_ATK_SPEED'),
                res_types=dict(NONE=res['NONE'], MANA=res['MANA'], ENERGY=res['ENERGY']))


def opcodes():
    names = ('NotifyTickTimeSync', 'NotifyUnitHealth', 'NotifyUnitMana', 'NotifyUnitResource',
             'NotifyUnitExp', 'NotifyCombineUnitMod', 'NotifyUnitLevel', 'NotifyAllUnitSalaryExp',
             'NotifySpellLvState', 'NotifyUpgradeSpell')
    values = class_literals('both/opcode.py', 'EOPCODE')
    return {name: values[name] for name in names}


def main():
    data = dict(status='project-owned derivation; recovered code never imported or executed',
                map=dict(name=MAP_NAME, rule_id='sync_5v5_basic_com'),
                salary=salary_rows(), exp=exp_rows(), constants=constants(),
                heroes=hero_rows(), opcodes=opcodes(),
                level_growth=dict(shape='c * (0.7025 + 0.0175 * (2 * level - 3))',
                                  offset=LEVEL_GROWTH_A, slope=LEVEL_GROWTH_B))
    (OUT / 'match_economy_data.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    (ROOT / 'server/combat_gateway/economy_data.json').write_text(
        (OUT / 'match_economy_data.json').read_text())
    (OUT / 'source_hashes.json').write_text(json.dumps(source_hashes(), indent=1, sort_keys=True) + '\n')
    print('salary gold', data['salary']['gold']['change_points_ms'], data['salary']['gold']['val_per_sec'])
    print('salary exp ', data['salary']['exp']['change_points_ms'], data['salary']['exp']['val_per_sec'])
    print('heroes', sorted(data['heroes']), 'opcodes', len(data['opcodes']))


if __name__ == '__main__':
    main()
