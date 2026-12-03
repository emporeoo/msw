"""Derive generic notification opcodes from the frozen K0 schema without source execution."""
import hashlib
import json
from pathlib import Path
import sys

from review_source_sol2 import functions, source

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
K0 = HERE.parent / 'phase7k0-kit-contract'
SCHEMA = K0 / 'notify_schema_typed.json'
SCHEMA_SHA = 'cd10923e59392a0d78820bf8ba80ca8bf7482c57813cd5a83ee944c4f1e6751a'
TARGET = ROOT / 'server/combat_gateway/kit_notify_data.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def derive():
    assert sha(SCHEMA) == SCHEMA_SHA
    schema = json.loads(SCHEMA.read_text())
    assert not schema['parse_failures']
    body = functions('gcore/bases/notify.py', ('NewPackParams',))['NewPackParams']
    assert 'callable(func)' in body and 'inspect.getargspec(notify_class.RunNotify)' in body
    oracle_path = K0 / 'input_oracle.json'
    oracle = json.loads(oracle_path.read_text())['packer_probe']['observation']
    assert oracle['input'] == oracle['output'] == [7, None]
    classes = schema['classes']
    opcodes = {name: row['opcode'] for name, row in sorted(classes.items())}
    assert all(type(opcode) is int and opcode > 0 for opcode in opcodes.values())
    custom = sorted(name for name, row in classes.items() if row['custom_pack'])
    assert custom == ['NotifyCreateActor', 'NotifyCreateUnit', 'NotifyUIKillHeroEvent', 'NotifyUnitLevel']
    return dict(classification='CONFIRMED source opcode/wire inventory; no receiver or gameplay activation claim',
                opcodes=opcodes, custom_packers=custom,
                wire_policy=dict(defaults='Retain every supplied argument, including trailing None; do not insert omitted defaults',
                                 floats='Existing float32 encoder', references='Existing encoded extension values'),
                sources=dict(schema_sha256=SCHEMA_SHA,
                             base_notify=source.PINS['gcore/bases/notify.py'],
                             new_pack_params_sha256=hashlib.sha256(body.encode()).hexdigest(),
                             installed_packer_oracle_sha256=sha(oracle_path)))


if __name__ == '__main__':
    data = (json.dumps(derive(), sort_keys=True, indent=1) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == data
    else:
        with TARGET.open('xb') as stream:
            stream.write(data)
    print('Generic notification schema and installed trailing-None contract verified')
