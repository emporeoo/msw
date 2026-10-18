"""Audit proposed review files without rewriting historical publication records."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
PHASE = OUT.parent
EXCLUDED = 'analysis/phase7g2b-economy-leveling/supersession_proposal.md'


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--label', default='continuation')
    args = cli.parse_args()
    assert re.fullmatch('[a-z0-9-]+', args.label)
    destination = OUT / ('secret_audit_' + args.label + '.json')
    assert not destination.exists()
    secrets = set()
    for number in (0, 1):
        source = ROOT / ('analysis/phase7d1-dynamic-collision/client%d/private/Documents/project-guest-v1' % number)
        secrets.add(source.read_bytes().strip())
    credentials = json.loads((ROOT / '.local/postgres/credentials.json').read_text())
    secrets.update(value.encode() for value in credentials.values() if len(value) >= 6)
    assert len(secrets) >= 4 and all(secrets)
    output = subprocess.run(['git', 'status', '--porcelain=v1', '--untracked-files=all'],
                            cwd=ROOT, capture_output=True, text=True, check=True).stdout
    files = sorted({line[3:] for line in output.splitlines()
                    if (ROOT / line[3:]).is_file() and '/private/' not in line[3:]})
    patterns = {
        'password literal': re.compile(rb'password\s*[=:]\s*[\'\"][^\'\"]{6,}', re.I),
        'database URI': re.compile(rb'postgres(?:ql)?://[^\s\"\']+:[^\s\"\']+@'),
        'bearer literal': re.compile(rb'\bBearer\s+[A-Za-z0-9._\-]{20,}'),
        'email address': re.compile(rb'[A-Za-z0-9_.+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')}
    matches = []
    for name in files:
        if name == EXCLUDED or name == destination.relative_to(ROOT).as_posix():
            continue
        data = (ROOT / name).read_bytes()
        reasons = (['retained credential bytes'] if any(value in data for value in secrets) else [])
        reasons += [reason for reason, pattern in patterns.items() if pattern.search(data)]
        if reasons:
            matches.append(dict(path=name, reasons=reasons))
    entry = json.loads((OUT / 'entry_hashes.json').read_text())
    preserved = hashlib.sha256((ROOT / EXCLUDED).read_bytes()).hexdigest() == entry[EXCLUDED]
    assert preserved, 'do not edit historical identifying prose as an audit workaround'
    private_ignored = subprocess.run(['git', 'check-ignore', '-q',
        'analysis/phase7g2b-economy-leveling/private/probe'], cwd=ROOT).returncode == 0
    record = dict(scope='Proposed review/publication files only; no publication performed',
        scanned=len(files)-1, retained_secret_values=len(secrets), matches=matches,
        private_ignored=private_ignored, clean=not matches and private_ignored,
        excluded_preexisting_identifying_prose=[dict(path=EXCLUDED, unchanged=True,
            reason='Historical account-picker prose contains personal identifiers. Excluded from proposed publication; private entry original retained. Resolve publication treatment before any future commit.')])
    destination.write_text(json.dumps(record, indent=2)+'\n')
    print(json.dumps(record, indent=2))
    raise SystemExit(0 if record['clean'] else 1)
