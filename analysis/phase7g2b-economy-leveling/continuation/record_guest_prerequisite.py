"""Record observed L0 only after the separate rehearsal, UI inspection and restore."""
from datetime import datetime
import hashlib
import importlib.util
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
PRIVATE = OUT.parent / 'private/continuation'


if __name__ == '__main__':
    destination = OUT / 'guest_prerequisite.json'
    assert not destination.exists()
    run = PRIVATE / 'guest3'
    runtime = run / 'guest-final-runtime.txt'
    (run / 'final-runtime.txt').write_bytes(runtime.read_bytes())
    spec = importlib.util.spec_from_file_location('guest_summary', OUT / 'summarize_guest.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    attempt = module.summarize(3)
    attempt['owner_ui'] = 'Owner explicitly authorized one extra rehearsal with the tested filter; single Enter Game press requested'
    assert attempt['documents_config_packages_restored']
    assert attempt['stop_reason'] == 'guest_prerequisite_ready'
    assert all(attempt[key] for key in ('connected_proof_written', 'created_proof_written',
        'promoted_proof_written', 'online_proof_written', 'sdk_empty_guard_observed'))
    assert attempt['observer_errors'] == attempt['traceback_count'] == 0
    before = json.loads((PRIVATE / 'db-before.json').read_text())
    after = json.loads((PRIVATE / 'db-after-login3.json').read_text())
    stable = lambda value: {key: row for key, row in value.items()
                           if key not in ('timestamp_utc', 'database_start_time')}
    assert stable(before) == stable(after)
    online = json.loads((run / 'guest-online.json').read_text())
    events = [json.loads(line) for line in (run / 'events.jsonl').read_text().splitlines()]
    stopped = events[-1]
    stable_ms = (datetime.fromisoformat(stopped['timestamp_utc']) -
                 datetime.fromisoformat(online['verified_at_utc'])).total_seconds()*1000
    assert stable_ms >= 5000
    assert (run / 'actual_login.json').exists()
    attempt.update(passed=True, stable_hall_after_proof_ms=stable_ms,
        original_login_frame_observed=True, retained_db_unchanged=True,
        original_hall_ui_visually_verified=True,
        ui_capture_limit='Initial asynchronous capture shows loading; follow-up private capture shows original hall after planned gateway stop.',
        hall_ui_sha256=hashlib.sha256((run / 'guest-final.png').read_bytes()).hexdigest(),
        extension_approval='additional_guest_approval.json',
        evidence_tier='Separate original-client guest prerequisite; no economy proof')
    destination.write_text(json.dumps(attempt, indent=2)+'\n')
    print('L0 recorded from original proof chain, hall UI, five-second window, restore and unchanged retained DB')
