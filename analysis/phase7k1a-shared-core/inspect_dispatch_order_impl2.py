"""Fingerprint source module dispatch and post-damage observation order as data."""
import ast
import hashlib
import json
from pathlib import Path
import sys
import textwrap

from review_source_sol2 import functions, source

TARGET = Path(__file__).with_name('source_dispatch_order_impl2.json')
NAMES = {
    'gcore/systems/spell_system.py': ('StartCastSpell', 'SpellEnd', 'BreakChannel', 'SpellChannelEnd'),
    'gcore/spells/common_town_portal.py': ('SpellCheck', 'SpellStart', 'SpellEnd',
        'OnTakeDamage', 'SpellChannelBreak', 'SpellChannelEnd'),
    'gcore/systems/damage_system.py': ('DoModifyHealth', '_OnDamage'),
    'gcore/components/statistic_comp.py': ('statisticMakeDamage', 'statisticTakeDamage'),
}


def derive():
    records, bodies = {}, {}
    for virtual, names in NAMES.items():
        found = functions(virtual, names)
        bodies[virtual] = found
        records[virtual] = dict(source=source.PINS[virtual], functions={
            name: hashlib.sha256(body.encode()).hexdigest() for name, body in found.items()})
    damage = bodies['gcore/systems/damage_system.py']['DoModifyHealth']
    tree = ast.parse(textwrap.dedent(damage))
    calls = {node.func.attr: node.lineno for node in ast.walk(tree)
             if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)}
    assert calls['_OnDamage'] < calls['statisticMakeDamage'] < calls['statisticTakeDamage']
    for name in ('statisticMakeDamage', 'statisticTakeDamage'):
        tree = ast.parse(textwrap.dedent(bodies['gcore/components/statistic_comp.py'][name]))
        first = tree.body[0].body[0]
        assert isinstance(first, ast.If) and isinstance(first.body[0], ast.Return)
        assert isinstance(first.test, ast.Compare) and isinstance(first.test.ops[0], ast.Is)
    recall = bodies['gcore/spells/common_town_portal.py']
    tree = ast.parse(source.parsable(textwrap.dedent(recall['SpellStart'])))
    yields = [ast.unparse(node.value) for node in ast.walk(tree) if isinstance(node, ast.Yield)]
    assert yields == ['channel_time']
    assert 'spell.caster.drive_move' in recall['SpellCheck']
    assert 'spell.caster.server_model_height' in recall['SpellCheck']
    return dict(classification='CONFIRMED pinned source dispatch/order; dedicated-server parity UNKNOWN',
        sources=records, source_recall_yields=yields,
        post_damage_order=['_OnDamage', 'timestamps', 'statisticMakeDamage', 'statisticTakeDamage'],
        boundary='Existing bounded recall module and neutral TIME coroutine only; charge/parallel/immunity open',
        excluded=['new live abilities', 'summons/return_end', 'new geometry consumers', 'native approval'])


if __name__ == '__main__':
    value = derive()
    if '--check' in sys.argv:
        assert json.loads(TARGET.read_text()) == value
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print('Pinned source dispatch and observer order verified')
