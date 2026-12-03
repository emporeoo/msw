"""Fingerprint source damage hit accounting without executing recovered code."""
import hashlib
import json
from pathlib import Path
import sys

from review_source_sol2 import functions, source

TARGET = Path(__file__).with_suffix('.json')


def derive():
    groups = {
        'gcore/components/statistic_comp.py': ('statisticSpellHit', 'statisticSpellHit2Hero',
            'statisticGetSpellDamage2Hero', 'statisticSpellDamage', 'statisticSpellDamage2Hero'),
        'gcore/systems/damage_system.py': ('DealDamage', 'DoModifyHealth'),
    }
    return dict(classification='CONFIRMED recovered source; dedicated-server parity UNKNOWN',
        functions={virtual: {name: hashlib.sha256(body.encode()).hexdigest()
            for name, body in functions(virtual, names).items()} for virtual, names in groups.items()},
        pins={virtual: source.PINS[virtual] for virtual in groups},
        contract='Hit after early veto and immunity, before calculation; one global hit per cast GUID; '
            'per-hero hit remembers the latest five distinct GUIDs; damage records actual removed HP')


if __name__ == '__main__':
    value = json.dumps(derive(), sort_keys=True, indent=2) + '\n'
    if '--check' in sys.argv:
        assert TARGET.read_text() == value
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(value)
    print('Source hit statistics fingerprints reproduced')
