"""Pin source distance arithmetic and notify contract without executing recovered code."""
import ast
import hashlib
import json
from pathlib import Path
import sys

from extract_core_data import source_module, EXTRA_SOURCES, sha

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TARGET = HERE / 'spell_distance_source_sol1.json'


def derive():
    source = source_module()
    functions = {}
    for virtual, names in {
            'gcore/components/spell_comp.py': ('spellExecDistanceFormula', 'spellOnModifyDistance'),
            'gcore/events/attr_trigger.py': ('_ModUnitAttr_AtkDistance', '_ModUnitAttr_SpellDistance'),
            'gcore/bases/mod_data.py': ('UpdateResult',),
            'gcore/entities/spell.py': ('__init__', 'init_from_dict'),
    }.items():
        if virtual in EXTRA_SOURCES:
            path, tier = source.view.resolve(virtual)
            assert sha(path) == EXTRA_SOURCES[virtual]
            source.PINS[virtual] = dict(path=path.relative_to(ROOT).as_posix(), tier=tier, sha256=sha(path))
            text = source.lit.read_source_text(path)
        else:
            text = source.text(virtual)
        lines = text.splitlines()
        found = {}
        for node in ast.walk(ast.parse(source.parsable(text))):
            if isinstance(node, ast.FunctionDef) and node.name in names:
                body = '\n'.join(lines[node.lineno - 1:node.end_lineno])
                found.setdefault(node.name, []).append(hashlib.sha256(body.encode()).hexdigest())
        assert set(found) == set(names), (virtual, found.keys())
        functions[virtual] = found
    schema_path = ROOT / 'analysis/phase7k0-kit-contract/notify_schema_typed.json'
    schema = json.loads(schema_path.read_text())['classes']['NotifySpellDistance']
    assert schema['opcode'] == 109 and [p['name'] for p in schema['parameters']] == ['unit', 'spell_infos']
    return dict(classification='CONFIRMED recovered source arithmetic and player notification; no native geometry',
                source_pins=source.PINS, functions=functions, notify=schema,
                schema_sha256=sha(schema_path),
                boundary='Spell-distance consumer only; ordinary attack-distance changes remain refused')


if __name__ == '__main__':
    output = (json.dumps(derive(), indent=2, sort_keys=True) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == output
    else:
        with TARGET.open('xb') as stream:
            stream.write(output)
    print('Source spell-distance contract reproduced')
