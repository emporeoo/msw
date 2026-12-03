"""Pin the existing source damage consumers now connected to organic100101 hits."""
import ast
import hashlib
import json
from pathlib import Path
import sys

from extract_core_data import source_module, clean, sha

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TARGET = HERE / 'organic_attack_source_sol1.json'


def derive():
    source = source_module()
    functions = {}
    for virtual, names in {
        'gcore/spells/common_close_atk.py': ('SpellHit',),
        'gcore/spells/common_close_atk_util.py': ('RangeDamage',),
        'gcore/systems/damage_system.py': ('DealDamage', 'CalcSpellCrit', 'CalcAttackerVamp'),
        'gcore/systems/cure_system.py': ('DealVampireCure',),
    }.items():
        text = source.text(virtual)
        lines = text.splitlines()
        rows = {node.name: hashlib.sha256('\n'.join(lines[node.lineno - 1:node.end_lineno]).encode()).hexdigest()
                for node in ast.walk(ast.parse(source.parsable(text)))
                if isinstance(node, ast.FunctionDef) and node.name in names}
        assert set(rows) == set(names)
        functions[virtual] = rows
    damage = clean(source.merged('SpellProto')[100101]['damage'])
    core_path = ROOT / 'server/combat_gateway/kit_core_data.json'
    core = json.loads(core_path.read_text())
    assert core['spells']['100101']['damage'] == damage
    assert core['attribute_defaults']['crit_bonus'] == [2]
    return dict(classification='CONFIRMED source normal100101 damage/critical/vampire consumers; geometry unchanged',
                functions=functions, source_pins=source.PINS, damage=damage,
                core_data_sha256=sha(core_path),
                boundary='Existing Captain organic target selection only; no new hero, native or original-client tier')


if __name__ == '__main__':
    output = (json.dumps(derive(), indent=2, sort_keys=True) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == output
    else:
        with TARGET.open('xb') as stream:
            stream.write(output)
    print('Organic100101 source damage consumers reproduced')
