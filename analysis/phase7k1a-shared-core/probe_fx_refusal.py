"""Probe: does a refused victim leave a stale buffered hit-FX row?"""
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
    attacker = combat.heroes[11]
    spell = Spell(100101, 'atk1', 1000, caster_guid=11)
    damage = KitDamage(core)
    # An unregistered soldier is refused by ``_victim``.
    stranger = type('Soldier', (), dict(guid=999, unit_type=4, is_dead=False,
                                        invincible=False, immune_damage=False))()
    try:
        damage.deal_damage(dict(type=3, base=10), attacker, spell, [stranger],
                           fx_proto_index=0)
        print('no refusal raised')
    except UnsupportedCombat as error:
        print('refused as expected:', str(error)[:60])
    print('buffered after refusal:', combat.hit_fx_by_target, combat.hit_fx)
finally:
    combat.close()
