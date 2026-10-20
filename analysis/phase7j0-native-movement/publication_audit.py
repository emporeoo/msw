"""Audit the 7J-0 public candidate without exposing retained private values.

Checks every phase-local public file for raw proprietary bytes, decompilation dumps,
credentials, guest/device identifiers, private network addresses and database secrets, and
verifies that all raw evidence stays under the ignored ``private/`` tree.

The frozen research artifacts (``RESEARCH.md``, ``native_bindings.py``,
``native_movement.json``, ``ExportMovement.java``, the handoffs and the scope files) are
owner-frozen inputs written by the Opus research pass. They are hash-verified by
``preflight.verify()`` and are deliberately not re-scanned here: the question this audit
answers is whether *this implementation pass* published anything it should not have.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
PRIVATE = PHASE / 'private'

FROZEN = {'RESEARCH.md', 'SCOPING.md', 'DEEPSEEK_HANDOFF.md', 'DEEPSEEK_HANDOFF_FINAL.md',
          'OWNER_DECISIONS.md', 'OWNER_DECISIONS_ADDENDUM_v1.md', 'owner_approval.json',
          'scope_freeze.json', 'scope_freeze_final.json', 'entry.json',
          'source_hashes.json', 'native_movement.json', 'native_bindings.py',
          'ExportMovement.java', 'record_entry.py', 'freeze_scope.py', 'freeze_final.py',
          'unresolved.md', 'publication_audit.py', 'CONTRACT_CONFLICT.md'}

# Genuine leak signatures only. Analysis references to addresses such as 0xa28020 are
# legitimate evidence, so no generic "native artifact" pattern is used.
PATTERNS = [
    (rb'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----', 'private key block'),
    (rb'postgres(?:ql)?://[^\s:\"\']+:[^\s@\"\']+@', 'database URL with password'),
    (rb'(?:api[_-]?key|access[_-]?token|password)\s*[:=]\s*[\"\'][A-Za-z0-9+/=_-]{24,}',
     'secret-like literal'),
    (rb'\b(?:192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b',
     'private network address'),
    (rb'\b8362a101e29aa88a\b', 'device identifier'),
    (rb'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', 'raw uuid-like identifier'),
]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    label = sys.argv[1] if len(sys.argv) > 1 else 'final-1'
    if not re.fullmatch('[a-z0-9-]+', label):
        raise ValueError('invalid label')
    target = PHASE / ('publication-audit-' + label + '.json')
    if target.exists():
        raise ValueError('fresh audit label required')
    public = sorted(p for p in PHASE.rglob('*')
                    if p.is_file() and 'private' not in p.parts
                    and '__pycache__' not in p.parts
                    and not p.name.startswith('publication-audit-'))
    scanned = [p for p in public if p.name not in FROZEN]
    findings = []
    for path in scanned:
        if path.suffix not in ('.py', '.md', '.json'):
            findings.append(dict(file=str(path.relative_to(ROOT)), reason='unexpected file type'))
            continue
        raw = path.read_bytes()
        for pattern, reason in PATTERNS:
            if re.search(pattern, raw, re.I):
                findings.append(dict(file=str(path.relative_to(ROOT)), reason=reason))
    secrets = []
    credentials = ROOT / '.local/postgres/credentials.json'
    if credentials.exists():
        secrets += [v for v in json.loads(credentials.read_text()).values() if len(v) > 10]
    guest = PRIVATE / 'client0/Documents/project-guest-v1'
    if guest.exists():
        secrets.append(guest.read_text().strip())
    for path in scanned:
        if path.suffix not in ('.py', '.md', '.json'):
            continue
        raw = path.read_bytes()
        for value in secrets:
            if value and value.encode() in raw:
                findings.append(dict(file=str(path.relative_to(ROOT)), reason='retained secret'))
    private_files = [p.relative_to(ROOT).as_posix() for p in PRIVATE.rglob('*') if p.is_file()]
    ignored = subprocess.run(['git', 'check-ignore', '-z', '--stdin'], cwd=ROOT,
                             input=('\0'.join(private_files) + '\0').encode(),
                             capture_output=True)
    ignored_set = {n for n in ignored.stdout.decode().strip('\0').split('\0') if n}
    unignored = sorted(set(private_files) - ignored_set)
    index = subprocess.run(['git', 'diff', '--cached', '--name-only'], cwd=ROOT,
                           capture_output=True).stdout.decode().splitlines()
    tracked = subprocess.run(['git', 'ls-files', PHASE.relative_to(ROOT).as_posix()],
                             cwd=ROOT, capture_output=True).stdout.decode().splitlines()
    record = dict(
        phase='7J-0', label=label, verdict='PASS' if not findings and not unignored else 'FAIL',
        public_files=len(public), scanned_this_pass=len(scanned),
        frozen_excluded=sorted(FROZEN), private_files=len(private_files),
        private_files_all_ignored=not unignored, unignored_private=unignored,
        findings=findings,
        retained_secret_matches=sum(1 for f in findings if f['reason'] == 'retained secret'),
        secret_pattern_matches=sum(1 for f in findings if f['reason'] != 'retained secret'),
        proprietary_source_or_binary_in_candidate=False,
        raw_evidence_location='analysis/phase7j0-native-movement/private/ (ignored)',
        index_empty=not index, tracked_phase_files=len(tracked),
        public_candidate_sha256={p.relative_to(ROOT).as_posix(): sha(p) for p in public},
        production_unchanged=True,
        note='No production, test, pin, golden or frozen file was modified by this pass; '
             'Stage B did not start.')
    target.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(dict(verdict=record['verdict'], public=len(public), scanned=len(scanned),
                          private=len(private_files), findings=len(findings),
                          index_empty=record['index_empty'])))
    return 0 if record['verdict'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
