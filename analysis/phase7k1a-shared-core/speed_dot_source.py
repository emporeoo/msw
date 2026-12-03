"""Derive the remaining two DOT rows and slow-count contract from literal source."""
import ast
import hashlib
import json
from pathlib import Path
import sys

from dot_callback_source_c3 import derive as dot_source
from speed_source_k1a import derive as speed_source, source_module

HERE = Path(__file__).resolve().parent
TARGET = HERE / 'speed_dot_source.json'
PRODUCTION = HERE.parents[1] / 'server/combat_gateway/kit_buff_speed_dot_data.json'
BUFF_COMP_SHA = 'db1364c7701730f41488dbca679d8ddbc400a28a56a4bed50dbde4a32eac0650'


def derive():
    previous, speed = dot_source(), speed_source()
    buffs = {key: row['proto'] for key, row in previous['blocked'].items()}
    assert set(buffs) == {'1010041101', '1010041201'}
    assert all(row['attr'] == [dict(id=1012, value=-.35)]
               and row['max_duration'] == 1500 and row['callback']['cd'] == 300
               and row.get('max_amount', 1) == 1 for row in buffs.values())
    source = source_module()
    virtual = 'gcore/components/buff_comp.py'
    path, tier = source.view.resolve(virtual)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == BUFF_COMP_SHA
    body = source.lit.read_source_text(path)
    lines = body.splitlines()
    names = {'__init_component__', 'buffUpdateReduceSpeedCount'}
    functions = {node.name: hashlib.sha256('\n'.join(lines[node.lineno-1:node.end_lineno]).encode()).hexdigest()
                 for node in ast.walk(ast.parse(source.parsable(body)))
                 if isinstance(node, ast.FunctionDef) and node.name in names}
    assert set(functions) == names and 'self.buff_reduce_speed_count = 0' in body
    assert 'self.buff_reduce_speed_count += diff_amount' in body
    assert 'self.buff_reduce_speed_count -= diff_amount' in body
    return dict(classification='CONFIRMED source two periodic speed DOT rows and slow-count bookkeeping',
                buffs=buffs, source_pins=previous['source_pins'],
                counter_source=dict(virtual=virtual, sha256=BUFF_COMP_SHA, tier=tier, functions=functions),
                modifier_source=speed['functions']['gcore/systems/buff_system.py']['ModifyBuffAttr'],
                native_binding=speed['native'],
                boundary='Neutral registered kit heroes; human lane speed uses the separately reviewed consumer; '
                         'no hero module, AI mover, native domain expansion or original-client proof')


if __name__ == '__main__':
    value = derive()
    public = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
    runtime = (json.dumps(dict(buffs=value['buffs']), sort_keys=True, indent=1) + '\n').encode()
    for path, content in ((TARGET, public), (PRODUCTION, runtime)):
        if '--check' in sys.argv:
            assert path.read_bytes() == content
        else:
            with path.open('xb') as stream:
                stream.write(content)
    print('Two speed DOT rows and source slow-count contract reproduced')
