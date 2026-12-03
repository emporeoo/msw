"""Derive the inborn passive / common_lv_up / Captain passive contract, without source execution.

Recovered client Python is read only as text: functions are pinned by the SHA-256 of their
source lines and module constants are taken from literal assignments and literal
``RangeDict.add`` calls. Map and spell rows come from the existing literal readers.
"""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

from extract_core_data import source_module, clean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TARGET = HERE / 'inborn_source_k1a.json'
PRODUCTION = ROOT / 'server/combat_gateway/kit_inborn_data.json'
MAP_NAME = 'pvp_5v5_match_pre_com'
HEROES = (1001,)
SPELL_NAME_LIST = ('atk', 'atk1', 'atk2', 'atk3', 'atk4', 'spl1', 'spl2', 'spl3', 'spl4', 'splp')
FIELDS = ('code', 'spell_type', 'need_lv', 'cannot_forbid', 'cannot_forbid2', 'is_visual_spell',
          'casting_immune_effect', 'parallel', 'switch_id', 'buff_id', 'cooldown_amount', 'cost_value')
FUNCTIONS = {
    'gcore/systems/spell_system.py': ('FastCastSpell', 'CastPassiveSpellInborn', 'CheckSpellCaster',
                                      'InitUnitSpellComp', 'StartCastSpell', 'SwitchSpell'),
    'gcore/components/spell_comp.py': ('spellIsForbid', 'spellCheckBuff', 'spellCheckAmount',
                                       'spellCheckCooldown', 'spellCheckMana', 'spellCanLevelUp',
                                       'spellLearnFromProtoCore', 'spellLearnBySpellId', '_spellLearnSwitchSpell',
                                       'spellLearnCommonSpell', 'spellLearnSummonerSpell', 'spellLearnTalentSpell',
                                       'spellLearnInteractSpell', 'spellLearnMapSpell', 'spellLearnActivitySpell',
                                       'spellHasLearnSpellId', 'spellHasLearnSpellSlot', 'spellHasSwitched',
                                       'spellGetSwitchIndex'),
    'gcore/components/statistic_comp.py': ('statisticCastSpell',),
    'gcore/components/unit_comp.py': ('unitSetWeaponVisible', 'unitGetWeaponVisible'),
    'gcore/systems/unit_system.py': ('SetUnitWeaponVisible',),
    'gcore/systems/exp_system.py': ('UnitLvlUp',),
    'gcore/action/buff_action.py': ('Action_AddBuffByIndex', 'Action_DelBuffByIndex'),
    'gcore/action/spell_action.py': ('Action_SwitchSpell', 'Action_SetUISpellPowered'),
    'gcore/action/unit_action.py': ('Action_SetWeaponVisible',),
    'gcore/spells/common_lv_up.py': ('SpellStart', 'OnLevelUp', 'OnDelCallback', 'OnTakeDamage'),
    'gcore/spells/meiguoduizhang_passive.py': ('SpellStart', 'SpellClear', '_OnSheildGo', '_OnSwitchSpell',
                                               '_OnShieldBack', '_SwitchSpel2', '_OnSwitchSpl2Back'),
    'gcore/spells/meiguoduizhang_shield_util.py': ('HasShield', 'SetHasShield', 'SwitchAtkByIndex'),
    'gcore/spells/home_speed_refresh.py': ('SpellStart', 'SpellEnd', '_OnIntOutCb', '_SwitchCombatStatus'),
}


def pregame_reader():
    spec = importlib.util.spec_from_file_location(
        'inborn_pregame_reader', ROOT / 'analysis/phase7c7-pre228-startup/extract_pregame_data.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def function_pins(source):
    result = {}
    for virtual, names in FUNCTIONS.items():
        path, tier = source.view.resolve(virtual)
        text = source.text(virtual)
        lines = text.splitlines()
        found = {}
        for node in ast.walk(ast.parse(source.parsable(text))):
            if isinstance(node, ast.FunctionDef) and node.name in names:
                assert node.name not in found, (virtual, node.name)
                found[node.name] = hashlib.sha256('\n'.join(lines[node.lineno - 1:node.end_lineno]).encode()).hexdigest()
        assert set(found) == set(names), (virtual, set(names) - set(found))
        result[virtual] = dict(file_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), tier=tier, functions=found)
    return result


