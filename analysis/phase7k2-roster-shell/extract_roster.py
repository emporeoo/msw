"""Normalize the accepted 91-hero roster from pinned literals, never recovered execution."""
import ast
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE.parent / 'phase7k0-kit-contract'))
from server.combat_gateway.hero_attributes import HeroAttributes

PLAN = ROOT / 'analysis/phase7-master-scope-revision-v1/data/hero_contract_plan.csv'
PLAN_SHA = '5a4fd3e93775a988c5ee08174197fc4f4857519145c82dd50d94765342c45b76'
ROSTER = ROOT / 'analysis/phase7k-eq2-master-investigation/data/hero_roster.json'
ROSTER_SHA = 'fe025095fe96b5af8c60743643452307376adc28f63c2f0c74549ea411094991'
LEGACY = ROOT / 'analysis/phase7g2b-economy-leveling/extract_economy_data.py'
TARGET = HERE / 'roster_templates_v2.json'
PRODUCTION = ROOT / 'server/combat_gateway/roster_data.json'
COMMON = {'common_close_atk', 'common_ranged_atk'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def legacy_helper():
    entry = json.loads((HERE.parent / 'phase7-autonomous-foundations/entry.json').read_text())
    assert sha(LEGACY) == entry['tracked'][LEGACY.relative_to(ROOT).as_posix()]
    spec = importlib.util.spec_from_file_location('roster_accepted_economy_reader', LEGACY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def source_module():
    spec = importlib.util.spec_from_file_location('roster_pinned_source', HERE.parent / 'phase7k0-kit-contract/source.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def derive():
    source = source_module()
    assert sha(PLAN) == PLAN_SHA and sha(ROSTER) == ROSTER_SHA
    with PLAN.open(encoding='utf-8', newline='') as stream:
        plan = list(csv.DictReader(stream))
    ids = sorted(int(row['hero']) for row in plan)
    pool = sorted(int(row['hero']) for row in plan if row['pve_pool'] == '1')
    assert len(ids) == len(set(ids)) == 91 and len(pool) == 32
    heroes = source.table('game_data/HeroUnitProto.py')
    spells = source.merged('SpellProto')
    source.text('both/consts.py')
    consts = source.lit.load_consts(source.resolve('both/consts.py')[0])
    maximum = source.lit.literal(consts['UNIT_MAX_LEVEL'], consts)
    codes = source.lit.literal(consts['DUAL_NOTIFY_ATTR'].args[0], consts)
    enum = next(node for node in ast.parse(source.text('both/consts.py')).body
                if isinstance(node, ast.ClassDef) and node.name == 'EUnitResType')
    resources = {node.targets[0].id: ast.literal_eval(node.value) for node in enum.body
                 if isinstance(node, ast.Assign)}
    protected = []
    for node in consts['PROTECT_LIST'].elts:
        assert isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
        assert node.value.id == 'EUnitResType'
        protected.append(resources[node.attr])
    for name in ('gcore/components/mod_comp.py', 'gcore/components/unit_comp.py',
                 'gcore/systems/unit_system.py'):
        source.text(name)
    helper = legacy_helper()
    economy = json.loads((ROOT / 'server/combat_gateway/economy_data.json').read_text())
    assert economy['salary']['init_lv'] == 1 and economy['salary']['exp']['init_val'] == 0
    rows, common, custom = {}, [], []
    for hero_id in ids:
        hero = heroes[hero_id]
        assert not hero.get('lambda'), ('unported template lambda', hero_id)
        growth = {name: helper.growth_coefficient(ast.parse(value['lambda'], mode='eval').body)
                  for name, value in hero.get('lv', {}).items()}
        slots = {name: hero.get(name) for name in helper.SPELL_SLOTS}
        slots['_table'] = spells
        sid = hero.get('atk1')
        code = spells[sid]['code'] if sid is not None else None
        is_common = code in COMMON
        (common if is_common else custom).append(hero_id)
        row = dict(id=hero_id, unit_type=hero['unit_type'], res_type=hero['res_type'],
                   model_id=hero['model_id'], model_radius=hero['model_radius'], radius=hero['radius'],
                   attr=helper.attribute_table(hero), growth=growth,
                   spells=helper.spell_table(hero_id, slots), spell_max_lv=list(hero.get('spell_max_lv', ())),
                   basic_attack=dict(spell_id=sid, code=code, source_common=is_common),
                   infinite_buffs=list(hero.get('infinite_buffs', ())),
                   coverage='UNVERIFIED_K0', source_growth=hero.get('lv', {}))
        model = HeroAttributes.from_row(row, 1, codes)
        row['initial'] = dict(level=economy['salary']['init_lv'], exp=economy['salary']['exp']['init_val'],
                              gold=economy['salary']['gold']['init_val'],
                              health=model.effective('max_health'), mana=model.effective('max_mana'),
                              resource=0 if row['res_type'] in protected else model.effective('max_res'))
        for level in range(1, maximum + 1):
            model = HeroAttributes.from_row(row, level, codes)
            expected = dict(hero['attr'])
            for next_level in range(2, level + 1):
                for name, expression in hero.get('lv', {}).items():
                    expected[name] = expected.get(name, 0) + source.scalar(expression, next_level)
            for name in set(model.mods) | set(row['attr']['org']) | set(row['attr']['pct']):
                actual = expected.get(name, 0) * (1 + expected.get(name + '_pct', 0))
                assert model.effective(name) == actual, (hero_id, level, name)
            assert model.effective('max_health') > 0 and model.effective('atk_speed') > 0
        rows[str(hero_id)] = row
    assert len(common) == 52
    source.validate(rows)
    return dict(classification='CONFIRMED source data/models; K0 gameplay coverage NOT achieved by this artifact',
                accepted_heroes=ids, pve_pool=pool, unit_max_level=maximum, heroes=rows,
                common_attack_heroes=common, custom_attack_heroes=custom,
                missing_ordinary_atk1=[hid for hid in ids if heroes[hid].get('atk1') is None],
                inputs=dict(scope_plan_sha256=PLAN_SHA, roster_sha256=ROSTER_SHA,
                            accepted_growth_parser_sha256=sha(LEGACY),
                            attribute_model_sha256=sha(ROOT / 'server/combat_gateway/hero_attributes.py')),
                resource_types=resources, protect_list=protected,
                source_pins={name: source.PINS[name] for name in sorted(source.PINS)})


if __name__ == '__main__':
    value = derive()
    encoded = (json.dumps(value, sort_keys=True, indent=1) + '\n').encode()
    runtime = dict(heroes={hid: {key: row[key] for key in
                   ('id', 'unit_type', 'res_type', 'model_radius', 'attr', 'growth', 'spells', 'initial', 'basic_attack')}
                   for hid, row in value['heroes'].items()})
    production = (json.dumps(runtime, sort_keys=True, indent=1) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == encoded
        assert PRODUCTION.read_bytes() == production
        print('All91 template derivations and every-level source/model checks match')
    else:
        with TARGET.open('xb') as stream:
            stream.write(encoded)
        with PRODUCTION.open('xb') as stream:
            stream.write(production)
        print('Wrote source-derived roster data; no K0 completion or live exposure')
