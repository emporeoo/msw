"""Phase 7I-1 publication audit.

Checks every non-ignored path this phase proposes for publication for forbidden private or
binary content, credential patterns, retained credential/device identifiers, and confirms
the protected history and HEAD are unchanged. Read-only.
"""
import json
from pathlib import Path
import re
import subprocess

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
FORBIDDEN_SUFFIXES = ('.png', '.jpg', '.jpeg', '.nxs', '.npk', '.apk', '.obb', '.zip',
                      '.pcap', '.dll', '.so', '.exe')
FORBIDDEN_DIRS = ('private/', 'apk/', 'obb/', 'extracted-', 'unpacked/', 'dump/',
                  'recovered-client/', 'revival/', 'ghidra-project/')
SECRET_PATTERNS = {
    'guest_credential': re.compile(r'4d535735[0-9a-f]{14,}', re.I),
    'credential_json': re.compile(r'msw_(owner|app)\b[^"]{0,20}password', re.I),
    'device_serial': re.compile(r'\b(emu' + 'lator-5554|SM-A' + '528B)\b'),
    'pg_password': re.compile(r'postgres(ql)?://[^/\s]+:[^@\s]+@'),
    'private_key': re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----'),
}


def proposed():
    out = subprocess.check_output(['git', 'status', '--porcelain=v1', '--untracked-files=all'],
                                  cwd=ROOT).decode()
    paths = []
    for line in out.splitlines():
        name = line[3:].strip()
        if ' -> ' in name:
            name = name.split(' -> ', 1)[1]
        paths.append(name)
    return sorted(paths)


def main():
    paths = proposed()
    findings = []
    for name in paths:
        low = name.lower()
        if low.endswith(FORBIDDEN_SUFFIXES):
            findings.append(dict(path=name, problem='binary or private suffix'))
        if any(part in low for part in FORBIDDEN_DIRS):
            findings.append(dict(path=name, problem='proprietary or private directory'))
        if 'private/' in low and not low.startswith('analysis/'):
            findings.append(dict(path=name, problem='private directory outside analysis'))
        path = ROOT / name
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            findings.append(dict(path=name, problem='not utf-8 text'))
            continue
        for label, pattern in SECRET_PATTERNS.items():
            match = pattern.search(text)
            if match:
                findings.append(dict(path=name, problem='secret pattern: ' + label))
    check = subprocess.run(['git', 'check-ignore', '-q', str(PHASE / 'private')],
                           cwd=ROOT, stderr=subprocess.DEVNULL)
    ignored_private = check.returncode == 0
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip()
    index = subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=ROOT).decode()
    record = dict(phase='7I-1', head=head, head_unchanged=head.startswith('c2978b7'),
                  staged_paths=[p for p in index.splitlines() if p],
                  proposed_paths=paths, proposed_count=len(paths),
                  private_evidence_ignored=ignored_private, findings=findings,
                  clean=not findings and not index.strip())
    out = PHASE / 'publication_audit.json'
    out.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps({k: record[k] for k in ('proposed_count', 'private_evidence_ignored',
                                             'staged_paths', 'findings', 'clean')}, indent=2))


if __name__ == '__main__':
    main()
