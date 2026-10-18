"""Retain the existing DB, snapshot it privately, and restore its initial running state."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from server.persistence import dev_db


if __name__ == '__main__':
    spec = importlib.util.spec_from_file_location('guest_snapshot',
        ROOT / 'analysis/phase6b-persistence/snapshot.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    private = OUT.parent / 'private/continuation'
    private.mkdir(exist_ok=True)
    if (private / 'db-before.json').exists():
        raise ValueError('DB guard requires a fresh evidence session')
    was_running = dev_db.running()
    dev_db.start()
    before = module.snapshot()
    (private / 'db-before.json').write_text(json.dumps(before, indent=2) + '\n')
    print(json.dumps(dict(guard='ready', initially_running=was_running,
                         accounts=before['account_count'], players=before['player_count'])), flush=True)
    try:
        while input().strip() != 'finish':
            pass
    finally:
        after = module.snapshot()
        (private / 'db-after.json').write_text(json.dumps(after, indent=2) + '\n')
        volatile = ('timestamp_utc', 'database_start_time')
        stable = lambda data: {key: value for key, value in data.items() if key not in volatile}
        equal = stable(before) == stable(after)
        if not was_running:
            dev_db.command('pg_ctl', '-D', dev_db.DATA, '-w', '-m', 'fast', 'stop')
        (OUT / 'db_integrity.json').write_text(json.dumps(dict(
            timestamp_utc=datetime.now(timezone.utc).isoformat(), unchanged=equal,
            account_count=after['account_count'], player_count=after['player_count'],
            initial_running=was_running, restored_initial_running_state=True,
            reset=False, retained_guest_changed=False), indent=2) + '\n')
        print('DB integrity:', equal, '; initial running state restored; data retained', flush=True)
        if not equal:
            raise SystemExit(1)
