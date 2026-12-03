"""Is the ``return_end`` second-stage refusal reachable from loaded content?

``kit_recall._elapsed`` refuses when ``'return_end' in DATA['animations']``. The loaded
animation table comes from the 1001 kit extraction, so the check is about that table, not
about the 10041 spell row. This probe states which condition actually holds.
"""
import sys

sys.path.insert(0, '.')
from server.combat_gateway import kit_core

animations = kit_core.DATA['animations']
spell = kit_core.SPELLS[10041]
print('loaded animation names:', sorted(animations))
print("'return_end' present:", 'return_end' in animations)
print('10041 anim_name:', spell.get('anim_name'), '| in animations:',
      spell.get('anim_name') in animations)
print('10041 keys:', sorted(spell))
print('loaded spells with a summon row:',
      [sid for sid, proto in kit_core.SPELLS.items() if proto.get('summon')])
print('loaded splp rows with summon:',
      [(sid, bool(proto.get('summon'))) for sid, proto in kit_core.SPELLS.items()
       if proto.get('spell_type') == 4][:5])