def module_constants(source, virtual):
    """Top-level literal assignments plus literal ``NAME.add(lo, hi, value)`` range rows."""
    tree = ast.parse(source.parsable(source.text(virtual)))
    constants, ranges = {}, {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                constants[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                pass
        elif (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
              and isinstance(node.value.func, ast.Attribute) and node.value.func.attr == 'add'
              and isinstance(node.value.func.value, ast.Name)):
            ranges.setdefault(node.value.func.value.id, []).append([ast.literal_eval(a) for a in node.value.args])
    return constants, ranges


def enum_members(text, name):
    tree = ast.parse(text)
    node = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == name)
    return {t.targets[0].id: ast.literal_eval(t.value) for t in node.body
            if isinstance(t, ast.Assign) and isinstance(t.targets[0], ast.Name) and t.targets[0].id != '_reload_all'}


def spell_row(spells, sid):
    proto = spells.get(sid)
    assert proto is not None, sid
    row = {name: clean(proto[name]) if isinstance(proto[name], (dict, list, tuple)) else proto[name]
           for name in FIELDS if name in proto}
    if 'buff_id' in row:
        row['buff_id'] = list(row['buff_id'])
    # Source ``Spell.__init__``: ``is_passive = not proto['active']`` only when the key exists.
    row['has_active'] = 'active' in proto
    row['passive'] = 'active' in proto and not proto['active']
    return row


def learned(spells, hero, common, summoners, taunts):
    """Source InitUnitSpellComp insertion sequence: (spell_id, ui_slot, levelable)."""
    rows, known = [], set()

    def add(sid, slot, levelable):
        rows.append([sid, slot, levelable])
        known.add(sid)
        switch = spells[sid].get('switch_id')
        while switch and switch not in known:
            rows.append([switch, slot, levelable])
            known.add(switch)
            switch = spells[switch].get('switch_id')

    for slot in SPELL_NAME_LIST:
        sid = hero.get(slot)
        if sid:
            add(sid, slot, spells[sid].get('need_lv') is not None)
    for sid in common:
        add(sid, 'common%s' % sid if spells[sid].get('active', True) else str(sid), False)
    for sid in summoners:
        add(sid, 'summoner%s' % sid, False)
    for sid in taunts:
        if sid in spells:
            add(sid, 'interact%s' % sid, False)
    return rows


def derive():
    source = source_module()
    reader = pregame_reader()
    spells = source.merged('SpellProto')
    info = reader.table('MapInfoProto')[MAP_NAME]
    heroes = reader.table('HeroUnitProto')
    startup = json.loads((ROOT / 'server/combat_gateway/startup_data.json').read_text(encoding='utf-8'))
    consts_text = source.parsable(source.text('both/consts.py'))
    fixed = enum_members(consts_text, 'EFixedSpellId')
    events = enum_members(consts_text, 'ECbEvent')
    taunts = (fixed['TAUNT'], fixed['TAUNT_SKIN'])
    assert info.get('map_hero_spell') is None
    common = list(info['common_spells'])
    assert common == [10000, 10013, 10018, 10039]
    lv_up, _ = module_constants(source, 'gcore/spells/common_lv_up.py')
    passive, passive_ranges = module_constants(source, 'gcore/spells/meiguoduizhang_passive.py')
    shield, _ = module_constants(source, 'gcore/spells/meiguoduizhang_shield_util.py')
    hero_rows = {}
    for unit_id in HEROES:
        hero = heroes[unit_id]
        summoners = startup['unit_templates'][str(unit_id)]['summoner_spells']
        order = learned(spells, hero, common, summoners, taunts)
        inborn = [row for row in order if spells[row[0]].get('active', True) is False and not row[2]]
        hero_rows[str(unit_id)] = dict(learned=order, inborn=[row[0] for row in inborn],
                                       summoner_spells=summoners, talent_spells=[])
    ids = sorted({row[0] for value in hero_rows.values() for row in value['learned']})
    data = dict(
        map=dict(name=MAP_NAME, common_spells=common, map_hero_spell=None),
        heroes=hero_rows,
        spells={str(sid): spell_row(spells, sid) for sid in ids},
        fixed_spell_ids={name: fixed[name] for name in ('LVUP_SPELL_ID', 'XF_SPELL_ID', 'BMXF_SPELL_ID',
                                                        'TAUNT', 'TAUNT_SKIN', 'HERO_BORN_SPEED_UP')},
        events={name: events[name] for name in ('ON_UNIT_LV_UP', 'ON_TAKE_DAMAGE', 'ON_SWITCH_SPELL',
                                                'ON_SPELL_END', 'ON_CAST_SPELL', 'ON_SET_WEAPON_VISIBLE')},
        common_lv_up=dict(LEVEL_UP_SPELL=lv_up['LEVEL_UP_SPELL'], LVUP_CURE_LIMIT_LEVEL=lv_up['LVUP_CURE_LIMIT_LEVEL']),
        captain_passive=dict({name: passive[name] for name in ('INDEX_SPEED_BUFF', 'INDEX_EFFECT_BUFF',
                                                              'INDEX_SHIELD_GO_BUFF', 'UI_SFX_INDEX', 'EVENT_ID_SPL2')},
                             INDEX_SHIELD_BUFF_DICT=passive_ranges['INDEX_SHIELD_BUFF_DICT']),
        shield_util={name: shield[name] for name in ('NORMAL_ATK_INDEX_WITH_SHIELD', 'SPECIAL_ATI_INDEX',
                                                     'NORMAL_ATK_INDEX_NOT_SHIELD', 'EVENT_ON_SHIELD_GO',
                                                     'EVENT_ON_SHIELD_BACK')})
    assert data['common_lv_up'] == dict(LEVEL_UP_SPELL='level_up_spell', LVUP_CURE_LIMIT_LEVEL=6)
    assert data['captain_passive']['INDEX_SHIELD_BUFF_DICT'] == [[1, 5, 2], [6, 10, 3], [11, 15, 4], [16, 18, 5]]
    assert hero_rows['1001']['inborn'] == [100151, 10013, 10018]
    return dict(classification='CONFIRMED source literals/functions; INFERRED server learning sequence '
                               'uses startup summoner spells and no talent or activity spells',
                runtime=data, functions=function_pins(source), source_pins=source.PINS,
                boundary='Inborn needs every inborn module ported; 10018 home_speed_refresh needs C-TRIGGER '
                         'and the native speed path and stays refused')


if __name__ == '__main__':
    value = derive()
    public = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
    runtime = (json.dumps(value['runtime'], sort_keys=True, indent=1) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == public and PRODUCTION.read_bytes() == runtime
    else:
        for path, data in ((TARGET, public), (PRODUCTION, runtime)):
            with path.open('xb') as stream:
                stream.write(data)
    print('Inborn passive, common_lv_up and Captain passive source contract reproduced')
