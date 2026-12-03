"""Register source cast/hit correlation without changing earlier registrations."""
import register_speed_dot
import register_c_v2 as register_c

register_c.C_SCOPE['server/combat_gateway/combat_damage.py'] += '; source per-hero spell hit/damage records'
register_c.C_SCOPE['server/combat_gateway/kit_core.py'] += '; source cast GUID hit correlation and five-GUID per-victim memory'
register_c.C_SCOPE['server/combat_gateway/kit_damage.py'] += '; source ordered hit and actual removed-health accounting'


if __name__ == '__main__':
    register_c.main()
