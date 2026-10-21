"""Independent agreement with the three accepted 1001 data contracts."""
import json
import sys
from phase import PHASE,ROOT,sha
from extract import encoded
import source as s


def derive():
    paths={n:ROOT/'server/combat_gateway'/n for n in ['basic_attack_data.json','hero_combat_data.json','economy_data.json']}
    basic,combat,economy=[json.loads(p.read_text(encoding='utf-8')) for p in paths.values()]
    kit=json.loads((PHASE/'kit_data/1001.json').read_text(encoding='utf-8'));hero=kit['hero'];accepted=economy['heroes']['1001']
    attr=dict(hero['attr']);pct=attr.pop('atk_speed_pct')
    spell=kit['spells']['100101'];anims=kit['animation'][str(hero['model_id'])]['anims']
    checks=dict(attack_damage=hero['attr']['atk_damage']==basic['attack_damage'],
        attack_speed=hero['attr']['atk_speed']*(1+pct)==basic['attack_speed'],
        attack_distance=s.scalar(spell['distance'],0)==basic['distance'],
        hero_radius=hero['model_radius']==combat['heroes']['1001']['model_radius'],
        base_attributes=attr==accepted['attr']['org'] and pct==accepted['attr']['pct']['atk_speed'],
        growth=all(s.scalar(hero['lv'][name],level)==c*(economy['level_growth']['offset']+economy['level_growth']['slope']*(2*level-3)) for name,c in accepted['growth'].items() for level in range(1,19)),
        learn_chain=all(hero[slot]==v['spell_id'] and all(kit['spells'][str(hero[slot])].get(k)==v[k] for k in ['need_lv','next_learn_spell']) for slot,v in accepted['spells'].items()),
        attack_animation_events=all({ev[1]:ev[2] for ev in next(a for a in anims if a['name']==name)['events']}==events for name,events in basic['animations'].items()))
    assert all(checks.values()),checks
    return dict(checks=checks,passed=True,inputs={n:sha(p) for n,p in paths.items()},
        note='basic_attack_data.model_radius=2.5 is the old victim fixture radius, not the hero radius; hero_combat_data owns that contract.')


if __name__=='__main__':
    raw=encoded(derive());p=PHASE/'accepted_data_comparison.json'
    if '--check' in sys.argv:assert p.read_bytes()==raw
    else:p.write_bytes(raw)
    print('8 accepted 1001 comparisons passed')
