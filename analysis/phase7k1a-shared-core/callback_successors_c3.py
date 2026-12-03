"""Preserve unaccepted tests and update only newly obsolete callback refusal cases."""
import ast
import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROWS = (
    ('test_kit_damage_v3', 'KitDamageTests', 'test_unported_rows_and_victims_fail_closed',
     'test_kit_damage_c3', 'ON_TAKE_CRIT', 'ON_DAMAGE_DODGE'),
    ('test_core_corrections_v3', 'CoreCorrections', 'test_damage_callbacks_refused_before_health_or_events_change',
     'test_core_corrections_c3',
     "('ON_CAL_HEALTH', 'ON_CALC_DAMAGE_REDUCE', 'ON_CURE_CRIT',\n                          'ON_TAKE_CRIT')",
     "('ON_CALC_DAMAGE_REDUCE', 'ON_DAMAGE_DODGE')"),
    ('test_damage_review_sol1_v4', 'DamageReview', 'test_pre_calculation_events_still_refuse_before_mutation',
     'test_damage_review_c3',
     "('ON_CAL_HEALTH', 'ON_CALC_DAMAGE_REDUCE', 'ON_CURE_CRIT',\n                      'ON_TAKE_CRIT', 'ON_TAKE_ATK_DAMAGE')",
     "('ON_CALC_DAMAGE_REDUCE', 'ON_DAMAGE_DODGE')"),
    ('test_organic_attack_damage_sol1_v2', 'OrganicDamage', 'test_unported_damage_subscriber_still_refuses_before_health_or_heal',
     'test_organic_damage_c3', 'ON_TAKE_CRIT', 'ON_DAMAGE_DODGE'),
    ('test_damage_limits_cure', 'DamageLimitsCure', 'test_cure_hook_refusal_before_shared_roll_and_empty_target_no_draw',
     'test_cure_limits_c3', 'ON_CURE_CRIT', 'ON_DAMAGE_DODGE'),
)


def derive(row):
    original, cls, method, target, old, new = row
    path = HERE / (original + '.py')
    text = path.read_text()
    tree = ast.parse(text)
    node = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == method)
    body = '\n'.join(text.splitlines()[node.lineno - 1:node.end_lineno])
    assert body.count(old) == 1
    body = body.replace(old, new)
    # The previous adapter's receiver-refusal intent stays, with newly supported stages removed.
    lines = body.splitlines()
    lines = [line for line in lines if not line.lstrip().startswith(('#', '"""'))]
    body = '\n'.join(lines)
    return '''"""Guarded unaccepted successor: supported callback stages have positive C3 cases."""
import hashlib
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import %s as original
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway import kit_core, kit_damage
from server.combat_gateway.tests.test_phase7h2_hero_combat import send_attack, at
from test_kit_core_v2 import match

assert hashlib.sha256((HERE / %r).read_bytes()).hexdigest() == %r
SPL2 = kit_core.SPELLS[100121]


class %s(original.%s):
%s


if __name__ == '__main__':
    unittest.main()
''' % (original, original + '.py', hashlib.sha256(path.read_bytes()).hexdigest(), cls, cls, body)


if __name__ == '__main__':
    for row in ROWS:
        path = HERE / (row[3] + '.py')
        value = derive(row)
        if '--check' in sys.argv:
            assert path.read_text() == value, path.name
        else:
            with path.open('x', encoding='utf-8') as stream:
                stream.write(value)
    print('Five guarded callback successors verified; all incoming files preserved')
