"""Extract real armor/shield buff rows and fingerprint their lifecycle as data."""
import hashlib
import json
from pathlib import Path
import sys

from extract_core_data import source_module, clean
from review_source_sol2 import functions, source

HERE = Path(__file__).resolve().parent
TARGET = HERE / 'combined_shield_source_sol2.json'
PRODUCTION = HERE.parents[1] / 'server/combat_gateway/kit_shield_data.json'


def derive():
    data = source_module()
    buffs = data.merged('BuffProto')
    rows = {str(key): clean(buffs[key]) for key in range(1007413, 1007417)}
    fingerprints = {}
    for virtual, names in {
        'gcore/systems/buff_system.py': ('AddBuffFromProto', 'ModifyBuffAttr', 'ModifyBuffShield',
            'ApplyBuffShield', 'DelBuffFromUnit', 'DelBuffShields'),
        'gcore/systems/damage_system.py': ('CalcVictimShield', '_CalcVictimShield'),
    }.items():
        fingerprints[virtual] = {name: hashlib.sha256(body.encode()).hexdigest()
                                for name, body in functions(virtual, names).items()}
    return dict(classification='CONFIRMED recovered literals/order; dedicated-server parity UNKNOWN',
                buffs=rows, functions=fingerprints, literal_pins=data.PINS,
                lifecycle_pins={key: source.PINS[key] for key in fingerprints},
                boundary='Single-amount combined buffs with represented attributes; stacked combined buffs refused')


if __name__ == '__main__':
    value = derive()
    public = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
    runtime = (json.dumps(dict(buffs=value['buffs']), sort_keys=True, indent=1) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == public and PRODUCTION.read_bytes() == runtime
    else:
        for path, content in ((TARGET, public), (PRODUCTION, runtime)):
            with path.open('xb') as stream:
                stream.write(content)
    print('Combined armor/shield source data and lifecycle fingerprints reproduced')
