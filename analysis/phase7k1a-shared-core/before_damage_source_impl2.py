"""Pin pre-defense ratio/reduction order and the source damage snapshot quirk."""
import hashlib
import json
from pathlib import Path
import sys

from review_source_sol2 import functions, source

TARGET = Path(__file__).with_suffix('.json')


def derive():
    virtual = 'gcore/systems/damage_system.py'
    body = functions(virtual, ('DealDamage',))['DealDamage']
    make, take = (body.index('ECbEvent.' + event) for event in
                  ('ON_BEFORE_MAKE_DAMAGE', 'ON_BEFORE_TAKE_DAMAGE'))
    assert make < take < body.index('damage += damage * attacker.phy_damage_ratio')
    assert 'damage=damage, event_ratio_change_list=ratio_change_list, **params' in body
    assert 'damage=damage, event_reduce_damage_list=reduce_damage_list, event_origin_damage=origin_damage, **params' in body
    assert body.index('params = dict(event_caster=attacker') < make
    return dict(classification='CONFIRMED source pre-defense mutable callback contract',
        source=source.PINS[virtual], function_sha256=hashlib.sha256(body.encode()).hexdigest(),
        order=['critical', 'ON_BEFORE_MAKE_DAMAGE', 'ON_BEFORE_TAKE_DAMAGE', 'defense/resistance'],
        snapshot='Victim damage is attacker-adjusted; event_damage retains the pre-attacker snapshot',
        addition='ADDITION skips both stages', minimum='Later defense stage floors to one')


if __name__ == '__main__':
    value = derive()
    if '--check' in sys.argv:
        assert json.loads(TARGET.read_text()) == value
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print('Pre-defense damage callback source fingerprint verified')
