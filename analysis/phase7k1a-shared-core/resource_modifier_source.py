"""Fingerprint the source modifier and level-up callback functions, without executing them."""
import ast
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'phase7k0-kit-contract'))
import source

FUNCTIONS = {
    'gcore/systems/mod_system.py': ('ModifyUnitMana', 'ModifyUnitResource'),
    'gcore/systems/exp_system.py': ('UnitLvlUp',),
    'gcore/spells/common_lv_up.py': ('SpellStart', 'OnLevelUp', 'OnDelCallback', 'OnTakeDamage'),
}



def derive():
    result = {}
    for virtual, names in FUNCTIONS.items():
        text = source.text(virtual)
        lines = text.splitlines(keepends=True)
        tree = ast.parse(source.parsable(text))
        functions = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name in names:
                assert node.name not in functions
                body = ''.join(lines[node.lineno - 1:node.end_lineno]).encode('utf-8')
                functions[node.name] = dict(line=node.lineno, sha256=hashlib.sha256(body).hexdigest())
        assert set(functions) == set(names), virtual
        result[virtual] = dict(source=source.PINS[virtual], functions=functions)
    return dict(classification='CONFIRMED recovered client source references; dedicated-server parity UNKNOWN',
                sources=result, scenarios='RESOURCE_CALLBACK_CONTRACT_SOL1.md',
                unsupported='common_lv_up remains unported pending buff callback support')


if __name__ == '__main__':
    result = derive()
    target = HERE / 'resource_modifier_source.json'
    if '--check' in sys.argv:
        assert json.loads(target.read_text()) == result
        print('Resource/level-up source fingerprints match')
    else:
        with target.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(result, indent=2) + '\n')
