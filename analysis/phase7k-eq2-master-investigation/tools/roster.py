"""Hero roster -> spell-id closure -> script inventory (restricted literal reads only)."""
import json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import srcview as s


def merged(kind):
    out, src = {}, {}
    for m in sorted(k for k in set(s.BASE) | set(s.ACTIVE_MAP) if re.match(r'game_data/\w*%s\.py$' % kind, k)):
        t, p, tier, h = s.table(m)
        for k, v in t.items():
            out[k] = v
            src[k] = m
        src.setdefault('_tables', []).append(dict(virtual=m, path=p, tier=tier, sha256=h, rows=len(t)))
    return out, src


def ids_in(value):
    """Integer ids nested anywhere in a proto value (used for closure candidates only)."""
    if isinstance(value, bool):
        return
    if isinstance(value, int):
        yield value
    elif isinstance(value, (list, tuple)):
        for x in value:
            yield from ids_in(x)
    elif isinstance(value, dict):
        for x in value.values():
            yield from ids_in(x)


SPELL_LINK_KEYS = ('next_learn_spell', 'switch_id', 'change_spell_id', 'server_check_spell_id',
                   'can_parallel_spell_ids', 'gather_spl')


def closure(roots, spells):
    seen, todo = set(), [r for r in roots if r]
    while todo:
        i = todo.pop()
        if i in seen or i not in spells:
            continue
        seen.add(i)
        p = spells[i]
        for k in SPELL_LINK_KEYS:
            if k in p:
                todo.extend(x for x in ids_in(p[k]) if x in spells)
        if '_base_id' in p and p['_base_id'] in spells:
            pass  # inheritance parent is data only; not an executable link
    return seen


def main():
    spells, ssrc = merged('SpellProto')
    buffs, bsrc = merged('BuffProto')
    heroes, hp, htier, hsha = s.table('game_data/HeroUnitProto.py')
    opn = s.table('game_data/OpenHeroProto.py')[0]
    scripts = json.loads((s.DATA / 'spell_scripts.json').read_text(encoding='utf-8'))
    # script-to-script references: an import of a sibling spells module, or a code string
    roster = {}
    for hid, h in sorted(heroes.items()):
        slots = {k: h.get(k) for k in ('atk1', 'spl1', 'spl2', 'spl3', 'spl4', 'splp')}
        extra = list(ids_in(h.get('spells'))) + list(ids_in(h.get('switch_spell_list')))
        ids = closure([v for v in slots.values() if v] + extra, spells)
        codes = Counter(spells[i].get('code') for i in ids)
        script_names = sorted(c for c in codes if c)
        # util modules imported by the hero's scripts
        utils = set()
        for c in script_names:
            for imp in scripts.get(c, {}).get('imports', []):
                if imp.split('.')[0] in scripts:
                    utils.add(imp.split('.')[0])
        buff_ids = set()
        for i in ids:
            buff_ids.update(x for x in ids_in(spells[i].get('buff_id')) if x in buffs)
        roster[hid] = dict(
            name=h.get('name'), pinyin=h.get('pingyin_name'), is_phy=h.get('is_phy'),
            team_role=h.get('team_role'), slots=slots, extra_spell_ids=extra,
            spell_ids=sorted(ids), spell_rows=len(ids), scripts=script_names,
            util_scripts=sorted(utils - set(script_names)),
            missing_scripts=sorted(c for c in script_names if c not in scripts),
            buff_ids=sorted(buff_ids),
            buff_codes=sorted(set(str(buffs[b].get('code')) for b in buff_ids if buffs[b].get('code'))),
            infinite_buffs=list(ids_in(h.get('infinite_buffs'))),
            lines=sum(scripts.get(c, {}).get('lines', 0) for c in set(script_names) | utils))
    out = dict(
        hero_table=dict(path=hp, tier=htier, sha256=hsha, rows=len(heroes)),
        open_hero=dict((k, dict(heroes=list(ids_in(v.get('heroes'))), disable=list(ids_in(v.get('disable')))))
                       for k, v in opn.items()),
        spell_tables=ssrc['_tables'], buff_tables=bsrc['_tables'],
        spell_rows=len(spells), buff_rows=len(buffs), roster=roster)
    (s.DATA / 'hero_roster.json').write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str),
                                             encoding='utf-8')
    print(len(roster), len(spells), len(buffs))


if __name__ == '__main__':
    main()
