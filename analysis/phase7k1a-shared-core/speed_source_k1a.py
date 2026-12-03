"""Derive the 7K-1A speed-path source contract and its native evidence binding, without source execution."""
import ast
import hashlib
import json
from pathlib import Path
import sys

from extract_core_data import source_module, clean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TARGET = HERE / 'speed_source_k1a.json'
PRODUCTION = ROOT / 'server/combat_gateway/kit_speed_data.json'
NATIVE = ROOT / 'analysis/phase7k0b-native-contracts/speed_k1a'
FUNCTIONS = {
    'gcore/events/attr_trigger.py': ('_ModUnitAttr_Speed',),
    'gcore/bases/mod_data.py': ('SpeedSpecialModify',),
    'gcore/components/mod_comp.py': ('modUpdateAttr',),
    'gcore/systems/buff_system.py': ('YieldUpdateBuffAttrRatio', 'ModifyBuffAttr'),
}


def text(source, virtual):
    try:
        return source.text(virtual)
    except AssertionError:
        path, _ = source.view.resolve(virtual)
        return source.lit.read_source_text(path)


def derive():
    source = source_module()
    pins = {}
    for virtual, names in FUNCTIONS.items():
        body = text(source, virtual)
        lines = body.splitlines()
        found = {node.name: hashlib.sha256('\n'.join(lines[node.lineno - 1:node.end_lineno]).encode()).hexdigest()
                 for node in ast.walk(ast.parse(source.parsable(body)))
                 if isinstance(node, ast.FunctionDef) and node.name in names}
        assert set(found) == set(names), virtual
        pins[virtual] = found
    consumer = text(source, 'gcore/events/attr_trigger.py')
    assert 'mapper.SetSpeed(unit.guid, max(round(unit.speed, 2), 1e-05))' in consumer
    special = text(source, 'gcore/bases/mod_data.py')
    for literal in ('calc_result = 52.0 + (calc_result - 52.0) * 0.5',
                    'calc_result = 22.0 - (22.0 - calc_result) * 0.5', 'calc_result *= speed_rate'):
        assert literal in special, literal
    buff = clean(source.merged('BuffProto')[100025])
    attr_rows, _, _, _ = source.view.table('game_data/AttrProto.py')
    assert buff['is_damping'] is True and buff['attr'] == [dict(id=1012, value=0.7)]
    row = attr_rows[1012]
    assert (row['attr_name'], row['attr_type'], row['py_arg']) == ('speed', 'pct', 1.0)
    comparison = json.loads((NATIVE / 'speed_comparison_k1a.json').read_text())
    assert comparison['exact'] and comparison['positions'] == 4840
    runtime = dict(fountain_buff=dict(id=100025, attr_id=1012, value=0.7, py_arg=1.0, is_damping=True),
                   soft_cap=52.0, soft_floor=22.0, soft_factor=0.5, mover_round_digits=2, mover_floor=1e-05)
    return dict(classification='CONFIRMED source speed consumer and SpeedSpecialModify; native SetSpeed exact on '
                               'the measured speed_k1a fixtures (GX candidate pending post-capture review)',
                runtime=runtime, functions=pins, source_pins=source.PINS,
                native=dict(comparison_sha256=hashlib.sha256((NATIVE / 'speed_comparison_k1a.json').read_bytes()).hexdigest(),
                            frozen_sha256=comparison['frozen_sha256'], capture_sha256=comparison['capture_sha256']),
                boundary='Human lane mover only; AI/soldier movement, non-neutral time_rate and unmeasured domains refused or INFERRED')


if __name__ == '__main__':
    value = derive()
    public = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
    runtime = (json.dumps(value['runtime'], sort_keys=True, indent=1) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == public and PRODUCTION.read_bytes() == runtime
    else:
        for path, data in ((TARGET, public), (PRODUCTION, runtime)):
            with path.open('xb') as stream:
                stream.write(data)
    print('Speed-path source contract reproduced')
