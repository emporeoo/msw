"""Internal pre-passive roster birth packing; no selection or live gateway route."""
import json
import math
from pathlib import Path

from .hero_attributes import HeroAttributes
from .match_economy import CODES
from .static_world import unit_frame

TEMPLATES = json.loads(Path(__file__).with_name('roster_birth_data.json').read_text())['unit_templates']
ROSTER = json.loads(Path(__file__).with_name('roster_data.json').read_text())['heroes']


def frame(combat, guid):
    from .combat_damage import HeroState, UnsupportedCombat
    hero = combat.heroes.get(guid)
    if (combat.closed or combat.tick != 0 or not isinstance(hero, HeroState)
            or combat.hero_identities.get(guid) != (hero.unit_id, hero.actor_guid, hero.faction)
            or str(hero.unit_id) not in TEMPLATES or hero.faction not in (1, 2)
            or any(type(value) not in (int, float) or not math.isfinite(value)
                   for value in (hero.x, hero.z, hero.orientation))):
        raise UnsupportedCombat('birth requires a registered initial roster hero')
    row = ROSTER[str(hero.unit_id)]
    expected = HeroAttributes.from_row(row, 1, CODES)
    initial = row['initial']
    if (hero.level != 1 or hero.attributes != expected or not hero.attributes.matches(hero)
            or hero.is_dead or hero.fake_dead or hero.layer or hero.in_different_space
            or hero.status != 2 or hero.unit_type != row['unit_type']
            or (hero.health, hero.mana, hero.resource, hero.exp, hero.gold, hero.total_gold)
            != tuple(initial[name] for name in ('health', 'mana', 'resource', 'exp', 'gold', 'gold'))):
        raise UnsupportedCombat('roster birth is limited to unchanged pre-passive state')
    kit = combat.kits.heroes.get(guid) if combat.kits is not None else None
    if kit is not None and (kit.cur_spell is not None or kit.buffs):
        raise UnsupportedCombat('active kit state cannot use pre-passive birth packing')
    record = dict(guid=guid, unit_id=hero.unit_id, faction=hero.faction, actor_guid=hero.actor_guid,
                  x=hero.x, z=hero.z, yaw=hero.orientation)
    return unit_frame(record, TEMPLATES)
