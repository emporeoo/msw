"""Pin the source hook registry, callback fields and named events without execution."""
import ast
import hashlib
import json
from pathlib import Path
import sys

from extract_core_data import enum
from review_source_sol2 import functions, source

HERE = Path(__file__).resolve().parent
TARGET = HERE.parents[1] / 'server/combat_gateway/kit_hook_data.json'


def derive():
    names = ('eventSubscribe', 'eventUnsubscribe', 'eventPublish', '_PublishPriorityEvents',
             '_CheckEventBoundMethodForSubscribe', '_CheckEventBoundMethodForUnsubscribe',
             '__release_component__')
    bodies = functions('gcore/components/event_comp.py', names)
    event_source = dict(source.PINS['gcore/components/event_comp.py'])
    events = enum(source.text('both/consts.py'), 'ECbEvent')
    assert events and len(set(events.values())) == len(events)
    callback_text = source.text('gcore/entities/event_callback.py')
    tree = ast.parse(source.parsable(callback_text))
    fields = next(ast.literal_eval(node.value.args[1]) for node in tree.body
                  if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)
                  and any(isinstance(target, ast.Name) and target.id == 'EventCallback' for target in node.targets))
    assert fields == ('guid', 'event', 'func', 'kwargs', 'end_tick', 'priority')
    captain_path = 'gcore/spells/meiguoduizhang_shield_util.py'
    captain_tree = ast.parse(source.parsable(source.text(captain_path)))
    custom_events = {node.targets[0].id: ast.literal_eval(node.value) for node in captain_tree.body
                     if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                     and node.targets[0].id in ('EVENT_ON_SHIELD_GO', 'EVENT_ON_SHIELD_BACK')}
    assert set(custom_events) == {'EVENT_ON_SHIELD_GO', 'EVENT_ON_SHIELD_BACK'}
    assert all(isinstance(value, str) and value for value in custom_events.values())
    return dict(classification='CONFIRMED recovered named-hook source; plain equal-priority order remains INFERRED',
                events=events, custom_events=custom_events, callback_fields=list(fields),
                sources=dict(event_comp=event_source, consts=source.PINS['both/consts.py'],
                             event_callback=source.PINS['gcore/entities/event_callback.py'],
                             captain_events=source.PINS[captain_path]),
                functions={name: hashlib.sha256(body.encode()).hexdigest() for name, body in bodies.items()},
                rules=dict(expiry='end_tick < current_tick, lazy removal on publication',
                           priority='Ascending stable sort then reverse traversal; swallowing stops priority callbacks only',
                           ordinary='Snapshot keys, skip removed keys, use current callback at dispatch',
                           failures='Log ordinary source errors; UnsupportedCombat propagates as replacement coverage policy'))


if __name__ == '__main__':
    data = (json.dumps(derive(), sort_keys=True, indent=1) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == data
    else:
        with TARGET.open('xb') as stream:
            stream.write(data)
    print('Source event registry fingerprints and named events verified')
