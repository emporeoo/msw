"""Publishable-file secret audit for Phase 7G-2B.

Scans every file this phase adds or modifies outside an ignored ``private/``
directory for the retained guest credentials, the project database credentials and
common token shapes. Writes counts and matching paths only, never a secret.
"""
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
PHASE = 'analysis/phase7g2b-economy-leveling/'

PATTERNS = (
    re.compile(rb'password\s*[=:]\s*[\'\"][^\'\"]{6,}'),
    re.compile(rb'postgres(?:ql)?://[^\s\"\']+:[^\s\"\']+@'),
    re.compile(rb'\bBearer\s+[A-Za-z0-9._\-]{20,}'),
)


def guest_material():
    values = set()
    for folder in (OUT.parent / 'phase7d1-dynamic-collision/client0/private',
                   OUT.parent / 'phase7d1-dynamic-collision/client1/private'):
        path = folder / 'Documents/project-guest-v1'
        if path.is_file():
            values.add(path.read_bytes().strip())
    return values


def credentials():
    path = ROOT / '.local/postgres/credentials.json'
    if not path.is_file():
        return set()
    return {value.encode() for value in json.loads(path.read_text()).values() if len(value) >= 6}


def publishable():
    listed = subprocess.run(('git', 'status', '--porcelain=v1', '--untracked-files=all'),
                            cwd=ROOT, capture_output=True, text=True, check=True).stdout
    paths = []
    for line in listed.splitlines():
        path = line[3:].strip()
        if '/private/' in path or path.endswith('/private'):
            continue
        candidate = ROOT / path
        if candidate.is_file():
            paths.append(path)
    for name in ('REPORT.md', 'REVIEW_PACKAGE.md', 'unresolved.md', 'supersession_proposal.md',
                 'golden_comparison.json', 'implementation_hashes.json'):
        if (OUT / name).is_file():
            paths.append(PHASE + name)
    return sorted(set(paths))


def main():
    secrets = guest_material() | credentials()
    hits = []
    scanned = 0
    for path in publishable():
        data = (ROOT / path).read_bytes()
        scanned += 1
        if any(secret in data for secret in secrets):
            hits.append(dict(path=path, reason='retained credential bytes'))
            continue
        for pattern in PATTERNS:
            if pattern.search(data):
                hits.append(dict(path=path, reason='credential-shaped literal'))
                break
    record = dict(scanned=scanned, guest_values=len(secrets), matches=hits,
                  private_ignored=bool(subprocess.run(
                      ('git', 'check-ignore', '-q', PHASE + 'private/probe'),
                      cwd=ROOT).returncode == 0),
                  clean=not hits)
    (OUT / 'secret_audit.json').write_text(json.dumps(record, indent=1, sort_keys=True) + '\n')
    print(json.dumps(record, indent=1, sort_keys=True))
    raise SystemExit(0 if not hits else 1)


if __name__ == '__main__':
    sys.exit(main())
