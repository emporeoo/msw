"""Pin DOT/debuff, wire text, vision and caller options across source damage stages."""
import hashlib
import json
from pathlib import Path
import sys

from review_source_sol2 import functions, source

TARGET = Path(__file__).with_suffix('.json')


def derive():
    rows = {}
    for virtual, names in {'gcore/action/damage_action.py': ('Action_DealDamage',),
                           'gcore/systems/damage_system.py': ('DealDamage', 'DoModifyHealth', '_OnDamage')}.items():
        bodies = functions(virtual, names)
        rows[virtual] = dict(source=source.PINS[virtual], functions={name: hashlib.sha256(body.encode()).hexdigest()
            for name, body in bodies.items()})
        if 'DoModifyHealth' in bodies:
            body = bodies['DoModifyHealth']
            assert "and not is_dot" in body
            assert 'not spell.is_passive and not is_debuff and not is_dot and expose_vision' in body
            assert 'if not make_death and health_reduce >= victim.health:' in body
            assert 'touch_shield, show_text)' in body
    return dict(classification='CONFIRMED source damage context/notification options; no new live producer',
        sources=rows, options=['is_debuff', 'show_text', 'expose_vision', 'make_death', 'extra_info'],
        dot='Proto is_dot disables hit flash and exposure; post observer weather_dot preserves it',
        vision='Passive/debuff/DOT damage does not call visionBlown',
        extra_info='Same object propagated at source stages that supply it')


if __name__ == '__main__':
    value = derive()
    if '--check' in sys.argv:
        assert json.loads(TARGET.read_text()) == value
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print('Source damage context and notification options fingerprint verified')
