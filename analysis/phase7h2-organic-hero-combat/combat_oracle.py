"""Independent numeric oracle over pinned source-derived tables."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / 'analysis/phase7h1-hero-death-respawn/hero_death_data.json'
DATA = json.loads(DATA_PATH.read_text())


def damage(attack, armor):
    return max(1, int(Fraction(str(attack)) * 500 / (500 + max(0, Fraction(str(armor))))))


def rewards(victim, killer, recipients=(), first=True):
    rows = DATA['bounty']['rows']
    kind = 'kill' if victim.get('kills', 0) else 'death'
    counter = victim.get('kills' if kind == 'kill' else 'deaths', 0)
    row = rows[min(counter, len(rows) - 1)]
    farm = Fraction(str(victim.get('farm', 0))) - Fraction(str(victim.get('enemy_farm', 0))) / Fraction('4.6')
    farm_bonus = 0
    for item in rows:
        if item['farm_count'] > farm:
            break
        farm_bonus = item['farm_count_bonus']
    gross = row[kind + '_count_bonus'] + farm_bonus + victim.get('carried', 0)
    bounty = min(gross, DATA['bounty']['max_shangjin'])
    share = {item['reward_type']: item for item in DATA['share'] if item['hero_num'] == len(recipients)}
    exp_row = share.get('exp', {})
    kill_gold_ratio = Fraction(str(share.get('gold', {}).get('kill_ratio', 1)))
    weight = Fraction(str(DATA['kill_weight'].get(str(len(recipients) + 1), 1)))
    base_exp = DATA['respawn']['rows'][str(victim.get('level', 1))]['kill_exp']
    result = {}
    for hero in [*recipients, killer]:
        is_killer = hero is killer
        ratio = Fraction(str(DATA['level_diff'].get(str(hero.get('level', 1) - victim.get('level', 1)), 1)))
        exp_ratio = Fraction(str(exp_row.get('kill_ratio' if is_killer else 'assist_ratio', 1)))
        exp = int(base_exp * ratio * exp_ratio + max(victim.get('exp', 0) - hero.get('exp', 0), 0) * weight)
        gold = int(bounty * kill_gold_ratio) + (60 if first else 0) if is_killer \
            else row[kind + '_assist_bonus'] // len(recipients)
        result[str(hero['guid'])] = dict(gold=gold, exp=exp)
    return result, max(gross - DATA['bounty']['max_shangjin'], 0)
