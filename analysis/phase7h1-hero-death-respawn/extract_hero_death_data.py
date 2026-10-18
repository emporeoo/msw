"""Derive the Phase 7H-1 hero death / hero-kill / respawn tables from recovered data.

Never imports or executes recovered game modules. Every table is read through the
project's constrained AST literal reader (``analysis/phase7c7-pre228-startup/
extract_pregame_data.py``) and every enum through a ``Name = <literal>`` class-body
reader. Inline formula literals stay in production code next to the source function
they mirror, exactly as the accepted 7G-2B economy module does.

Outputs (project-owned, safe to commit):

* ``hero_death_data.json``       -- tables the server loads.
* ``source_hashes.json``         -- SHA-256 of every recovered source cited here.

Fail closed: an unexpected table shape, a missing level row or a changed enum value
aborts instead of substituting a default.
"""
import ast
import hashlib
import importlib.util
import json
import re
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
spec = importlib.util.spec_from_file_location(
    'pregame_reader', OUT.parent / 'phase7c7-pre228-startup/extract_pregame_data.py')
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)

MAP_NAME = 'pvp_5v5_match_pre_com'
UNIT_MAX_LEVEL = 18
WELL_SUB_TYPE = 64
HERO_UNIT_TYPE = 1

# Cited recovered sources (virtual filename -> why it is cited).
CITED = {
    'gcore/systems/unit_system.py': 'KillUnit, _DeathRemove, _DeathRegisterReborn, '
        'CalcUnitRebornTime, RebornUnit, _CalcGoldAndExp_Hero, GetLevelDiffExpRatio, '
        '_GetExpGoldShareInfo, __HeroAddGold, _DeathRecord, _DeathLogic, UpdateFrame_UnitReborn',
    'gcore/components/unit_comp.py': 'unitInitForBorn, unitInitForMapper, unitReleaseForMapper, '
        'unitReleaseForDeath, unitDie',
    'gcore/systems/statistic_system.py': 'ExtractAssistsInfo, KillHero, RecordKillHeroCount',
    'gcore/components/statistic_comp.py': 'GetHeroKillGold, CostShangjinGold, statisticBeKilled, '
        'statisticKillUnit, statisticOnReborn, statisticTakeDamage, MAX_SHANGJIN',
    'gcore/entities/combat_unit_mgr.py': 'RegisterUnitReborn, RemoveUnitReborn, UpdateTimer, '
        'GetUnitRebornCd',
    'gcore/entities/combat_unit.py': 'can_reborn default',
    'gcore/notifys/unit_notify.py': '248 NotifyUnitDie, 247 NotifyUnitReborn, '
        '251 NotifyRegisterUnitReborn, 249 NotifyDelUnit',
    'gcore/notifys/ui_notify.py': '461 NotifyUIKillHeroEvent packing',
    'gvisual/visuals/unit_visual.py': 'DisplayExpAndGold gold_infos shape',
    'gcore/combat_env.py': 'InitFromMapName exp keys, GetRebornTime, GetKillExp',
    'gcore/combat_update.py': 'CoreGameUpdateFrame 500_1 reborn phase',
    'gcore/systems/building_system.py': 'GetFactionWell',
    'gcore/action/unit_action.py': 'Action_CalcUnitRebornTime',
    'both/opcode.py': '247/251/461 opcodes',
    'both/consts.py': 'MAKE_DAMAGE_EFFECT_DURATION, kill intervals, EUnitStatus, EKillEvent, '
        'EExpGoldFrom, EUnitType, EUnitSubtype',
    'game_data/ExpConfigProto.py': 'reborn_time_pvp and base_kill_exp per level',
    'game_data/HeroKillGoldModifyProto.py': 'hero bounty rows',
    'game_data/ExpGoldShareProto.py': 'hero kill/assist share ratios',
    'game_data/ExpKillWeightProto.py': 'assist EXP weight by hero count',
    'game_data/HeroLevelDiffExpProto.py': 'hero level-difference EXP ratio',
    'game_data/MapUnitProto.py': 'well sub_type for the respawn position',
    'game_data/MapRuleProto.py': 'ex_reborn_time_ratio presence',
    'game_data/MapInfoProto.py': 'exp_key_list presence on the active map',
}


