"""Read pinned source as AST data, never import recovered modules."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import re

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
spec = importlib.util.spec_from_file_location('bounded_reader',
    OUT.parent / 'phase7c7-pre228-startup/extract_pregame_data.py')
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)

SOURCES = ('both/consts.py', 'both/opcode.py', 'gcore/systems/surrender_system.py',
    'gcore/maps/entities/game_over_info.py', 'gcore/notifys/visual_notify.py',
    'gcore/notifys/game_notify.py', 'gcore/notifys/surrender_notify.py',
    'gcore/systems/combat_system.py', 'gcore/systems/map_system.py', 'gcore/combat_update.py',
    'gcore/combat_env.py', 'gvisual/visual_env.py', 'gvisual/visual_main.py',
    'game_data/MatchIdProto.py', 'game_data/MapInfoProto.py', 'game_data/MapRuleProto.py',
    'game_ui/dialog/battle/setting_02.py', 'mb/components/player_combat_logic.py',
    'game_ui/components/game_over_ui.py', 'game_ui/dialog/game_over/game_over_ui_new.py',
    'game_ui/dialog/game_over/game_over_award_new.py',
    'game_ui/dialog/game_over/battle_detail_new.py',
    'game_ui/dialog/friendchat/history_game_ui_new.py', 'both/game_over_info_util.py',
    'gcore/systems/statistic_system.py', 'mb/components/player_reconnect_combat_logic.py',
    'mb/components/player_hall_logic.py')


def source(suffix):
    stem, _ = reader.source_row(suffix)
    return ROOT / 'recovered-client/original/py' / (stem + '.py')


def tree(suffix):
    return ast.parse(re.sub(r'(?<=\d)L\b', '', source(suffix).read_text(encoding='utf8')))


def derive():
    pins = json.loads((OUT / 'source_hashes.json').read_text())
    for name, row in pins.items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == row['sha256'], name
    enums = {}
    for cls in tree('both/consts.py').body:
        if isinstance(cls, ast.ClassDef):
            values = {}
            for n in cls.body:
                if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name):
                    try:
                        values[n.targets[0].id] = ast.literal_eval(n.value)
                    except (ValueError, TypeError):
                        pass
            enums[cls.name] = values

    def literal(node):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Attribute):
            return enums[node.value.attr][node.attr]
        return ast.literal_eval(node)

    schemas = {}
    for cls in tree('gcore/maps/entities/game_over_info.py').body:
        if not isinstance(cls, ast.ClassDef):
            continue
        fields, objects, components, dictionaries = {}, {}, {}, {}
        for n in ast.walk(cls):
            if not isinstance(n, ast.Call) or not isinstance(n.func, ast.Attribute):
                continue
            kind = n.func.attr
            if kind not in ('InitKey', 'InitObjKey', 'InitCompKey', 'InitObjDictKey'):
                continue
            key = literal(n.args[0])
            if kind == 'InitKey':
                fields[key] = literal(n.args[1])
            else:
                target = n.args[1].body.func.id
                {'InitObjKey': objects, 'InitCompKey': components, 'InitObjDictKey': dictionaries}[kind][key] = target
        if fields or objects or components or dictionaries:
            schemas[cls.name] = dict(fields=fields, objects=objects, components=components, dictionaries=dictionaries)
    consts = reader.Literals('both/consts.py')
    info = reader.table('MapInfoProto')['pvp_5v5_match_pre_com']
    rule = reader.table('MapRuleProto')[info['rule_id']]
    match = reader.table('MatchIdProto')[6]
    surrender = next(n for n in tree('gcore/systems/surrender_system.py').body if isinstance(n, ast.ClassDef))
    thresholds = ast.literal_eval(next(n.value for n in surrender.body if isinstance(n, ast.Assign)))
    check = next(n for n in surrender.body if isinstance(n, ast.FunctionDef) and n.name == '_CheckSurrender')
    assert sorted(ast.literal_eval(n.value) for n in ast.walk(check) if isinstance(n, ast.Yield)) == [1000, 1000, 5000]
    required = {'GameOverInfo'}
    pending = list(required)
    while pending:
        row = schemas[pending.pop()]
        for kind in list(row['objects'].values()) + list(row['components'].values()) + list(row['dictionaries'].values()):
            if kind not in required:
                required.add(kind)
                pending.append(kind)
    schemas = {name: row for name, row in schemas.items() if name in required}
    data = dict(enable_ms=info.get('surrender_enable_time', consts.value('SURRENDER_ENABLE_TIME')) * 1000 + info['combat_vx_time'],
        cooldown_ms=info.get('surrender_cd', consts.value('SURRENDER_CD')) * 1000,
        timeout_ms=consts.value('SURRENDER_TIME') * 1000, thresholds=thresholds,
        team_delay_ms=1000, game_over_delay_ms=5000, shutdown_delay_ms=3000,
        combat_vx_time=info['combat_vx_time'], map_name=match['map_name'], match_name=match['match_name'],
        rule_id=info['rule_id'], is_allow_give_up=rule['is_allow_give_up'],
        can_surrender_fast=match.get('can_surrender_fast', False),
        reason=enums['EGameOverReason']['SURRENDER'], status_over=enums['EGameStatus']['OVER'],
        player_status={k: enums['EPlayerStatus'][k] for k in ('IN_HALL', 'IN_BATTLE', 'IN_BILLING')}, schemas=schemas)
    return data


if __name__ == '__main__':
    if not (OUT / 'source_hashes.json').exists():
        pins = {str(source(name).relative_to(ROOT)).replace('\\', '/'):
                dict(sha256=hashlib.sha256(source(name).read_bytes()).hexdigest(), virtual_filename=name)
                for name in SOURCES}
        (OUT / 'source_hashes.json').write_text(json.dumps(pins, indent=2) + '\n')
    data = derive()
    (OUT / 'derived_data.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps({k: v for k, v in data.items() if k != 'schemas'}))
