"""Pin health-floor, multiplicative veto and fatal proxy order from source."""
import hashlib
import json
from pathlib import Path
import sys

from review_source_sol2 import functions, source

TARGET = Path(__file__).with_suffix('.json')


def derive():
    virtual = 'gcore/systems/damage_system.py'
    body = functions(virtual, ('DoModifyHealth',))['DoModifyHealth']
    terms = ('if victim.immune_health_pct', 'ECbEvent.ON_BEFORE_CAL_HEALTH',
             'if not make_death', 'ECbEvent.ON_BEFORE_TAKE_FATAL_DAMAGE',
             'core_env.mod_system.ModifyUnitHealth', 'self._OnDamage')
    indices = [body.index(term) for term in terms]
    assert indices == sorted(indices)
    assert 'if reduce_ratio <= 0:\n                immune_damage = True' in body
    assert 'if is_proxy_list:\n                return' in body
    return dict(classification='CONFIRMED source health callback ordering; no native/live approval',
        source=source.PINS[virtual], function_sha256=hashlib.sha256(body.encode()).hexdigest(),
        order=list(terms), rules=['Any nonpositive ratio vetoes even if their product is positive',
            'Any nonempty fatal proxy list vetoes, including a False item',
            'Veto returns before post-damage observers, timestamps, statistics, vision and death queue'])


if __name__ == '__main__':
    value = derive()
    if '--check' in sys.argv:
        assert json.loads(TARGET.read_text()) == value
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print('Source health/fatal callback fingerprint verified')
