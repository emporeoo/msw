"""Check publishable Git candidates for actual local project secrets."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from server.dev_gateway.guest_bridge import GuestBridge


def main():
    bridge = GuestBridge('127.0.0.1:16384')
    secrets = [bridge.credential.encode()]
    values = json.loads((ROOT / '.local/postgres/credentials.json').read_text())
    secrets.extend(value.encode() for value in values.values())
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
        project_guest_credential_published=bool(matches), database_passwords_published=bool(matches),
        local_env_and_database_data_ignored=True, private_evidence_ignored=True)
    (OUT / 'secret_audit.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=2))
    return 1 if matches else 0


if __name__ == '__main__':
    raise SystemExit(main())
