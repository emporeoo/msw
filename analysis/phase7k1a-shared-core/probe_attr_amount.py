"""Check whether any loaded buff can reach the attribute-amount-callback refusal.

``kit_core.modify_buff_amount`` refuses when a buff has BOTH
``on_amount_change_callback`` and ``attr_changes``. Source ``ModifyBuffAmount``
(``buff_system.py:278-286``) runs the callback then ``ModifyBuffAttr``, so the refusal
exists only because the port prepares attribute models before the callback runs.
"""
import sys

sys.path.insert(0, '.')
from server.combat_gateway import kit_core

rows = []
for buff_id, proto in sorted(kit_core.BUFFS.items()):
    if proto.get('attr') and proto.get('max_amount', 1) > 1:
        rows.append((buff_id, len(proto['attr']), proto.get('max_amount'),
                     proto.get('callback'), proto.get('damage') is not None))
print('loaded multi-amount buffs with attr (the only ones that can hit the refusal):')
for row in rows:
    print('  ', row)
print('count', len(rows))

# The callback is installed only by kit_buff_callbacks / DOT rows.
import json
from pathlib import Path
dot = json.loads(Path('server/combat_gateway/kit_buff_dot_data.json').read_text(encoding='utf-8'))
speed = json.loads(Path('server/combat_gateway/kit_buff_speed_dot_data.json').read_text(encoding='utf-8'))
print('dot rows', sorted(dot.get('rows', dot))[:8] if isinstance(dot, dict) else 'n/a')
print('speed-dot rows', sorted(speed.get('rows', speed))[:8] if isinstance(speed, dict) else 'n/a')
