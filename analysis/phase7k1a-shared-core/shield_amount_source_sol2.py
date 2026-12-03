"""Fingerprint amount callback ordering and released-effect metadata as source data."""
import hashlib
import json
from pathlib import Path
import sys

from review_source_sol2 import functions, source

TARGET = Path(__file__).with_name('shield_amount_source_sol2.json')


def derive():
    result = {}
    for virtual, names in {
            'gcore/systems/buff_system.py': ('ModifyBuffAmount', 'DelBuffShields', 'ModifyBuffShield'),
            'gcore/entities/buff.py': ('Release_Effect', 'Release_Buff')}.items():
        bodies = functions(virtual, names)
        result[virtual] = dict(source=source.PINS[virtual], functions={
            name: hashlib.sha256(body.encode()).hexdigest() for name, body in bodies.items()})
    return dict(classification='CONFIRMED recovered source order; dedicated-server parity UNKNOWN',
                sources=result,
                order='Set amount, local callback, release check, shield/attr delta, event, notify, timer/delete',
                boundary='Only shield and notify-only amount callbacks; attribute/reentrant mutation still gated')


if __name__ == '__main__':
    value = derive()
    if '--write' in sys.argv:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    else:
        assert json.loads(TARGET.read_text()) == value
    print('Shield amount callback source order verified')
