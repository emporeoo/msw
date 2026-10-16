"""Inspect installed literal config without importing recovered game modules."""
import importlib.util
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
spec = importlib.util.spec_from_file_location('tables', OUT.parent / 'phase7a-match-handoff/extract_modes.py')
tables = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tables)


def table(suffix):
    row = next(r for r in json.loads((OUT / 'source_evidence.json').read_text())
               if r['virtual_filename'].replace('\\', '/').endswith('/' + suffix))
    return tables.literals(ROOT / row['source_path'])


if __name__ == '__main__':
    targets = [('game_data/MatchIdProto.py', 6), ('game_data/MapHeroSelectProto.py', 'aitrain'),
               ('game_data/MapRuleProto.py', 'sync_5v5_basic_com'),
               ('game_data/MapInfoProto.py', 'pvp_5v5_match_pre_com'), ('game_data/AIMapProto.py', 6)]
    result = {name: tables.expanded(table(name), key) for name, key in targets}
    hero_lists = table('game_data/MapHeroListProto.py')
    open_heroes = set(table('game_data/OpenHeroProto.py')['openhero']['heroes'])
    pool = sorted(set(hero_lists['allhero']['heroes']) & open_heroes)
    excluded = set(hero_lists['pay_hero_list']['heroes']) & open_heroes
    catalogue = dict(select_hero_pool=pool, own_hero_dict={h: 0 for h in pool if h not in excluded},
                     ai_hero_pool=sorted(set(hero_lists['benefitaihero']['heroes']) & set(pool)),
                     source='installed MapHeroSelectProto aitrain -> test -> default; BaseSelectHero.InitSelectOwnHeros SET',
                     persisted=False)
    (ROOT / 'server/combat_gateway/hero_catalogue.json').write_text(json.dumps(catalogue, indent=2) + '\n')
    (OUT / 'private/config.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result, ensure_ascii=True))
