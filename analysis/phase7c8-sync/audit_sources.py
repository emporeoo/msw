"""Resolve active archive modules before trusting reconstructed source contracts."""
import importlib.util
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
spec = importlib.util.spec_from_file_location('active_archive_audit', OUT.parent / 'phase6a-hall-bootstrap/audit_sources.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
audit.OUT = OUT

if __name__ == '__main__':
    manifest = json.loads((ROOT / 'recovered-client/original_manifest.json').read_text())['inputs']
    suffixes = ('gcore/systems/combat_system.py', 'gcore/combat_update.py', 'gcore/notifys/game_notify.py',
        'gcore/notifys/visual_notify.py', 'gcore/notifys/move_notify.py', 'gcore/bases/notify_manager.py',
        'gcore/systems/unit_system.py', 'gvisual/visual_update.py', 'gvisual/visuals/input_visual.py',
        'gvisual/visuals/move_visual.py', 'gcore/systems/move_system.py', 'gcore/components/mod_comp.py',
        'gcore/bases/mod_data.py', 'gcore/systems/ai_system.py', 'gcore/systems/damage_system.py',
        'gcore/systems/spell_system.py', 'gcore/systems/building_system.py', 'gcore/combat_env.py',
        'gcore/maps/components/map_spawn_component.py', 'gcore/entities/combat_game.py')
    stems = [key.removesuffix('.bin') for key, row in manifest.items()
             if any(row['virtual_filename'].replace('\\', '/').endswith('/' + name) for name in suffixes)]
    assert len(stems) == len(suffixes), (len(stems), len(suffixes))
    stems.extend(('01913d0a', '077c2662', 'd52f40e4', 'cf552240', 'cce81169',
                  '3bf1b4b8', '419d053a', '6618fc92', 'd05580fa'))
    sys.argv = [sys.argv[0], *stems]
    audit.main()
