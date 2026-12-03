"""Extract source ordinary-attack data for the common_close_atk heroes with pinned kit data.

Reads the already-promoted pinned ``kit_data/<hero>.json`` and ``roster_data.json``; no
recovered Python is executed and no proprietary asset is modified.
"""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
KIT_DATA = ROOT / 'analysis/phase7k0-kit-contract/kit_data'
ROSTER = ROOT / 'server/combat_gateway/roster_data.json'
ATTACKS = ROOT / 'analysis/phase7k2-roster-shell/attack_dependencies_sol2.json'
TARGET = HERE / 'roster_attack_data.json'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def derive():
    roster = json.loads(ROSTER.read_text())
    ledger = json.loads(ATTACKS.read_text())
    rows = {}
    for hero_id, entry in sorted(ledger['heroes'].items()):
        if entry['category'] != 'common_close':
            continue
        path = KIT_DATA / (hero_id + '.json')
        if not path.exists():
            continue
        kit = json.loads(path.read_text())
        hero = kit['hero']
        atk1 = hero.get('atk1')
        if atk1 is None or str(atk1) not in kit['spells']:
            continue
        spell = kit['spells'][str(atk1)]
        if spell.get('code') != 'common_close_atk':
            continue
        model_key = str(kit['animation'].keys().__iter__().__next__()) if kit.get('animation') else None
        anims = kit['animation'][model_key]['anims'] if model_key else []
        by_name = {row['name']: row for row in anims}
        names = entry['variants'][0]['animations']
        if any(name not in by_name for name in names):
            continue
        events = {name: {event: value for _, event, value, _ in by_name[name]['events']}
                  for name in names}
        rows[hero_id] = dict(
            hero_id=int(hero_id), model_id=int(model_key) if model_key else None,
            atk1=int(atk1), code=spell['code'], distance=spell['distance'],
            anim_name=spell.get('anim_name'), animations=names,
            lengths={name: by_name[name]['len'] for name in names}, events=events,
            damage=spell['damage'],
            attr=roster['heroes'][hero_id]['attr']['org'],
            atk_speed_pct=roster['heroes'][hero_id]['attr']['pct'].get('atk_speed', 0),
            growth=roster['heroes'][hero_id]['growth'],
            model_radius=roster['heroes'][hero_id]['model_radius'],
            res_type=roster['heroes'][hero_id]['res_type'],
            spell=spell,
            source=dict(kit_data=sha(path)))
    return dict(
        classification='CONFIRMED pinned source attack rows; not an attack consumer or K0 acceptance',
        boundary='common_close_atk heroes with pinned kit_data only; no ranged/custom module, '
                 'no projectile, no native geometry, no live allowlist',
        attacks=ATTACKS.relative_to(ROOT).as_posix(), roster=ROSTER.relative_to(ROOT).as_posix(),
        heroes={k: v for k, v in sorted(rows.items(), key=lambda item: int(item[0]))})


if __name__ == '__main__':
    value = derive()
    data = (json.dumps(value, indent=1, sort_keys=True) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == data
    else:
        with TARGET.open('xb') as stream:
            stream.write(data)
    print('Extracted %d common-close ordinary attack rows' % len(value['heroes']))
