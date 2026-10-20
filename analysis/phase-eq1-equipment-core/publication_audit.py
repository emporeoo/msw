"""Audit the bounded public candidate without exposing retained private values."""
import json
import re
import subprocess
import sys

from preflight import PHASE, ROOT, git, sha, verify


def main():
    label = sys.argv[1]
    if not re.fullmatch('[a-z0-9-]+', label):
        raise ValueError('invalid label')
    target = PHASE / ('publication-audit-' + label + '.json')
    if target.exists():
        raise ValueError('fresh audit label required')
    entry = verify()
    changed = git('diff', '--name-only').splitlines()
    allowed = {'HANDOFF.md', 'ROADMAP.md', 'server/combat_gateway/README.md',
        'server/combat_gateway/combat_damage.py', 'server/combat_gateway/gameplay_start.py',
        'server/combat_gateway/hero_attributes.py', 'server/combat_gateway/match_end.py'}
    assert set(changed) <= allowed, 'unexpected tracked changes'
    files = {ROOT / name for name in changed}
    files.update(p for p in PHASE.rglob('*') if p.is_file() and 'private' not in p.parts
                 and '__pycache__' not in p.parts and not p.name.startswith('publication-audit-'))
    files.update(ROOT / ('server/combat_gateway/' + name) for name in ('equipment.py', 'equipment_data.json'))
    known = list(json.loads((ROOT / '.local/postgres/credentials.json').read_text()).values())
    known.append((PHASE / 'private/client0/Documents/project-guest-v1').read_text().strip())
    patterns = [rb'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----',
        rb'postgres(?:ql)?://[^\s:\"\']+:[^\s@\"\']+@',
        rb'(?:api[_-]?key|access[_-]?token|password)\s*[:=]\s*[\"\'][A-Za-z0-9+/=_-]{24,}']
    for path in sorted(files):
        assert path.suffix in ('.py', '.md', '.json'), 'unexpected public file type'
        raw = path.read_bytes()
        assert not any(len(v) > 10 and v.encode() in raw for v in known), 'retained secret in ' + str(path.relative_to(ROOT))
        assert not any(re.search(pattern, raw, re.I) for pattern in patterns), 'secret-like literal in ' + str(path.relative_to(ROOT))
    private = [p.relative_to(ROOT).as_posix() for p in (PHASE / 'private').rglob('*') if p.is_file()]
    result = subprocess.run(['git', 'check-ignore', '-z', '--stdin'], cwd=ROOT,
        input=('\0'.join(private) + '\0').encode(), capture_output=True)
    assert set(result.stdout.decode().strip('\0').split('\0')) == set(private), 'private evidence is not all ignored'
    assert not any('/private/' in n for n in git('ls-files', PHASE.relative_to(ROOT).as_posix()).splitlines())
    record = dict(phase='EQ-1', verdict='PASS', protected_paths=len(entry['protected']),
        protected_history_identical=True, new_test_supersessions=0, index_empty=True,
        retained_secret_matches=0, secret_pattern_matches=0, private_files_ignored=len(private),
        proprietary_source_or_binary_in_candidate=False,
        public_candidate_sha256={p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(files)})
    target.write_text(json.dumps(record, indent=2) + '\n')
    print('PASS:', len(files), 'public files;', len(private), 'private files ignored; no secret matches; history/index unchanged')


if __name__ == '__main__':
    main()