def manifest():
    return json.loads((ROOT / 'recovered-client/original_manifest.json').read_text())['inputs']


def stem_of(virtual):
    rows = [(key.removesuffix('.bin'), row) for key, row in manifest().items()
            if row['virtual_filename'].replace('\\', '/').endswith('/script/' + virtual)]
    if len(rows) != 1:
        raise ValueError(('expected exactly one recovered source', virtual, len(rows)))
    return rows[0][0]


def source_hashes():
    rows = {}
    for virtual in sorted(CITED):
        path = ROOT / 'recovered-client/original/py' / (stem_of(virtual) + '.py')
        rows[str(path.relative_to(ROOT)).replace('\\', '/')] = dict(
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            virtual_filename=virtual, cited_for=CITED[virtual])
    return rows


def class_literals(virtual, class_name):
    source = (ROOT / 'recovered-client/original/py' / (stem_of(virtual) + '.py')).read_text(encoding='utf8')
    tree = ast.parse(re.sub(r'(?<=\d)L\b', '', source))
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            return {item.targets[0].id: ast.literal_eval(item.value)
                    for item in node.body
                    if isinstance(item, ast.Assign) and isinstance(item.targets[0], ast.Name)
                    and isinstance(item.value, ast.Constant)}
    raise ValueError(('missing recovered class', virtual, class_name))


def module_literal(virtual, name):
    source = (ROOT / 'recovered-client/original/py' / (stem_of(virtual) + '.py')).read_text(encoding='utf8')
    tree = ast.parse(re.sub(r'(?<=\d)L\b', '', source))
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name) and node.targets[0].id == name):
            return ast.literal_eval(node.value)
    raise ValueError(('missing module literal', virtual, name))


def map_rule():
    info = reader.table('MapInfoProto')[MAP_NAME]
    rules = reader.table('MapRuleProto')
    return info, rules[info['rule_id']]


def respawn_tables():
    """ExpConfigProto rows for the two keys ``InitFromMapName`` selects on this map."""
    info, _ = map_rule()
    keys = info.get('exp_key_list')
    if keys:
        raise ValueError('this map selects alternate exp keys; the bounded scope requires defaults')
    config = reader.table('ExpConfigProto')
    rows = {}
    for level in range(1, UNIT_MAX_LEVEL + 1):
        row = config[level]
        if row['lv'] != level:
            raise ValueError(('level row mismatch', level))
        rows[str(level)] = dict(reborn_ms=row['reborn_time_pvp'] * 1000,
                                kill_exp=row['base_kill_exp'])
    return dict(level_key='exp_per_lv', reborn_key='reborn_time_pvp',
                kill_exp_key='base_kill_exp', rows=rows)


def bounty_table():
    gold = reader.table('HeroKillGoldModifyProto')
    rows = []
    for key in sorted(gold):
        row = gold[key]
        rows.append(dict(index=key, kill_count_bonus=row['kill_count_bonus'],
                         death_count_bonus=row['death_count_bonus'],
                         kill_assist_bonus=row['kill_assist_bonus'],
                         death_assist_bonus=row['death_assist_bonus'],
                         farm_count=row['farm_count'], farm_count_bonus=row['farm_count_bonus']))
    if [row['index'] for row in rows] != list(range(len(rows))):
        raise ValueError('hero bounty rows are not a dense 0-based index')
    return dict(rows=rows, max_shangjin=module_literal('gcore/components/statistic_comp.py',
                                                       'MAX_SHANGJIN'))


def share_table():
    share = reader.table('ExpGoldShareProto')
    rows = [row for row in share.values() if row.get('unit_type') == HERO_UNIT_TYPE]
    rows.sort(key=lambda row: (row['hero_num'], row['reward_type']))
    if len(rows) != 10:
        raise ValueError('unexpected hero share row count')
    return rows


