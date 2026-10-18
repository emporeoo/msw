"""Closure DB guard: snapshot before/after the suite, never reset, restore initial state."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
PRIVATE = OUT.parent / 'private/closure'
sys.path.insert(0, str(ROOT))
from server.persistence import dev_db

VOLATILE = ('timestamp_utc', 'database_start_time')


def snapshot():
    spec = importlib.util.spec_from_file_location('guest_snapshot', ROOT / 'analysis/phase6b-persistence/snapshot.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.snapshot()


def before(label):
    PRIVATE.mkdir(parents=True, exist_ok=True)
    path = PRIVATE / ('db-before-' + label + '.json')
    if path.exists():
        raise ValueError('fresh label required')
    was_running = dev_db.running()
    dev_db.start()
    data = dict(snapshot(), initially_running=was_running)
    path.write_text(json.dumps(data, indent=2) + '\n')
    print(json.dumps(dict(initially_running=was_running, accounts=data['account_count'],
                          players=data['player_count'])))


def after(label):
    first = json.loads((PRIVATE / ('db-before-' + label + '.json')).read_text())
    destination = OUT / ('db_integrity-' + label + '.json')
    if destination.exists():
        raise ValueError('fresh label required')
    data = snapshot()
    (PRIVATE / ('db-after-' + label + '.json')).write_text(json.dumps(data, indent=2) + '\n')
    stable = lambda value: {key: row for key, row in value.items()
                           if key not in VOLATILE and key != 'initially_running'}
    equal = stable(first) == stable(data)
    if not first['initially_running']:
        dev_db.command('pg_ctl', '-D', dev_db.DATA, '-w', '-m', 'fast', 'stop')
    record = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), label=label, unchanged=equal,
        account_count=data['account_count'], player_count=data['player_count'],
        initial_running=first['initially_running'], running_now=dev_db.running(), reset=False)
    destination.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record))
    if not equal or record['running_now'] != first['initially_running']:
        raise SystemExit(1)


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('before', 'after'):
        raise SystemExit('usage: db_check.py before|after LABEL')
    {'before': before, 'after': after}[sys.argv[1]](sys.argv[2])
