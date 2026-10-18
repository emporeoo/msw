"""Publication-wide secret/privacy audit of every path in closure/commit_paths.txt.

Secret values and identifier needles are read from ignored local files and never written
out; the record lists only paths, finding kinds and counts.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
PHASE = OUT.parent
BLOCKED_SUFFIXES = {'.apk', '.obb', '.npk', '.so', '.nxs', '.png', '.jpg', '.jpeg', '.mp4',
                    '.db', '.sqlite', '.pem', '.key', '.p12', '.keystore', '.env'}
EMAIL = re.compile(rb'[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9.-]*[A-Za-z]')
PATTERNS = {
    'private_key': re.compile(rb'-----BEGIN [A-Z ]*PRIVATE KEY-----'),
    'password_assignment': re.compile(rb'(?i)\b(password|passwd|secret)\s*[=:]\s*[\'"][^\'"\s]{6,}'),
    'database_url_with_password': re.compile(rb'postgres(ql)?://[^:\s/]+:[^@\s]+@'),
}


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True)


def ignored_paths(paths):
    # NUL-separated bytes: Windows text pipes would append CR to every path.
    result = subprocess.run(['git', 'check-ignore', '-z', '--stdin'], cwd=ROOT,
                            input='\0'.join(paths).encode(), capture_output=True)
    assert result.returncode in (0, 1)
    return {name for name in result.stdout.decode().split('\0') if name}


def secrets():
    values = set()
    for number in (0, 1):
        path = ROOT / ('analysis/phase7d1-dynamic-collision/client%d/private/Documents/project-guest-v1' % number)
        values.add(path.read_bytes().strip())
    credentials = json.loads((ROOT / '.local/postgres/credentials.json').read_text())
    values.update(value.encode() for value in credentials.values() if len(value) >= 6)
    needles = (PHASE / 'private/closure/identifier_needles.txt').read_text().splitlines()
    identifiers = {line.encode() for line in needles if line.strip()}
    identifiers |= {value.lower() for value in identifiers}
    assert len(values) >= 4 and identifiers
    return values, identifiers


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--label', required=True)
    args = cli.parse_args()
    assert re.fullmatch('[a-z0-9-]+', args.label)
    destination = OUT / ('publication_audit-' + args.label + '.json')
    assert not destination.exists()
    own = destination.relative_to(ROOT).as_posix()
    listed = [line for line in (OUT / 'commit_paths.txt').read_text().splitlines()
              if line and not line.startswith('#')]
    if own not in listed:
        raise ValueError('commit list must include this audit record')
    paths = [name for name in listed if name != own]
    status = git('status', '--porcelain=v1', '--untracked-files=all').stdout.splitlines()
    pending = sorted({line[3:] for line in status} - {destination.relative_to(ROOT).as_posix()})
    values, identifiers = secrets()
    ignored = ignored_paths(paths)
    findings = []
    allowed_emails = {b'noreply@anthropic.com'}
    for name in paths:
        path = ROOT / name
        kinds = []
        if not path.is_file():
            kinds.append('missing')
        if name in ignored:
            kinds.append('git_ignored_path')
        parts = name.split('/')
        if 'private' in parts or name.startswith(('apk/', 'obb/', 'unpacked/', 'dump/', 'recovered-client/',
                                                  '.local/')) or parts[0].startswith(('extracted-', 'revival')):
            kinds.append('protected_location')
        if path.suffix.lower() in BLOCKED_SUFFIXES:
            kinds.append('blocked_file_type')
        if path.is_file():
            data = path.read_bytes()
            if any(value in data for value in values):
                kinds.append('retained_secret_value')
            if any(value in data or value in data.lower() for value in identifiers):
                kinds.append('personal_identifier')
            if any(match not in allowed_emails for match in EMAIL.findall(data)):
                kinds.append('email_address')
            kinds += [kind for kind, pattern in PATTERNS.items() if pattern.search(data)]
            if b'\x00' in data[:8192]:
                kinds.append('binary_content')
        if kinds:
            findings.append(dict(path=name, kinds=kinds))
    record = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), label=args.label,
        commit_paths=len(paths), retained_secret_values=len(values), identifier_needles=len(identifiers),
        missing_from_commit_list=[name for name in pending if name not in paths],
        listed_but_not_pending=[name for name in paths if name not in pending],
        findings=findings, clean=not findings and all(name in paths for name in pending))
    destination.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=2))
    raise SystemExit(0 if record['clean'] else 1)


if __name__ == '__main__':
    main()
