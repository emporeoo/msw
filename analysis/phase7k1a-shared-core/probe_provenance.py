"""Probe: does kit spell damage update the victim's damage provenance?

Source ``damage_system.py:421`` sets ``victim.last_make_damage_spell_id = spell.spell_id``
for every resolved damage, and ``wave_rewards.settle`` validates
``victim.last_damage_spell``/``immediate_source`` before paying a kill reward.
"""
import sys

sys.path.insert(0, '.')
sys.path.insert(0, 'analysis/phase7k1a-shared-core')
import test_nonhero_spell_damage as nonhero

case = nonhero.NonheroDamage(methodName='runTest')
case.setUp()
try:
    target = case.soldier()
    print('soldier before: last_damage_spell',
          getattr(target, 'last_damage_spell', 'MISSING'),
          'immediate_source', getattr(target, 'immediate_source', 'MISSING'))
    case.combat.kits.statistic_cast(case.hero, case.spell)
    case.damage.deal_damage(dict(type=3, base=10), case.hero, case.spell, [target])
    print('after kit damage: last_damage_spell',
          getattr(target, 'last_damage_spell', 'MISSING'),
          'immediate_source', getattr(target, 'immediate_source', 'MISSING'))
    print('health', target.health, 'hero guid', case.hero.guid,
          'spell id', case.spell.spell_id)
finally:
    case.tearDown()
