"""Check publishable Git candidates against real local project and SDK secrets."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from server.dev_gateway.guest_bridge import GuestBridge
from server.dev_gateway.protocol import decode
import msgpack


if __name__ == '__main__':
    bridge = GuestBridge('127.0.0.1:16384')
    secrets = [bridge.credential.encode()]
    credentials = json.loads((ROOT / '.local/postgres/credentials.json').read_text())
    secrets.extend(value.encode() for value in credentials.values())
    sdk_values = set()
    for folder in (OUT / 'private').iterdir():
        if not folder.is_dir() or not (folder / 'events.jsonl').exists():
            continue
        for line in (folder / 'events.jsonl').read_text().splitlines():
            event = json.loads(line)
            if event['event'] != 'post_reply_rpc' or event['method_index'] != 3:
                continue
            fields = decode(bytes.fromhex(event['frame_hex'])[6:], 'EntityMessage')
            raw = fields.get('parameters', b'')
            parameters = msgpack.unpackb(raw, raw=True, strict_map_key=False) if raw else {}
            if isinstance(parameters, dict):
                for name in (b'sauth', b'device_token'):
                    value = parameters.get(name)
                    if isinstance(value, bytes) and len(value) > 20:
                        sdk_values.add(value)
    secrets.extend(sdk_values)
    # Combat connect_server authmsg is the device udid; check both raw and hex forms.
    udids = set()
    for frame in (OUT / 'private').glob('*/first_combat_frame.json'):
        value = bytes.fromhex(json.loads(frame.read_text())['decoded']['authmsg']['hex'])
        udids.update((value, value.hex().encode()))
    secrets.extend(udids)
    listed = subprocess.run(['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'],
        cwd=ROOT, capture_output=True, check=True).stdout
    matches, checked = [], 0
    for raw in listed.split(b'\0'):
        if not raw:
            continue
        path = ROOT / raw.decode('utf8')
        if not path.is_file():
            continue
        data = path.read_bytes()
        checked += 1
        if any(secret in data for secret in secrets):
            matches.append(path.relative_to(ROOT).as_posix())
    record = dict(publishable_files_checked=checked, raw_secret_matches=matches,
        project_guest_and_database_secrets_checked=True, sdk_raw_values_checked=len(sdk_values), device_udid_forms_checked=len(udids),
        private_evidence_ignored=True, local_env_and_database_data_ignored=True)
    (OUT / 'secret_audit.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record))
    raise SystemExit(1 if matches else 0)
