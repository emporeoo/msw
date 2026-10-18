"""Independent oracle for the Phase 7H-1 hero-kill reward and respawn arithmetic.

Deliberately does **not** import ``server.combat_gateway.hero_lifecycle``: it re-reads the
pinned derivation and re-implements the source formulas from the recovered function
shapes, so a mistake in the production helper cannot hide behind itself. The tests
compare this oracle against the wire and state the production engine actually produced.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PHASE = Path(__file__).resolve().parent
DATA = json.loads((PHASE / 'hero_death_data.json').read_text())
SERVER_DATA = json.loads((ROOT / 'server/combat_gateway/hero_death_data.json').read_text())

REBORN = {int(level): row['reborn_ms'] for level, row in DATA['respawn']['rows'].items()}
KILL_EXP = {int(level): row['kill_exp'] for level, row in DATA['respawn']['rows'].items()}
BOUNTY = DATA['bounty']['rows']
MAX_SHANGJIN = DATA['bounty']['max_shangjin']
SHARE = DATA['share']
WEIGHT = DATA['kill_weight']
DIFF = {int(key): value for key, value in DATA['level_diff'].items()}
WELLS = {int(key): (row['x'], row['z']) for key, row in DATA['wells'].items()}
FIRST_BLOOD = 60
FARM_DIVISOR = 4.6


def reborn_ms(level, total_tick):
    seconds = total_tick // 1000
    if seconds < 300:
        ratio = 0
    elif seconds < 900:
        ratio = (seconds - 300) // 30 * 0.01
    else:
        ratio = min(0.5, 0.2 + (seconds - 900) // 30 * 0.03)
    return min(70000, int(REBORN[level] * (1 + ratio)))


def bounty(victim_kills, victim_deaths, shangjin, enemy_shangjin, left_shangjin):
    if victim_kills > 0:
        row = BOUNTY[min(victim_kills, len(BOUNTY) - 1)]
        gold = row['kill_count_bonus']
        assist = row['kill_assist_bonus']
    else:
        row = BOUNTY[min(victim_deaths, len(BOUNTY) - 1)]
        gold = row['death_count_bonus']
        assist = row['death_assist_bonus']
    more = shangjin - enemy_shangjin / FARM_DIVISOR
    farm = 0
    for item in BOUNTY:
        if item['farm_count'] > more:
            break
        farm = item['farm_count_bonus']
    total = gold + farm + left_shangjin
    carried = total - MAX_SHANGJIN if total > MAX_SHANGJIN else 0
    return min(total, MAX_SHANGJIN), assist, carried


def share(hero_num):
    exp_row = gold_row = None
    for row in SHARE:
        if 'hero_num' in row and row['hero_num'] != hero_num:
            continue
        if row['reward_type'] == 'exp':
            exp_row = row
        elif row['reward_type'] == 'gold':
            gold_row = row
    return (gold_row['kill_ratio'] if gold_row else 1.0,
            exp_row['kill_ratio'] if exp_row else 1.0,
            exp_row['assist_ratio'] if exp_row else 1.0)


def solo_hero_kill(victim_level, attacker_level, *, first_blood=True,
                   victim_total_exp=0, attacker_total_exp=0, hero_num=0):
    """Expected ``(gold, exp, bounty_gold, carried, exp_ratio)`` for one solo hero kill."""
    bounty_gold, _assist, carried = bounty(0, 0, 0, 0, 0)
    gold_ratio, exp_kill_ratio, _assist_ratio = share(hero_num)
    weight = WEIGHT.get(str(hero_num + 1), 1.0)
    ratio = DIFF.get(attacker_level - victim_level, 1.0)
    gold = int(bounty_gold * gold_ratio) + (FIRST_BLOOD if first_blood else 0)
    exp = int(KILL_EXP[victim_level] * ratio * exp_kill_ratio
              + max(victim_total_exp - attacker_total_exp, 0) * weight)
    return gold, exp, bounty_gold, carried, ratio


def well(faction):
    return WELLS[faction]


def packet_opcodes(runtime, unpack):
    return [unpack(frame)[-1] for _, _, _, frame in runtime.journal]
