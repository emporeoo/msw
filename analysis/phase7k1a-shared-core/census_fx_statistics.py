"""Census of source FX/statistics producers and the loaded content that reaches them.

Read-only. Reproduces the evidence behind HIT_FX_K1A.md and
DAMAGE_CURE_STATISTICS_K1A.md: which source call sites emit hit FX, which statistics
functions are still unported, and which loaded buff rows still trip an ``add_buff``
refusal.

Both censuses use an explicit table rather than name matching, because the port
deliberately renames source functions (``statisticSpellHit`` -> ``statistic_hit``) and
folds some inline (``statisticShieldDamage`` inside ``kit_shields.absorb``).
"""
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from review_source_sol2 import source

DAMAGE_ACTION = 'gcore/action/damage_action.py'

#: source statistic name -> where the port implements it, or None when unported.
PORTED = {
    'statisticMakeDamage': 'kit_damage._statistics',
    'statisticTakeDamage': 'kit_damage._statistics',
    'statisticMakeCure': 'kit_damage._make_cure',
    'statisticTakeCure': 'kit_damage._take_cure',
    'statisticMakeBuff': 'kit_core._statistic_make_buff',
    'statisticShieldAdd': 'kit_core._statistic_shield_add',
    'statisticTakeBuff': 'kit_core._statistic_take_buff',
    'statisticImproveCount': 'inline in _statistic_make_buff/_make_cure',
    'statisticSpellHit': 'kit_core.statistic_hit',
    'statisticSpellHit2Hero': 'kit_core.statistic_hit',
    'statisticGetSpellDamage2Hero': 'kit_core.statistic_hero_detail',
    'statisticSpellDamage': 'kit_damage._statistics',
    'statisticSpellDamage2Hero': 'kit_damage._statistics',
    'statisticShieldDamage': 'inline in kit_shields.absorb',
    'statisticHeroEnterCombatStatus': 'inline enter_combat_status flags',
    'statisticHeroLeaveCombatStatus': 'inline enter_combat_status flags',
    'statisticCastSpell': 'kit_core.statistic_cast',
    'statisticSpellDamagePerHit': 'derivable from spell_detail; no consumer',
    'statisticKillUnit': 'inline kill_soldier_cnt/kill_any_unit_cnt',
    'statisticOnReborn': 'inline hero lifecycle reborn state',
    'statisticBeKilled': 'inline death_count/cur_death_count',
}

#: Source statistics the port still lacks, grouped by the contract they wait on.
UNPORTED = {
    'achievement tier (needs HeroAchievementParametersProto + Action_Achievement*)': [
        'statisticECureAdd', 'statisticECureUpdate', 'statisticECureCount',
        'statisticShieldCount', 'statisticShieldUpdate', 'statisticNoHeroCommonAchTag',
        'statisticSetHeroCommonAchTag', 'statisticAddAchievement', 'statisticGetAchievement',
        'statisticAssist', 'statisticAssistAnyUnit', 'statisticAssistBoss',
        'statisticKillAnyUnit', 'statisticKillBoss', 'statisticControlCount',
        'statisticComboKill', 'statisticClearComboKill', 'statisticBurstCount',
        'statisticDamageRecord', 'statisticLikeEventCount', 'statisticCanLikeEventCount',
        'statisticChengRangEventCount', 'statisticCanChengRangEventCount',
        'statisticCombatAttr', 'statisticSpellUpgrade', 'statisticAddCombatPhrase',
        'statisticCombatChatPingBiInfo', 'statisticGetMonsterSpecialSpell',
    ],
    'match summary / anti-idle reporting': [
        'statistic30Tick', 'statisticCmdTick', 'statisticCheckGuajiTakeOver',
        'statisticGetGuajiTimes', 'statisticGuajiDetailOnGameOver',
        'statisticTryShowCautionUI', 'statisticStartStopTakeOverAITimer',
        'statisticGetKdaRate', 'statisticKDA', 'statisticGetHeroDamage',
        'statisticGetRecentDamageInfo', 'statisticRecentTakeDamage',
        'statisticHasDamageTo', 'statisticLastCount', 'statisticExp', 'statisticGold',
        'statisticInputAction',
    ],
    'control-time bookkeeping beyond the speed_down row': [
        'statisticMakeEffect', 'statisticTakeEffect',
        'statisticMakeHeroControlStartTime', 'statisticMakeHeroControlEndTime',
        'statisticTakeHeroControlStartTime', 'statisticTakeHeroControlEndTime',
        'statisticSetAssistStartTickTime',
    ],
}


def fx_sites():
    """Every ``CombineCreateHitFx`` call site and its enclosing source function."""
    body = source.text(DAMAGE_ACTION)
    tree = ast.parse(source.parsable(body))
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef):
            continue
        for child in ast.walk(node):
            if isinstance(child, ast.Call) and 'CombineCreateHitFx' in ast.unparse(child.func):
                found.append((node.name, child.lineno))
    return sorted(found, key=lambda row: row[1])


def statistic_names():
    body = source.text('gcore/components/statistic_comp.py')
    tree = ast.parse(source.parsable(body))
    return sorted(n.name for n in ast.walk(tree)
                  if isinstance(n, ast.FunctionDef) and n.name.startswith('statistic'))


def attr_amount_hook_rows():
    """Loaded buffs that could reach ``modify_buff_amount``'s attribute-callback refusal.

    ``kit_core.modify_buff_amount`` refuses a buff that has both an
    ``on_amount_change_callback`` and ``attr_changes``. Source ``ModifyBuffAmount``
    (``buff_system.py:278-286``) runs the callback and then ``ModifyBuffAttr``, so the
    refusal exists only because the port prepares attribute models before the callback.
    A row can only reach it with ``attr`` present and ``max_amount > 1``, because
    ``add_buff`` routes a single-amount buff down the refresh/replace path instead.
    """
    from server.combat_gateway import kit_core
    return [(buff_id, len(proto['attr']), proto.get('max_amount'),
             bool(proto.get('callback')))
            for buff_id, proto in sorted(kit_core.BUFFS.items())
            if proto.get('attr') and proto.get('max_amount', 1) > 1]


def refused_loaded_buffs():
    """Loaded buff rows whose proto still trips an ``add_buff`` refusal, with the reason."""
    from server.combat_gateway import kit_core
    flags = ('add_attr', 'immune_effect', 'is_damping', 'auto_increase', 'regionslow_effect')
    rows = []
    for buff_id, proto in sorted(kit_core.BUFFS.items()):
        present = [name for name in flags if proto.get(name)]
        shield = proto.get('shield') or {}
        if shield.get('check_func'):
            present.append('shield.check_func')
        if present:
            rows.append((buff_id, present))
    return rows


if __name__ == '__main__':
    names = statistic_names()
    declared = set(PORTED) | {n for group in UNPORTED.values() for n in group}
    print('hit-FX sites:', fx_sites())
    print('source statistic functions:', len(names))
    print('ported:', len(PORTED), 'declared unported:', len(declared - set(PORTED)))
    missing = sorted(set(names) - declared)
    print('undeclared (needs a disposition):', missing)
    assert not missing, 'every source statistic needs an explicit disposition'
    for group, entries in UNPORTED.items():
        print('  unported -', group, ':', len(entries))
    print('loaded buff rows still refused:', refused_loaded_buffs())
    print('loaded buffs that can reach the attribute-amount refusal:',
          attr_amount_hook_rows())
