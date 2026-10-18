"""Opus review F2: re-evaluate the published creation-schema flag with the AccountAvatar filter.

Reads only the hash-gated private guest logs already summarized in guest_attempts.json and
guest_prerequisite.json. Neither record is rewritten; a separate sanitized record is written.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
PRIVATE = OUT.parent / 'private/continuation'


def recorded_hashes():
    attempts = {row['attempt']: row for row in json.loads((OUT / 'guest_attempts.json').read_text())['attempts']}
    attempts[3] = json.loads((OUT / 'guest_prerequisite.json').read_text())
    return attempts


def check(number, published):
    run = PRIVATE / ('guest' + str(number))
    log_path = run / 'final-runtime.txt'
    if hashlib.sha256(log_path.read_bytes()).hexdigest() != published['raw_evidence_sha256']['final-runtime.txt']:
        raise ValueError('private log differs from the published raw evidence hash')
    epoch = (PRIVATE / ('device-login' + str(number)) / 'epoch.txt').read_text().strip()
    fresh = log_path.read_text(errors='replace').rsplit('PHASE7G2B_EPOCH ' + epoch, 1)[1]
    records = [json.loads(line.split('PHASE5D_JSON ', 1)[1])
               for line in fresh.splitlines() if 'PHASE5D_JSON ' in line]
    created = [row for row in records if row['event'] == 'account_created']
    account = [row for row in created if row.get('class_name') == 'AccountAvatar']
    valid = lambda row: (row['received_seq'] == 1 and row['proxy_stub_matches']
                         and row['proxy_owner_matches'])
    return dict(attempt=number,
        published_client_creation_schema_valid=published['client_creation_schema_valid'],
        created_rows_by_class={row.get('class_name'): row['received_seq'] for row in created},
        account_avatar_rows=len(account),
        account_avatar_schema_valid=len(account) == 1 and valid(account[0]),
        other_rows_are_player_avatar=all(row.get('class_name') == 'PlayerAvatar'
                                         for row in created if row not in account))


if __name__ == '__main__':
    destination = OUT / 'opus_l0_schema_recheck.json'
    assert not destination.exists()
    published = recorded_hashes()
    rows = [check(number, published[number]) for number in (2, 3)]
    destination.write_text(json.dumps(dict(
        timestamp_utc=datetime.now(timezone.utc).isoformat(), finding='FINAL_REVIEW F2',
        cause='summarize_guest.py counts PlayerAvatar account_created rows (same filter defect as the pre-fix watcher)',
        records_rewritten=False, attempts=rows,
        conclusion='Published false flags are a summarizer artifact when the AccountAvatar row is valid and the only other row is PlayerAvatar'),
        indent=2) + '\n')
    print(json.dumps(rows, indent=2))
