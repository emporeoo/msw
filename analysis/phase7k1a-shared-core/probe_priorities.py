"""Reachability probe for the remaining named 7K-1A priorities.

For each refusal named in the owner's priority list, report whether any loaded C content
row can actually reach it, so work is spent on reachable requirements first.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, '.')
from server.combat_gateway import kit_core

print('== loaded content size ==')
print('spells', len(kit_core.SPELLS), 'buffs', len(kit_core.BUFFS))

print('\n== 1. stacked combined shield/attribute (kit_shields.prepare) ==')
rows = [(b, p.get('max_amount', 1)) for b, p in kit_core.BUFFS.items()
        if p.get('shield') and p.get('attr') and p.get('max_amount', 1) > 1]
print('loaded rows reaching it:', rows or 'NONE')

print('\n== 2. conditional shields (effect.check_func) ==')
rows = [(b, (p.get('shield') or {}).get('check_func')) for b, p in kit_core.BUFFS.items()
        if (p.get('shield') or {}).get('check_func')]
print('loaded rows reaching it:', rows or 'NONE')

print('\n== 3. atk1 / ordinary attack switching (kit_switching) ==')
sw = [b for b, p in kit_core.BUFFS.items() if p.get('change_spell_id') or p.get('switch_spell')]
print('buffs with a switch target:', sw or 'NONE')
hero = kit_core.DATA.get('hero')
print('hero row type:', type(hero).__name__)
if isinstance(hero, dict):
    print('hero keys sample:', list(hero)[:6])

print('\n== 4. return_end summon lifecycle ==')
print('return_end spell present:', 10014 in kit_core.SPELLS or any(
    p.get('name') == 'return_end' for p in kit_core.SPELLS.values()))
for sid, p in kit_core.SPELLS.items():
    mod = p.get('spell_module') or ''
    if 'return_end' in str(mod) or 'portal' in str(mod):
        print(' ', sid, mod)

print('\n== 5. pre-calculation hook stages ==')
PRE = ('ON_BEFORE_DEAL_DAMAGE', 'ON_BEFORE_MAKE_DAMAGE', 'ON_BEFORE_TAKE_DAMAGE',
       'ON_SPL_EFFECT_DAMAGE', 'ON_DAMAGE_BEFORE_MOD_HEALTH')
from server.combat_gateway import kit_damage
print('port already models:', sorted(kit_damage.SOURCE_DAMAGE_EVENTS)[:8])
print('PRE_DAMAGE_EVENTS count:', len(kit_damage.PRE_DAMAGE_EVENTS))
