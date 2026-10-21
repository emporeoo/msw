"""Source soldier death rewards, including nearby heroes and the faction EXP pool."""
import json
import math
from pathlib import Path

from .building_entities import unit_ref
from .hero_select import notify_frame

DATA = json.loads(Path(__file__).with_name('wave_data.json').read_text(encoding='utf-8'))


def validate(combat, attacker, victim, context=None):
    from .combat_damage import ActionContext, UnsupportedCombat
    if (getattr(combat, 'waves', None) is None
            or combat.wave_units.get(victim.guid) is not victim
            or combat.units.get(victim.guid) is not victim):
        raise UnsupportedCombat('unregistered wave reward victim')
    data = combat.waves.data
    row = data['units'].get(str(victim.unit_id))
    continuous = combat.waves.scheduler is not None
    level_ok = type(victim.level) is int and 0 <= victim.level <= 50
    expected_health = (row['levels'][victim.level]['attrs']['max_health']
                       if continuous and row is not None and level_ok else row['attrs']['max_health'] if row else None)
    if continuous and getattr(victim, 'super_enhanced', False):
        expected_health *= 1.3
    if (row is None or victim.unit_type != 4 or victim.sub_type != row['sub_type']
            or (not level_ok if continuous else victim.level != 0) or victim.actor_guid != 0 or victim.layer != 0
            or victim.faction not in (1, 2) or victim.max_health != expected_health
            or victim.fake_dead or victim.reward_proxy or victim.before_kill_proxy
            or victim.fatal_proxy or victim.in_different_space):
        raise UnsupportedCombat('unsupported wave reward victim state')
    if (attacker is victim or attacker.faction not in (1, 2)
            or attacker.faction == victim.faction or attacker.in_different_space):
        raise UnsupportedCombat('invalid wave reward attacker')
    if attacker.unit_type == 1:
        if (combat.heroes.get(attacker.guid) is not attacker
                or combat.hero_identities.get(attacker.guid) != (
                    attacker.unit_id, attacker.actor_guid, attacker.faction)
                or not attacker.attributes.matches(attacker)):
            raise UnsupportedCombat('wave reward hero identity changed')
    elif attacker.unit_type == 4:
        source = data['units'].get(str(attacker.unit_id))
        launched = combat.soldier_combat.authorizes_context(context, attacker, victim)
        if (not launched and (combat.wave_units.get(attacker.guid) is not attacker
                             or combat.units.get(attacker.guid) is not attacker) or source is None
                or attacker.sub_type != source['sub_type']
                or (type(attacker.level) is not int or not 0 <= attacker.level <= 50 if continuous else attacker.level != 0)
                or attacker.actor_guid != 0 or attacker.layer != 0):
            raise UnsupportedCombat('wave reward soldier identity changed')
    elif attacker.unit_type == 6:
        towers = combat.towers
        record = towers.buildings.units.get(attacker.guid) if towers is not None else None
        if (getattr(combat, '_tower_casters', {}).get(attacker.guid) is not attacker
                or record is None or (attacker.unit_id, attacker.faction) != (
                    record['unit_id'], record['faction'])):
            raise UnsupportedCombat('wave reward tower identity changed')
    else:
        raise UnsupportedCombat('unsupported wave reward attacker type')
    if context is not None and (not isinstance(context, ActionContext)
                                or context.caster is not attacker
                                or type(context.spell_id) is not int or context.spell_id <= 0):
        raise UnsupportedCombat('invalid wave reward damage context')
    if (not combat.settlement_salary or set(combat.exp_soldier_pool) != {1, 2}
            or any(type(value) not in (int, float) or not math.isfinite(value) or value < 0
                   for value in combat.exp_soldier_pool.values())):
        raise UnsupportedCombat('unsupported wave reward economy state')
    for hero in combat.heroes.values():
        if (hero.reward_proxy or hero.support_equipment or hero.chengjie_penalty
                or hero.exclusive_owner is not None or hero.unit_type != 1
                or combat.hero_identities.get(hero.guid) != (hero.unit_id, hero.actor_guid, hero.faction)
                or not hero.attributes.matches(hero)):
            raise UnsupportedCombat('unsupported wave reward hero state')
        if any(not math.isfinite(value) for value in (hero.x, hero.z, hero.gold, hero.total_gold,
                                                      hero.exp, hero.total_exp)):
            raise UnsupportedCombat('invalid wave reward recipient values')
    if not all(math.isfinite(value) for value in (victim.x, victim.z, victim.health,
                                                combat.economy.hero_average_level)):
        raise UnsupportedCombat('invalid wave reward geometry or level average')
    return True


