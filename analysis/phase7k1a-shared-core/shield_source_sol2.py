"""Fingerprint shield lifecycle source without executing recovered code."""
import hashlib
import json
from pathlib import Path
import sys

from review_source_sol2 import functions, source

HERE = Path(__file__).resolve().parent
NAMES = {
    'gcore/systems/buff_system.py': ('ApplyBuffShield', 'ModifyBuffShield', 'ClearBuffShield',
        'ApplyShieldEffect', 'DelBuffShield', 'DelBuffShields', 'OnShieldEffect'),
    'gcore/systems/damage_system.py': ('CalcVictimShield', '_CalcVictimShield', 'CalcVictimInherentShield'),
    'gcore/components/buff_comp.py': ('buffAddShield', 'buffDelShield'),
    'gcore/components/statistic_comp.py': ('statisticShieldDamage',),
}


def derive():
    result = {}
    for virtual, names in NAMES.items():
        bodies = functions(virtual, names)
        result[virtual] = dict(source=source.PINS[virtual], functions={
            name: hashlib.sha256(body.encode()).hexdigest() for name, body in bodies.items()})
    return dict(classification='CONFIRMED recovered source; dedicated-server parity UNKNOWN', sources=result)


if __name__ == '__main__':
    target = HERE / 'shield_source_sol2.json'
    value = derive()
    if '--check' in sys.argv:
        assert json.loads(target.read_text()) == value
        print('Shield source fingerprints match')
    else:
        with target.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
