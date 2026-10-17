"""Extract a bounded combat contract using restricted literal/arithmetic readers."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
spec = importlib.util.spec_from_file_location('pregame_reader',
    OUT.parent / 'phase7c7-pre228-startup/extract_pregame_data.py')
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)


def derive():
    pins = json.loads((OUT / 'source_hashes.json').read_text())
    for name, value in pins.items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != value['sha256']:
            raise ValueError(('source lock mismatch', name))
    unit = reader.table('MapUnitProto')[4039]
    consts = reader.Literals('both/consts.py')
    consts3 = reader.Literals('both/consts3.py')
    template = reader.template(unit, consts, consts3)
    hp = reader.arithmetic(unit['lambda']['max_health'], 0)
    gold = reader.table('MapUnitGoldProto')[4039]['time_diff_0']
    exp = reader.table('MapUnitExpProto')[4039]['time_diff_0']
    shares = reader.table('ExpGoldShareProto')
    bonus = reader.table('GlobalExpBonusProto')[17]
    threshold = reader.table('ExpConfigProto')[1]['exp_per_lv']
    heroes = reader.table('HeroUnitProto')
    contexts = {}
    for name, ids in [('csSpellProto', (1001, 1013)), ('czzSpellProto', (1018,)),
                      ('lzySpellProto', (1004,)), ('kxrSpellProto', (1002,))]:
        spells = reader.table(name)
        for hero in ids:
            spell_id = heroes[hero]['atk1']
            proto = spells[spell_id]
            contexts[str(hero)] = dict(spell_id=spell_id, spell_type=proto['spell_type'],
                is_normal_attack=proto['spell_type'] == 1,
                is_passive=not proto.get('active', True), code=proto['code'],
                source_table=name, slot='atk1', configured_damage_types=[d['type'] for d in proto['damage']])
    assert (unit['unit_type'], unit['sub_type'], hp, gold, exp, threshold) == (4, 42, 1226, 38, 52, 180)
    assert shares[11]['kill_ratio'] == shares[16]['kill_ratio'] == bonus['lv_max'][0]['ratio'] == 1.0
    data = dict(unit_id=4039, unit_type=unit['unit_type'], sub_type=unit['sub_type'], level=0,
        max_health=hp, radius=unit['radius'], model_radius=unit['model_radius'], sight=unit['sight'],
        gold=gold, exp=exp, level_up_exp=threshold, damage_type=7, sub_damage_type=5,
        reward_distance=103, unit_templates={'4039': template}, contexts=contexts)
    derivation = dict(health_formula=ast.unparse(unit['lambda']['max_health']), level=0,
        max_health=hp, constructor_health=template['base'][2],
        gold_table_key='4039/time_diff_0', exp_table_key='4039/time_diff_0',
        gold=gold, exp=exp, share_exp=shares[11], share_gold=shares[16], level_bonus=bonus,
        level_up_threshold=threshold, learn_spell=False, omitted_soldier_passives=unit.get('spells', []),
        action_context='Source atk1 metadata only; explicit type-7 proof action is not the configured attack.',
        contexts=contexts, recovered_python_executed=False)
    return data, derivation


if __name__ == '__main__':
    data, derivation = derive()
    (ROOT / 'server/combat_gateway/damage_data.json').write_text(json.dumps(data, indent=2) + '\n')
    (OUT / 'derivation.json').write_text(json.dumps(derivation, indent=2) + '\n')
    print(json.dumps({k: data[k] for k in ('unit_id', 'level', 'max_health', 'gold', 'exp')}))
