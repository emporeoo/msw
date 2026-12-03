"""Check assignment publication bytes and retained historical content without exposing secrets."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NATIVE = ROOT / 'analysis/phase7k0b-native-contracts'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit():
    import successors
    scoped=successors.current()
    files = [ROOT / 'HANDOFF.md', ROOT / 'ROADMAP.md']
    files.extend(ROOT / name for name in scoped)
    for folder in [HERE, NATIVE, ROOT / 'analysis/phase7j3-tower-scaling', ROOT / 'analysis/phase7k1a-shared-core',
                   ROOT / 'analysis/phase7k2-roster-shell']:
        files.extend(p for p in folder.rglob('*') if p.is_file()
                     and not set(p.relative_to(folder).parts) & {'private', '__pycache__'})
    secrets = set(json.loads((ROOT / '.local/postgres/credentials.json').read_text()).values())
    for line in (ROOT / '.env').read_text().splitlines():
        if line.startswith('MSW_DATABASE_URL='):
            password = urlparse(line.split('=', 1)[1]).password
            if password:
                secrets.add(unquote(password))
    guest = NATIVE / 'private/session0/Documents/project-guest-v1'
    secrets.add(guest.read_text().strip())
    assert all(len(value) >= 16 for value in secrets), 'unexpected short secret input'
    hits = []
    binaries = []
    patterns = [rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
                rb'AKIA[0-9A-Z]{16}', rb'(?i)(?:password|secret|token)\s*[:=]\s*[\x22\x27][A-Za-z0-9+/=_-]{24,}[\x22\x27]']
    for path in files:
        data = path.read_bytes()
        if b'\0' in data:
            binaries.append(path.relative_to(ROOT).as_posix())
        if any(value.encode() in data for value in secrets) or any(re.search(pattern, data) for pattern in patterns):
            hits.append(path.relative_to(ROOT).as_posix())
    for name in ['analysis/phase7k1a-shared-core/private/live/probe.json',
                 'analysis/phase7k2-roster-shell/private/probe.json',
                 'analysis/phase7k0b-native-contracts/private/probe.json',
                 'analysis/phase7-autonomous-foundations/private/session.txt', '.local/postgres/credentials.json',
                 'analysis/phase7k0b-native-contracts/__pycache__/cache.pyc']:
        assert subprocess.run(['git', 'check-ignore', '--quiet', name], cwd=ROOT).returncode == 0, name
    entry = json.loads((HERE / 'entry.json').read_text())
    drift = [name for name, digest in entry['tracked'].items()
             if name not in ('HANDOFF.md', 'ROADMAP.md') and sha(ROOT / name) != scoped.get(name,digest)]
    assert not subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=ROOT).strip()
    return dict(passed=not hits and not binaries and not drift, known_secret_values=len(secrets),
        scanned_files=len(files), secret_hit_files=hits, binary_files=binaries, historical_drift=drift,
        ignore_protections_verified=True, index_empty=True,
        files={p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(files)
               if not p.name.startswith(('secret_audit', 'package_manifest'))})


if __name__ == '__main__':
    result = audit()
    (HERE / 'secret_audit-sol-continuation.json').write_text(json.dumps({k: v for k, v in result.items() if k != 'files'}, indent=2) + '\n')
    (HERE / 'package_manifest-sol-continuation.json').write_text(json.dumps(result['files'], indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'files'}, indent=2))
    raise SystemExit(0 if result['passed'] else 1)
