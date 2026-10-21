"""Derive phase-local kit data, exhaustive port checklists and native case inventory."""
import argparse
import ast
from collections import Counter, defaultdict
import csv
import hashlib
import json
import re

from phase import PHASE, ROOT, sha
import source as s


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=1) + '\n').encode('utf-8')


def checklist(code):
    virtual = 'gcore/spells/' + code + '.py'
    text = s.text(virtual)
    tree = ast.parse(s.parsable(text))
    functions, actions, subscriptions, yields, custom = [], [], [], [], []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(dict(name=node.name, line=node.lineno))
        if isinstance(node, ast.Call):
            name = ast.unparse(node.func)
            if name.split('.')[-1].startswith('Action_'):
                actions.append(dict(name=name, line=node.lineno, args=[ast.unparse(a) for a in node.args],
                                    keywords={a.arg: ast.unparse(a.value) for a in node.keywords}))
            if any(word in name.lower() for word in ('subscribe', 'regist', 'addlistener', 'addevent', 'eventlisten')):
                subscriptions.append(dict(name=name, line=node.lineno, args=[ast.unparse(a) for a in node.args]))
        if isinstance(node, (ast.Yield, ast.YieldFrom)):
            yields.append(dict(line=node.lineno, value=ast.unparse(node.value) if node.value else None))
        if isinstance(node, ast.Attribute) and node.attr == 'custom':
            custom.append(dict(line=node.lineno, object=ast.unparse(node.value)))
    keys = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Subscript) and '.custom' in ast.unparse(node.value):
            keys.append(dict(line=node.lineno, key=ast.unparse(node.slice)))
        elif isinstance(node, ast.Call) and '.custom.' in ast.unparse(node.func):
            keys.append(dict(line=node.lineno, key=ast.unparse(node.args[0]) if node.args else None))
    regex_count = len(re.findall(r'\bAction_\w+\s*\(', text))
    assert regex_count == len(actions), (code, regex_count, len(actions))
    return dict(source=virtual, source_sha256=s.PINS[virtual]['sha256'], functions=functions,
        action_calls=sorted(actions, key=lambda r:r['line']), subscriptions=subscriptions,
        yields=yields, custom_accesses=custom, custom_keys=keys,
        action_call_count=len(actions), independent_lexical_count=regex_count, coverage=1.0)


def clean(value):
    if isinstance(value, dict):
        return {str(k):clean(v) for k,v in value.items()
                if k not in ('desc','description','tips','strategy','battle_strategy','show_name','simple_spl_tips','spl_tips')
                and not k.endswith(('_tips','_desc'))
                and (k!='name' or (isinstance(v,str) and v.isascii()))}
    if isinstance(value,(list,tuple)):
        return [clean(v) for v in value]
    return value


