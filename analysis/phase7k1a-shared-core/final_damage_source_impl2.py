"""Fingerprint late source damage stages, without executing recovered code."""
import hashlib
import json
from pathlib import Path
import sys

from review_source_sol2 import functions, source

TARGET = Path(__file__).with_suffix('.json')


def derive():
    virtual = 'gcore/systems/damage_system.py'
    body = functions(virtual, ('DealDamage',))['DealDamage']
    events = ('ON_DAMAGE_BEFORE_MOD_HEALTH', 'ON_FINAL_BEFORE_MAKE_DAMAGE',
              'ON_DAMAGE_BEFORE_MOD_SHIELD')
    indices = [body.index('ECbEvent.' + event) for event in events]
    assert indices == sorted(indices)
    assert indices[-1] < body.index('self.CalcVictimShield')
    assert 'event_sub_type=sub_type' in body
    assert 'for ratio in ratio_change_list:\n                damage *= ratio' in body
    assert 'damage = max(damage - sum(reduce_damage_list), 0)' in body
    return dict(classification='CONFIRMED source stage order and payloads; no native/client claim',
        source=source.PINS[virtual], function_sha256=hashlib.sha256(body.encode()).hexdigest(),
        order=list(events), rules=dict(before_health='Non-ADDITION observer after defense and resistance',
            final='Attacker multiplicative ratio list, including ADDITION; clamp to zero',
            before_shield='Victim subtractive reduction list, including ADDITION; clamp to zero',
            scope='Actual source-shaped Spell damage only; numeric producers retain refusal'))


if __name__ == '__main__':
    value = derive()
    if '--check' in sys.argv:
        assert json.loads(TARGET.read_text()) == value
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print('Late damage stages source fingerprint verified')
