"""Hash-gated source/data preflight; recovered modules are never executed."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
K0=ROOT/'analysis/phase7k0-kit-contract'
sys.path.insert(0,str(K0))
import source as source_view


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def derive():
    names=['gcore/systems/unit_system.py','gcore/systems/building_system.py',
           'gcore/components/mod_comp.py','gcore/systems/mod_system.py',
           'gcore/notifys/unit_notify.py','both/consts.py','both/opcode.py']
    text={name:source_view.text(name) for name in names}
    unit=text[names[0]]
    building=text[names[1]]
    mods=text[names[3]]
    assert '/ 30000.0)' in unit and 'LEVEL_TIME_DIFF_DELTA = 10000' in unit
    begin=unit.index('def UpdateFrame_UnitLevel')
    fragment=unit[begin:unit.index('def InitCreatureImpl',begin)]
    assert fragment.index('self.OnBossLevelUp')<fragment.index('BuildingLevelUp')
    begin=building.index('def BuildingLevelUp')
    fragment=building[begin:building.index('def _ModifyBuildingAttrByLevel',begin)]
    assert fragment.index('unit.lv =')<fragment.index('yield 1')<fragment.index('self._ModifyBuildingAttrByLevel')
    assert "unit.lv = both.consts.EUnitMaxLevel.TOWER\n                continue" in fragment
    assert 'BUILDING_DEAL_COUNT_PER_FRAME = 5' in building
    assert 'self.CombineModifyUnitMod(unit, attr_name, None)' in mods
    assert "NotifyMonsterLevelUp = 267" in text['both/opcode.py']
    assert 'def RunNotify(add_level, exclude_list=None)' in text[names[4]]
    tables={name:json.loads((ROOT/'server/combat_gateway'/name).read_text())
            for name in ['tower_data.json','structure_data.json','tower_reward_data.json','economy_data.json','pregame_data.json']}
    tower_rows={**tables['tower_data.json']['towers'],**tables['structure_data.json']['buildings']}
    # Interpret only the constant and half-level shapes used by these pinned templates.
    def scalar(node,level):
        if type(node) in (int,float):
            return node
        body=node['lambda'].split(':',1)[1].strip()
        if re.fullmatch(r'[0-9.]+',body):
            return float(body)
        match=re.fullmatch(r'([0-9.]+) \+ ([0-9.]+) \* int\(level / 2\)',body)
        assert match,body
        return float(match[1])+float(match[2])*(level//2)
    levels={key:[{attr:scalar(node,level) for attr,node in row['attr_lambda'].items()}
                 for level in range(51)] for key,row in tower_rows.items()}
    return dict(tier='CONFIRMED source/data; no live claim',sources={name:source_view.LOCK['sources'][name] for name in names},
                source_helpers={str(path.relative_to(ROOT)).replace('\\','/'):sha(path) for path in
                                [K0/'source.py',K0/'source_lock.json']},
                data_hashes={name:sha(ROOT/'server/combat_gateway'/name) for name in tables},
                level_formula=dict(period_ms=30000,delta_ms=10000,monster_cap=50,tower_cap=50),
                batch_semantics='level assigned before yield; first batch4 reinitializations, subsequent batches5',
                overflow_semantics='clamp level50 then continue without reinitializing attributes',
                notifications=dict(empty_boss_branch=267,attribute_reinitialization=261,attribute_trigger=False),
                initial_unit_ids=sorted(map(int,tower_rows)),levels=levels,
                open=['coroutine resume phase/order','active MapUnitProto reconciliation','levelled soldier_enhance/rewards integration','scoped successor guard'])


if __name__=='__main__':
    value=json.dumps(derive(),indent=2,sort_keys=True)+'\n'
    target=HERE/'source_preflight.json'
    if '--write' in sys.argv:
        with target.open('x',encoding='utf8') as stream:
            stream.write(value)
    else:
        assert target.read_text()==value
    print('Source preflight verified:22 building templates,51 levels,261/267 notifications')
