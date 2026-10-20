"""Phase 7J-0 research entry and recovered-source pins (read-only; never imports recovered code).

Writes entry.json (Git/index/runner baseline plus protected hashes) and source_hashes.json
(cited recovered modules with their P4 folded-constants overlay status). Refuses to
overwrite either record.

Usage: .venv/Scripts/python.exe -I analysis/phase7j0-native-movement/record_entry.py
"""
import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
OVERLAY = ROOT / 'dump/script-decoder/p4-folded-constants-v1'
MANIFEST = ROOT / 'analysis/research/hero-training-equipment-feasibility/p4-repair/overlay_manifest.json'
# module id -> (virtual path, role in 7J-0)
SOURCES = {
    '32acf5e0': ('gcore/systems/move_system.py', 'server AI movement update, pool read, WALK/STOP/TELE/AOI packing'),
    'd2fcdf88': ('gvisual/visuals/move_visual.py', 'client HandleAIMovement and update_all_movement consumer'),
    'ba7dd511': ('gcore/notifys/move_notify.py', 'NotifyAIMovement receiver class'),
    '2268c82d': ('both/opcode.py', 'EOPCODE.NotifyAIMovement = 6'),
    '61ccb70a': ('gcore/combat_update.py', 'CoreGameUpdateFrame order; human PosToAll path'),
    '1c5f43ae': ('gcore/systems/ai_system.py', 'soldier MovePathPoints and lane waypoint construction'),
    '85a212ac': ('gcore/bases/notify_manager.py', 'NotifyFaction routing and receive dispatch'),
    '5c357121': ('gcore/bases/notify.py', 'default pass-through UnpackParms'),
    '22ca25fa': ('gvisual/entities/visual_unit_mgr.py', 'every client unit registered in clogic'),
    '49a0d5ef': ('gcore/combat_env.py', 'server mapper MESSAGE_REMOTE and EnableSightMap(True, True)'),
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT).decode().strip()


def main():
    for name in ('entry.json', 'source_hashes.json'):
        if (PHASE / name).exists():
            raise SystemExit(name + ' already exists')
    inventory = {row['id']: row for row in json.loads((OVERLAY / 'inventory.json').read_text(encoding='utf-8'))
                 if row['corpus'] == 'original'}
    overlays = {row['id']: row for row in json.loads(MANIFEST.read_text(encoding='utf-8'))['files']
                if row['corpus'] == 'original'}
    sources = {}
    for module, (virtual, role) in SOURCES.items():
        path = ROOT / 'recovered-client/original/py' / (module + '.py')
        if module not in inventory:
            raise SystemExit('module missing from P4 inventory: ' + module)
        row = dict(sha256=sha(path), virtual=virtual, role=role, p4_inventoried=True)
        if module in overlays:
            overlay = OVERLAY / overlays[module]['overlay']
            if sha(overlay) != overlays[module]['overlay_sha256']:
                raise SystemExit('P4 overlay hash mismatch: ' + module)
            row.update(p4_overlay=str(overlay.relative_to(ROOT)).replace('\\', '/'),
                       p4_overlay_sha256=sha(overlay),
                       p4_note='overlay differs only at hero-waypoint offset lists (lines 1075-1076) '
                               'and line 2036; no cited 7J-0 line changes' if module == '1c5f43ae'
                               else 'overlay differs; re-verify cited lines')
        else:
            row.update(p4_overlay=None, p4_note='no folded site; published source used')
        sources['recovered-client/original/py/%s.py' % module] = row
    names = [n for n in git('ls-files', '-z').split('\0') if n and (ROOT / n).is_file()]
    hashes = {n: sha(ROOT / n) for n in names}
    eq1 = importlib.util.spec_from_file_location('eq1_preflight', ROOT / 'analysis/phase-eq1-equipment-core/preflight.py')
    runner_state = 'unknown'
    try:
        module = importlib.util.module_from_spec(eq1)
        eq1.loader.exec_module(module)
        module.verify()
        runner_state = 'EQ-1 preflight.verify passes'
    except ValueError as error:
        runner_state = 'EQ-1 preflight.verify refuses: ' + str(error)
    record = dict(
        phase='7J-0 research/scoping (Opus); not an implementation entry',
        head=git('rev-parse', 'HEAD'), branch=git('branch', '--show-current'),
        upstream=git('rev-parse', '@{u}'),
        status=git('status', '--porcelain=v1', '--untracked-files=all'),
        index=git('diff', '--cached', '--name-only'),
        eq1_commit=git('log', '-1', '--format=%H %s', 'HEAD'),
        latest_runner='analysis/phase-eq1-equipment-core/run_tests.py',
        latest_runner_state=runner_state,
        tracked_files=len(hashes),
        protected={n: h for n, h in hashes.items()
                   if n.startswith(('analysis/', 'tools/')) or '/tests/' in n},
        production={n: h for n, h in hashes.items() if n.startswith('server/') and '/tests/' not in n},
        database='not started or queried by this research task',
        device='no device, emulator, adb or live client activity in this research task')
    (PHASE / 'entry.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    (PHASE / 'source_hashes.json').write_text(json.dumps(sources, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(head=record['head'], protected=len(record['protected']),
                          production=len(record['production']), runner=runner_state,
                          sources=len(sources))))


if __name__ == '__main__':
    main()
