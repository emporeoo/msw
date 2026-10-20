"""Verify restored device records, retained database rows and historical contracts."""
import argparse
import json
from pathlib import Path
import subprocess

import preflight

PHASE, ROOT = preflight.PHASE, preflight.ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label')
    args = parser.parse_args()
    target = PHASE / ('integrity-' + args.label + '.json')
    if target.exists():
        raise ValueError('fresh integrity label required')
    entry = preflight.verify()
    before = json.loads((PHASE / 'database-before.json').read_text())
    after = preflight.database()
    if before != after:
        raise ValueError('retained database rows changed')
    device = sorted((PHASE / 'live').glob('device_integrity-attempt-*.json'))
    records = [json.loads(path.read_text()) for path in device]
    fields = ('document_hashes_identical', 'neox_identical', 'apk_obb_native_identical',
              'npks_identical', 'guest_unchanged', 'client_stopped', 'generated_overlay_removed')
    if not records or not all(row['document_count'] == 113 and all(row[key] for key in fields)
                              for row in records):
        raise ValueError('device restoration record missing or failed')
    inventories = list((PHASE / 'private').glob('completion-client*/documents-before.json'))
    inventories += list((PHASE / 'private').glob('native-client*/documents-before.json'))
    values = [json.loads(path.read_text()) for path in inventories]
    if not values or not all(value == values[0] for value in values):
        raise ValueError('fresh device backups differ')
    golden = preflight.load('j1_final_wave_golden', PHASE / 'golden_wave.py').verify()
    index = subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=ROOT).decode().strip()
    if index:
        raise ValueError('index changed')
    row = dict(verdict='PASS', head=entry['head'], index_empty=True,
        protected_paths_verified=len(entry['protected']), preserved_7j0_files=len(entry['j0_files']),
        source_manifests_verified=['source_hashes.json', 'soldier_source_hashes.json',
                                  'projectile_source_hashes.json', 'packet_source_hashes.json'],
        device_sessions_restored=len(records), documents_per_session=113,
        device_records=[path.relative_to(PHASE).as_posix() for path in device],
        fresh_backup_inventories_identical=len(values), retained_guest_unchanged=True,
        retained_database_rows_identical=True, database_before=before, database_after=after,
        database_reset=False, golden=golden, production_sha256={name: preflight.sha(ROOT / name)
            for name in preflight.supersessions()}, stage_commit_push_performed=False)
    target.write_text(json.dumps(row, indent=2) + '\n')
    print(json.dumps({key: row[key] for key in ('verdict', 'device_sessions_restored',
        'retained_guest_unchanged', 'retained_database_rows_identical', 'index_empty')}))


if __name__ == '__main__':
    main()
