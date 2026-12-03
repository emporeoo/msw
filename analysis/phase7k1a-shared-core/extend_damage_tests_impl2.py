"""Create guarded successors for four unaccepted pre-defense refusal assertions."""
import ast
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = (
    ('test_kit_damage_v2', 'KitDamageTests', 'test_unported_rows_and_victims_fail_closed',
     'test_kit_damage_v3', 'ON_BEFORE_MAKE_DAMAGE', 'ON_TAKE_CRIT', None),
    ('test_core_corrections_v2', 'CoreCorrections', 'test_damage_callbacks_refused_before_health_or_events_change',
     'test_core_corrections_v3', "'ON_BEFORE_TAKE_DAMAGE', ", '', None),
    ('test_damage_review_sol1_v3', 'DamageReview', 'test_pre_calculation_events_still_refuse_before_mutation',
     'test_damage_review_sol1_v4', "'ON_BEFORE_TAKE_DAMAGE', ", '', 'test_damage_review_sol3_v2'),
    ('test_organic_attack_damage_sol1', 'OrganicDamage', 'test_unported_damage_subscriber_still_refuses_before_health_or_heal',
     'test_organic_attack_damage_sol1_v2', 'ON_BEFORE_MAKE_DAMAGE', 'ON_TAKE_CRIT', None),
)


def derive(row):
    original, cls, method, target, old, new, inherited = row
    path = HERE / ((inherited or original) + '.py')
    text = path.read_text()
    node = next(node for node in ast.walk(ast.parse(text))
                if isinstance(node, ast.FunctionDef) and node.name == method)
    body = '\n'.join(text.splitlines()[node.lineno-1:node.end_lineno])
    assert body.count(old) == 1
    body = body.replace(old, new)
    guards = '\n'.join("assert hashlib.sha256((HERE / %r).read_bytes()).hexdigest() == %r" %
        (name + '.py', hashlib.sha256((HERE / (name + '.py')).read_bytes()).hexdigest())
        for name in dict.fromkeys((original, inherited or original)))
    return '''"""Retain incoming cases; supersede only newly ported pre-defense refusals."""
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

%s
SPL2 = kit_core.SPELLS[100121]


class %s(original.%s):
%s


if __name__ == '__main__':
    unittest.main()
''' % (original, guards, cls, cls, body)


if __name__ == '__main__':
    for row in ROWS:
        with (HERE / (row[3] + '.py')).open('x', encoding='utf-8') as stream:
            stream.write(derive(row))
    print('Four guarded successors written; all original test files preserved')
