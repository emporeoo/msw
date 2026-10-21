"""Typed receiver inventory and conservative kit reachability, derived from source AST."""
import ast
from collections import defaultdict
import json
import re

from phase import PHASE,ROOT,sha
from extract import encoded
import source as s


def types_for(name,node,default):
    attrs={a.attr for a in ast.walk(node) if isinstance(a,ast.Attribute)
           and isinstance(a.value,ast.Name) and a.value.id==name}
    if name in {'auto_cast','auto_select','hit_flash','touch_shield','fake_dead','visible','in_different_space','run_cast_fusion'}:
        return dict(type='bool',wire='MessagePack bool',label='INFERRED source flag semantics')
    if name in {'speed','max_dist','move_rocker_o','effect_value'}:
        return dict(type='number | null',wire='MessagePack integer or float32 or nil',label='INFERRED numeric source domain')
    if name in {'fx_faction','unit_status'}:
        return dict(type='integer | null',wire='MessagePack integer or nil',label='INFERRED enum domain')
    if name in {'loop_end_notify','mid_jump_notify','path','attach'}:
        return dict(type='string | integer | null',wire='MessagePack str/bin, integer or nil',label='INFERRED animation/resource/bone identifier, receiver retained')
    if name=='scale_v':
        return dict(type='number | position-vector | null',wire='MessagePack number, ExtType 44 or nil',label='CONFIRMED receiver numeric/vector overload')
    if name=='v' and node.name=='NotifySetUnitIsChasing':
        return dict(type='bool',wire='MessagePack bool',label='CONFIRMED receiver chase flag')
    if name in {'summoner_spells','tower_guids'}:
        return dict(type='array[integer]',wire='MessagePack array of integer IDs',label='INFERRED ID collection')
    if name in {'unit','caster','target','attacker','victim','base_unit','ori_unit','passenger','driver'} or attrs & {'guid','position','is_dead','anim_control','buff_dict','spell_comp','health'}:
        return dict(type='unit-reference',wire='MessagePack ExtType 43',label='CONFIRMED receiver object usage',attributes=sorted(attrs))
    if name in {'pos','position','target_pos','target_loc','sync_face_pos'} or attrs & {'x','y','z'}:
        return dict(type='position-vector',wire='MessagePack ExtType 44, nested integer xyz at scale 100',label='CONFIRMED project encoder; INFERRED parameter domain',attributes=sorted(attrs))
    if name in {'combat_member'}:
        return dict(type='combat-member-reference',wire='MessagePack ExtType 47',label='CONFIRMED project hero-select encoder')
    if name in {'target_or_pos','source_or_pos'}:
        return dict(type='unit-reference | position-vector | null',wire='ExtType 43 | ExtType 44 | nil',label='INFERRED source overload')
    if name.endswith(('_name','_slot','_string')) or name in {'slot','key','event','event_tag','slot_name','anim_name','id_or_slot'}:
        return dict(type='string | integer' if name in {'key','event','event_tag','id_or_slot'} else 'string',wire='MessagePack str/bin or integer',label='INFERRED identifier domain')
    if name in {'orientation','ori','faceori','fx_dir','rotation','anim_rate','speed_rate','height','distance_z','linear_height','up_height','org_height','x','z','posx','posz','pos_x','pos_z','rotate_y','distance','scale_v'}:
        return dict(type='number | null' if default=='None' or name in {'ori','faceori','fx_dir','rotation'} else 'number',wire='MessagePack integer or float32',label='INFERRED numeric source domain')
    if name in {'health','mana','resource','real_damage','cure','gold','exp','total_exp','max_health','amount','cooldown','add_cooldown','left_duration','max_duration','timeout','delay','atype','type','state','status','ach_val','fx_index','spell_lv','gameover_reason','failed_faction'}:
        return dict(type='integer | null' if default=='None' else 'integer',wire='MessagePack integer',label='INFERRED source numeric domain, scaled health/mana/resource are integers')
    if name.endswith(('_dict','_dic','_data','_infos','_info','_proto')) or name in {'param','custom','extra_proto','ex_args','data','info','params'}:
        keys=[]
        for call in ast.walk(node):
            if isinstance(call,ast.Call) and isinstance(call.func,ast.Attribute) and isinstance(call.func.value,ast.Name) and call.func.value.id==name and call.func.attr=='get' and call.args:
                try:keys.append(ast.literal_eval(call.args[0]))
                except ValueError:pass
        return dict(type='map | array | null',wire='recursive project encoders',label='INFERRED structured domain; nested value types remain source-specific',receiver_keys=sorted(set(keys),key=str))
    if default in ('True','False') or name.startswith(('is_','need_','can_','ignore_','check_','enable','show_','force_')):
        return dict(type='bool',wire='MessagePack bool',label='CONFIRMED default' if default in ('True','False') else 'INFERRED parameter semantics')
    if name.endswith(('_guid','_id','_idx','_type','_tick','_time','_num','_count','_level')) or name in ('guid','tick','time','level','lv','faction','spell_id','duration'):
        return dict(type='integer',wire='MessagePack integer',label='INFERRED parameter semantics')
    if name.endswith(('_list','_args','_ids')) or name in ('args','data','info','params','bullet_info','bullet_list'):
        return dict(type='array[MessagePack-value] | null',wire='MessagePack array through recursive project encoders',label='INFERRED collection; UNKNOWN narrower element domain')
    if default is not None:
        try:
            value=ast.literal_eval(default)
            if value is not None:return dict(type=type(value).__name__,wire='project value encoder',label='CONFIRMED default type; non-default values need call-site proof')
        except (ValueError,SyntaxError):pass
    return dict(type='MessagePack-value',wire='nil | bool | integer | float32 | string/bin | array | map | registered extension',label='UNKNOWN narrower domain; explicit open schema constraint')


