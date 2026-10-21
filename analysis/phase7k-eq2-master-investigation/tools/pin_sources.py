"""Pin every recovered/active source this investigation cites to its resolved path and SHA-256."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import srcview as s  # noqa: E402

CITED = (
    # data tables
    'game_data/HeroUnitProto.py', 'game_data/OpenHeroProto.py', 'game_data/MapHeroListProto.py',
    'game_data/MapHeroSelectProto.py', 'game_data/MatchIdProto.py', 'game_data/MapInfoProto.py',
    'game_data/HeroSpellProto.py', 'game_data/SummonerProto.py', 'game_data/TalentProto.py',
    'game_data/TalentDefaultConfigProto.py', 'game_data/TalentSlotProto.py', 'game_data/EquipProto.py',
    'game_data/AttrProto.py', 'game_data/equipSpellProto.py', 'game_data/equipBuffProto.py',
    'game_data/AnimSkDataProto.py', 'game_data/AIHeroParamProto.py', 'game_data/AISplParamProto.py',
    'game_data/UBAISplParamProto.py', 'game_data/proto_list.py', 'game_data_langs/en/HeroUnitProto.py',
    'game_data_langs/en/EquipProto.py',
    # loader and constants
    'both/data_consts.py', 'both/consts.py', 'both/opcode.py', 'both/data/data_main.py',
    'both/data/data_components/spell_comp.py', 'both/data/data_components/equip_comp.py',
    # execution model
    'gcore/combat_env.py', 'gvisual/visual_env.py', 'gcore/bases/notify.py', 'gcore/bases/notify_manager.py',
    'gcore/action_env.py',
    # engine subsystems
    'gcore/systems/spell_system.py', 'gcore/components/spell_comp.py', 'gcore/entities/spell.py',
    'gcore/systems/damage_system.py', 'gcore/action/damage_action.py', 'gcore/systems/buff_system.py',
    'gcore/components/buff_comp.py', 'gcore/entities/buff.py', 'gcore/systems/buff_cb_system.py',
    'gcore/systems/mod_system.py', 'gcore/bases/mod_data.py', 'gcore/components/mod_comp.py',
    'gcore/events/attr_trigger.py', 'gcore/systems/select_system.py', 'gcore/systems/bullet_system.py',
    'gcore/entities/bullet.py', 'gcore/system_components/bullet_mapper_comp.py', 'gcore/systems/move_system.py',
    'gcore/entities/force_move.py', 'gcore/action/move_action.py', 'gcore/systems/trigger_system.py',
    'gcore/systems/obstacle_system.py', 'gcore/systems/equip_system.py', 'gcore/components/equip_comp.py',
    'gcore/systems/unit_system.py', 'gcore/entities/combat_member.py', 'gcore/entities/actor.py',
    'gcore/systems/talent_system.py', 'gcore/notifys/visual_notify.py', 'gcore/notifys/move_notify.py',
    'gcore/notifys/unit_notify.py',
    # worked examples
    'gcore/spells/meiguoduizhang_spl1.py', 'gcore/spells/meiguoduizhang_spl2.py',
    'gcore/spells/meiguoduizhang_spl3.py', 'gcore/spells/meiguoduizhang_passive.py',
    'gcore/spells/meiguoduizhang_shield_util.py', 'gcore/spells/common_close_atk.py',
    'gcore/spells/common_ranged_atk.py', 'gcore/spells/common_town_portal.py', 'gcore/spells/eqp_dianjin.py',
    'gcore/spells/eqp_zhongshang1_passive.py', 'gcore/spells/summoner_shanxian.py',
    'gcore/spells/summoner_zhiliao.py',
)
EXTRA = ('analysis/phase7i1-tower-combat/extract_tower_data.py',
         'analysis/runtime-alignment/updated_script_diff.json',
         'dev-overrides/src/practice_observe.py')


def main():
    out = {}
    for v in CITED:
        path, tier = s.resolve(v)
        if path is None:
            raise SystemExit('unresolved cited source: ' + v)
        out[v] = dict(path=str(path.relative_to(s.ROOT)).replace('\\', '/'), tier=tier, sha256=s.sha(path))
    for p in EXTRA:
        out[p] = dict(path=p, tier='project', sha256=s.sha(s.ROOT / p))
    scripts = json.loads((s.DATA / 'spell_scripts.json').read_text(encoding='utf-8'))
    res = dict(note='Resolution: active-1327 overlay > base-p4 > base. Every scanned spell script is pinned '
                    'individually in data/spell_scripts.json (sha256 field).',
               scanned_spell_scripts=len(scripts),
               scanned_active_overlay_scripts=sum(1 for x in scripts.values() if x['tier'] == 'active-1327'),
               cited=out)
    (s.PHASE / 'source_hashes.json').write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8')
    print(len(out), 'pinned')


if __name__ == '__main__':
    main()
