"""Check every publishable file against both real guests, DB credentials and captured identities.

Guests: the two retained 7D-1 client backups (hash-checked against their baselines) and
this phase's fresh client0 backup (must equal the 7D-1 client0 guest). Identity, SDK and
combat session-code forms come from every retained private events.jsonl capture
(7C-9 and 7D-1). Nothing secret is written; only counts and matching paths.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from server.dev_gateway.protocol import decode  # noqa: E402
import msgpack  # noqa: E402

PREVIOUS = OUT.parent / 'phase7d1-dynamic-collision'


if __name__ == '__main__':
    guests = []
    for folder in (PREVIOUS / 'client0/private', PREVIOUS / 'client1/private', OUT / 'private/client0'):
        raw = (folder / 'Documents/project-guest-v1').read_bytes()
        baseline = json.loads((folder / 'documents-before.json').read_text())
        assert hashlib.sha256(raw).hexdigest() == baseline['project-guest-v1']
        guests.append(raw)
    assert guests[2] == guests[0] and guests[0] != guests[1]
    credentials = json.loads((ROOT / '.local/postgres/credentials.json').read_text())
    secrets = set(guests) | {value.encode() for value in credentials.values()}
    identities, sdk, codes = set(), set(), set()
    for base in (OUT / 'private', PREVIOUS / 'private', PREVIOUS / 'client0/private', PREVIOUS / 'client1/private',
                 OUT.parent / 'phase7c9-collision-replication/private'):
        for path in base.rglob('events.jsonl'):
            for line in path.read_text().splitlines():
                row = json.loads(line)
                if row['event'] == 'post_reply_rpc' and row['method_index'] == 3:
                    fields = decode(bytes.fromhex(row['frame_hex'])[6:], 'EntityMessage')
                    raw = fields.get('parameters', b'')
                    parameters = msgpack.unpackb(raw, raw=True, strict_map_key=False) if raw else {}
                    if isinstance(parameters, dict):
                        for name in (b'sauth', b'device_token'):
                            value = parameters.get(name)
                            if isinstance(value, bytes) and len(value) > 20:
                                sdk.add(value)
                elif row['event'] == 'combat_frame' and row['method_index'] == 2:
                    fields = decode(bytes.fromhex(row['frame_hex'])[6:], 'ConnectServerRequest')
                    for key in ('authmsg', 'deviceid'):
                        value = fields[key]
                        identities.update((value, value.hex().encode()))
                elif row['event'] == 'combat_response' and row.get('method') == 'ConnectCombatSuccCb':
                    fields = decode(bytes.fromhex(row['plain_frame_hex'])[6:], 'EntityMessage')
                    value = msgpack.unpackb(fields['parameters'], raw=False)['code']
                    codes.update((value, value.hex().encode()))
    secrets.update(identities | sdk | codes)
    listed = subprocess.run(['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'],
                            cwd=ROOT, capture_output=True, check=True).stdout
    matches, checked = [], 0
    for raw in listed.split(b'\0'):
        if not raw:
            continue
        path = ROOT / raw.decode('utf8')
        if not path.is_file():
            continue
        checked += 1
        data = path.read_bytes()
        if any(secret in data for secret in secrets if secret):
            matches.append(path.relative_to(ROOT).as_posix())
    ignored = subprocess.run(['git', 'check-ignore', '-q', str(OUT / 'private/client0/Documents/project-guest-v1')],
                             cwd=ROOT).returncode == 0
    value = dict(publishable_files_checked=checked, raw_secret_matches=matches,
        independent_guest_credentials_checked=2, fresh_probe_backup_guest_matches_client0=True,
        project_database_secrets_checked=True, sdk_values_checked=len(sdk),
        device_identity_forms_checked=len(identities), combat_session_code_forms_checked=len(codes),
        private_evidence_ignored=ignored)
    assert ignored
    (OUT / 'secret_audit.json').write_text(json.dumps(value, indent=2) + '\n')
    print(json.dumps(value))
    raise SystemExit(1 if matches else 0)
