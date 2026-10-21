"""Export project-owned summary tables (no proprietary text beyond names/ids/counts).

Writes ``data/hero_kit_matrix.csv``, ``data/equipment_matrix.csv`` and ``data/summary.json``.
"""
import csv
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import srcview as s  # noqa: E402
import families as fm  # noqa: E402

FAMILY_SHORT = [name.split(' ', 1)[0] for name, _ in fm.FAMILY_RULES]


def en_names(virtual, key):
    try:
        t = s.table(virtual)[0]
    except Exception:  # absent language table: fall back to ids
        return {}
    return {k: (v.get(key) or v.get('name')) for k, v in t.items() if isinstance(v, dict)}


def tier_for(h, frequency, foundation_threshold=10):
    prims = set(h['authoritative_actions']) | set(h['features'])
    residual = sorted(p for p in prims if frequency.get(p, 0) < foundation_threshold)
    fam = set(x.split(' ', 1)[0] for x in h['families'])
    gated = sorted(fam & {'F17', 'F19', 'F20', 'F21', 'F24'})
    return residual, gated


def main():
    fam = json.loads((s.DATA / 'hero_families.json').read_text(encoding='utf-8'))
    ro = json.loads((s.DATA / 'hero_roster.json').read_text(encoding='utf-8'))['roster']
    names = en_names('game_data_langs/en/HeroUnitProto.py', 'name')
    freq = fam['primitive_frequency']
    rows = []
    for hid, h in sorted(fam['heroes'].items(), key=lambda x: int(x[0])):
        residual, gated = tier_for(h, freq)
        fams = set(x.split(' ', 1)[0] for x in h['families'])
        rows.append(dict(hero=hid, en=names.get(int(hid), ''), pinyin=h['pinyin'],
                         benefit_ai=int(h['benefit_ai']), pay=int(h['pay_hero']), scripts=h['scripts'],
                         script_lines=h['lines'], spell_rows=h['spell_rows'], buff_rows=h['buff_rows'],
                         authoritative_primitives=len(set(h['authoritative_actions']) | set(h['features'])),
                         residual_below_10=len(residual), gated_families=' '.join(gated),
                         **{f: int(f in fams) for f in FAMILY_SHORT},
                         residual=' '.join(residual)))
    with open(s.DATA / 'hero_kit_matrix.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    eq = json.loads((s.DATA / 'equipment_catalogue.json').read_text(encoding='utf-8'))['items']
    en_eq = en_names('game_data_langs/en/EquipProto.py', 'show_name')
    erows = []
    for i, x in sorted(eq.items(), key=lambda kv: int(kv[0])):
        fields = sorted(set('%s:%s' % (a['name'], a['field']) for a in x['attrs']))
        events = sorted(set(e for f in x['effects'] for e in f['events']))
        if not x['buyable']:
            cls = 'not-buyable'
        elif x['eq1']:
            cls = 'EQ-1 implemented'
        elif not x['effects'] and not x['summoner_spell'] and not any(a['mutex'] for a in x['attrs']) \
                and all(a['field'] == 'val' and a['name'] in ('atk_damage', 'max_health', 'phy_armor', 'mgc_resist')
                        for a in x['attrs']) and not any(a['name'] == 'mgc_resist' for a in x['attrs']):
            cls = 'A stat-only (stats the engine already consumes)'
        elif not x['effects'] and not x['summoner_spell']:
            cls = 'B/C stat-only (needs attribute/damage branch)'
        elif x['summoner_spell']:
            cls = 'D jungle/summoner-switch'
        elif any(f['active'] for f in x['effects']):
            cls = 'D active'
        else:
            cls = 'D passive'
        erows.append(dict(item=i, en=en_eq.get(int(i), ''), type=x['type'], gold=x['gold'], tree_depth=x['tree_depth'],
                          buyable=int(x['buyable']), class_=cls, attr_fields=' '.join(fields),
                          mutex=int(any(a['mutex'] for a in x['attrs'])), gtx=int(x['gtx']),
                          effect_scripts=' '.join('%s(%s%s)' % (f['code'], 'A' if f['active'] else 'P', f['lines'])
                                                  for f in x['effects']),
                          effect_lines=sum(f['lines'] or 0 for f in x['effects']), events=' '.join(events),
                          summoner=' '.join(map(str, x['summoner_spell']))))
    with open(s.DATA / 'equipment_matrix.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(erows[0]))
        w.writeheader()
        w.writerows(erows)
    lines = [r['script_lines'] for r in rows]
    scripts = json.loads((s.DATA / 'spell_scripts.json').read_text(encoding='utf-8'))
    distinct = {c for hid in fam['heroes'] for c in set(ro[hid]['scripts']) | set(ro[hid]['util_scripts'])
                if c in scripts}
    summary = dict(
        kit_distinct_scripts=len(distinct), kit_distinct_script_lines=sum(scripts[c]['lines'] for c in distinct),
        open_heroes=len(rows), benefit_ai_heroes=sum(r['benefit_ai'] for r in rows),
        pay_heroes=sum(r['pay'] for r in rows), kit_script_lines_summed_per_hero=sum(lines),
        kit_script_lines_median=statistics.median(lines), kit_script_lines_max=max(lines),
        benefit_ai_script_lines=sum(r['script_lines'] for r in rows if r['benefit_ai']),
        distinct_authoritative_primitives=len(freq), primitives_used_by_one_hero=len(fam['singleton_primitives']),
        residual_below_10_median=statistics.median(r['residual_below_10'] for r in rows),
        heroes_with_gated_families=sum(1 for r in rows if r['gated_families']),
        family_frequency=fam['family_frequency'],
        equipment_classes=dict(Counter(r['class_'] for r in erows)),
        equipment_effect_lines=sum(r['effect_lines'] for r in erows if r['buyable']),
        hero_table=ro and 'see hero_roster.json')
    (s.DATA / 'summary.json').write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(summary, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
