"""Verify post-409 startup, 546/515 and 228 call order in normalized bytecode.

Loads recovered .pyc code objects with xdis; never imports or executes game code.
"""
import hashlib
import json
from pathlib import Path

from xdis import Bytecode
from xdis.load import load_module
from xdis.opcodes import opcode_27

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
TARGETS = {
    '916b9d2b': ('StartServerGame',),
    'd3eb7bf7': ('MapSystem.MapInit',),
    '037393b6': ('PlayComponent.Play_Init', 'PlayComponent._InitSpawnSoldier'),
    '30eaa454': ('PlayComponent.Play_Init', 'PlayComponent._InitEvent', 'PlayComponent._SubscribeEvent',
                 'PlayComponent._MarkMonsterInit', 'PlayComponent._PartMonsterEvent'),
    '10bcc6b2': ('MonsterEvent.FirstSpawn', 'MonsterEvent.TriggerSpawn', 'MonsterEvent.SyncSpawnEventStatus',
                 'MonsterEvent.NeedSyncNextSpawnTime', 'MonsterEvent.Init'),
    '15f6ac53': ('MonsterMarkEvent.FirstSpawn', 'MonsterMarkEvent.TriggerMark'),
    '2cdf5ef7': ('PlayComponent.Play_Init',),
    '7db6d234': ('PlayComponent.Play_Init',),
    '08274ca8': ('PlayComponent.Play_Init',),
    '18b377e8': ('PlayComponent.Play_Init', 'PlayComponent.LearnBoomSpell'),
    '6832c884': ('CreateServerUnit',),
    'f3484e0b': ('spellLearnBySpellId',),
    'a5e7d797': ('SpellLearn', 'FastCastPassiveSpell'),
    '2a7b0d3f': ('InitMapQuanshuiTrigger', 'AddTriggerCircle'),
    '1a331826': ('InitMapFactionSpell', 'OnBuildingCreate'),
    '5eed97ae': ('InitGameStart', 'InitSendGold', '_Add_GameOver_Timer'),
    'b03b860f': ('WorldViewSoundSystemStart',),
    '42961cfe': ('GameStart_DynamicSys', 'GlobalStatisticTimer'),
    '91929217': ('GamingMvpSystemStart',),
    '04a69d48': ('HeroInteractSystemStart',),
    'b5abcd99': ('NotifyStartGameGo.RunNotify', 'NotifyStartGameGo.PostNotify',
                 'NotifyStartCombatVX.PreNotify', 'NotifyStartCombatVX.RunNotify'),
    'eeeec4e9': ('NotifyAddBossUnbornHead.RunNotify', 'NotifyUpdateSpawnEventStatus.RunNotify'),
    '85d433af': ('NotifySetRecommendEquipments.RunNotify', 'NotifyBattleSettingChange.RunNotify'),
    '099b639a': ('UnitSetRecommendEquips',),
    'ac644ef9': ('UpdateSelectConfig',),
    '3695e340': ('UpdateSetupData', 'RefreshBattleSetting'),
    '4d36bf52': ('EquipVisual.NotifySetRecommendEquipments',),
    '01913d0a': ('NotifySetMainUnit.RunNotify',),
    '85a212ac': ('NotifyManager._RunInSender',),
    '5c357121': ('Notify.NewPackParams',),
    '2fbec080': ('OnGameStart',),
    '6ebe9923': ('AddUnit',),
}


def walk(code, prefix=''):
    name = prefix + '.' + code.co_name
    yield name, code
    for value in code.co_consts:
        if hasattr(value, 'co_code'):
            yield from walk(value, name)


def calls(row):
    """Ordered attribute/const names, a compact proxy for call order."""
    return [i['argument'].replace('"', "'") for i in row['instructions'] if i['opcode'] in ('LOAD_ATTR', 'LOAD_CONST', 'LOAD_GLOBAL')]


def before(sequence, *names):
    positions = [sequence.index(n) for n in names]
    return positions == sorted(positions)


def find(details, stem, suffix):
    return next(r for r in details if r['stem'] == stem and r['method'].endswith(suffix))