def derive():
    output = {}
    spells, buffs = s.merged('SpellProto'), s.merged('BuffProto')
    heroes = s.table('game_data/HeroUnitProto.py')
    ai = s.table('game_data/AIHeroParamProto.py')
    aispl = s.table('game_data/AISplParamProto.py')
    animation = s.table('game_data/AnimSkDataProto.py')
    roster = json.loads((s.UPSTREAM/'data/hero_roster.json').read_text(encoding='utf-8'))['roster']
    plan = list(csv.DictReader((ROOT/'analysis/phase7-master-scope-revision-v1/data/hero_contract_plan.csv').open(encoding='utf-8')))
    pool = {int(r['hero']) for r in plan if r['pve_pool']=='1'}
    assert len(pool)==32 and 1001 in pool
    selected = pool | {1001}
    all_ids = {int(r['hero']) for r in plan}
    all_spells = set()
    variants = defaultdict(list)
    for hid in sorted(all_ids):
        hero = heroes[hid]
        spell_ids = set(roster[str(hid)]['spell_ids'])
        all_spells.update(spell_ids)
        for sid in sorted(spell_ids):
            for key in ('shape','missile','force_move','knockup'):
                for index,row in enumerate(spells[sid].get(key,[]) or []):
                    variant = row.get('type',('knockup' if row.get('height',0) else 'knockback') if key=='knockup' else 'default')
                    variants[(key,str(variant))].append(dict(hero=hid,spell=sid,index=index,parameters=row))
        if hid not in selected:
            continue
        codes = set(roster[str(hid)]['scripts']) | set(roster[str(hid)]['util_scripts'])
        buff_ids = set(roster[str(hid)]['buff_ids']) | set(hero.get('infinite_buffs',[]))
        for code in codes:
            text=s.text('gcore/spells/'+code+'.py')
            tree=ast.parse(s.parsable(text))
            buff_ids.update(n.value for n in ast.walk(tree) if isinstance(n,ast.Constant)
                            and isinstance(n.value,int) and not isinstance(n.value,bool) and n.value in buffs)
        for sid in spell_ids:
            buff_ids.update(x for x in s.ints(spells[sid]) if x in buffs)
        spell_rows={str(i):spells[i] for i in sorted(spell_ids)}
        buff_rows={str(i):buffs[i] for i in sorted(buff_ids) if i in buffs}
        hero_row={k:hero[k] for k in ('id','model_id','radius','model_radius','atk_type','attr','lv',
                  'res_type','speed','sight','atk1','spl1','spl2','spl3','spl4','splp','infinite_buffs') if k in hero}
        data=dict(hero=hero_row, spells=spell_rows,buffs=buff_rows,
            scripts=sorted(codes), animation={str(hero['model_id']):animation.get(hero['model_id'])},
            ai_hero=ai.get(hid), ai_spells={str(k):v for k,v in aispl.items() if str(k).startswith(str(hid)+'_')},
            derived={key:{str(i):r[key] for i,r in spells.items() if i in spell_ids and key in r}
                     for key in ('missile','force_move','knockup','shape','damage','charge','share_cd','switch_id')})
        s.validate(data)
        output['kit_data/'+str(hid)+'.json']=clean(data)
    codes = sorted(set(roster['1001']['scripts']) | set(roster['1001']['util_scripts']) |
        {'common_town_portal','return_end','common_lv_up','home_speed_refresh','summoner_shanxian','summoner_zhiliao'})
    available = {v[len('gcore/spells/'):-3] for v in set(s.view.BASE)|set(s.view.ACTIVE_MAP) if v.startswith('gcore/spells/')}
    for missing in set(codes)-available:
        raise ValueError('verify summoner code name: '+missing)
    for code in codes:
        output['checklists/'+code+'.json']=checklist(code)
    summary=json.loads((ROOT/'analysis/phase7-master-scope-revision-v1/data/contract_summary.json').read_text())
    mapping={'shape':'C-SHAPE','missile':'C-BULLET','force_move':'C-FORCEMOVE','knockup':'C-KNOCK'}
    cases=[]
    for (key,variant),uses in sorted(variants.items()):
        s.validate([u['parameters'] for u in uses])
        contract=mapping[key]
        numeric=defaultdict(list)
        for use in uses:
            for name,value in use['parameters'].items():
                for arg in (0,1,100,1000):
                    v=s.scalar(value,arg)
                    if isinstance(v,(int,float)) and not isinstance(v,bool):numeric[name].append(v)
        cases.append(dict(id=key+'-'+variant,contract=contract,variant=variant,
            affected_heroes=sorted({u['hero'] for u in uses}),pool_count=len({u['hero'] for u in uses}&pool),
            contract_weight=summary['contracts'][contract],source_uses=uses,
            sampled_parameter_extremes={n:dict(min=min(v),max=max(v)) for n,v in numeric.items()},
            dynamic_argument_domain=[0,1,100,1000], dynamic_extremes_are_domain_bounded=True,
            status='measurement pending'))
    for contract,vs in {'C-GUIDED':['target-static','target-moving','target-removed'],
        'C-CRASH':['unit','wall','grazing'], 'C-TELEPORT':['clear','blocked','nearest2'],
        'C-TRIGGER':['enter','leave'], 'C-SIGHT':['invisible','true-sight','share','spot'],
        'C-PATH':['position','unit','wall','crowding'], 'C-FLY':['ground-wall','flying-wall']}.items():
        for variant in vs:
            cases.append(dict(id=contract+'-'+variant,contract=contract,variant=variant,
                contract_weight=summary['contracts'].get(contract,dict(heroes=91,pve_pool=32)),status='measurement pending'))
    output['cases.json']=dict(cases=cases,scope='91 selectable kits, data variants and explicit behavioral cases',
        case_count=len(cases),all_hero_spell_rows=len(all_spells))
    output['pipeline_summary.json']=dict(heroes=sorted(selected),hero_count=len(selected),
        checklist_count=len(codes),action_calls=sum(v['action_call_count'] for k,v in output.items() if k.startswith('checklists/')),
        lambda_policy='Single-argument arithmetic AST only; unknown nodes fail closed. No eval, compile or recovered imports.',
        source_resolution='active-1327, P4 repaired base, published base')
    output['source_hashes.json']=dict(recovered=s.PINS, project_dependencies={
        p.relative_to(ROOT).as_posix():sha(p) for p in [s.UPSTREAM/'tools/srcview.py',
        ROOT/'analysis/phase7i1-tower-combat/extract_tower_data.py',s.UPSTREAM/'private/virtual_index.json',
        s.UPSTREAM/'data/active_overlay_selection.json',s.UPSTREAM/'data/hero_roster.json',
        ROOT/'analysis/phase7-master-scope-revision-v1/data/hero_contract_plan.csv',
        ROOT/'analysis/phase7-master-scope-revision-v1/data/contract_summary.json']})
    return output


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    output=derive()
    hashes={}
    for name,value in output.items():
        raw=encoded(value)
        hashes[name]=hashlib.sha256(raw).hexdigest()
        path=PHASE/name
        if args.check:
            assert path.read_bytes()==raw, 'nonreproducible: '+name
        else:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
    for name in ('extract.py','source.py'):
        hashes[name]=sha(PHASE/name)
    if args.check:
        assert json.loads((PHASE/'extraction_hashes.json').read_text())==hashes
    else:
        (PHASE/'extraction_hashes.json').write_bytes(encoded(hashes))
    print(('PASS reproduction: ' if args.check else 'Generated: ')+str(len(output))+' outputs')


if __name__=='__main__':
    main()
