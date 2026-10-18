"""Offline replay of the watcher defect; never releases proofs to a live gateway."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

OUT = Path(__file__).resolve().parent
PRIVATE = OUT.parent / 'private/continuation'


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == '__main__':
    destination = OUT / 'watcher_fix_validation.json'
    assert not destination.exists()
    source = PRIVATE / 'guest2'
    runtime = source / 'final-runtime.txt'
    epoch = (PRIVATE / 'device-login2/epoch.txt').read_text().strip()
    old_path, new_path = OUT / 'guest_proofs_pre_player_filter.py', OUT / 'guest_proofs.py'
    old, new = load(old_path, 'old_watcher'), load(new_path, 'fixed_watcher')
    with TemporaryDirectory(dir=PRIVATE) as folder:
        root = Path(folder).resolve()
        assert root.is_relative_to(PRIVATE.resolve())
        run = root / 'offline-replay'
        run.mkdir()
        for name in ('live_response.json', 'live_create_entity.json', 'live_become_player.json'):
            shutil.copyfile(source / name, run / name)
        old.PRIVATE = new.PRIVATE = root
        try:
            old.derive(run, runtime.read_text(errors='replace'), epoch)
        except ValueError as error:
            old_error = str(error)
        else:
            raise AssertionError('original defect did not reproduce')
        assert old_error == 'unexpected created account registry'
        stages = new.derive(run, runtime.read_text(errors='replace'), epoch)
        assert set(stages) == {'connected', 'created', 'promoted', 'guest-online'}
        assert stages['created']['class_name'] == 'AccountAvatar'
        assert stages['guest-online']['sdk_identity_absent']
        destination.write_text(json.dumps(dict(
            evidence_tier='offline replay of preserved live observation; no new live proof',
            old_error=old_error, corrected_stages=sorted(stages),
            original_player_online_observed=True, original_hall_start_observed=True,
            stable_hall_duration_proven=False, L0_passed=False,
            no_proof_files_written=True, fresh_live_retry_required=True,
            source_runtime_sha256=hashlib.sha256(runtime.read_bytes()).hexdigest(),
            old_watcher_sha256=hashlib.sha256(old_path.read_bytes()).hexdigest(),
            corrected_watcher_sha256=hashlib.sha256(new_path.read_bytes()).hexdigest()), indent=2)+'\n')
    print('Original defect reproduced; corrected predicates pass offline; L0 remains unpassed')
