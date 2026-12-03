"""Pin source pre-add ordering and separate initial/display buff durations."""
import ast
import hashlib
import json
from pathlib import Path
import sys

from extract_core_data import source_module

HERE = Path(__file__).resolve().parent
TARGET = HERE / 'preadd_source_sol2.json'


def derive():
    source = source_module()
    bodies = {}
    for virtual, names in {
        'gcore/systems/buff_system.py': ('AddBuffFromProto', 'CheckCanAddBuff', 'ResetBuffDuration'),
        'gcore/entities/buff.py': ('Buff.__init__',),
        'gcore/components/event_comp.py': ('eventPublish',),
    }.items():
        text = source.text(virtual)
        lines = text.splitlines()
        tree = ast.parse(source.parsable(text))
        found = {}
        for node in tree.body:
            candidates = [(node.name, node)] if isinstance(node, ast.FunctionDef) else (
                [(node.name + '.' + child.name, child) for child in node.body
                 if isinstance(child, ast.FunctionDef)] if isinstance(node, ast.ClassDef) else [])
            for name, function in candidates:
                if name not in names and function.name in names:
                    name = function.name
                if name in names:
                    found[name] = hashlib.sha256('\n'.join(
                        lines[function.lineno - 1:function.end_lineno]).encode()).hexdigest()
        assert set(found) == set(names), (virtual, set(names) - set(found))
        bodies[virtual] = found
    return dict(classification='CONFIRMED recovered pre-add ordering/duration arithmetic',
                functions=bodies, source_pins=source.PINS,
                order=['ON_BEFORE_BUFF', 'CheckCanAddBuff', 'ON_BEFORE_ADDED_BUFF',
                       'sum extra_duration_list', 'lookup existing buff'],
                initial_display_max='max(left_duration, proto_max_duration)',
                boundary='Supported non-debuff hero buffs, neutral clock; negative adjusted duration refused')


if __name__ == '__main__':
    value = (json.dumps(derive(), indent=2, sort_keys=True) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == value
    else:
        with TARGET.open('xb') as stream:
            stream.write(value)
    print('Pre-add source ordering and Buff constructor hashes reproduced')
