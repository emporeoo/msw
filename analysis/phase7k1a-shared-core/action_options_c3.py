"""Pin source direct damage, repeated targets and noncritical extra damage."""
import hashlib
import json
from pathlib import Path
import sys

from review_source_sol2 import functions, source

TARGET = Path(__file__).with_suffix('.json')


def derive():
    records = {}
    for virtual, names in {
        'gcore/action/damage_action.py': ('Action_DealDamage',),
        'gcore/systems/damage_system.py': ('DealDamage',),
    }.items():
        bodies = functions(virtual, names)
        records[virtual] = dict(source=source.PINS[virtual], functions={
            name: hashlib.sha256(body.encode()).hexdigest() for name, body in bodies.items()})
        if 'Action_DealDamage' in bodies:
            body = bodies['Action_DealDamage']
            assert 'repeated_add_func(target.guid)' in body
            assert 'damage_without_shield = 0' in body
            assert "dont_crit_extra_damage=dont_crit_extra_damage" in body
        else:
            body = bodies['DealDamage']
            assert 'origin_damage = damage + dont_crit_extra_damage' in body
            assert body.index('damage *= attacker.crit_bonus') < body.index('damage += dont_crit_extra_damage')
    return dict(classification='CONFIRMED source action options; no new live ability', sources=records,
        rules=['Direct damage bypasses calculation, crit, defense and absorption; subtype ADDITION',
               'Repeated GUIDs are registered before dead/invincible filtering',
               'Noncritical extra receives building/category/all/special/QWER ratios before crit',
               'Origin includes noncritical extra; critical multiplies only ordinary damage'])


if __name__ == '__main__':
    value = derive()
    if '--check' in sys.argv:
        assert value == json.loads(TARGET.read_text())
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print('Source action option contracts verified')
