"""Phase 7I-1 independent numeric oracle (review-repaired).

Re-derives every expected number from the *pinned* ``tower_data.json`` and
``basic_attack_data.json`` using exact rational arithmetic. It deliberately does not import
``tower_combat`` or any production helper, so an implementation error cannot be mirrored.

Source formulas, quoted from the recovered text:

* ``mod_data.UpdateAttr``/``modInitAttrFromProto``: a plain proto ``attr`` is an ``org``
  *add* onto the ``ATTR_DICT`` default, so ``pene_phy_percent`` is ``1.0 + attr``.
* ``ModComplexType.UpdateResult``: ``org * prod(1 - pctr)``.
* ``damage_system.DealDamage``: building attacker skips the victim multipliers;
  ``max(dmg, 1)``; ``max(int(dmg * (1 - resist)), 1)``; ``real = int(real + addition)``.
* ``building_system.MissileHitCallback``/``_AddtionDamage``: stack ratio
  ``1 + amount * user_defined[0]`` on both ``damage[4]`` and the REAL ``damage[5]``.
* ``building_system._OnTownBeforeTakeDamage``: append ``real * (1 - user_defined[1])``.

The review found the original oracle mirrored the implementation's errors (a negative
penetration percent, no addition, a 90 % guard share and no tower armour); this version
derives each of those independently.
"""
from fractions import Fraction
from decimal import Decimal


def exact(value):
    """Exact fraction of a table value.

    ``Fraction(0.1)`` is the *binary* float (slightly below one tenth) and would silently
    change truncation outcomes, so table values are converted through their shortest
    decimal representation instead.
    """
    if isinstance(value, Fraction):
        return value
    if isinstance(value, Decimal):
        return Fraction(value)
    if isinstance(value, int):
        return Fraction(value)
    return Fraction(Decimal(repr(float(value))))


def lambda_constant(node):
    """The constant body of a pinned ``lambda level: c`` / ``lambda distance: c``."""
    if isinstance(node, (int, float)):
        return exact(node)
    return Fraction(node['lambda'].split(':', 1)[1].strip())


def tower_attack_damage(attr_lambda, level=0):
    """``CalcValueFromLambda`` for ``400 + 28 * int(level / 2)`` shapes."""
    text = attr_lambda['atk_damage']['lambda'].split(':', 1)[1].strip()
    head, tail = text.split('+', 1)
    step = tail.split('*', 1)[0]
    return Fraction(str(head.strip())) + Fraction(str(step.strip())) * int(level / 2)


def effective_pene_percent(tower_attr, attr_defaults):
    """``org`` add: ``ATTR_DICT`` default plus the proto value."""
    return exact(attr_defaults['pene_phy_percent']) + exact(tower_attr.get('pene_phy_percent', 0))


def resist_reduce(victim_resist, pene_percent, pene=Fraction(0), resist_coef=Fraction(500)):
    """``_CalcVictimResist``."""
    victim_resist = exact(victim_resist)
    if victim_resist >= 0:
        active = max(Fraction(0), (victim_resist - pene) * exact(pene_percent))
    else:
        active = victim_resist
    if active >= 0:
        return active / (resist_coef + active)
    return active / (resist_coef - active)


def stack_ratio(user_defined, amount, max_amount):
    """``1 + buff.amount * user_defined[0]``; ``ModifyBuffAmount`` caps at ``max_amount``."""
    return 1 + Fraction(min(amount, max_amount)) * exact(user_defined[0])


def tower_hit_damage(tower_row, spell_row, hero_armor, hero_max_health, amount, max_amount,
                     attr_defaults):
    """One tower hero hit: ``(main, addition)``."""
    ratio = stack_ratio(spell_row['user_defined'], amount, max_amount)
    ad = tower_attack_damage(tower_row['attr_lambda'])
    main = Fraction(0)
    for part in spell_row['damage'][4].get('self_bonus', ()):
        main += ad * lambda_constant(part['power'])
    main = max(main * ratio, Fraction(1))
    reduce = resist_reduce(hero_armor, effective_pene_percent(tower_row['attr'], attr_defaults))
    main = max(int(main * (1 - reduce)), 1)
    addition = Fraction(0)
    for part in spell_row['damage'][5].get('target_bonus', ()):
        addition += exact(hero_max_health) * lambda_constant(part['power'])
    addition = max(int(max(addition * ratio, Fraction(1))), 1)
    return main, addition


def cooldown_ms(attack_speed, max_attack_speed):
    """``_StartCoolDown``: ``1 / min(atk_speed, MAX_ATK_SPEED) * 1000`` (not truncated)."""
    return Fraction(1) / min(exact(attack_speed), exact(max_attack_speed)) * 1000


def tower_damage_reduce(bd_damage_reduce, protections, now):
    """``damage_reduce`` after ``_ModifyBuildingDefenseAttr(False)`` and the passives.

    ``protections`` is ``[(pctr, start, max_duration)]``; a buff is active while
    ``now < start + max_duration``.
    """
    value = Fraction(1)
    if bd_damage_reduce:
        value *= 1 - exact(bd_damage_reduce)
    for pctr, start, duration in protections:
        if not duration or now < start + duration:
            value *= 1 - exact(pctr)
    return value


def hero_hit_tower(attack_damage, power, damage_reduce, tower_armor, guard_share):
    """One hero normal-attack hit on a tower.

    ``_CalcBuildingRatio`` passes a pure AD normal attack whole. Then the victim's
    ``damage_reduce``, ``max(.., 1)``, tower armour through ``_CalcVictimResist`` (hero
    penetration 0 and percent 1.0), ``max(int(..), 1)``, ``int`` real damage, and the
    guard-town list entry ``real * guard_share`` subtracted from the real damage.
    """
    damage = exact(attack_damage) * exact(power) * exact(damage_reduce)
    damage = max(damage, Fraction(1))
    real = max(int(damage * (1 - resist_reduce(tower_armor, 1))), 1)
    if guard_share:
        return max(real - real * exact(guard_share), Fraction(0))
    return Fraction(real)


def hits_to_destroy(tower_hp, per_hit):
    """Hits needed when every hit deals ``per_hit`` and HP never regenerates."""
    hp = exact(tower_hp)
    hits = 0
    while hp > 0:
        hp = max(hp - exact(per_hit), Fraction(0))
        hits += 1
    return hits
