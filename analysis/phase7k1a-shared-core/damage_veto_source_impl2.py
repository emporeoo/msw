"""Fingerprint the source early damage-veto callback and its misspelled list key."""
import hashlib
import json
from pathlib import Path
import sys

from review_source_sol2 import functions, source

TARGET = Path(__file__).with_suffix('.json')


def derive():
    virtual = 'gcore/systems/damage_system.py'
    bodies = functions(virtual, ('_CheckGeDangEffect', 'DealDamage'))
    check = bodies['_CheckGeDangEffect']
    assert 'hanle_result=handle_result' in check and 'return handle_result[0]' in check
    deal = bodies['DealDamage']
    assert deal.index('self._CheckGeDangEffect') < deal.index('self._CheckCanImmune')
    assert deal.index('self._CheckGeDangEffect') < deal.index('spell.is_normal_crit = None')
    return dict(classification='CONFIRMED source damage veto, no gameplay/native approval',
        source=source.PINS[virtual], functions={name: hashlib.sha256(body.encode()).hexdigest()
            for name, body in bodies.items()},
        arguments=['attacker', 'victim', 'event_spell', 'hanle_result'],
        result='First list item only; truthy veto returns zero damage/origin before immunity/critical/shields')


if __name__ == '__main__':
    value = derive()
    if '--check' in sys.argv:
        assert json.loads(TARGET.read_text()) == value
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print('Source early damage veto fingerprint verified')
