"""Source-shaped hero death, hero-kill reward and respawn arithmetic (Phase 7H-1).

Every table comes from ``hero_death_data.json``, which
``analysis/phase7h1-hero-death-respawn/extract_hero_death_data.py`` derives from the
recovered client tables with the project's constrained AST literal reader. No recovered
module is imported and no table value is retyped here.

Only the literals that live *inside* the cited source functions are mirrored below, each
next to the function it reproduces, exactly as the accepted 7G-2B economy module mirrors
its inline ratios.

Ownership: pure functions over the match-owned hero state. They never send, never mutate
a hero except through the two explicitly named source mutators
(:func:`cost_shangjin` writes the victim's carried bounty).
"""
import json
from pathlib import Path


class UnsupportedHeroLifecycle(ValueError):
    pass


DATA = json.loads(Path(__file__).with_name('hero_death_data.json').read_text())
REBORN_ROWS = {int(level): row for level, row in DATA['respawn']['rows'].items()}
BOUNTY = DATA['bounty']['rows']
MAX_SHANGJIN = DATA['bounty']['max_shangjin']
SHARE = DATA['share']
KILL_WEIGHT = DATA['kill_weight']
LEVEL_DIFF = {int(diff): ratio for diff, ratio in DATA['level_diff'].items()}
WELLS = {int(faction): row for faction, row in DATA['wells'].items()}
CONSTANTS = DATA['constants']

# ``CalcUnitRebornTime`` literals.
REBORN_CAP_MS = 70000
REBORN_RATIO_START_MS = 300000
REBORN_RATIO_LATE_MS = 900000
# ``GetHeroKillGold``: ``more_exp_gold = cur_shangjin_gold - cur_enemy_shangjin_gold / 4.6``.
FARM_SHANGJIN_DIVISOR = 4.6
# ``_CalcGoldAndExp_Hero``: ``first_blood_reward = 60``.
FIRST_BLOOD_GOLD = 60
# ``_CalcGoldAndExp_Hero``: ``GetDistanceUnitToUnit(victim, hero) > 103``.
ASSIST_DISTANCE = 103


def _reborn_row(level):
    row = REBORN_ROWS.get(level)
    if row is None:
        raise UnsupportedHeroLifecycle('no respawn row for hero level %r' % (level,))
    return row


def reborn_time_ms(level, total_tick):
    """``unit_system.CalcUnitRebornTime`` on a map without ``ex_reborn_time_ratio``.

    The source computes ``tick_time_sec`` with Python 2 integer division and then divides
    by 30 the same way, so the ratio steps once per 30 whole seconds.
    """
    row = _reborn_row(level)
    tick_sec = total_tick // 1000
    if tick_sec < REBORN_RATIO_START_MS // 1000:
        ratio = 0
    elif tick_sec < REBORN_RATIO_LATE_MS // 1000:
        ratio = (tick_sec - REBORN_RATIO_START_MS // 1000) // 30 * 0.01
    else:
        ratio = min(0.5, 0.2 + (tick_sec - REBORN_RATIO_LATE_MS // 1000) // 30 * 0.03)
    # ex_ration is 1: the extractor refuses a map that overrides it.
    # hero_reborn_time_ratio is the unit_system default 1.
    return min(REBORN_CAP_MS, int(row['reborn_ms'] * (1 + ratio)))


def kill_exp(level):
    """``combat_env.GetKillExp`` on the ``base_kill_exp`` key."""
    return _reborn_row(level)['kill_exp']


def bounty_row(victim):
    """``GetHeroKillGold`` row selection from the victim's own counters."""
    if victim.cur_kill_count > 0:
        return 'kill', min(victim.cur_kill_count, len(BOUNTY) - 1)
    return 'death', min(victim.cur_death_count, len(BOUNTY) - 1)


def hero_kill_gold(victim):
    """``GetHeroKillGold(proto_name, is_real=True)`` without the ``CostShangjinGold`` clamp."""
    kind, index = bounty_row(victim)
    row = BOUNTY[index]
    kill_gold = row['kill_count_bonus'] if kind == 'kill' else row['death_count_bonus']
    assist_gold = row['kill_assist_bonus'] if kind == 'kill' else row['death_assist_bonus']
    more_exp_gold = victim.cur_shangjin_gold - victim.cur_enemy_shangjin_gold / FARM_SHANGJIN_DIVISOR
    farm_bonus = 0
    for item in BOUNTY:
        if item['farm_count'] > more_exp_gold:
            break
        farm_bonus = item['farm_count_bonus']
    return dict(gold=kill_gold + farm_bonus + victim.left_shangjin, assist_gold=assist_gold,
                kill_gold=kill_gold, farm_bonus=farm_bonus, row_index=index, row_kind=kind)


def cost_shangjin(victim):
    """``statistic_comp.CostShangjinGold`` including its carried-bounty clamp."""
    value = hero_kill_gold(victim)
    gold = value['gold']
    if gold > MAX_SHANGJIN:
        victim.left_shangjin = gold - MAX_SHANGJIN
        gold = MAX_SHANGJIN
    else:
        victim.left_shangjin = 0
    value['gold'] = gold
    return value


def share_ratios(hero_num):
    """``_GetExpGoldShareInfo`` for a hero victim: ``(gold_kill, exp_kill, exp_assist)``."""
    exp_proto, gold_proto = {}, {}
    for row in SHARE:
        if 'hero_num' in row and row['hero_num'] != hero_num:
            continue
        if row['reward_type'] == 'exp':
            exp_proto = row
        elif row['reward_type'] == 'gold':
            gold_proto = row
    return (gold_proto.get('kill_ratio', 1.0), exp_proto.get('kill_ratio', 1.0),
            exp_proto.get('assist_ratio', 1.0))


def kill_weight(hero_num):
    """``ExpKillWeightProto[hero_num + 1]['weight']`` with the source default."""
    return KILL_WEIGHT.get(str(hero_num + 1), 1.0)


def level_diff_exp_ratio(attacker_level, victim_level):
    """``unit_system.GetLevelDiffExpRatio`` for a hero victim."""
    return LEVEL_DIFF.get(attacker_level - victim_level, 1.0)


def well_position(faction):
    """``building_system.GetFactionWell(faction).position`` from the map's well placement."""
    row = WELLS.get(faction)
    if row is None:
        raise UnsupportedHeroLifecycle('no faction well for faction %r' % (faction,))
    return row['x'], row['z']


def opcode(name):
    return CONSTANTS['opcodes'][name]