if __name__ == '__main__':
    details = []
    for stem, names in TARGETS.items():
        path = ROOT / 'recovered-client/original/pyc' / (stem + '.pyc')
        found = []
        for name, code in walk(load_module(str(path))[3]):
            if not any(name.endswith('.' + target) for target in names):
                continue
            found.append(name)
            details.append(dict(stem=stem, method=name, arguments=list(code.co_varnames[:code.co_argcount]),
                                argcount=code.co_argcount, pyc_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                instructions=[dict(offset=i.offset, opcode=i.opname, argument=i.argrepr)
                                              for i in Bytecode(code, opcode_27)]))
        assert len(found) >= len(names), (stem, found, names)
    checks = {}
    start = calls(find(details, '916b9d2b', '.StartServerGame'))
    checks['StartServerGame order'] = before(start, 'MapInit', 'InitMapQuanshuiTrigger', 'InitMapFactionSpell',
        'InitGameStart', 'WorldViewSoundSystemStart', 'GameStart_DynamicSys', 'GamingMvpSystemStart',
        'HeroInteractSystemStart', "'NotifyStartGameGo'", "'NotifyStartCombatVX'", 'SendGameLoaded')
    start_ops = {i['opcode'] for i in find(details, '916b9d2b', '.StartServerGame')['instructions']}
    checks['StartServerGame has no yield'] = 'YIELD_VALUE' not in start_ops
    map_init = calls(find(details, 'd3eb7bf7', 'MapSystem.MapInit'))
    checks['MapInit sends409 before component construction'] = before(map_init, "'NotifyInitMapVisual'", 'PlayComponent', 'itervalues', 'Play_Init')
    checks['MapInit 5v5 tuple includes BOOM and RIVER'] = all(n in map_init for n in ('SPAWN', 'MONSTER', 'RES_OCCUPY', 'RIVER', 'RES_BUFFER', 'BOOM'))
    event = calls(find(details, '30eaa454', '._InitEvent'))
    checks['monster _InitEvent: FirstSpawn before NotifyAddBossUnbornHead'] = before(event, 'FirstSpawn', "'NotifyAddBossUnbornHead'")
    trigger = calls(find(details, '10bcc6b2', 'MonsterEvent.TriggerSpawn'))
    # The expire<=0 branch syncs before its callback; the positive-expire branch (all 5v5 events) is after NewTimer.
    timer_branch = trigger[trigger.index('NewTimer'):]
    checks['TriggerSpawn: NewTimer then SyncSpawnEventStatus, countdown timer only if needed'] = before(
        timer_branch, 'NewTimer', 'SyncSpawnEventStatus', 'countdown_sec')
    sync = calls(find(details, '10bcc6b2', 'MonsterEvent.SyncSpawnEventStatus'))
    checks['SyncSpawnEventStatus emits591'] = "'NotifyUpdateSpawnEventStatus'" in sync
    for stem in ('2cdf5ef7', '7db6d234'):
        checks['%s Play_Init gated on yule' % stem] = "'yule'" in calls(find(details, stem, 'PlayComponent.Play_Init'))
    boom = calls(find(details, '18b377e8', 'LearnBoomSpell'))
    checks['Boom creates4086 then4099 then learns spell'] = before(boom, 4086, 4099, 'spellLearnBySpellId') if False else \
        before([str(x) for x in boom], '4086', '4099', 'spellLearnBySpellId')
    unit = calls(find(details, '6832c884', '.CreateServerUnit'))
    checks['CreateServerUnit: 245 before main-unit246, passive, immune'] = before(unit, "'NotifyCreateUnit'", "'NotifySetMainUnit'", 'CastPassiveSpellInborn', 'AddImmune')
    rule = calls(find(details, '5eed97ae', '.InitGameStart'))
    checks['Rule InitGameStart: God unit then gold then gameover timer'] = before(rule, 'CreateServerUnit', 'InitSendGold', '_Add_GameOver_Timer')
    learn = calls(find(details, 'f3484e0b', '.spellLearnBySpellId'))
    checks['spellLearnBySpellId has no notification'] = not any(str(n).startswith("'Notify") for n in learn)
    main_unit = calls(find(details, '01913d0a', 'NotifySetMainUnit.RunNotify'))
    checks['246 receiver: equipment recommendation before RefreshBattleSetting'] = before(main_unit, 'InitEquipmentRecommend', 'RefreshBattleSetting')
    refresh = calls(find(details, '3695e340', '.RefreshBattleSetting'))
    checks['RefreshBattleSetting: four515 then SetRedundancyCnt'] = before(refresh, 'UpdateSetupData', "'SetRedundancyCnt'")
    for method in ('NotifySetRecommendEquipments.RunNotify', 'NotifyBattleSettingChange.RunNotify'):
        names = calls(find(details, '85d433af', method))
        checks['%s has no reply notify' % method] = not any(str(n).startswith("'Notify") for n in names)
    go = find(details, 'b5abcd99', 'NotifyStartGameGo.RunNotify')
    checks['228 RunNotify optional rebuid only'] = go['arguments'] == ['rebuid']
    checks['228 sets PLAYING and finishes loading'] = before(calls(go), 'OnGameStart', 'PLAYING', 'MapStartGameVisual')
    record = dict(methods=len(details), checks=checks, passed=all(checks.values()))
    (OUT / 'private/bytecode-details.json').write_text(json.dumps(details, indent=2) + '\n')
    summary = [{k: v for k, v in r.items() if k != 'instructions'} for r in details]
    (OUT / 'bytecode_audit.json').write_text(json.dumps(dict(record, methods_detail=summary), indent=2) + '\n')
    print(json.dumps(record, indent=2))
    assert record['passed'], [k for k, v in checks.items() if not v]
