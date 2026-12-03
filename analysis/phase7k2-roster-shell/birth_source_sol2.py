"""Pin source creation/resource branches, without importing recovered modules."""
import ast
import hashlib
import json
from pathlib import Path
import sys

from extract_roster import source_module

TARGET = Path(__file__).with_suffix('.json')


def derive():
    source = source_module()
    result = {}
    for virtual, names in {
        'gcore/components/mod_comp.py': ('modInitAttrFromProto',),
        'gcore/components/unit_comp.py': ('unitInitForBase', 'unitInitForBorn'),
        'gcore/systems/unit_system.py': ('CreateBaseUnit', 'CreateServerUnit', 'InitGoldExpPerSec')}.items():
        value = source.text(virtual)
        lines = value.splitlines()
        functions = {node.name: hashlib.sha256('\n'.join(lines[node.lineno - 1:node.end_lineno]).encode()).hexdigest()
                     for node in ast.walk(ast.parse(source.parsable(value)))
                     if isinstance(node, ast.FunctionDef) and node.name in names}
        assert set(functions) == set(names)
        result[virtual] = dict(source=source.PINS[virtual], functions=functions)
    return dict(classification='CONFIRMED source creation before passive activation; live K0 coverage UNKNOWN',
                sources=result,
                resources='modInitAttrFromProto zeros PROTECT_LIST only; unitInitForBorn fills ENERGY only',
                scope='Level1 map salary/EXP; template lambdas absent on all91; no talents, skills or infinite buffs run')


if __name__ == '__main__':
    value = derive()
    if '--write' in sys.argv:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    else:
        assert json.loads(TARGET.read_text()) == value
    print('Source birth-state branches verified')