def kill_weight():
    weight = reader.table('ExpKillWeightProto')
    return {str(key): weight[key]['weight'] for key in sorted(weight)}


def level_diff():
    table = reader.table('HeroLevelDiffExpProto')
    return {str(key): table[key]['diff_exp_ratio'] for key in sorted(table)}


def wells():
    _, rule = map_rule()
    if 'ex_reborn_time_ratio' in rule:
        raise ValueError('this map overrides the respawn time ratio; the bounded scope requires none')
    units = reader.table('MapUnitProto')
    buildings = json.loads((ROOT / 'server/combat_gateway/startup_data.json').read_text())['buildings']
    rows = {}
    for building in buildings:
        if units[building['unit_id']]['sub_type'] != WELL_SUB_TYPE:
            continue
        faction = building['faction']
        if faction in rows:
            raise ValueError(('duplicate faction well', faction))
        rows[str(faction)] = dict(x=round(float(building['pos'][0]), 2),
                                  z=round(float(building['pos'][2]), 2),
                                  unit_id=building['unit_id'])
    if sorted(rows) != ['1', '2']:
        raise ValueError('expected exactly one well per combat faction')
    return rows


def constants():
    consts = reader.Literals('both/consts.py')
    status = class_literals('both/consts.py', 'EUnitStatus')
    kill_event = class_literals('both/consts.py', 'EKillEvent')
    exp_gold = class_literals('both/consts.py', 'EExpGoldFrom')
    unit_type = class_literals('both/consts.py', 'EUnitType')
    opcodes = class_literals('both/opcode.py', 'EOPCODE')
    return dict(
        make_damage_effect_duration=consts.value('MAKE_DAMAGE_EFFECT_DURATION'),
        double_kill_interval=consts.value('DOUBLE_KILL_INTERVAL'),
        quintuple_kill_interval=consts.value('QUINTUPLE_KILL_INTERVAL'),
        unit_status_die=status['DIE'], unit_status_normal=status['NORMAL'],
        unit_type_hero=unit_type['HERO'], unit_type_soldier=unit_type['SOLDIER'],
        kill_event={name: kill_event[name] for name in (
            'NORMAL_KILL', 'FIRST_BLOOD', 'FIRST_KILL', 'SEVENTH_KILL',
            'SEVENTH_KILL_PER_THREE_KILL', 'END', 'FACTION_WIPE_OUT', 'DOUBLE_KILL',
            'SINGLE_KILL', 'FACTION_FIRST_BLOOD')},
        kill_event_combat_list=[kill_event[name] for name in (
            'DOUBLE_KILL', 'TRIPLE_KILL', 'ULTRA_KILL', 'RAMPAGE')],
        exp_gold_from_hero=exp_gold['HERO'], exp_gold_from_hero_assist=exp_gold['HERO_ASSIST'],
        opcodes={name: opcodes[name] for name in (
            'NotifyUnitReborn', 'NotifyUnitDie', 'NotifyDelUnit',
            'NotifyRegisterUnitReborn', 'NotifyUIKillHeroEvent')})


def main():
    data = dict(status='project-owned derivation; recovered code never imported or executed',
                map=MAP_NAME,
                respawn=respawn_tables(), bounty=bounty_table(), share=share_table(),
                kill_weight=kill_weight(), level_diff=level_diff(), wells=wells(),
                constants=constants())
    (OUT / 'hero_death_data.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    (ROOT / 'server/combat_gateway/hero_death_data.json').write_text(
        (OUT / 'hero_death_data.json').read_text())
    (OUT / 'source_hashes.json').write_text(json.dumps(source_hashes(), indent=1, sort_keys=True) + '\n')
    print('reborn lv1', data['respawn']['rows']['1'], 'lv18', data['respawn']['rows']['18'])
    print('bounty rows', len(data['bounty']['rows']), 'max', data['bounty']['max_shangjin'])
    print('wells', data['wells'], 'opcodes', data['constants']['opcodes'])


if __name__ == '__main__':
    main()