def derive():
    ops={n:int(v) for n,v in re.findall(r'^\s*(Notify\w+)\s*=\s*(\d+)',s.text('both/opcode.py'),re.M)}
    inventory={}
    for virtual in sorted(set(s.view.BASE)|set(s.view.ACTIVE_MAP)):
        if not virtual.startswith('gcore/notifys/') or not virtual.endswith('.py'):continue
        text=s.text(virtual)
        tree=ast.parse(s.parsable(text))
        for klass in tree.body:
            if not isinstance(klass,ast.ClassDef) or not klass.name.startswith('Notify'):continue
            methods={n.name:n for n in klass.body if isinstance(n,ast.FunctionDef)}
            run=methods.get('RunNotify')
            inherited=run is None
            if run is None:run=methods.get('PostNotify') or methods.get('UnpackParms')
            if run is None:
                run=ast.parse('def RunNotify(*args): pass').body[0]
            names=[n.arg for n in run.args.args]
            defaults=dict(zip(names[len(names)-len(run.args.defaults):],[ast.unparse(v) for v in run.args.defaults]))
            branches=any(isinstance(n,ast.Attribute) and n.attr=='IS_SYNC' for n in ast.walk(klass))
            inventory[klass.name]=dict(opcode=ops.get(klass.name),source=virtual,line=klass.lineno,
                source_sha256=s.PINS[virtual]['sha256'],IS_SYNC_branching=branches,
                custom_pack='PackParms' in methods,custom_unpack='UnpackParms' in methods,
                inherited_RunNotify=inherited,signature_method=run.name,
                parameters=[dict(name=n,default=defaults.get(n),**types_for(n,klass,defaults.get(n))) for n in names])
    names=defaultdict(set)
    nodes=[]
    failures=[]
    prefixes=('gcore/action/','gcore/systems/','gcore/system_components/','gcore/buff_codes/','gcore/components/','gcore/entities/')
    seeds={p.stem for p in (PHASE/'checklists').glob('*.json')}
    for virtual in sorted(set(s.view.BASE)|set(s.view.ACTIVE_MAP)):
        if not virtual.endswith('.py') or not (virtual.startswith(prefixes) or virtual in {'gcore/spells/'+c+'.py' for c in seeds}):continue
        try:tree=ast.parse(s.parsable(s.text(virtual)))
        except SyntaxError as exc:
            failures.append(dict(source=virtual,error=str(exc)))
            continue
        for node in ast.walk(tree):
            if isinstance(node,ast.FunctionDef):
                idx=len(nodes)
                names[node.name].add(idx)
                nodes.append((virtual,node))
    todo=[i for i,(v,n) in enumerate(nodes) if v.startswith('gcore/spells/')]
    todo += [i for i,(v,n) in enumerate(nodes) if any(t in n.name for t in ('Invisible','TrueSight','SetParentTile','UnitObstacle'))]
    visited=set();reached=defaultdict(list)
    while todo:
        i=todo.pop()
        if i in visited:continue
        visited.add(i)
        virtual,node=nodes[i]
        for call in ast.walk(node):
            if not isinstance(call,ast.Call):continue
            name=ast.unparse(call.func).split('.')[-1]
            todo.extend(names.get(name,()))
            for arg in call.args:
                if isinstance(arg,ast.Constant) and isinstance(arg.value,str) and arg.value.startswith('Notify'):
                    reached[arg.value].append(dict(source=virtual,function=node.name,line=call.lineno,route=name))
        for ref in ast.walk(node):
            if isinstance(ref,ast.Name) and isinstance(ref.ctx,ast.Load):todo.extend(names.get(ref.id,()))
            if isinstance(ref,ast.Constant) and isinstance(ref.value,str) and ref.value in inventory:
                site=dict(source=virtual,function=node.name,line=ref.lineno,route='literal or deferred callback')
                if site not in reached[ref.value]:reached[ref.value].append(site)
    for name in ['NotifySetInputAction','NotifyUpgradeSpell','NotifyPlayerSelectHeroInfo','NotifySelectHeroInfo','NotifyStartForceMove','NotifyStartKnockMove','NotifySetParentTile']:
        reached.setdefault(name,[])
    for name,row in inventory.items():
        row['scoped_reachable']=name in reached
        row['call_sites']=reached.get(name,[])
    observations=json.loads((PHASE/'trace_pilot.json').read_text())['notification_argument_observations']
    for name,args in observations.items():
        if name not in inventory:continue
        for i,param in enumerate(inventory[name]['parameters']):
            param['training_observed_types']=args.get(str(i),[])
    overrides={
        ('NotifySetInputAction','data'):('integer | array','CONFIRMED receiver tagged union: actions 1/2 scalar or array; 3 cast array; 7 scaled integer orientation; 8 direction pair'),
        ('NotifySetInputAction','custom'):('map | null','CONFIRMED wire btn_info map, or nil default'),
        ('NotifyPlayerSelectHeroInfo','player_guid'):('string/bin','CONFIRMED wire retained-player reference, redacted in input oracle'),
        ('NotifyPlayerSelectHeroInfo','info_data'):('array[integer] | integer | map','CONFIRMED wire SUMMONER_SPELLS is an array of two spell IDs; other info_type branches differ'),
        ('NotifySpellStart','param'):('map[integer, bool | integer | string]','CONFIRMED receiver keys: 1 active, 2 amount, 3 slot, 4 animation percentage, 5 target GUID'),
        ('NotifyStartForceMove','_time'):('number','CONFIRMED training numeric millisecond duration'),
    }
    for (name,arg),(typ,evidence) in overrides.items():
        param=next(p for p in inventory[name]['parameters'] if p['name']==arg)
        param.update(type=typ,label=evidence,wire='existing recursive project encoder; see input_contract.md and receiver source')
    return dict(classes=inventory,reachable_names=sorted(reached),parse_failures=failures,
        reachability='Conservative function-name closure including all buff components. Dynamic dispatch and callbacks can add edges; full inventory retained.',
        wire_policy=dict(unit_ref='server/combat_gateway/building_entities.py unit_ref, ExtType 43',
            float='MessagePack float32 through existing project encoding',
            vector='server/combat_gateway/static_world.py vector: ExtType 44, integer xyz truncated at scale 100',
            defaults='RunNotify defaults retained. Installed-client dummy probe returned [7, null] unchanged; ArgSpec is not callable. See input_oracle.json.'),
        training_observations_sha256=sha(PHASE/'trace_pilot.json'),
        source_hashes=s.PINS)


if __name__=='__main__':
    out=derive();raw=encoded(out);path=PHASE/'notify_schema_typed.json'
    import sys
    if '--check' in sys.argv:assert path.read_bytes()==raw
    else:path.write_bytes(raw)
    print('Typed inventory:',len(out['classes']),'classes;',len(out['reachable_names']),'reachable names;',len(out['parse_failures']),'parse gaps')
