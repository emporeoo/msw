"""Read selected source literals without executing recovered modules."""
import ast
import json
import re
from baseline import ROOT, PHASE, load, sha


def derive():
    baseline = json.loads((PHASE / 'baseline.json').read_text())
    for name, row in baseline['source_hashes'].items():
        if sha(ROOT / name) != row['sha256']:
            raise ValueError('source changed: ' + name)
    old = load('h1_extract', ROOT / 'analysis/phase7h1-hero-death-respawn/extract_hero_death_data.py')
    heroes = old.reader.table('HeroUnitProto')
    startup = json.loads((ROOT / 'server/combat_gateway/startup_data.json').read_text())
    rows = {key: dict(model_radius=heroes[int(key)].get('model_radius', heroes[int(key)].get('radius', 3)))
            for key in startup['unit_templates'] if int(key) < 2000}
    const_path = ROOT / 'recovered-client/original/py/d52f40e4.py'
    tree = ast.parse(re.sub(r'(?<=\d)L\b', '', const_path.read_text(encoding='utf-8')))
    events = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'EKillEvent')
    combat_list = next(ast.literal_eval(node.value) for node in events.body
        if isinstance(node, ast.Assign) and node.targets[0].id == 'COMBAT_LIST')
    return dict(heroes=rows, kill_event_combat_list=combat_list)


if __name__ == '__main__':
    data = derive()
    raw = json.dumps(data, indent=2) + '\n'
    for path in (PHASE / 'combat_data.json', ROOT / 'server/combat_gateway/hero_combat_data.json'):
        with path.open('x', encoding='utf-8') as stream:
            stream.write(raw)
    print(raw)
