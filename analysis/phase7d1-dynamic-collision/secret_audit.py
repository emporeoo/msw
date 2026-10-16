"""Check publishable files against both real guests and complete nested captures."""
import json
import hashlib
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from server.dev_gateway.protocol import decode
import msgpack


if __name__ == '__main__':
    guests = set()
    for folder in (OUT/'client0', OUT/'client1'):
        raw = (folder/'private/Documents/project-guest-v1').read_bytes()
        baseline = json.loads((folder/'private/documents-before.json').read_text())
        assert hashlib.sha256(raw).hexdigest()==baseline['project-guest-v1']
        guests.add(raw)
    assert len(guests)==2
    credentials = json.loads((ROOT/'.local/postgres/credentials.json').read_text())
    secrets = guests | {value.encode() for value in credentials.values()}
    identities,sdk,codes = set(),set(),set()
    for path in (OUT/'private').rglob('events.jsonl'):
        for line in path.read_text().splitlines():
            row = json.loads(line)
            if row['event']=='post_reply_rpc' and row['method_index']==3:
                fields = decode(bytes.fromhex(row['frame_hex'])[6:],'EntityMessage')
                raw = fields.get('parameters',b'')
                parameters = msgpack.unpackb(raw,raw=True,strict_map_key=False) if raw else {}
                if isinstance(parameters,dict):
                    for name in (b'sauth',b'device_token'):
                        value = parameters.get(name)
                        if isinstance(value,bytes) and len(value)>20:
                            sdk.add(value)
            elif row['event']=='combat_frame' and row['method_index']==2:
                fields = decode(bytes.fromhex(row['frame_hex'])[6:],'ConnectServerRequest')
                for key in ('authmsg','deviceid'):
                    value = fields[key]
                    identities.update((value,value.hex().encode()))
            elif row['event']=='combat_response' and row.get('method')=='ConnectCombatSuccCb':
                fields = decode(bytes.fromhex(row['plain_frame_hex'])[6:],'EntityMessage')
                value = msgpack.unpackb(fields['parameters'],raw=False)['code']
                codes.update((value,value.hex().encode()))
    secrets.update(identities|sdk|codes)
    listed = subprocess.run(['git','ls-files','--cached','--others','--exclude-standard','-z'],
                            cwd=ROOT,capture_output=True,check=True).stdout
    matches,checked = [],0
    for raw in listed.split(b'\0'):
        if not raw:
            continue
        path = ROOT/raw.decode('utf8')
        if not path.is_file():
            continue
        checked += 1
        data = path.read_bytes()
        if any(secret in data for secret in secrets if secret):
            matches.append(path.relative_to(ROOT).as_posix())
    value = dict(publishable_files_checked=checked,raw_secret_matches=matches,
        independent_guest_credentials_checked=2,project_database_secrets_checked=True,
        sdk_values_checked=len(sdk),device_identity_forms_checked=len(identities),
        combat_session_code_forms_checked=len(codes),complete_nested_jsonl_checked=True,
        private_evidence_ignored=True)
    (OUT/'secret_audit.json').write_text(json.dumps(value,indent=2)+'\n')
    print(json.dumps(value))
    raise SystemExit(1 if matches else 0)
