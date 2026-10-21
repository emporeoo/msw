"""Full active in-match equipment catalogue with effect dependencies (literal reads only)."""
import json, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import srcview as s
import roster as r

BUYABLE_TYPES = (1, 2, 3, 4, 5, 6)  # both/data/data_components/equip_comp SHOW_EQUIP_TYPE_LIST (P4 bytecode)
EQ1 = (1001, 1004, 1011, 1027, 1029, 1030, 1031)


def depth(i, eq, d=0):
    subs = eq.get(i, {}).get('sub_item') or ()
    return max([d] + [depth(x, eq, d + 1) for x in subs])


def main():
    eq, ep, etier, esha = s.table('game_data/EquipProto.py')
    attrs, ap, atier, asha = s.table('game_data/AttrProto.py')
    spells, _ = r.merged('SpellProto')
    buffs, _ = r.merged('BuffProto')
    scripts = json.loads((s.DATA / 'spell_scripts.json').read_text(encoding='utf-8'))
    items = {}
    for i, p in sorted(eq.items()):
        alist = []
        for a in p.get('attrs') or ():
            row = attrs.get(a['id'], {})
            alist.append(dict(id=a['id'], name=row.get('attr_name'), field=row.get('attr_type'),
                              value=a['value'], py_arg=row.get('py_arg'), mutex=a.get('mutex')))
        spell_refs = [x['id'] for x in (p.get('spell_passive') or ())]
        if p.get('spell_active_id'):
            spell_refs.append(p['spell_active_id'])
        effects = []
        for sid in spell_refs:
            sp = spells.get(sid, {})
            code = sp.get('code')
            sc = scripts.get(code, {})
            bids = [b for b in r.ids_in(sp.get('buff_id')) if b in buffs]
            effects.append(dict(spell=sid, code=code, lines=sc.get('lines'), active=sid == p.get('spell_active_id'),
                                cooldown=sp.get('cooldown'), events=sc.get('events', []),
                                actions=sorted(sc.get('actions', {})), native=sc.get('native_direct', []),
                                buff_codes=sorted(set(c for b in bids for c in (buffs[b].get('buff_code_name_list') or ()))),
                                buff_effects=sorted(set(e.get('name') for b in bids for e in (buffs[b].get('effect') or ()) if isinstance(e, dict))),
                                missing_proto=sid not in spells, missing_script=bool(code) and code not in scripts))
        items[i] = dict(name=p.get('show_name'), nickname=p.get('nickname'), type=p.get('type'), gold=p.get('gold'),
                        sell_gold=p.get('sell_gold'), sub_item=list(p.get('sub_item') or ()), tree_depth=depth(i, eq),
                        buyable=p.get('type') in BUYABLE_TYPES, eq1=i in EQ1, attrs=alist,
                        passive_meta=[{k: v for k, v in x.items() if k != 'id'} for x in (p.get('spell_passive') or ())],
                        effects=effects, summoner_spell=list(p.get('summoner_spell') or ()),
                        gtx=bool(p.get('gtx_self') or p.get('gtx_friend')), auto_buy_only=list(p.get('auto_buy_only') or ()),
                        extra_type=list(p.get('extra_type') or ()), equip_type=p.get('equip_type'))
    out = dict(sources=dict(equip=dict(path=ep, tier=etier, sha256=esha), attr=dict(path=ap, tier=atier, sha256=asha)),
               items=items)
    (s.DATA / 'equipment_catalogue.json').write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str), encoding='utf-8')
    buy = [x for x in items.values() if x['buyable']]
    print(len(items), len(buy))
    print('attr names', Counter((a['name'], a['field']) for x in buy for a in x['attrs']).most_common())


if __name__ == '__main__':
    main()