def _add_gold(combat, hero, amount, gold_infos):
    hero.gold += amount
    hero.total_gold += amount
    hero.cur_shangjin_gold += amount
    for enemy in combat.heroes.values():
        if enemy.faction != hero.faction:
            enemy.cur_enemy_shangjin_gold += amount
    gold_infos[str(hero.guid).encode()] = ((hero.gold, hero.total_gold), amount)


def settle(combat, attacker, victim, context):
    from .combat_damage import UnsupportedCombat
    with combat.lock:
        if combat.closed or combat.game_over or victim.is_dead or victim.health > 0:
            return False
        validate(combat, attacker, victim, context)
        if victim.immediate_source != attacker.guid or victim.last_damage_spell != context.spell_id:
            raise UnsupportedCombat('wave death damage provenance changed')
        nearby = [hero for hero in combat.heroes.values()
                  if not hero.is_dead and hero.faction == attacker.faction
                  and math.hypot(hero.x - victim.x, hero.z - victim.z) <= 103]
        killer_hero = attacker.unit_type == 1
        if killer_hero and attacker in nearby:
            nearby.remove(attacker)
        count = len(nearby) + int(killer_hero)
        reward = (combat.waves.data['units'][str(victim.unit_id)]['levels'][victim.level]['reward']
                  if combat.waves.scheduler is not None else DATA['rewards'][str(victim.unit_id)])
        gold_infos, exp_infos, grants = {}, {}, []
        pool_added = 0
        if count == 0:
            pool_added = reward['exp']
            combat.exp_soldier_pool[attacker.faction] += pool_added
        else:
            shares = {row['reward_type']: row for row in DATA['shares'].values()
                      if row['hero_num'] == min(count, 5)}
            for hero in nearby + ([attacker] if killer_hero else []):
                share = 'kill_ratio' if hero is attacker else 'share_ratio'
                gold = int(reward['gold'] * shares['gold'][share])
                _add_gold(combat, hero, gold, gold_infos)
                ratio = combat.economy.level_diff_exp_ratio(victim, hero)
                base_exp = reward['exp'] * shares['exp'][share] * ratio
                bonus = combat.economy.exp_pool_bonus(hero, base_exp)
                # Last-hit bonuses are separate AddUnitExp calls in the source.
                if hero is attacker:
                    if bonus:
                        combat.economy.add_unit_exp(hero, int(bonus))
                    combat.economy.add_unit_exp(hero, int(base_exp))
                    granted = int(bonus) + int(base_exp)
                else:
                    granted = int(base_exp + bonus)
                    combat.economy.add_unit_exp(hero, granted)
                exp_infos[str(hero.guid).encode()] = hero.exp
                grants.append(dict(guid=hero.guid, gold=gold, exp=granted,
                                   exp_ratio=ratio, exp_pool_bonus=bonus,
                                   share=hero is not attacker))
        if killer_hero:
            attacker.kill_soldier_cnt += 1
            attacker.kill_any_unit_cnt += 1
        victim.health = 0
        victim.is_dead = True
        victim.death_tick = combat.tick
        victim.status = 1
        victim.credited_killer = attacker.guid
        removed = combat.mapper_units.pop(victim.guid, None) is not None
        if combat.waves.scheduler is not None:
            combat.waves.scheduler.remove(victim.guid)
        combat.economy.mod_queue.pop(victim.guid, None)
        combat.soldier_ai.remove(victim.guid)
        combat.soldier_combat.remove(victim.guid)
        combat.wave_sight.remove(victim.guid)
        combat.ai_movement.remove(victim.guid)
        combat.deaths.append(dict(attacker=attacker.guid, immediate_source=victim.immediate_source,
            exclusive_owner=victim.exclusive_owner, victim=victim.guid, assists=[],
            gold=sum(grant['gold'] for grant in grants), exp=sum(grant['exp'] for grant in grants),
            rewards=grants, exp_pool_added=pool_added, spell_id=context.spell_id, tick=combat.tick,
            killer_kind='hero' if killer_hero else 'tower' if attacker.unit_type == 6 else 'soldier',
            stopped_movement=True, mapper_removed=removed, transient_state_cleared=True))
        combat.events.append(('NotifyUnitDie', notify_frame(unit_ref(attacker.guid), unit_ref(victim.guid),
            False, gold_infos, exp_infos, True, False, False, False, 248)))
        combat.pending_delete.append(victim.guid)
        return True
