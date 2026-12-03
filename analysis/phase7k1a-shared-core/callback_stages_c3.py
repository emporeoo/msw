"""Pin remaining damage/cure event argument contracts without source execution."""
import ast
import hashlib
import json
from pathlib import Path
import sys
import textwrap

from review_source_sol2 import functions, source

TARGET = Path(__file__).with_suffix('.json')
NAMES = {
    'gcore/systems/damage_system.py': ('DealDamage', 'DoModifyHealth'),
    'gcore/systems/cure_system.py': ('DealHealthCure', 'DealVampireCure', 'CalcCureBeforeModifyHealth'),
}
EVENTS = ('ON_MAKE_CRIT', 'ON_TAKE_CRIT', 'ON_ATK_DAMAGE', 'ON_ATK_EFFECT_DAMAGE',
          'ON_ATK_DAMAGE_OTHERS', 'ON_TAKE_ATK_DAMAGE', 'ON_SPL_EFFECT_DAMAGE',
          'ON_CAL_HEALTH', 'ON_BEFORE_MAKE_CURE', 'ON_CURE_CRIT', 'ON_MAKE_CURE',
          'ON_TAKE_CURE', 'ON_VAMPIRE_CURE')


def derive():
    records, events = {}, {}
    for virtual, names in NAMES.items():
        bodies = functions(virtual, names)
        records[virtual] = dict(source=source.PINS[virtual], functions={
            name: hashlib.sha256(body.encode()).hexdigest() for name, body in bodies.items()})
        for name, body in bodies.items():
            tree = ast.parse(source.parsable(textwrap.dedent(body)))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                    continue
                if node.func.attr != 'eventPublish' or not node.args:
                    continue
                event = getattr(node.args[0], 'attr', None)
                if event in EVENTS:
                    events[event] = dict(function=name, line=node.lineno,
                        receiver=ast.unparse(node.func.value),
                        keywords={kw.arg or '**': ast.unparse(kw.value) for kw in node.keywords})
    assert set(events) == set(EVENTS)
    return dict(classification='CONFIRMED source callback contracts; no native/live approval',
                sources=records, events=events)


if __name__ == '__main__':
    value = derive()
    if '--check' in sys.argv:
        assert value == json.loads(TARGET.read_text())
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print('Source damage/cure callback contracts verified')
