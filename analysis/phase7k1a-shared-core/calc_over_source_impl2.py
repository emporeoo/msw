"""Fingerprint damage reduction after absorption and its separate vampire basis."""
import hashlib
import json
from pathlib import Path
import sys

from review_source_sol2 import functions, source

TARGET = Path(__file__).with_suffix('.json')


def derive():
    virtual = 'gcore/systems/damage_system.py'
    body = functions(virtual, ('DealDamage',))['DealDamage']
    event = body.index('ECbEvent.ON_ALL_DAMAGE_CALC_OVER')
    assert body.index('self.CalcVictimShield') < event < body.index('self.CalcAttackerVamp')
    assert 'real_damage = max(real_damage - sum(reduce_damage_list), 0)' in body
    assert 'damage_vamp = max(damage - sum(reduce_damage_list), 0)' in body
    return dict(classification='CONFIRMED source post-absorption stage; no native/live claim',
        source=source.PINS[virtual], function_sha256=hashlib.sha256(body.encode()).hexdigest(),
        order=['shield', 'inherent shield', 'direct kill', 'ON_ALL_DAMAGE_CALC_OVER', 'vampire cure'],
        rule='Subtract the same list sum from post-shield real and pre-shield damage separately, floor each at zero')


if __name__ == '__main__':
    value = derive()
    if '--check' in sys.argv:
        assert json.loads(TARGET.read_text()) == value
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print('Post-absorption damage/vampire source fingerprint verified')
