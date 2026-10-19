"""Freeze the Phase 7I-1 scope: pin the baseline, scope document and source evidence.

Read-only over the repository; writes only ``scope_freeze.json`` in this phase folder.
Refuses to overwrite an existing freeze.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]

SOURCES = {
    'recovered-client/original/py/1a331826.py': 'gcore/systems/building_system.py',
    'recovered-client/original/py/1711d7cf.py': 'gcore/spells/tower_atk.py',
    'recovered-client/original/py/13d8d3de.py': 'gcore/spells/tower_td_atk.py',
    'recovered-client/original/py/3f1f4d42.py': 'gcore/spells/well_atk.py',
    'recovered-client/original/py/977033b8.py': 'gcore/systems/damage_system.py',
    'recovered-client/original/py/0e910edd.py': 'gcore/action/damage_action.py',
    'recovered-client/original/py/1ca998be.py': 'gcore/action/bullet_action.py',
    'recovered-client/original/py/688b555f.py': 'gcore/systems/bullet_system.py',
    'recovered-client/original/py/0861164f.py': 'gcore/notifys/bullet_notify.py',
    'recovered-client/original/py/e385eb2c.py': 'gcore/system_components/bullet_common_comp.py',
    'recovered-client/original/py/a86f7b8a.py': 'gvisual/visuals_components/bullet_visual_comp.py',
    'recovered-client/original/py/be77493e.py': 'gvisual/visuals/bullet_visual.py',
    'recovered-client/original/py/480f4d08.py': 'game_data/MapUnitSpellProto.py',
    'recovered-client/original/py/8f9ea8a0.py': 'game_data/MapUnitProto.py',
    'recovered-client/original/py/6832c884.py': 'gcore/systems/unit_system.py',
    'recovered-client/original/py/a5e7d797.py': 'gcore/systems/spell_system.py',
    'recovered-client/original/py/d52f40e4.py': 'both/consts.py',
    'recovered-client/runtime-3.23.1327/cf552240/consts2.py': 'both/consts2.py',
}

PRODUCTION = (
    'server/combat_gateway/building_entities.py',
    'server/combat_gateway/combat_damage.py',
    'server/combat_gateway/basic_attack.py',
    'server/combat_gateway/match_runtime.py',
    'server/combat_gateway/startup_data.json',
    'server/combat_gateway/lifecycle_data.json',
    'server/combat_gateway/hero_death_data.json',
)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT).decode().strip()


def main():
    target = PHASE / 'scope_freeze.json'
    if target.exists():
        raise SystemExit('scope is already frozen: ' + str(target))
    for name in SOURCES:
        assert (ROOT / name).is_file(), name
    status = git('status', '--porcelain=v1', '--untracked-files=normal')
    tracked = git('ls-files', '-z').split('\0')
    protected = {name: sha(ROOT / name) for name in tracked
                 if name.startswith('analysis/') or '/tests/' in name}
    record = dict(
        phase='7I-1',
        title='Tower combat',
        frozen_utc=datetime.now(timezone.utc).isoformat(),
        baseline_head=git('rev-parse', 'HEAD'),
        baseline_branch=git('branch', '--show-current'),
        worktree_clean_before_freeze=not status.strip(),
        scoping_sha256=sha(PHASE / 'SCOPING.md'),
        accepted_baseline=dict(phase='7H-2', label='opus-review-1',
            record_sha256=sha(ROOT / 'analysis/phase7h2-organic-hero-combat/tests-opus-review-1.json'),
            discovered=697, successful=696, expected_failure='N1',
            implementation_pins='v5'),
        baseline_reverification=dict(
            command='.venv\\Scripts\\python.exe analysis/phase7h2-organic-hero-combat/'
                    'run_tests_approved.py baseline-verify-1 --pins 5',
            discovered=697, tests_run=697, successful=696,
            expected_failures=1, failures=0, errors=0, skipped=0,
            golden_error=None, label_removed_after_verification=True,
            note='Diagnostic re-verification only; the accepted opus-review-1 record is unchanged.'),
        sources={name: dict(virtual=SOURCES[name], sha256=sha(ROOT / name)) for name in SOURCES},
        production_before={name: sha(ROOT / name) for name in PRODUCTION},
        protected_historical_paths=len(protected),
        protected=protected,
        acceptance_gates=[
            'tower_startup_and_spell_ownership',
            'target_acquisition_and_priority',
            'automatic_attacks_timing_bullet_and_damage',
            'tower_versus_human_hero',
            'human_lethal_death_and_respawn',
            'tower_damage_reception',
            'tower_destruction_lifecycle',
            'original_client_integration',
        ],
        evidence_tiers=dict(source=['CONFIRMED', 'INFERRED', 'UNKNOWN'],
            integration='host tests', live='original client'),
        supersession=dict(requested=0, authorised=0,
            policy='No additional accepted-test supersession. A new conflict stops work '
                   'and raises a proposal.'),
        exclusions=['pre_die_list protection chain', 'base destruction / KILL_BASE',
            'well_atk', 'soldier waves and AI', 'hero skill kits', 'bot AI',
            'ten-human multiplayer', 'reconnect', 'UDP/KCP', 'N1 / F2 / F4',
            'persistent settlement'],
        database_before_sha256=sha(PHASE / 'database-before.json'),
        device_backup_documents=113,
        no_commit_push_or_stage=True,
    )
    target.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(dict(scoping_sha256=record['scoping_sha256'],
        baseline_head=record['baseline_head'], sources=len(SOURCES),
        protected=len(protected), production=len(PRODUCTION)), indent=2))


if __name__ == '__main__':
    main()
