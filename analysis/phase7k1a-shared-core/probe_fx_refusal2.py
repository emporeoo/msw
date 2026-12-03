"""Probe: do cure/reduce-resource leave FX buffered when they refuse?"""
import sys

sys.path.insert(0, '.')
sys.path.insert(0, 'analysis/phase7k1a-shared-core')
import test_final_damage_impl2 as final
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_damage import KitDamage
from server.combat_gateway.combat_damage import UnsupportedCombat

combat = final.combat_for([1001, 1001])
try:
    core = combat.enable_kits(seed=0)
    attacker, victim = combat.heroes[11], combat.heroes[12]
    spell = Spell(100121, 'spl2', 1000, caster_guid=11)
    damage = KitDamage(core)
    # A subscriber the cure producer cannot model forces a refusal.
    core.subscribe(core.heroes[11], 'ON_DAMAGE_DODGE', 'x', lambda **_: None)
    for name, call in (
        ('cure', lambda: damage.deal_cure(dict(type=5, base=100), attacker, spell, [victim],
                                          fx_proto_index=0)),
        ('reduce', lambda: damage.reduce_resource(dict(type=4, base=10), attacker, spell,
                                                  [victim], fx_proto_index=0)),
    ):
        try:
            call()
            print(name, 'no refusal')
        except UnsupportedCombat as error:
            print(name, 'refused:', str(error)[:50])
        print('  buffered:', combat.hit_fx_by_target, combat.hit_fx)
finally:
    combat.close()
