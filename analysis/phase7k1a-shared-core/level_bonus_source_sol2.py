"""Derive constant-power caster-level attribute bonuses without recovered execution."""
import ast
import hashlib
import json
from pathlib import Path
import sys

from extract_core_data import source_module, clean
from review_source_sol2 import functions, source

HERE = Path(__file__).resolve().parent
TARGET = HERE / 'level_bonus_source_sol2.json'
PRODUCTION = HERE.parents[1] / 'server/combat_gateway/kit_buff_attribute_data.json'


def derive():
    data = source_module()
    buffs = data.merged('BuffProto')
    rows = {str(key): clean(buffs[key]) for key in (10846104, 4001808)}
    fingerprints = {}
    for virtual, names in {
        'gcore/systems/buff_system.py': ('AddBuffFromProto', 'ModifyBuffAttr', 'ModifyBuffAmount', 'DelBuffFromUnit'),
        'gcore/systems/damage_system.py': ('CalcTotalBonus', 'CalcAttackerDamage', '_CalSubtypeDamage'),
    }.items():
        fingerprints[virtual] = {name: hashlib.sha256(body.encode()).hexdigest()
                                for name, body in functions(virtual, names).items()}
    virtual = 'gcore/entities/buff.py'
    text = source.text(virtual)
    buff = next(node for node in ast.parse(source.parsable(text)).body
                if isinstance(node, ast.ClassDef) and node.name == 'Buff')
    init = next(node for node in buff.body if isinstance(node, ast.FunctionDef) and node.name == '__init__')
    body = '\n'.join(text.splitlines()[init.lineno - 1:init.end_lineno])
    fingerprints[virtual] = {'Buff.__init__': hashlib.sha256(body.encode()).hexdigest()}
    return dict(classification='CONFIRMED recovered source; dedicated-server parity UNKNOWN',
                buffs=rows, functions=fingerprints, literal_pins=data.PINS,
                lifecycle_pins={key: source.PINS[key] for key in fingerprints},
                boundary='Constant-power self_bonus source110 only; caster level frozen for buff lifetime; no general bonus snapshot contract')


if __name__ == '__main__':
    value = derive()
    public = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
    runtime = (json.dumps(dict(buffs=value['buffs']), sort_keys=True, indent=1) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == public and PRODUCTION.read_bytes() == runtime
    else:
        with TARGET.open('xb') as stream:
            stream.write(public)
        if '--runtime' in sys.argv:
            with PRODUCTION.open('xb') as stream:
                stream.write(runtime)
    print('Caster-level attribute source data and lifecycle fingerprints reproduced')
