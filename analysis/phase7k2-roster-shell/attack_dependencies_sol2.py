"""Inventory source attack consumers for all91 shells without treating common code as coverage."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

from extract_roster import source_module, TARGET as ROSTER

HERE = Path(__file__).resolve().parent
TARGET = HERE / 'attack_dependencies_sol2.json'


def derive():
    source = source_module()
    roster = json.loads(ROSTER.read_text())['heroes']
    heroes = source.table('game_data/HeroUnitProto.py')
    spells = source.merged('SpellProto')
    rows = {}
    for hid, hero in roster.items():
        sid = hero['basic_attack']['spell_id']
        code = hero['basic_attack']['code']
        category = ('absent_atk1' if sid is None else 'common_close' if code == 'common_close_atk'
                    else 'common_ranged' if code == 'common_ranged_atk' else 'custom_module')
        chain = []
        seen = set()
        current = sid
        while current is not None and current not in seen:
            seen.add(current)
            proto = spells[current]
            chain.append(dict(spell_id=current, code=proto['code'], distance=proto.get('distance', 0),
                              animations=[proto['anim_name']] + list(proto.get('random_anim', ()))
                              if 'anim_name' in proto else [],
                              damage_fields=[sorted(damage) for damage in proto.get('damage', ())],
                              missile_rows=len(proto.get('missile', ())),
                              shape_rows=len(proto.get('shape', ())),
                              buff_rows=len(proto.get('buff_id', ())), switch_id=proto.get('switch_id')))
            current = proto.get('switch_id')
        rows[hid] = dict(category=category, model_id=heroes[int(hid)].get('model_id'),
                         res_type=hero['res_type'], model_radius=hero['model_radius'],
                         variants=chain, cycle_to=current,
                         implemented_basic_caster=hid == '1001')
    counts = dict(sorted(Counter(row['category'] for row in rows.values()).items()))
    assert len(rows) == 91
    assert counts == dict(absent_atk1=1, common_close=39, common_ranged=13, custom_module=38)
    functions = {}
    for virtual in ('gcore/spells/common_close_atk.py', 'gcore/spells/common_close_atk_util.py',
                    'gcore/spells/common_ranged_atk.py'):
        text = source.text(virtual)
        lines = text.splitlines()
        functions[virtual] = {node.name: hashlib.sha256('\n'.join(
            lines[node.lineno-1:node.end_lineno]).encode()).hexdigest()
            for node in ast.walk(ast.parse(source.parsable(text))) if isinstance(node, ast.FunctionDef)}
    return dict(classification='CONFIRMED source dependency inventory; no new attack/K0 implementation',
                heroes=rows, categories=counts, functions=functions, source_pins=source.PINS,
                roster_sha256=hashlib.sha256(ROSTER.read_bytes()).hexdigest(),
                boundaries=['39 close includes Captain, not39 supported casters',
                            '13 ranged still need hero missile/native consumers',
                            '38 custom modules plus1 absent atk1 are39 non-common paths',
                            'Each template still needs its own animation events, ranges, variants and source hit consumers'])


if __name__ == '__main__':
    value = (json.dumps(derive(), sort_keys=True, indent=2) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == value
    else:
        with TARGET.open('xb') as stream:
            stream.write(value)
    print('91 source attack dependencies reproduced:39 close/13 ranged/38 custom/1 absent; no coverage promotion')
