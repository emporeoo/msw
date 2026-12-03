"""Report which kit refusals are reachable from the loaded C content rows."""
import sys
from pathlib import Path

sys.path.insert(0, '.')
from server.combat_gateway import kit_core
from server.combat_gateway.kit_attributes import ATTR_PROTOS

buff_rows = kit_core.DATA['buffs']
spell_rows = kit_core.DATA['spells']

print('loaded buffs', len(buff_rows), 'spells', len(spell_rows))
flags = ('add_attr', 'immune_effect', 'is_damping', 'auto_increase', 'regionslow_effect',
         'callback', 'notify_client_type', 'is_dot')
for buff_id, proto in sorted(buff_rows.items(), key=lambda kv: int(kv[0])):
    present = [f for f in flags if proto.get(f)]
    shield = proto.get('shield') or {}
    if present or shield.get('check_func') or (proto.get('attr') and proto.get('max_amount', 1) > 1):
        print(buff_id, 'flags', present, 'shield_check', bool(shield.get('check_func')),
              'combined_stack', bool(proto.get('attr')) and proto.get('max_amount', 1) > 1)

print('--- spells with unported damage keys ---')
for spell_id, proto in sorted(spell_rows.items(), key=lambda kv: int(kv[0])):
    hits = []
    for row in proto.get('damage', ()) or ():
        for key in ('can_dodge', 'monster_damage_ratio', 'can_crit'):
            if row.get(key):
                hits.append(key)
    if hits:
        print(spell_id, sorted(set(hits)))
