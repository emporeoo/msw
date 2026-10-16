"""Publish bounded, nonsecret proof summaries and retained database integrity."""
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n')


if __name__ == '__main__':
    proofs = [json.loads((OUT / name).read_text()) for name in
              ('f1_live_validation.json', 'dynamic-one-05.json', 'dynamic-pair-08.json')]
    assert all(proof['status'] == 'PASSED' for proof in proofs)
    notes = {
        'f1-pair-01': ('REJECTED_SETUP', 'Privacy overlay covered primary Accept; secondary SDK reload required relaunch.'),
        'f1-pair-02': ('PASSED', 'Early human12 movement precedes 7s layer transition; authoritative tile fanout and peer isolation passed.'),
        'dynamic-one-03': ('REJECTED_RESTORE', 'Remove passed; JSON Unicode keys did not restore the intended native building. Added byte-string conversion and native state assertion.'),
        'dynamic-one-04': ('PARTIAL', 'Restore/native agreement passed; removed gesture stopped inside the final footprint cells. Bounded Windows file-sharing retry fixed; resumed in the same run.'),
        'dynamic-one-05': ('PASSED', 'Complete native footprint crossing after removal; restoration blocks again.'),
        'dynamic-pair-06': ('REJECTED_SETUP', 'Secondary SDK flow returned to launcher; no combat. Setup exceeded capture window.'),
        'dynamic-pair-07': ('REJECTED_SETUP', 'Late privacy overlays blocked Match; no combat. Added bounded original-control helper.'),
        'dynamic-pair-08': ('PASSED', 'Both real humans cross after removal and are blocked after restore; survivor remains healthy.')}
    attempts = []
    orders = {}
    for name, (status, note) in notes.items():
        run = OUT / 'private' / name
        clients = []
        for folder in sorted(run.glob('client*')):
            path = folder / 'events.jsonl'
            if not path.exists():
                continue
            events = [json.loads(line) for line in path.read_text().splitlines()]
            controls = [dict(operation=row['operation'], sequence=row['sequence'],
                unit_guid=row['unit_guid'], position=row['position'],
                revision=row['world']['revision'], obstacle_present=27 in set(map(int, row['world']['active'])))
                for row in events if row['event'] == 'dev_collision_control']
            clients.append(dict(client=folder.name, events_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                responses=dict(Counter(row['method'] for row in events if row['event'] == 'combat_response')),
                controls=controls,
                errors=dict(Counter(row['event'] for row in events if 'error' in row['event'])),
                disconnected=any(row['event'] == 'combat_disconnected' for row in events)))
            if name in ('dynamic-one-05', 'dynamic-pair-08'):
                orders[name + '/' + folder.name] = [dict(event=row['event'],
                    operation=row.get('operation'), sequence=row.get('sequence'),
                    method=row.get('method'), timestamp_utc=row['timestamp_utc'])
                    for row in events if row['event'] in ('dev_collision_control', 'combat_disconnected')
                    or row['event'] == 'combat_response' and row['method'] in
                    ('NotifyStartGameGo', 'NotifyStartCombatVX', 'NotifySetParentTile')]
        attempts.append(dict(attempt=name, status=status, conclusion=note,
            enabled_behavior='F1 early movement' if name.startswith('f1') else 'dev present/remove/restore',
            native_source_assumptions='exact ARM64 native, explicit trace reset, known radius2 placement',
            obstacle=None if name.startswith('f1') else 27,
            expected='current peer position' if name.startswith('f1') else 'blocked, full crossing, blocked',
            movement_route='original joystick489; planned relocations excluded',
            private_evidence='private/' + name, clients=clients))
    save('attempts.json', dict(online_attempt_count=len(attempts), attempts=attempts,
        native_probe_launches_counted_separately=True))
    save('message_order.json', dict(dev_mutation_protocol=False,
        mutation_order=['stop and sample', 'explicit native/server mutation acknowledgements',
            'original NotifySetParentTile planned position', 'original joystick489',
            'authoritative12 while moving and stop', 'stopped native/rendered sample'],
        traces=orders))
    save('runtime_evidence.json', dict(status='PASSED', online_attempts=len(attempts),
        accepted_proofs=['f1-pair-02', 'dynamic-one-05', 'dynamic-pair-08'],
        proofs=proofs, no_original_destruction_gameplay=True,
        snapback_observation='bounded progress samples, correct native world and stopped residuals; no exhaustive per-render-frame reset counter'))
    if '--metadata-only' in sys.argv:
        print('Refreshed proof metadata; retained completed database snapshots')
        raise SystemExit(0)
    spec = importlib.util.spec_from_file_location('snapshot7d1', OUT.parent / 'phase6b-persistence/snapshot.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    before = json.loads((OUT / 'before-db.json').read_text())
    after = module.snapshot()
    save('after-db.json', after)
    keys = ('account_count', 'player_count', 'accounts', 'players', 'migrations')
    assert all(before[key] == after[key] for key in keys)
    save('db_integrity.json', dict(status='PASSED', account_count=after['account_count'],
        player_count=after['player_count'], accounts_profiles_timestamps_migrations_unchanged=True,
        reset=False, runtime_match_state_persisted=False))
    print('Published eight-attempt evidence and unchanged PostgreSQL2/2 integrity')
