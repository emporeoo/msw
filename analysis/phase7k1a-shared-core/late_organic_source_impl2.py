"""Pin separate primary and NORMAL_RANGE Action_DealDamage first-target scopes."""
import hashlib
import json
from pathlib import Path
import sys

from review_source_sol2 import functions, source

TARGET = Path(__file__).with_suffix('.json')


def derive():
    rows = {}
    for virtual, function in (('gcore/spells/common_close_atk.py', 'SpellHit'),
                              ('gcore/action/damage_action.py', 'Action_DealDamage')):
        body = functions(virtual, (function,))[function]
        rows[virtual] = dict(source=source.PINS[virtual], function=function,
                             function_sha256=hashlib.sha256(body.encode()).hexdigest())
        if function == 'SpellHit':
            assert body.count('Action_DealDamage(') == 2
            assert 'sub_type=both.consts.EDamageSubType.NORMAL_RANGE' in body
        else:
            assert 'is_first = True' in body and 'is_first = False' in body
            assert body.index('is_first = True') < body.index('for target in target_list:')
            assert body.index('if not _CheckCanDamage') > body.index('info = DealDamage(')
    return dict(classification='CONFIRMED source producer call structure; accepted geometry unchanged',
        sources=rows, rules=['Primary call starts first=True', 'Secondary call separately starts first=True',
                            'Later calculated secondary targets use first=False',
                            'Skip dead/invincible/immune before calculation and recheck after callbacks'])


if __name__ == '__main__':
    value = derive()
    if '--check' in sys.argv:
        assert json.loads(TARGET.read_text()) == value
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print('Organic late-stage producer structure verified')
