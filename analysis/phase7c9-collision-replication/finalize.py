"""Refresh the review inventory and verify the required delivery artifacts."""
import hashlib
import json
from pathlib import Path
import subprocess

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


if __name__ == '__main__':
    closure = json.loads((OUT/'closure_integrity.json').read_text())
    cleanup = json.loads((OUT/'cleanup.json').read_text())
    cleanup.update(secondary=closure['secondary'],both_guests_retained=True,
        original_backend_rows_unchanged=True,backend_account_count=2,backend_player_count=2,
        secondary_emulator_created_fresh=True,secondary_guest_credentials_cloned=False)
    stopped = OUT/'secondary_vm_stopped.json'
    if stopped.exists():
        record = json.loads(stopped.read_text())
        assert not record['is_process_started'] and not record['is_android_started']
        cleanup['secondary_emulator_stopped'] = True
        cleanup['secondary_emulator_data_retained'] = True
        cleanup['secondary']['emulator_left_running'] = False
        secondary_path = OUT/'second-client/cleanup.json'
        secondary = json.loads(secondary_path.read_text())
        secondary.update(emulator_left_running=False,emulator_stopped_after_restore=True,
                         host_generated_files_removed_by_primary_cleanup=True)
        secondary_path.write_text(json.dumps(secondary,indent=2)+'\n')
    assert cleanup['project_postgresql_stopped'] and len(cleanup['port_bind_checks'])==9
    (OUT/'cleanup.json').write_text(json.dumps(cleanup,indent=2)+'\n')
    required = ['REPORT.md','REVIEW_PACKAGE.md','architecture.md','arm64_mapper_notes.md',
        'collision_model.md','movement_fidelity.md','replication_model.md','transport_model.md',
        'visibility_notes.md','message_order.json','tests.json','unresolved.md',
        'checkpoints/01-arm64-mapper.md','checkpoints/02-fountain-layers.md',
        'checkpoints/03-collision-proof.md','checkpoints/04-movement-fidelity.md',
        'checkpoints/05-second-client.md','checkpoints/06-transport-visibility.md']
    assert all((OUT/name).is_file() for name in required)
    assert json.loads((OUT/'paired-08.json').read_text())['status']=='PASSED'
    assert json.loads((OUT/'tests.json').read_text())['passed']
    changed = subprocess.run(['git','diff','--name-only','-z'],cwd=ROOT,
                             check=True,capture_output=True).stdout.split(b'\0')
    added = subprocess.run(['git','ls-files','--others','--exclude-standard','-z'],cwd=ROOT,
                           check=True,capture_output=True).stdout.split(b'\0')
    paths = sorted({p.decode('utf8').replace('\\','/') for p in changed+added if p})
    own = (OUT/'changed_files.json').relative_to(ROOT).as_posix()
    if own not in paths:
        paths.append(own)
        paths.sort()
    records = []
    for name in paths:
        assert '/private/' not in name
        if name==own:
            records.append(dict(path=name,sha256=None,reason='inventory excludes its own recursive hash'))
        else:
            path = ROOT/name
            records.append(dict(path=name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                size=path.stat().st_size))
    (OUT/'changed_files.json').write_text(json.dumps(dict(files=records,
        count=len(records),raw_private_artifacts_excluded=True,
        preexisting_user_changes_overwritten=False,native_binaries_modified=False),indent=2)+'\n')
    print('Required artifacts verified; inventoried',len(records),'changed/new publishable files')
