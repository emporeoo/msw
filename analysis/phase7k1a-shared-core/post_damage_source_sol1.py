"""Fingerprint the recovered post-damage argument flow as data, never executable code."""
import ast
import hashlib
import json
from pathlib import Path
import sys
import textwrap

from review_source_sol2 import functions, source

TARGET = Path(__file__).with_suffix('.json')
NAMES = {
    'gcore/action/damage_action.py': ('Action_DealDamage',),
    'gcore/systems/damage_system.py': ('DealDamage', 'DoModifyHealth', '_OnDamage'),
}


def derive():
    records = {}
    bodies = {}
    for virtual, names in NAMES.items():
        found = functions(virtual, names)
        bodies.update(found)
        records[virtual] = dict(source=source.PINS[virtual], functions={
            name: hashlib.sha256(body.encode()).hexdigest() for name, body in found.items()})
    tree = ast.parse(source.parsable(textwrap.dedent(bodies['_OnDamage'])))
    params = next(node.value for node in ast.walk(tree) if isinstance(node, ast.Assign)
                  and any(isinstance(target, ast.Name) and target.id == 'params' for target in node.targets))
    keys = [keyword.arg for keyword in params.keywords]
    assert len(keys) == 13
    assert 'real_damage = int(real_damage + damage_addition)' in bodies['DealDamage']
    assert 'damage_without_shield = damage' in bodies['DealDamage']
    assert 'event_real_damage=real_damage' in bodies['_OnDamage']
    assert 'sub_type=sub_type' in bodies['Action_DealDamage']
    action = ast.parse(source.parsable(textwrap.dedent(bodies['Action_DealDamage']))).body[0]
    defaults = dict(zip([arg.arg for arg in action.args.args][-len(action.args.defaults):],
                        action.args.defaults))
    assert ast.literal_eval(defaults['sub_type']) is None
    assert ast.literal_eval(defaults['is_debuff']) is False
    assert ast.literal_eval(defaults['extra_info']) is None
    return dict(classification='CONFIRMED recovered source argument flow; dedicated-server parity UNKNOWN',
                sources=records, event_arguments=keys,
                distinctions=dict(origin='before critical multiplication',
                                  damage_without_shield='after mitigation, before shield absorption',
                                  real_damage='after shields/direct-kill, before HP floors or overkill clamping',
                                  health_reduce='requested reduction after HP floor, not actual HP lost'),
                defaults=dict(is_debuff=False, is_dot=False, extra_info=None, sub_type=None),
                boundary='Full payload for actual spell damage and organic kit attacks; numeric legacy hits lack a source spell')


if __name__ == '__main__':
    value = derive()
    if '--check' in sys.argv:
        assert json.loads(TARGET.read_text()) == value
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print('Post-damage source arguments verified')
